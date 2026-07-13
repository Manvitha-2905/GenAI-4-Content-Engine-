"""
content_writer.py - Text generation module for ForgeContent Studio.

Handles taglines, blog introductions, and social media posts
via OpenRouter chat completions with retry + exponential backoff.

Uses free OpenRouter models with an automatic fallback chain so that
if the primary model is unavailable the next one is tried immediately.
"""

import json
import logging
import time
from typing import Any

import requests

from settings import (
    FEW_SHOT_EXAMPLES,
    OPENROUTER_API_KEY,
    OPENROUTER_BASE_URL,
    RETRY_BACKOFF,
    TEXT_MODEL,
    TEXT_RETRIES,
)

logger = logging.getLogger(__name__)

# Ordered list of free models to try. The primary model is first;
# the rest are fallbacks tried automatically on failure.
FREE_MODEL_CHAIN: list[str] = [
    TEXT_MODEL,                          # from settings / .env (primary)
    "google/gemma-4-31b-it:free",        # fallback 1
    "google/gemma-4-26b-a4b-it:free",    # fallback 2
    "openai/gpt-oss-20b:free",           # fallback 3
    "nvidia/nemotron-3-nano-30b-a3b:free", # fallback 4
]
# De-duplicate while preserving order
_seen: set[str] = set()
FREE_MODEL_CHAIN = [
    m for m in FREE_MODEL_CHAIN if not (m in _seen or _seen.add(m))  # type: ignore[func-returns-value]
]


# ── Core API Caller ───────────────────────────────────────────────────────


def _call_model(
    system_prompt: str,
    user_prompt: str,
    model: str,
    max_retries: int = TEXT_RETRIES,
) -> str:
    """Attempt one specific model with retry + exponential backoff.

    Raises:
        RuntimeError: if all retries fail.
    """
    headers = {
        "Authorization": f"Bearer {OPENROUTER_API_KEY}",
        "Content-Type": "application/json",
    }
    payload: dict[str, Any] = {
        "model": model,
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
        "max_tokens": 1024,
    }

    last_exc: Exception | None = None
    for attempt in range(1, max_retries + 1):
        try:
            logger.info("API attempt %d/%d model=%s", attempt, max_retries, model)
            resp = requests.post(
                f"{OPENROUTER_BASE_URL}/chat/completions",
                headers=headers,
                json=payload,
                timeout=60,
            )
            resp.raise_for_status()
            data = resp.json()

            # Some free models return 200 but with an error body
            if "error" in data:
                raise ValueError(f"API error body: {data['error']}")

            choices = data.get("choices")
            if not choices:
                raise ValueError(f"Empty choices in response: {str(data)[:200]}")

            content = choices[0]["message"]["content"]
            if not content or not content.strip():
                raise ValueError("Empty content in response")

            logger.info("Success on attempt %d model=%s", attempt, model)
            return content.strip()

        except Exception as exc:
            last_exc = exc
            logger.warning("Attempt %d failed (model=%s): %s", attempt, model, exc)
            if attempt < max_retries:
                # Use a longer backoff for rate-limit errors (429)
                is_rate_limit = "429" in str(exc) or "Too Many Requests" in str(exc)
                backoff = 8 if is_rate_limit else RETRY_BACKOFF[min(attempt - 1, len(RETRY_BACKOFF) - 1)]
                logger.info("Waiting %ds before retry (rate_limit=%s)", backoff, is_rate_limit)
                time.sleep(backoff)

    raise RuntimeError(
        f"Model {model} failed after {max_retries} retries: {last_exc}"
    ) from last_exc


def _call_openrouter(
    system_prompt: str,
    user_prompt: str,
    max_retries: int = TEXT_RETRIES,
    model: str = TEXT_MODEL,
) -> str:
    """Call OpenRouter with automatic fallback across free models.

    Tries the requested model first, then each fallback in order.
    Raises RuntimeError only if every model in the chain fails.
    """
    # Build chain: requested model first, then any others not already tried
    chain = [model] + [m for m in FREE_MODEL_CHAIN if m != model]

    last_exc: Exception | None = None
    for m in chain:
        try:
            return _call_model(system_prompt, user_prompt, m, max_retries)
        except RuntimeError as exc:
            logger.warning("Model %s exhausted, trying next fallback. Error: %s", m, exc)
            last_exc = exc

    raise RuntimeError(
        f"All models in the free chain failed. Last error: {last_exc}"
    ) from last_exc


