"""
studio.py - ForgeContent Studio | Main UI

Sequential pipeline: each step result is revealed as it completes.
tagline → blog → social → image → video
"""

import json
import logging
import time
from typing import Any

import streamlit as st

from settings import SUPPORTED_TONES
from content_writer import generate_tagline, generate_blog_intro, generate_social_posts
from visual_creator import build_image_prompt, generate_image
from video_producer import generate_video

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger(__name__)

st.set_page_config(
    page_title="PulseForge AI",
    page_icon="⚡",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ── Styles ────────────────────────────────────────────────────────────────

st.markdown("""
<style>
  @import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700;800&family=Space+Grotesk:wght@400;500;600;700&display=swap');

  :root {
    --army-darkest:  #1a2412;
    --army-dark:     #2d3d1e;
    --army-mid:      #4a5e3a;
    --army-light:    #6b8f47;
    --army-bright:   #8ab563;
    --army-pale:     #b8d4a0;
    --accent-gold:   #c9a84c;
    --bg-page:       #0f1a0a;
    --bg-surface:    #182410;
    --bg-card:       #1e2e14;
    --bg-card-hover: #243518;
    --border-subtle: #2e3d22;
    --border-active: #4a5e3a;
    --text-primary:  #e8f0e0;
    --text-secondary:#a8bc90;
    --text-muted:    #6a7d58;
    --text-accent:   #8ab563;
    --shadow-sm: 0 2px 8px rgba(0,0,0,0.4);
    --shadow-md: 0 4px 20px rgba(0,0,0,0.5);
    --shadow-lg: 0 8px 40px rgba(0,0,0,0.6);
    --radius-sm: 8px;
    --radius-md: 12px;
    --radius-lg: 18px;
  }

  html, body, [data-testid="stApp"] {
    background-color: var(--bg-page) !important;
    font-family: 'Inter', sans-serif;
    color: var(--text-primary);
  }
  [data-testid="stMain"] { background-color: var(--bg-page) !important; }

  [data-testid="stSidebar"] {
    background: linear-gradient(180deg, var(--army-darkest) 0%, var(--bg-surface) 100%) !important;
    border-right: 1px solid var(--border-subtle) !important;
  }
  [data-testid="stSidebar"] * { color: var(--text-primary) !important; }
  [data-testid="stSidebar"] .stTextInput > div > div > input,
  [data-testid="stSidebar"] .stTextArea > div > div > textarea {
    background-color: var(--bg-card) !important;
    border: 1px solid var(--border-subtle) !important;
    border-radius: var(--radius-sm) !important;
    color: var(--text-primary) !important;
  }
  [data-testid="stSidebar"] .stTextInput > div > div > input:focus,
  [data-testid="stSidebar"] .stTextArea > div > div > textarea:focus {
    border-color: var(--army-light) !important;
    box-shadow: 0 0 0 3px rgba(74,94,58,0.3) !important;
    outline: none !important;
  }
  [data-testid="stSidebar"] .stSelectbox > div > div {
    background-color: var(--bg-card) !important;
    border: 1px solid var(--border-subtle) !important;
    border-radius: var(--radius-sm) !important;
    color: var(--text-primary) !important;
  }
  [data-testid="stSidebar"] label,
  [data-testid="stSidebar"] .stTextInput label,
  [data-testid="stSidebar"] .stTextArea label,
  [data-testid="stSidebar"] .stSelectbox label {
    color: var(--text-secondary) !important;
    font-size: 0.82rem !important;
    font-weight: 500 !important;
  }
  [data-testid="stSidebar"] .stTextInput input::placeholder,
  [data-testid="stSidebar"] .stTextArea textarea::placeholder {
    color: #7a9468 !important; opacity: 1 !important;
  }

  .stButton > button {
    background: linear-gradient(135deg, var(--army-mid) 0%, var(--army-light) 100%) !important;
    color: #fff !important; border: none !important;
    border-radius: var(--radius-md) !important;
    font-family: 'Space Grotesk', sans-serif !important;
    font-weight: 600 !important; font-size: 0.95rem !important;
    padding: 0.65rem 1.8rem !important;
    box-shadow: var(--shadow-sm) !important;
    transition: transform 0.15s ease, box-shadow 0.15s ease !important;
  }
  .stButton > button:hover {
    transform: translateY(-2px) !important;
    box-shadow: var(--shadow-md), 0 0 20px rgba(107,143,71,0.35) !important;
    filter: brightness(1.1) !important;
  }

  .stDownloadButton > button {
    background: transparent !important;
    color: var(--army-bright) !important;
    border: 1px solid var(--border-active) !important;
    border-radius: var(--radius-sm) !important;
    font-size: 0.85rem !important; font-weight: 500 !important;
    padding: 0.45rem 1.2rem !important;
    transition: background 0.2s ease, color 0.2s ease !important;
  }
  .stDownloadButton > button:hover {
    background: var(--army-mid) !important; color: #fff !important;
  }

  hr { border: none !important; border-top: 1px solid var(--border-subtle) !important; margin: 1.5rem 0 !important; }

  [data-testid="stExpander"] {
    background-color: var(--bg-card) !important;
    border: 1px solid var(--border-subtle) !important;
    border-radius: var(--radius-md) !important;
  }
  [data-testid="stExpander"] summary { color: var(--text-secondary) !important; font-weight: 500 !important; }

  [data-testid="stProgressBar"] > div > div {
    background: linear-gradient(90deg, var(--army-mid), var(--army-bright)) !important;
    border-radius: 99px !important;
  }

  ::-webkit-scrollbar { width: 6px; height: 6px; }
  ::-webkit-scrollbar-track { background: var(--bg-page); }
  ::-webkit-scrollbar-thumb { background: var(--army-mid); border-radius: 99px; }
  ::-webkit-scrollbar-thumb:hover { background: var(--army-light); }

  /* ── Card components ── */
  .forge-card {
    background: var(--bg-card);
    border: 1px solid var(--border-subtle);
    border-radius: var(--radius-lg);
    padding: 1.4rem 1.5rem;
    margin-bottom: 1.2rem;
    position: relative; overflow: hidden;
    transition: border-color 0.25s ease, box-shadow 0.25s ease, transform 0.2s ease;
  }
  .forge-card:hover {
    border-color: var(--border-active);
    box-shadow: var(--shadow-md), 0 0 0 1px rgba(74,94,58,0.15);
    transform: translateY(-1px);
  }
  .forge-card::before {
    content: ''; position: absolute; top: 0; left: 0; right: 0; height: 2px;
    background: linear-gradient(90deg, var(--army-mid), var(--army-bright), transparent);
    opacity: 0; transition: opacity 0.25s ease;
  }
  .forge-card:hover::before { opacity: 1; }

  .forge-card-empty {
    background: var(--bg-card);
    border: 1px dashed var(--border-subtle);
    border-radius: var(--radius-lg);
    padding: 1.4rem 1.5rem; margin-bottom: 1.2rem; opacity: 0.55;
  }

  .forge-card-generating {
    background: var(--bg-card);
    border: 1px solid var(--army-mid);
    border-radius: var(--radius-lg);
    padding: 1.4rem 1.5rem; margin-bottom: 1.2rem;
    box-shadow: 0 0 18px rgba(74,94,58,0.2);
    animation: pulse-border 1.8s ease-in-out infinite;
  }
  @keyframes pulse-border {
    0%, 100% { box-shadow: 0 0 18px rgba(74,94,58,0.2); border-color: var(--army-mid); }
    50%       { box-shadow: 0 0 28px rgba(107,143,71,0.4); border-color: var(--army-bright); }
  }

  .card-header { display: flex; align-items: center; gap: 0.6rem; margin-bottom: 0.9rem; }
  .card-icon {
    font-size: 1rem; width: 30px; height: 30px;
    background: rgba(74,94,58,0.3); border-radius: 7px;
    display: flex; align-items: center; justify-content: center; flex-shrink: 0;
  }
  .card-title { font-family: 'Space Grotesk', sans-serif; font-size: 0.95rem; font-weight: 600; color: var(--text-primary); margin: 0; }
  .card-badge {
    display: inline-flex; align-items: center; gap: 0.25rem;
    background: rgba(107,143,71,0.2); color: var(--army-bright);
    padding: 0.15rem 0.55rem; border-radius: 99px;
    font-size: 0.68rem; font-weight: 600; letter-spacing: 0.04em;
    border: 1px solid rgba(107,143,71,0.3); margin-left: auto;
  }
  .card-badge-working {
    display: inline-flex; align-items: center; gap: 0.25rem;
    background: rgba(201,168,76,0.15); color: #e8b84b;
    padding: 0.15rem 0.55rem; border-radius: 99px;
    font-size: 0.68rem; font-weight: 600; letter-spacing: 0.04em;
    border: 1px solid rgba(201,168,76,0.3); margin-left: auto;
  }

  .tagline-text {
    font-family: 'Space Grotesk', sans-serif;
    font-size: 1.45rem; font-weight: 700;
    color: var(--army-bright); line-height: 1.3;
    letter-spacing: -0.01em; padding: 0.4rem 0;
  }
  .body-text { font-size: 0.88rem; color: var(--text-secondary); line-height: 1.7; }
  .video-concept-text { font-size: 0.85rem; color: var(--text-secondary); line-height: 1.75; white-space: pre-wrap; }

  .social-platform {
    display: flex; align-items: flex-start; gap: 0.75rem;
    padding: 0.8rem 0; border-bottom: 1px solid var(--border-subtle);
  }
  .social-platform:last-child { border-bottom: none; }
  .platform-pill {
    display: inline-block; font-size: 0.65rem; font-weight: 700;
    letter-spacing: 0.08em; text-transform: uppercase;
    padding: 0.2rem 0.55rem; border-radius: 99px; flex-shrink: 0; margin-top: 0.1rem;
  }
  .pill-twitter   { background: rgba(29,161,242,0.15);  color: #4db3f5; border: 1px solid rgba(29,161,242,0.3); }
  .pill-instagram { background: rgba(225,48,108,0.15);  color: #f06292; border: 1px solid rgba(225,48,108,0.3); }
  .pill-linkedin  { background: rgba(10,102,194,0.15);  color: #5b9bd5; border: 1px solid rgba(10,102,194,0.3); }
  .platform-text  { font-size: 0.86rem; color: var(--text-secondary); line-height: 1.6; }

  .image-prompt-text {
    font-size: 0.82rem; color: var(--text-muted);
    font-family: 'Inter', monospace; line-height: 1.6;
    background: var(--army-darkest); border: 1px solid var(--border-subtle);
    border-radius: var(--radius-sm); padding: 0.75rem 1rem;
  }
  .hero-image-wrapper {
    border-radius: var(--radius-md); overflow: hidden; margin-top: 0.5rem;
    box-shadow: var(--shadow-md); border: 1px solid var(--border-subtle);
  }
  .hero-image-wrapper img { width: 100%; display: block; transition: transform 0.35s ease; }
  .hero-image-wrapper:hover img { transform: scale(1.02); }

  .pipeline-step { display: flex; align-items: center; gap: 0.5rem; font-size: 0.8rem; color: var(--text-muted); padding: 0.25rem 0; }
  .step-dot { width: 7px; height: 7px; border-radius: 50%; background: var(--army-mid); flex-shrink: 0; }
  .step-dot.done    { background: var(--army-bright); box-shadow: 0 0 6px var(--army-bright); }
  .step-dot.running { background: #e8b84b; box-shadow: 0 0 6px #e8b84b; animation: blink 1s ease infinite; }
  @keyframes blink { 0%,100% { opacity: 1; } 50% { opacity: 0.3; } }

  .stat-row { display: flex; gap: 0.75rem; margin-bottom: 1rem; }
  .stat-box { flex: 1; background: rgba(74,94,58,0.1); border: 1px solid var(--border-subtle); border-radius: var(--radius-sm); padding: 0.6rem 0.8rem; text-align: center; }
  .stat-num { font-family: 'Space Grotesk', sans-serif; font-size: 1.2rem; font-weight: 700; color: var(--army-bright); }
  .stat-label { font-size: 0.65rem; color: var(--text-muted); text-transform: uppercase; letter-spacing: 0.08em; }

  .forge-header { display: flex; align-items: center; gap: 0.75rem; margin-bottom: 0.25rem; }
  .forge-logo-mark {
    width: 42px; height: 42px;
    background: linear-gradient(135deg, var(--army-mid), var(--army-bright));
    border-radius: 10px; display: flex; align-items: center; justify-content: center;
    font-size: 1.3rem; box-shadow: 0 0 18px rgba(107,143,71,0.45); flex-shrink: 0;
  }
  .forge-title { font-family: 'Space Grotesk', sans-serif; font-size: 1.9rem; font-weight: 700; color: var(--text-primary); line-height: 1.1; letter-spacing: -0.02em; }
  .forge-title span { color: var(--army-bright); }
  .forge-subtitle { font-size: 0.92rem; color: var(--text-muted); margin-top: 0.3rem; margin-bottom: 1.2rem; line-height: 1.5; }
  .sidebar-section-label { font-family: 'Space Grotesk', sans-serif; font-size: 0.7rem; font-weight: 600; letter-spacing: 0.12em; text-transform: uppercase; color: var(--text-muted) !important; margin: 1.2rem 0 0.4rem 0; }
  .forge-footer { text-align: center; font-size: 0.78rem; color: var(--text-muted); padding: 1rem 0 0.5rem; border-top: 1px solid var(--border-subtle); margin-top: 1rem; }
  .forge-footer a { color: var(--army-bright); text-decoration: none; }
  .forge-footer a:hover { text-decoration: underline; }
  .tone-chip { display: inline-block; background: rgba(74,94,58,0.2); color: var(--army-pale); border: 1px solid rgba(74,94,58,0.35); border-radius: 99px; font-size: 0.72rem; font-weight: 500; padding: 0.15rem 0.6rem; margin: 0.1rem; }

  /* ── Streamlit native markdown inside video brief ── */
  [data-testid="stMarkdown"] h2 {
    font-family: 'Space Grotesk', sans-serif !important;
    font-size: 1rem !important; font-weight: 600 !important;
    color: var(--army-bright) !important;
    margin: 1.1rem 0 0.4rem !important;
    border-bottom: 1px solid var(--border-subtle);
    padding-bottom: 0.3rem;
  }
  [data-testid="stMarkdown"] h3 {
    font-size: 0.9rem !important; font-weight: 600 !important;
    color: var(--text-primary) !important; margin: 0.8rem 0 0.3rem !important;
  }
  [data-testid="stMarkdown"] p {
    font-size: 0.87rem !important; color: var(--text-secondary) !important;
    line-height: 1.7 !important; margin: 0.3rem 0 !important;
  }
  [data-testid="stMarkdown"] ul, [data-testid="stMarkdown"] ol {
    font-size: 0.87rem !important; color: var(--text-secondary) !important;
    line-height: 1.7 !important; padding-left: 1.3rem !important;
  }
  [data-testid="stMarkdown"] li { margin: 0.2rem 0 !important; }
  [data-testid="stMarkdown"] strong { color: var(--text-primary) !important; }
  [data-testid="stMarkdown"] blockquote {
    border-left: 3px solid var(--army-mid) !important;
    padding-left: 0.8rem !important; color: var(--text-muted) !important;
    font-style: italic !important; margin: 0.5rem 0 !important;
  }
</style>
""", unsafe_allow_html=True)


# ── Header ────────────────────────────────────────────────────────────────

st.markdown("""
<div class="forge-header">
  <div class="forge-logo-mark">⚡</div>
  <div>
    <div class="forge-title">Pulse<span>Forge</span> AI</div>
  </div>
</div>
<div class="forge-subtitle">
  End-to-end AI campaign engine — taglines, blog copy, social posts,
  hero images, and video concepts generated in one pipeline.
</div>
""", unsafe_allow_html=True)

# ── Session state ─────────────────────────────────────────────────────────

if "results" not in st.session_state:
    st.session_state.results: dict[str, Any] = {}
if "generated" not in st.session_state:
    st.session_state.generated = False

# ── Sidebar ───────────────────────────────────────────────────────────────

STEP_LABELS = [
    ("tagline",      "Campaign Tagline"),
    ("blog",         "Blog Introduction"),
    ("social",       "Social Posts"),
    ("image_prompt", "Visual Prompt"),
    ("image_url",    "Hero Image"),
    ("video",        "Video Concept"),
]

TONE_DESCRIPTIONS = {
    "premium":      "🏅 Photorealistic luxury",
    "playful":      "🎨 Bright & colorful",
    "eco":          "🌿 Earthy & natural",
    "professional": "💼 Clean & modern",
    "luxury":       "✨ Cinematic high-end",
    "minimal":      "⬜ Scandinavian clean",
    "friendly":     "☀️ Warm & approachable",
}

with st.sidebar:
    st.markdown("""
    <div style="display:flex;align-items:center;gap:0.5rem;padding:0.5rem 0 1.2rem;">
      <div style="font-family:'Space Grotesk',sans-serif;font-size:1.1rem;font-weight:700;color:#8ab563;">⚡ PulseForge AI</div>
    </div>
    """, unsafe_allow_html=True)

    st.markdown('<div class="sidebar-section-label">Campaign Brief</div>', unsafe_allow_html=True)

    product_name = st.text_input("Product Name", placeholder="e.g. EcoGrip Yoga Mat")
    product_desc = st.text_area("Product Description", placeholder="Describe your product in a few sentences...", height=90)
    target_audience = st.text_input("Target Audience", placeholder="e.g. Health-conscious millennials")

    st.markdown('<div class="sidebar-section-label">Brand Voice</div>', unsafe_allow_html=True)
    brand_tone = st.selectbox("Brand Tone", options=SUPPORTED_TONES, index=0)
    st.markdown(
        f'<div style="font-size:0.78rem;color:#6a7d58;margin-top:0.3rem;">'
        f'{TONE_DESCRIPTIONS.get(brand_tone, "")}</div>',
        unsafe_allow_html=True,
    )

    st.markdown('<div style="height:1.2rem;"></div>', unsafe_allow_html=True)
    generate_btn = st.button("⚡ Generate Campaign", type="primary", use_container_width=True)

    st.markdown('<div style="height:1.5rem;"></div>', unsafe_allow_html=True)
    st.markdown('<div class="sidebar-section-label">Pipeline Steps</div>', unsafe_allow_html=True)

    r = st.session_state.results
    for key, label in STEP_LABELS:
        done = bool(r.get(key))
        dot_cls = "done" if done else ""
        icon = "✓" if done else "·"
        color = "#8ab563" if done else "#6a7d58"
        st.markdown(
            f'<div class="pipeline-step">'
            f'<div class="step-dot {dot_cls}"></div>'
            f'<span style="color:{color};">{icon} {label}</span>'
            f'</div>',
            unsafe_allow_html=True,
        )

st.divider()


# ── Card Render Helpers ───────────────────────────────────────────────────

def _card(icon: str, title: str, body_html: str, badge: str = "✓ READY") -> str:
    return (
        f'<div class="forge-card">'
        f'  <div class="card-header">'
        f'    <div class="card-icon">{icon}</div>'
        f'    <div class="card-title">{title}</div>'
        f'    <div class="card-badge">{badge}</div>'
        f'  </div>'
        f'  {body_html}'
        f'</div>'
    )


def _card_generating(icon: str, title: str) -> str:
    return (
        f'<div class="forge-card-generating">'
        f'  <div class="card-header">'
        f'    <div class="card-icon">{icon}</div>'
        f'    <div class="card-title">{title}</div>'
        f'    <div class="card-badge-working">⏳ GENERATING</div>'
        f'  </div>'
        f'  <div class="body-text" style="color:#6a7d58;">Working on it…</div>'
        f'</div>'
    )


def _card_empty(icon: str, title: str, desc: str) -> str:
    return (
        f'<div class="forge-card-empty">'
        f'  <div class="card-header">'
        f'    <div class="card-icon">{icon}</div>'
        f'    <div class="card-title">{title}</div>'
        f'  </div>'
        f'  <div class="body-text" style="color:#6a7d58;">{desc}</div>'
        f'</div>'
    )


def render_tagline(placeholder: Any, tagline: str) -> None:
    with placeholder.container():
        st.markdown(
            _card("🏷️", "Campaign Tagline", f'<div class="tagline-text">{tagline}</div>'),
            unsafe_allow_html=True,
        )
        st.download_button(
            "⬇ Download Tagline", data=tagline,
            file_name="tagline.txt", mime="text/plain", key="dl_tagline",
        )


def render_blog(placeholder: Any, blog: str) -> None:
    with placeholder.container():
        st.markdown(
            _card("📝", "Blog Introduction", f'<div class="body-text">{blog}</div>'),
            unsafe_allow_html=True,
        )
        st.download_button(
            "⬇ Download Blog", data=blog,
            file_name="blog_introduction.txt", mime="text/plain", key="dl_blog",
        )


def render_social(placeholder: Any, social: dict) -> None:
    platform_meta = {
        "twitter":   ("Twitter / X",  "pill-twitter"),
        "instagram": ("Instagram",     "pill-instagram"),
        "linkedin":  ("LinkedIn",      "pill-linkedin"),
    }
    platform_html = ""
    for pid, (plabel, pcls) in platform_meta.items():
        text = social.get(pid, "")
        if text:
            platform_html += (
                f'<div class="social-platform">'
                f'  <span class="platform-pill {pcls}">{plabel}</span>'
                f'  <span class="platform-text">{text}</span>'
                f'</div>'
            )
    with placeholder.container():
        st.markdown(
            _card("📱", "Social Media Posts", platform_html),
            unsafe_allow_html=True,
        )
        social_json = json.dumps(social, indent=2)
        with st.expander("View Raw JSON"):
            st.code(social_json, language="json")
        st.download_button(
            "⬇ Download Social Posts (JSON)", data=social_json,
            file_name="social_posts.json", mime="application/json", key="dl_social",
        )


def render_image_prompt(placeholder: Any, prompt: str) -> None:
    with placeholder.container():
        st.markdown(
            _card("🎨", "Visual Prompt", f'<div class="image-prompt-text">{prompt}</div>'),
            unsafe_allow_html=True,
        )


def render_image(placeholder: Any, image_url: str) -> None:
    with placeholder.container():
        if image_url:
            st.markdown(
                _card(
                    "🖼️", "Hero Image",
                    f'<div class="hero-image-wrapper"><img src="{image_url}" alt="AI Generated Hero Image" /></div>',
                ),
                unsafe_allow_html=True,
            )
            # Download as HTML data link for base64 images, or plain text for URLs
            if image_url.startswith("data:image"):
                # Extract format
                fmt = "png"
                if "jpeg" in image_url[:25] or "jpg" in image_url[:25]:
                    fmt = "jpg"
                st.markdown(
                    f'<a href="{image_url}" download="hero_image.{fmt}" '
                    f'style="display:inline-block;margin-top:0.5rem;padding:0.45rem 1.2rem;'
                    f'background:transparent;color:#8ab563;border:1px solid #4a5e3a;'
                    f'border-radius:8px;font-size:0.85rem;text-decoration:none;">⬇ Download Image</a>',
                    unsafe_allow_html=True,
                )
            else:
                st.download_button(
                    "⬇ Download Image URL", data=image_url,
                    file_name="hero_image_url.txt", mime="text/plain", key="dl_image",
                )
        else:
            st.markdown(
                _card_empty("🖼️", "Hero Image", "Image generation failed. Check API credits."),
                unsafe_allow_html=True,
            )


def render_video(placeholder: Any, video: str) -> None:
    with placeholder.container():
        if video:
            # Card header via HTML, body via st.markdown so markdown renders properly
            st.markdown(
                '<div class="forge-card" style="padding-bottom:0.5rem;">'
                '  <div class="card-header">'
                '    <div class="card-icon">🎬</div>'
                '    <div class="card-title">Video Concept</div>'
                '    <div class="card-badge">✓ READY</div>'
                '  </div>'
                '  <div style="font-size:0.75rem;color:#6a7d58;margin-bottom:0.8rem;'
                '       border:1px solid #2e3d22;border-radius:6px;padding:0.4rem 0.7rem;'
                '       background:rgba(74,94,58,0.08);">'
                '    📋 Production brief — scenes, camera, lighting, audio &amp; CTA for a 5–8 sec ad'
                '  </div>',
                unsafe_allow_html=True,
            )
            st.markdown(video)
            st.markdown('</div>', unsafe_allow_html=True)
            st.download_button(
                "⬇ Download Video Brief", data=video,
                file_name="video_concept.md", mime="text/markdown", key="dl_video",
            )
        else:
            st.markdown(
                _card_empty("🎬", "Video Concept", "Video concept generation failed."),
                unsafe_allow_html=True,
            )


# ── Sequential Pipeline ───────────────────────────────────────────────────

def run_pipeline_sequential(
    product: str, audience: str, tone: str,
    col1_slots: dict, col2_slots: dict,
    progress_bar: Any,
) -> dict[str, Any]:
    """
    Run each pipeline step one at a time, rendering each result
    immediately into its placeholder as soon as it's ready.

    Layout:
      col1: tagline, blog, social
      col2: image_prompt, hero image, video concept
    """
    results: dict[str, Any] = {}

    # Show all cards as "waiting" placeholders first
    col1_slots["tagline"].markdown(
        _card_empty("🏷️", "Campaign Tagline", "Waiting…"), unsafe_allow_html=True
    )
    col1_slots["blog"].markdown(
        _card_empty("📝", "Blog Introduction", "Waiting…"), unsafe_allow_html=True
    )
    col1_slots["social"].markdown(
        _card_empty("📱", "Social Media Posts", "Waiting…"), unsafe_allow_html=True
    )
    col2_slots["image_prompt"].markdown(
        _card_empty("🎨", "Visual Prompt", "Waiting…"), unsafe_allow_html=True
    )
    col2_slots["image_url"].markdown(
        _card_empty("🖼️", "Hero Image", "Waiting…"), unsafe_allow_html=True
    )
    col2_slots["video"].markdown(
        _card_empty("🎬", "Video Concept", "Waiting…"), unsafe_allow_html=True
    )

    try:
        # ── Step 1: Tagline ───────────────────────────────────────────────
        progress_bar.progress(5, text="⚡ Generating campaign tagline…")
        col1_slots["tagline"].markdown(
            _card_generating("🏷️", "Campaign Tagline"), unsafe_allow_html=True
        )
        tagline = generate_tagline(product=product, tone=tone)
        results["tagline"] = tagline
        render_tagline(col1_slots["tagline"], tagline)
        progress_bar.progress(20, text="✅ Tagline done — writing blog introduction…")
        time.sleep(2)

        # ── Step 2: Blog ──────────────────────────────────────────────────
        col1_slots["blog"].markdown(
            _card_generating("📝", "Blog Introduction"), unsafe_allow_html=True
        )
        blog = generate_blog_intro(
            product=product, audience=audience, tagline=tagline, tone=tone
        )
        results["blog"] = blog
        render_blog(col1_slots["blog"], blog)
        progress_bar.progress(38, text="✅ Blog done — composing social posts…")
        time.sleep(2)

        # ── Step 3: Social posts ──────────────────────────────────────────
        col1_slots["social"].markdown(
            _card_generating("📱", "Social Media Posts"), unsafe_allow_html=True
        )
        social = generate_social_posts(product=product, audience=audience, tone=tone)
        results["social"] = social
        render_social(col1_slots["social"], social)
        progress_bar.progress(55, text="✅ Social posts done — building visual prompt…")
        time.sleep(2)

        # ── Step 4: Image prompt (instant) ────────────────────────────────
        col2_slots["image_prompt"].markdown(
            _card_generating("🎨", "Visual Prompt"), unsafe_allow_html=True
        )
        image_prompt = build_image_prompt(product=product, tone=tone)
        results["image_prompt"] = image_prompt
        render_image_prompt(col2_slots["image_prompt"], image_prompt)
        progress_bar.progress(62, text="✅ Visual prompt ready — generating hero image…")

        # ── Step 5: Image ─────────────────────────────────────────────────
        col2_slots["image_url"].markdown(
            _card_generating("🖼️", "Hero Image"), unsafe_allow_html=True
        )
        image_url = generate_image(prompt=image_prompt)
        results["image_url"] = image_url
        render_image(col2_slots["image_url"], image_url)
        progress_bar.progress(82, text="✅ Hero image ready — writing video concept…")
        time.sleep(2)

        # ── Step 6: Video concept ─────────────────────────────────────────
        col2_slots["video"].markdown(
            _card_generating("🎬", "Video Concept"), unsafe_allow_html=True
        )
        video = generate_video(
            image_url=image_url or "N/A",
            tone=tone,
            product=product,
            tagline=tagline,
        )
        results["video"] = video
        render_video(col2_slots["video"], video)
        progress_bar.progress(100, text="✅ Campaign complete!")
        time.sleep(0.5)
        progress_bar.empty()

    except Exception as exc:
        logger.error("Pipeline error: %s", exc)
        progress_bar.empty()
        msg = str(exc)
        if "402" in msg or "Insufficient credits" in msg or "credits" in msg.lower():
            st.error(
                "💳 **Insufficient API credits.** Your OpenRouter account has run out of credits. "
                "Top up at [openrouter.ai/settings/credits](https://openrouter.ai/settings/credits) and try again."
            )
        elif "401" in msg or "Unauthorized" in msg:
            st.error("🔑 **Invalid API key.** Check your `OPENROUTER_API_KEY` in the `.env` file.")
        elif "429" in msg:
            st.error("⏳ **Rate limited.** Too many requests. Wait a moment and try again.")
        else:
            st.error(f"⚠️ Pipeline error: {exc}")

    return results


# ── Main Layout ───────────────────────────────────────────────────────────

col1, col2 = st.columns([1, 1], gap="large")

if generate_btn:
    if not product_name.strip():
        st.error("⚠️ Please enter a Product Name.")
    elif not target_audience.strip():
        st.error("⚠️ Please enter a Target Audience.")
    else:
        # Reset previous results
        st.session_state.results = {}
        st.session_state.generated = False

        progress_bar = st.progress(0, text="Initialising pipeline…")

        # Create empty placeholders in each column BEFORE running the pipeline
        with col1:
            slots_col1 = {
                "tagline": st.empty(),
                "blog":    st.empty(),
                "social":  st.empty(),
            }
        with col2:
            slots_col2 = {
                "image_prompt": st.empty(),
                "image_url":    st.empty(),
                "video":        st.empty(),
            }

        results = run_pipeline_sequential(
            product=product_name,
            audience=target_audience,
            tone=brand_tone,
            col1_slots=slots_col1,
            col2_slots=slots_col2,
            progress_bar=progress_bar,
        )

        st.session_state.results = results
        st.session_state.generated = bool(results)

        if results:
            assets = sum(1 for k in ["tagline", "blog", "social", "image_prompt", "image_url", "video"] if results.get(k))
            st.success(f"✅ Campaign complete! {assets}/6 assets generated.")
        else:
            st.warning("Pipeline completed but produced no results. Check your API keys.")

elif st.session_state.generated:
    # Re-render persisted results after a page interaction (no new run)
    r = st.session_state.results
    assets = sum(1 for k in ["tagline", "blog", "social", "image_prompt", "image_url", "video"] if r.get(k))
    st.markdown(
        f'<div class="stat-row">'
        f'<div class="stat-box"><div class="stat-num">{assets}</div><div class="stat-label">Assets Ready</div></div>'
        f'<div class="stat-box"><div class="stat-num">6</div><div class="stat-label">Total Steps</div></div>'
        f'<div class="stat-box"><div class="stat-num">1</div><div class="stat-label">Pipeline Run</div></div>'
        f'</div>',
        unsafe_allow_html=True,
    )
    with col1:
        if r.get("tagline"):
            render_tagline(st.empty(), r["tagline"])
        if r.get("blog"):
            render_blog(st.empty(), r["blog"])
        if r.get("social"):
            render_social(st.empty(), r["social"])
    with col2:
        if r.get("image_prompt"):
            render_image_prompt(st.empty(), r["image_prompt"])
        render_image(st.empty(), r.get("image_url", ""))
        render_video(st.empty(), r.get("video", ""))

else:
    # Empty state — show placeholder cards before first run
    empty_left = [
        ("🏷️", "Campaign Tagline",   "Your AI-generated tagline will appear here."),
        ("📝", "Blog Introduction",  "A 200-word blog intro crafted for your audience."),
        ("📱", "Social Media Posts", "Platform-optimised posts for Twitter, Instagram & LinkedIn."),
    ]
    empty_right = [
        ("🎨", "Visual Prompt", "Structured image prompt built from your brand tone."),
        ("🖼️", "Hero Image",    "AI-generated campaign visual."),
        ("🎬", "Video Concept", "Full video production brief with scenes and direction."),
    ]
    with col1:
        for icon, title, desc in empty_left:
            st.markdown(_card_empty(icon, title, desc), unsafe_allow_html=True)
    with col2:
        for icon, title, desc in empty_right:
            st.markdown(_card_empty(icon, title, desc), unsafe_allow_html=True)

# ── Footer ────────────────────────────────────────────────────────────────

st.markdown(
    '<div class="forge-footer">'
    '⚡ PulseForge AI &nbsp;·&nbsp; '
    'Built with <a href="https://streamlit.io" target="_blank">Streamlit</a> &nbsp;·&nbsp; '
    'Powered by <a href="https://openrouter.ai" target="_blank">OpenRouter</a> &nbsp;·&nbsp; '
    'Models: GPT-4o-mini · Gemini Flash Lite Image'
    '</div>',
    unsafe_allow_html=True,
)
