"""
visual_creator.py - AI Visual Generation Module for ForgeContent Studio.

Constructs a hero image prompt based on the product and brand tone,
then generates the image via Pollinations.ai (free, no API key required).
"""

import base64
import logging
import time
import urllib.parse

import requests

from settings import IMAGE_RETRIES, RETRY_BACKOFF, STYLE_MAP

logger = logging.getLogger(__name__)

# Pollinations.ai free image endpoint — no authentication needed
POLLINATIONS_URL = "https://image.pollinations.ai/prompt/{prompt}"


# ── Prompt Construction ───────────────────────────────────────────────────


def build_image_prompt(product: str, tone: str) -> str:
    """Build a detailed hero image prompt using the style map.

    Args:
        product: Product name.
        tone: Brand tone (e.g. 'premium', 'playful').

    Returns:
        Full image prompt string.
    """
    style = STYLE_MAP.get(tone.lower(), STYLE_MAP["premium"])
    prompt = (
        f"{style} of {product}. "
        "Centered composition. "
        "Soft studio lighting. "
        "16:9 aspect ratio. "
        "Shallow depth of field. "
        "Minimal background. "
        "No text. No logos. No watermark. "
        "Ultra high resolution."
    )
    return prompt


# ── Image Generation ──────────────────────────────────────────────────────


def _call_image_api(prompt: str) -> str:
    """Fetch an image from Pollinations.ai and return it as a base64 data URI.

    Pollinations is a free, no-key image generation service powered by
    Flux. It returns the image directly as binary JPEG/PNG.

    Args:
        prompt: The image generation prompt.

    Returns:
        Base64 data URI string (data:image/jpeg;base64,...).

    Raises:
        RuntimeError: On HTTP failure or non-image response.
    """
    encoded_prompt = urllib.parse.quote(prompt)
    url = (
        f"https://image.pollinations.ai/prompt/{encoded_prompt}"
        "?width=1024&height=576&model=flux&nologo=true&enhance=true"
    )

    logger.info("Requesting image from Pollinations: %s...", url[:80])

    try:
        resp = requests.get(url, timeout=90)

        if resp.status_code != 200:
            raise RuntimeError(
                f"Pollinations returned HTTP {resp.status_code}: {resp.text[:200]}"
            )

        content_type = resp.headers.get("Content-Type", "")
        if "image" not in content_type:
            raise RuntimeError(
                f"Expected image response, got Content-Type: {content_type}"
            )

        # Convert binary image to base64 data URI so it can be embedded in HTML
        fmt = "jpeg" if "jpeg" in content_type else "png"
        b64 = base64.b64encode(resp.content).decode("utf-8")
        data_uri = f"data:image/{fmt};base64,{b64}"

        logger.info(
            "Image generated via Pollinations (fmt=%s, size=%d bytes, data_uri_len=%d)",
            fmt, len(resp.content), len(data_uri),
        )
        return data_uri

    except requests.RequestException as e:
        raise RuntimeError(f"Pollinations request failed: {e}") from e


def generate_image(prompt: str) -> str:
    """Generate a hero image with retry logic.

    Args:
        prompt: The image generation prompt.

    Returns:
        Base64 data URI of the generated image, or empty string on failure.
    """
    last_exception: Exception | None = None
    for attempt in range(1, IMAGE_RETRIES + 1):
        try:
            logger.info("Image generation attempt %d/%d", attempt, IMAGE_RETRIES)
            result = _call_image_api(prompt)
            if result:
                logger.info("Image ready (len=%d)", len(result))
                return result
        except Exception as exc:
            last_exception = exc
            logger.warning("Image attempt %d failed: %s", attempt, exc)
            if attempt < IMAGE_RETRIES:
                backoff = RETRY_BACKOFF[min(attempt - 1, len(RETRY_BACKOFF) - 1)]
                time.sleep(backoff)

    logger.error(
        "Image generation failed after %d retries. Last error: %s",
        IMAGE_RETRIES,
        last_exception,
    )
    return ""