# ── Tagline Generation ────────────────────────────────────────────────────


def generate_tagline(product: str, tone: str) -> str:
    """Generate a campaign tagline using dynamic few-shot prompting."""
    examples = FEW_SHOT_EXAMPLES.get(tone.lower(), FEW_SHOT_EXAMPLES["premium"])
    few_shot_block = "\n\n".join(
        f"Product: {ex[0]}\nTagline: {ex[1]}" for ex in examples
    )
    system_prompt = (
        "You are a Creative Director. Generate ONE memorable campaign tagline.\n\n"
        "Rules:\n"
        "- Maximum 10 words\n"
        "- No hashtags\n"
        "- No quotation marks\n"
        "- Emotionally engaging and easy to remember\n"
        "- Match the requested brand tone exactly\n"
        "- Output ONLY the tagline, nothing else\n\n"
        f"Examples:\n{few_shot_block}"
    )
    return _call_openrouter(
        system_prompt,
        f"Product: {product}\nTone: {tone}\n\nTagline:",
    )


# ── Blog Introduction Generation ──────────────────────────────────────────


def generate_blog_intro(product: str, audience: str, tagline: str, tone: str) -> str:
    """Write a ~200 word blog introduction using role prompting."""
    system_prompt = (
        "You are an experienced Content Strategist.\n\n"
        "Write an engaging blog introduction.\n\n"
        "Rules:\n"
        "- Approximately 200 words\n"
        "- Naturally weave the campaign tagline into the narrative\n"
        "- No headings, no markdown, no bullet points\n"
        "- Output ONLY the blog text, nothing else"
    )
    user_prompt = (
        f"Audience: {audience}\n"
        f"Product: {product}\n"
        f"Campaign Tagline: {tagline}\n"
        f"Tone: {tone}\n\n"
        "Blog Introduction:"
    )
    return _call_openrouter(system_prompt, user_prompt)


# ── Social Posts Generation ───────────────────────────────────────────────


def _validate_social_json(raw: str) -> dict[str, str] | None:
    """Parse and validate social media JSON response."""
    try:
        cleaned = raw.strip()
        # Strip markdown code fences if present
        if cleaned.startswith("```"):
            cleaned = cleaned.split("\n", 1)[-1].rsplit("```", 1)[0].strip()
        # Find JSON object boundaries in case model adds commentary
        start = cleaned.find("{")
        end = cleaned.rfind("}") + 1
        if start == -1 or end == 0:
            return None
        cleaned = cleaned[start:end]
        data: dict[str, Any] = json.loads(cleaned)
        for key in ("twitter", "instagram", "linkedin"):
            if key not in data or not isinstance(data[key], str):
                return None
        return {k: data[k] for k in ("twitter", "instagram", "linkedin")}
    except (json.JSONDecodeError, TypeError):
        return None


def generate_social_posts(product: str, audience: str, tone: str) -> dict[str, str]:
    """Generate platform-specific social posts with structured JSON output."""
    system_prompt = (
        "You are a social media copywriter.\n\n"
        "Generate platform-specific posts and return ONLY a valid JSON object.\n"
        "No markdown. No explanations. No code fences. No extra text.\n\n"
        "Required schema (output exactly this structure):\n"
        '{"twitter": "...", "instagram": "...", "linkedin": "..."}\n\n'
        "Character limits:\n"
        "- twitter: max 280 characters\n"
        "- instagram: max 2200 characters\n"
        "- linkedin: max 700 characters"
    )
    user_prompt = (
        f"Product: {product}\n"
        f"Tone: {tone}\n"
        f"Audience: {audience}\n\n"
        "JSON:"
    )

    for attempt in range(1, 4):
        raw = _call_openrouter(system_prompt, user_prompt)
        parsed = _validate_social_json(raw)
        if parsed is not None:
            return parsed
        logger.warning("Social JSON parse failed on attempt %d. Raw: %s", attempt, raw[:200])

    logger.error("Social JSON parse failed after 3 attempts, returning empty.")
    return {"twitter": "", "instagram": "", "linkedin": ""}
