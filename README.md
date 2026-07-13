# ⚡ PulseForge AI

> End-to-end AI campaign engine — generate taglines, blog copy, social posts, hero images, and video concepts in one automated pipeline. **100% free. No API credits required.**

---

## What it does

Fill in a single product brief and PulseForge runs a 6-step pipeline that produces six campaign-ready assets — one by one, live in your browser.

| Step | Asset | Description |
|------|-------|-------------|
| 1 | 🏷️ **Tagline** | Punchy, tone-matched campaign tagline (≤ 10 words) |
| 2 | 📝 **Blog Intro** | ~200-word SEO-friendly blog introduction |
| 3 | 📱 **Social Posts** | Optimised copy for Twitter/X, Instagram, and LinkedIn |
| 4 | 🎨 **Visual Prompt** | Detailed image generation prompt from your brand tone |
| 5 | 🖼️ **Hero Image** | AI-generated campaign visual (Pollinations Flux) |
| 6 | 🎬 **Video Concept** | Full production brief — scenes, camera, audio, CTA |

---

## Quick start

### 1. Clone and install

```bash
git clone https://github.com/Manvitha-2905/GenAI-4-Content-Engine-.git
cd GenAI-4-Content-Engine-

python -m venv .venv
.venv\Scripts\activate          # Windows
# source .venv/bin/activate     # macOS / Linux

pip install -r requirements.txt
```

### 2. Add your API key

```bash
cp .env.example .env
```

Open `.env` and paste your [OpenRouter API key](https://openrouter.ai/keys):

```env
OPENROUTER_API_KEY=sk-or-v1-your-key-here
```

> A **free OpenRouter account** is all you need — no credits, no payment.  
> Image generation uses [Pollinations.ai](https://pollinations.ai) which requires no key at all.

### 3. Run

```bash
python -m streamlit run studio.py
```

Open **http://localhost:8501** in your browser.

---

## Try it with this example

Use these inputs to see the full pipeline in action:

| Field | Value |
|-------|-------|
| **Product Name** | EcoGrip Yoga Mat |
| **Product Description** | Comfortable, sustainable, long lasting |
| **Target Audience** | Millennials |
| **Brand Tone** | Minimal |

Hit **⚡ Generate Campaign** and watch each asset appear one by one.

---

## Project structure

```
GenAI-4-Content-Engine-/
├── studio.py           # Streamlit UI — sequential pipeline reveal
├── content_writer.py   # Tagline, blog, and social post generation
├── visual_creator.py   # Image prompt builder + Pollinations image generation
├── video_producer.py   # Video concept document generation
├── settings.py         # Models, retries, tones, few-shot examples
├── requirements.txt    # Python dependencies
├── .env.example        # Environment variable template
└── .gitignore
```

---

## Models used

All text generation goes through [OpenRouter](https://openrouter.ai) using free models. Images come from [Pollinations.ai](https://pollinations.ai).

| Task | Model | Cost |
|------|-------|------|
| Tagline, blog, social, video | `google/gemma-4-31b-it:free` | Free |
| Image generation | Pollinations Flux (1024×576) | Free |

The app has a 4-model fallback chain for text — if the primary model is rate-limited, it automatically tries the next one.

---

## Troubleshooting

**Pipeline error on first step** — Your free model may be rate-limited. Wait 30 seconds and try again.

**Image not appearing** — Pollinations can occasionally be slow. The app retries automatically. If it still fails, try again in a minute.

**`OPENROUTER_API_KEY` not found** — Make sure you copied `.env.example` to `.env` and filled in your key.

---

## Tech stack

- [Streamlit](https://streamlit.io) — UI
- [OpenRouter](https://openrouter.ai) — Free LLM API routing
- [Pollinations.ai](https://pollinations.ai) — Free image generation
- [python-dotenv](https://pypi.org/project/python-dotenv/) — Env management
- [Requests](https://docs.python-requests.org/) — HTTP client

---

## License

MIT
