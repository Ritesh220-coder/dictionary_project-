from concurrent.futures import ThreadPoolExecutor
import html
import json
import os
import re
import subprocess
import sys
import requests
import streamlit as st

try:
    from dotenv import load_dotenv

    load_dotenv(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".env"))
    load_dotenv()
except ImportError:
    pass

API_URL = "https://api.dictionaryapi.dev/api/v2/entries/en/"
WIKIPEDIA_API_URL = "https://en.wikipedia.org/w/api.php"
GEMINI_API_URL = "https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash:generateContent"
OPENAI_API_URL = "https://api.openai.com/v1/chat/completions"
GROQ_API_URL = "https://api.groq.com/openai/v1/chat/completions"
GROQ_MODELS_URL = "https://api.groq.com/openai/v1/models"
GROQ_MODEL = "openai/gpt-oss-20b"
GROQ_PREFERRED_MODELS = (
    "openai/gpt-oss-20b",
    "openai/gpt-oss-120b",
    "qwen/qwen3.8-27b",
    "llama-3.3-70b-versatile",
    "llama-3.1-8b-instant",
)
OPENAI_MODEL = "gpt-4o-mini"
MEDIA_HEADERS = {"User-Agent": "DictionaryAPIApp/1.0 (https://localhost)"}
SAMPLE_QUERIES = ["python", "ice cream", "serendipity", "break a leg"]
MAX_PHRASE_WORDS = 12
STOPWORDS = {
    "a", "an", "the", "is", "am", "are", "was", "were", "be", "been", "being",
    "to", "of", "in", "on", "at", "by", "for", "with", "from", "and", "or",
    "but", "it", "this", "that", "i", "you", "he", "she", "we", "they",
}

# -------------------- SVG ASSETS --------------------
BOOK_SVG = (
    '<svg class="book-svg" viewBox="0 0 80 68" fill="none" xmlns="http://www.w3.org/2000/svg" aria-hidden="true">'
    "<defs>"
    '<linearGradient id="bookLeft" x1="8" y1="8" x2="40" y2="58" gradientUnits="userSpaceOnUse">'
    '<stop offset="0%" stop-color="#38dcff"/><stop offset="100%" stop-color="#2c7bff"/>'
    "</linearGradient>"
    '<linearGradient id="bookRight" x1="40" y1="8" x2="72" y2="58" gradientUnits="userSpaceOnUse">'
    '<stop offset="0%" stop-color="#4e79ff"/><stop offset="100%" stop-color="#8b5cf6"/>'
    "</linearGradient>"
    '<linearGradient id="bookBase" x1="6" y1="54" x2="74" y2="62" gradientUnits="userSpaceOnUse">'
    '<stop offset="0%" stop-color="#19b5fe"/><stop offset="100%" stop-color="#6d5dfc"/>'
    "</linearGradient>"
    "</defs>"
    '<path d="M10 14C10 10.6863 12.6863 8 16 8H35C37.7614 8 40 10.2386 40 13V53C36.5 50.2 31.5 49 25 49H13C11.3431 49 10 47.6569 10 46V14Z" fill="url(#bookLeft)"/>'
    '<path d="M70 14C70 10.6863 67.3137 8 64 8H45C42.2386 8 40 10.2386 40 13V53C43.5 50.2 48.5 49 55 49H67C68.6569 49 70 47.6569 70 46V14Z" fill="url(#bookRight)"/>'
    '<path d="M6 21C6 19.3431 7.34315 18 9 18H10V49H25C31.5 49 36.5 50.5 40 54C43.5 50.5 48.5 49 55 49H70V18H71C72.6569 18 74 19.3431 74 21V52C74 54.2091 72.2091 56 70 56H48.5C45 56 42 57.6 40 60C38 57.6 35 56 31.5 56H10C7.79086 56 6 54.2091 6 52V21Z" fill="url(#bookBase)" opacity="0.92"/>'
    '<path d="M40 13V54" stroke="rgba(255,255,255,0.45)" stroke-width="1.6"/>'
    "</svg>"
)

ERROR_BADGE_SVG = (
    '<svg class="status-badge" viewBox="0 0 28 28" fill="none" xmlns="http://www.w3.org/2000/svg" aria-hidden="true">'
    '<circle cx="14" cy="14" r="14" fill="#ff5b69"/>'
    '<path d="M14 7.5V15.5" stroke="#ffffff" stroke-width="2.6" stroke-linecap="round"/>'
    '<circle cx="14" cy="19.8" r="1.5" fill="#ffffff"/>'
    "</svg>"
)

SUCCESS_BADGE_SVG = (
    '<svg class="status-badge" viewBox="0 0 28 28" fill="none" xmlns="http://www.w3.org/2000/svg" aria-hidden="true">'
    '<circle cx="14" cy="14" r="14" fill="#2ee5a8"/>'
    '<path d="M8.5 14.3L12.2 18L19.5 10.5" stroke="#ffffff" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round"/>'
    "</svg>"
)

AI_BADGE_SVG = (
    '<svg class="status-badge" viewBox="0 0 28 28" fill="none" xmlns="http://www.w3.org/2000/svg" aria-hidden="true">'
    "<defs>"
    '<linearGradient id="aiBadgeGrad" x1="2" y1="2" x2="26" y2="26" gradientUnits="userSpaceOnUse">'
    '<stop offset="0%" stop-color="#27c7ff"/><stop offset="100%" stop-color="#8b5cf6"/>'
    "</linearGradient>"
    "</defs>"
    '<circle cx="14" cy="14" r="14" fill="url(#aiBadgeGrad)"/>'
    '<path d="M14 6.5L15.7 11.7L21 13.5L15.7 15.3L14 20.5L12.3 15.3L7 13.5L12.3 11.7L14 6.5Z" fill="#ffffff"/>'
    "</svg>"
)

SEARCH_INPUT_ICON_DATA_URI = (
    "data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='20' height='20' "
    "viewBox='0 0 24 24' fill='none' stroke='%239ab0d9' stroke-width='2' "
    "stroke-linecap='round' stroke-linejoin='round'%3E"
    "%3Ccircle cx='11' cy='11' r='7'/%3E%3Cpath d='m20 20-3.5-3.5'/%3E%3C/svg%3E"
)

# -------------------- GLOBAL CSS --------------------
GLOBAL_CSS = f"""
    <style>
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');

    html, body, [class*="css"] {{
        font-family: 'Inter', sans-serif;
    }}

    .stApp {{
        background:
            radial-gradient(ellipse 55% 45% at 8% 12%, rgba(25, 130, 255, 0.16), transparent 70%),
            radial-gradient(ellipse 50% 50% at 94% 28%, rgba(105, 65, 255, 0.20), transparent 70%),
            radial-gradient(ellipse 65% 45% at 50% 100%, rgba(16, 42, 108, 0.45), transparent 75%),
            linear-gradient(135deg, #06132c 0%, #09173a 52%, #0d1d4d 100%);
        color: #f5f7ff;
    }}

    [data-testid="stHeader"] {{
        background: transparent;
    }}

    .block-container {{
        max-width: 840px;
        padding-top: 2.3rem;
        padding-bottom: 2.5rem;
    }}

    .hero {{
        text-align: center;
        margin: 0 auto 1.35rem auto;
    }}

    .book-wrap {{
        display: inline-flex;
        align-items: center;
        justify-content: center;
        margin-bottom: 0.3rem;
        filter: drop-shadow(0 0 24px rgba(46, 174, 255, 0.38));
    }}

    .book-svg {{
        width: 72px;
        height: 62px;
    }}

    .hero-title-row {{
        display: flex;
        align-items: center;
        justify-content: center;
        gap: 1.25rem;
        margin: 0.1rem 0 0.35rem 0;
    }}

    .hero-line-left,
    .hero-line-right {{
        flex: 1;
        max-width: 140px;
        height: 1px;
    }}

    .hero-line-left {{
        background: linear-gradient(90deg, transparent, rgba(160, 185, 235, 0.35));
    }}

    .hero-line-right {{
        background: linear-gradient(90deg, rgba(160, 185, 235, 0.35), transparent);
    }}

    .hero h1 {{
        color: #ffffff;
        font-size: clamp(2.15rem, 5vw, 3.35rem);
        font-weight: 800;
        letter-spacing: -1.4px;
        line-height: 1.08;
        margin: 0;
        white-space: nowrap;
    }}

    .hero h1 span {{
        background: linear-gradient(95deg, #27c7ff 0%, #5b86ff 45%, #8a64ff 100%);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
    }}

    .hero p {{
        color: #b7c6e4;
        font-size: 1.04rem;
        margin: 0.35rem 0 0 0;
    }}

    .st-key-search_shell {{
        background: linear-gradient(180deg, rgba(20, 38, 76, 0.78) 0%, rgba(13, 27, 58, 0.86) 100%);
        border: 1px solid rgba(98, 138, 224, 0.30) !important;
        border-radius: 22px !important;
        padding: 1.4rem 1.45rem 1.45rem 1.45rem !important;
        box-shadow: 0 24px 60px rgba(0, 0, 0, 0.42), inset 0 1px 0 rgba(255, 255, 255, 0.06);
        backdrop-filter: blur(14px);
    }}

    div[data-testid="stForm"] {{
        border: 0 !important;
        padding: 0 !important;
        background: transparent !important;
    }}

    div[data-testid="stTextInput"] [data-baseweb="input"],
    div[data-testid="stTextInput"] [data-baseweb="base-input"] {{
        background-color: rgba(11, 23, 52, 0.88) !important;
        border: 1px solid rgba(96, 126, 188, 0.38) !important;
        border-radius: 12px !important;
        min-height: 3.15rem !important;
        box-shadow: none !important;
    }}

    div[data-testid="stTextInput"] [data-baseweb="input"]:focus-within {{
        border-color: #2cb4ff !important;
        box-shadow: 0 0 0 2px rgba(44, 180, 255, 0.22) !important;
    }}

    div[data-testid="stTextInput"] input {{
        background-color: transparent !important;
        background-image: url("{SEARCH_INPUT_ICON_DATA_URI}") !important;
        background-repeat: no-repeat !important;
        background-position: 14px center !important;
        background-size: 18px 18px !important;
        color: #f5f8ff !important;
        padding-left: 2.75rem !important;
        padding-right: 0.95rem !important;
        font-size: 1rem !important;
    }}

    div[data-testid="stTextInput"] input::placeholder {{
        color: #93a7ce !important;
        opacity: 1 !important;
    }}

    div[data-testid="stFormSubmitButton"] button {{
        min-height: 3.15rem !important;
        border: 0 !important;
        border-radius: 12px !important;
        color: #ffffff !important;
        font-weight: 700 !important;
        font-size: 1rem !important;
        background: linear-gradient(100deg, #21c1ff 0%, #2b66ff 100%) !important;
        box-shadow: 0 8px 22px rgba(33, 146, 255, 0.35);
        transition: filter 0.18s ease, transform 0.18s ease, box-shadow 0.18s ease;
    }}

    div[data-testid="stFormSubmitButton"] button:hover {{
        filter: brightness(1.1);
        transform: translateY(-1px);
        box-shadow: 0 10px 26px rgba(33, 146, 255, 0.48);
    }}

    .status-card {{
        display: flex;
        align-items: flex-start;
        gap: 0.95rem;
        border-radius: 14px;
        padding: 1.05rem 1.25rem;
        margin-top: 0.25rem;
    }}

    .status-badge {{
        width: 26px;
        height: 26px;
        flex-shrink: 0;
        margin-top: 0.1rem;
    }}

    .status-body {{
        flex: 1;
        min-width: 0;
    }}

    .error-card {{
        background: linear-gradient(90deg, rgba(114, 29, 46, 0.48) 0%, rgba(86, 23, 39, 0.38) 100%);
        border: 1px solid rgba(232, 74, 98, 0.58);
        color: #f6dde2;
    }}

    .error-title {{
        color: #ff808b;
        font-size: 1.03rem;
        font-weight: 700;
        margin: 0 0 0.2rem 0;
    }}

    .error-sub {{
        color: #e7ccd2;
        font-size: 0.95rem;
        margin: 0;
        line-height: 1.45;
    }}

    .result-card {{
        background: linear-gradient(180deg, rgba(34, 54, 96, 0.64) 0%, rgba(27, 45, 84, 0.58) 100%);
        border: 1px solid rgba(114, 148, 220, 0.28);
        color: #eef3ff;
    }}

    .result-header {{
        display: flex;
        align-items: center;
        flex-wrap: wrap;
        gap: 0.55rem;
        margin-bottom: 0.35rem;
    }}

    .result-title {{
        margin: 0;
        color: #ffffff;
        font-size: 1.06rem;
        font-weight: 700;
    }}

    .word-highlight {{
        color: #3be8b0;
        font-weight: 700;
    }}

    .phonetic-pill {{
        color: #a8bde4;
        background: rgba(15, 30, 65, 0.55);
        border: 1px solid rgba(114, 148, 220, 0.25);
        border-radius: 999px;
        padding: 0.12rem 0.65rem;
        font-size: 0.84rem;
        font-style: italic;
    }}

    .def-text {{
        margin: 0.4rem 0 0 0;
        line-height: 1.6;
        color: #e4ecff;
        font-size: 0.97rem;
    }}

    .example-text {{
        color: #9fb5de;
        font-style: italic;
        font-size: 0.9rem;
        margin: 0.25rem 0 0 0;
    }}

    .pos-tag {{
        display: inline-block;
        font-size: 0.72rem;
        font-weight: 700;
        text-transform: uppercase;
        letter-spacing: 0.05em;
        color: #6bd4ff;
        background: rgba(33, 150, 243, 0.14);
        border: 1px solid rgba(64, 180, 255, 0.28);
        border-radius: 6px;
        padding: 0.08rem 0.45rem;
        margin-right: 0.45rem;
        vertical-align: 1px;
    }}

    .word-chip-label {{
        color: #3be8b0;
        font-weight: 700;
        margin-right: 0.35rem;
    }}

    .ai-card {{
        background: linear-gradient(180deg, rgba(31, 46, 94, 0.72) 0%, rgba(24, 34, 74, 0.68) 100%);
        border: 1px solid rgba(124, 110, 255, 0.38);
        color: #eef3ff;
        margin-top: 0.65rem;
    }}

    .ai-notice-card {{
        background: rgba(24, 38, 76, 0.52);
        border: 1px dashed rgba(124, 148, 220, 0.35);
        color: #b8c8e8;
        margin-top: 0.65rem;
    }}

    .tone-tag {{
        display: inline-block;
        font-size: 0.72rem;
        font-weight: 700;
        text-transform: uppercase;
        letter-spacing: 0.05em;
        color: #cbb8ff;
        background: rgba(139, 92, 246, 0.18);
        border: 1px solid rgba(155, 118, 255, 0.36);
        border-radius: 6px;
        padding: 0.1rem 0.5rem;
    }}

    .ai-section-label {{
        color: #79d4ff;
        font-size: 0.76rem;
        font-weight: 700;
        text-transform: uppercase;
        letter-spacing: 0.06em;
        margin: 0.65rem 0 0.18rem 0;
    }}

    .ai-examples {{
        margin: 0.25rem 0 0 0;
        padding-left: 1.15rem;
        color: #d7e3fc;
        font-size: 0.93rem;
        line-height: 1.55;
    }}

    .ai-examples li {{
        margin: 0.2rem 0;
    }}

    .footer {{
        display: flex;
        align-items: center;
        justify-content: center;
        gap: 1rem;
        color: #97add4;
        margin-top: 1.7rem;
        font-size: 0.92rem;
    }}

    .footer-line-left,
    .footer-line-right {{
        flex: 1;
        max-width: 115px;
        height: 1px;
    }}

    .footer-line-left {{
        background: linear-gradient(90deg, transparent, rgba(145, 170, 220, 0.25));
    }}

    .footer-line-right {{
        background: linear-gradient(90deg, rgba(145, 170, 220, 0.25), transparent);
    }}

    .footer-brand {{
        color: #29c5ff;
        font-weight: 700;
    }}

    #MainMenu, footer {{
        visibility: hidden;
    }}
    </style>
    """


# -------------------- API & DATA HELPERS --------------------
def _fetch_dictionary_entries(term: str) -> tuple[str, list | str | None]:
    """Perform an HTTP lookup for a single word or exact phrase (thread-safe)."""
    cleaned = " ".join(term.strip().split())
    if not cleaned:
        return "not_found", None

    url = API_URL + requests.utils.quote(cleaned)
    try:
        response = requests.get(url, timeout=10)
        if response.status_code == 404:
            return "not_found", None
        response.raise_for_status()
        data = response.json()
        if not data or not isinstance(data, list):
            return "not_found", None
        return "success", data
    except requests.exceptions.Timeout:
        return "error", "Request timed out. Try again."
    except requests.exceptions.ConnectionError:
        return "error", "Internet connection error!"
    except requests.exceptions.RequestException as exc:
        return "error", f"API Error: {exc}"
    except (ValueError, IndexError, KeyError, TypeError):
        return "error", "Unable to read the API response."


def tokenize_phrase(text: str) -> list[str]:
    """Extract unique words in order of appearance, prioritizing content words first if long."""
    raw_tokens = re.findall(r"[A-Za-z]+(?:'[A-Za-z]+)?", text)
    seen = set()
    ordered = []
    for tok in raw_tokens:
        low = tok.lower()
        if low not in seen:
            seen.add(low)
            ordered.append(tok)

    if len(ordered) > MAX_PHRASE_WORDS:
        content = [w for w in ordered if w.lower() not in STOPWORDS]
        if content:
            return content[:MAX_PHRASE_WORDS]
    return ordered[:MAX_PHRASE_WORDS]


@st.cache_data(ttl=3600, show_spinner=False)
def lookup_query(query: str) -> tuple[str, dict]:
    """Look up a single word, exact phrase, or multi-word sentence breakdown."""
    cleaned = " ".join(query.strip().split())
    status, payload = _fetch_dictionary_entries(cleaned)

    if status == "success":
        return "single", {"query": cleaned, "entries": payload}

    tokens = tokenize_phrase(cleaned)
    if len(tokens) <= 1:
        if status == "error":
            return "error", {"message": str(payload)}
        return "not_found", {"query": cleaned}

    # Multi-word phrase or sentence: look up each unique word concurrently
    with ThreadPoolExecutor(max_workers=min(6, len(tokens))) as pool:
        results = list(pool.map(_fetch_dictionary_entries, tokens))

    matched = []
    missing = []
    errors = []

    for token, (w_status, w_payload) in zip(tokens, results):
        if w_status == "success":
            matched.append({"token": token, "entries": w_payload})
        elif w_status == "error":
            errors.append(str(w_payload))
        else:
            missing.append(token)

    if matched:
        return "phrase", {
            "query": cleaned,
            "matched": matched,
            "missing": missing,
        }

    if errors:
        return "error", {"message": errors[0]}

    return "not_found", {"query": cleaned}


@st.cache_data(ttl=3600, show_spinner=False)
def fetch_audio_bytes(audio_url: str) -> bytes | None:
    """Download pronunciation audio bytes server-side so st.audio plays without CORS blocks."""
    if not audio_url:
        return None
    try:
        resp = requests.get(
            audio_url,
            timeout=8,
            headers=MEDIA_HEADERS,
        )
        resp.raise_for_status()
        return resp.content if resp.content else None
    except requests.exceptions.RequestException:
        return None


def _search_wikipedia_images(term: str, limit: int = 3) -> list[dict]:
    """Query Wikipedia search + pageimages for illustrative photos matching a word or phrase."""
    cleaned = " ".join(term.strip().split())
    if not cleaned:
        return []

    params = {
        "action": "query",
        "format": "json",
        "generator": "search",
        "gsrsearch": cleaned,
        "gsrlimit": 6,
        "prop": "pageimages|description",
        "piprop": "thumbnail",
        "pithumbsize": 600,
    }
    try:
        resp = requests.get(WIKIPEDIA_API_URL, params=params, headers=MEDIA_HEADERS, timeout=8)
        resp.raise_for_status()
        pages = (resp.json().get("query") or {}).get("pages") or {}
    except (requests.exceptions.RequestException, ValueError, TypeError):
        return []

    ordered_pages = sorted(pages.values(), key=lambda p: p.get("index", 999))
    found = []
    for page in ordered_pages:
        thumb = (page.get("thumbnail") or {}).get("source") or ""
        if not thumb:
            continue
        # Skip vector SVG diagrams/icons so st.image receives crisp raster photos
        if thumb.lower().split("?")[0].endswith(".svg"):
            continue
        found.append(
            {
                "title": (page.get("title") or cleaned).strip(),
                "description": (page.get("description") or "").strip(),
                "url": thumb,
            }
        )
        if len(found) >= limit:
            break
    return found


def _download_image_bytes(url: str) -> bytes | None:
    """Fetch image bytes safely with a User-Agent header."""
    if not url:
        return None
    try:
        resp = requests.get(url, headers=MEDIA_HEADERS, timeout=8)
        resp.raise_for_status()
        ctype = (resp.headers.get("Content-Type") or "").lower()
        if ctype and not ctype.startswith("image/"):
            return None
        return resp.content if resp.content else None
    except requests.exceptions.RequestException:
        return None


@st.cache_data(ttl=3600, show_spinner=False)
def fetch_visual_meanings(
    query: str,
    fallback_terms: tuple[str, ...] = (),
    limit: int = 3,
) -> list[dict]:
    """Fetch illustrative images for a word, phrase, or sentence."""
    candidates: list[dict] = []
    seen_urls: set[str] = set()

    def _add_candidates(items: list[dict]) -> None:
        for item in items:
            if item["url"] in seen_urls:
                continue
            seen_urls.add(item["url"])
            candidates.append(item)
            if len(candidates) >= limit:
                break

    _add_candidates(_search_wikipedia_images(query, limit=limit))

    # For sentences or phrases without enough direct hits, look up key content words
    if len(candidates) < limit and fallback_terms:
        content_terms = [t for t in fallback_terms if t.lower() not in STOPWORDS][:4]
        if not content_terms:
            content_terms = list(fallback_terms[:3])
        if content_terms:
            with ThreadPoolExecutor(max_workers=min(4, len(content_terms))) as pool:
                batches = list(pool.map(lambda t: _search_wikipedia_images(t, limit=1), content_terms))
            for batch in batches:
                _add_candidates(batch)
                if len(candidates) >= limit:
                    break

    if not candidates:
        return []

    with ThreadPoolExecutor(max_workers=len(candidates)) as pool:
        raw_bytes_list = list(pool.map(lambda c: _download_image_bytes(c["url"]), candidates))

    ready = []
    for item, img_bytes in zip(candidates, raw_bytes_list):
        if img_bytes:
            ready.append({**item, "bytes": img_bytes})
    return ready


def render_visual_gallery(query: str, fallback_terms: list[str] | None = None) -> None:
    """Render illustrative visual images for the searched word, phrase, or sentence."""
    if not st.session_state.get("show_images", True):
        return

    images = fetch_visual_meanings(query, tuple(fallback_terms or ()))
    if not images:
        st.caption("No visual illustrations available for this query.")
        return

    st.caption("Visual Meaning")
    cols = st.columns(len(images), gap="small")
    for col, item in zip(cols, images):
        with col:
            caption = item["title"]
            if item["description"]:
                desc = item["description"]
                if len(desc) > 55:
                    desc = desc[:52].rstrip() + "..."
                caption = f"{item['title']} — {desc}"
            st.image(item["bytes"], caption=caption, width="stretch")


def extract_phonetics(entries: list[dict]) -> tuple[str, list[tuple[str, str]]]:
    """Return first phonetic text and all unique labeled audio URLs across entries."""
    pronunciation = ""
    audio_urls = []
    seen_urls = set()

    for entry in entries:
        if not pronunciation and entry.get("phonetic"):
            pronunciation = str(entry["phonetic"]).strip()
        for p in entry.get("phonetics") or []:
            if not pronunciation and p.get("text"):
                pronunciation = str(p["text"]).strip()
            raw_audio = (p.get("audio") or "").strip()
            if not raw_audio:
                continue
            if raw_audio.startswith("//"):
                raw_audio = "https:" + raw_audio
            if raw_audio in seen_urls:
                continue
            seen_urls.add(raw_audio)

            lower_url = raw_audio.lower()
            if "-us." in lower_url:
                label = "US Audio"
            elif "-uk." in lower_url:
                label = "UK Audio"
            elif "-au." in lower_url:
                label = "AU Audio"
            else:
                label = f"Audio {len(audio_urls) + 1}" if audio_urls else "Audio"
            audio_urls.append((label, raw_audio))

    return pronunciation or "Not available", audio_urls


def extract_meanings(entries: list[dict]) -> list[dict]:
    """Merge and group meanings, examples, synonyms, and antonyms by part of speech."""
    by_pos: dict[str, dict] = {}

    for entry in entries:
        for meaning in entry.get("meanings") or []:
            pos = (meaning.get("partOfSpeech") or "N/A").strip().lower()
            bucket = by_pos.setdefault(
                pos,
                {
                    "pos": pos,
                    "definitions": [],
                    "synonyms": [],
                    "antonyms": [],
                    "_seen_defs": set(),
                },
            )

            for s in meaning.get("synonyms") or []:
                if s and s not in bucket["synonyms"]:
                    bucket["synonyms"].append(s)
            for a in meaning.get("antonyms") or []:
                if a and a not in bucket["antonyms"]:
                    bucket["antonyms"].append(a)

            for item in meaning.get("definitions") or []:
                text = (item.get("definition") or "").strip()
                if not text or text in bucket["_seen_defs"]:
                    continue
                bucket["_seen_defs"].add(text)
                bucket["definitions"].append(
                    {
                        "definition": text,
                        "example": (item.get("example") or "").strip(),
                    }
                )
                for s in item.get("synonyms") or []:
                    if s and s not in bucket["synonyms"]:
                        bucket["synonyms"].append(s)
                for a in item.get("antonyms") or []:
                    if a and a not in bucket["antonyms"]:
                        bucket["antonyms"].append(a)

    results = []
    for bucket in by_pos.values():
        if bucket["definitions"]:
            results.append(
                {
                    "pos": bucket["pos"],
                    "definitions": bucket["definitions"],
                    "synonyms": bucket["synonyms"][:10],
                    "antonyms": bucket["antonyms"][:10],
                }
            )
    return results


def _get_secret_or_env(key: str) -> str:
    """Safely read an API key from environment variables or Streamlit secrets (top-level or nested)."""
    for candidate in (key, key.lower()):
        env_val = (os.getenv(candidate) or "").strip()
        if env_val:
            return env_val

    try:
        secrets_obj = st.secrets
        for candidate in (key, key.lower()):
            if candidate in secrets_obj:
                val = secrets_obj[candidate]
                if val:
                    return str(val).strip()
        # Also search one level deep (e.g. [api] or [general] section in Streamlit Cloud secrets)
        for section_key in secrets_obj:
            section = secrets_obj[section_key]
            if hasattr(section, "get"):
                for candidate in (key, key.lower()):
                    val = section.get(candidate)
                    if val:
                        return str(val).strip()
    except Exception:
        return ""
    return ""


def _parse_ai_json(raw_text: str) -> dict | None:
    """Extract and validate structured explanation JSON from LLM text output."""
    cleaned = (raw_text or "").strip()
    if cleaned.startswith("```"):
        cleaned = re.sub(r"^```(?:json)?\s*", "", cleaned)
        cleaned = re.sub(r"\s*```$", "", cleaned)

    data = json.loads(cleaned)
    if not isinstance(data, dict):
        return None

    contextual = str(data.get("contextual_meaning") or "").strip()
    simplified = str(data.get("simplified_definition") or "").strip()
    tone_note = str(data.get("tone_note") or "").strip()
    raw_examples = data.get("examples") or []
    if isinstance(raw_examples, str):
        raw_examples = [raw_examples]
    examples = [str(ex).strip() for ex in raw_examples if str(ex).strip()][:2]

    if not contextual and not simplified:
        return None

    return {
        "contextual_meaning": contextual or simplified,
        "simplified_definition": simplified or contextual,
        "examples": examples,
        "tone_note": tone_note or "General",
    }


def _call_gemini_api(query: str, api_key: str) -> dict | None:
    """Request structured JSON explanation from the Gemini REST API."""
    prompt = (
        f'Explain the English word, idiom, phrase, or sentence "{query}". '
        "If it is an idiom or full sentence, explain the whole idiomatic or contextual meaning "
        "rather than just individual words. Return JSON with keys: "
        '"contextual_meaning" (concise accurate meaning of the whole query), '
        '"simplified_definition" (plain-English explanation for learners), '
        '"examples" (array of exactly 2 natural usage example sentences using or illustrating the query), '
        'and "tone_note" (short register/grammar label such as "Idiom · Informal", "Noun · Technical", or "Sentence · Polite").'
    )
    payload = {
        "contents": [{"parts": [{"text": prompt}]}],
        "generationConfig": {
            "temperature": 0.3,
            "responseMimeType": "application/json",
            "responseSchema": {
                "type": "OBJECT",
                "properties": {
                    "contextual_meaning": {"type": "STRING"},
                    "simplified_definition": {"type": "STRING"},
                    "examples": {"type": "ARRAY", "items": {"type": "STRING"}},
                    "tone_note": {"type": "STRING"},
                },
                "required": [
                    "contextual_meaning",
                    "simplified_definition",
                    "examples",
                    "tone_note",
                ],
            },
        },
    }
    resp = requests.post(
        GEMINI_API_URL,
        headers={"Content-Type": "application/json", "x-goog-api-key": api_key},
        json=payload,
        timeout=15,
    )
    resp.raise_for_status()
    body = resp.json()
    text = body["candidates"][0]["content"]["parts"][0]["text"]
    parsed = _parse_ai_json(text)
    if parsed:
        parsed["provider"] = "Gemini"
    return parsed


def _call_openai_compatible_api(
    query: str,
    api_key: str,
    endpoint_url: str,
    model: str,
    provider_name: str,
) -> dict | None:
    """Request structured JSON explanation from an OpenAI-compatible Chat Completions REST API."""
    system_msg = (
        "You are a clear English dictionary assistant. Respond ONLY with valid JSON containing keys: "
        '"contextual_meaning", "simplified_definition", "examples" (array of 2 concise sentences), '
        'and "tone_note" (short tone/grammar note).'
    )
    user_msg = (
        f'Explain "{query}". If it is an idiom, phrase, or sentence, give its holistic contextual '
        "and idiomatic meaning, a simple learner-friendly definition, 2 fresh usage examples, and a tone/grammar note."
    )
    payload = {
        "model": model,
        "temperature": 0.3,
        "response_format": {"type": "json_object"},
        "messages": [
            {"role": "system", "content": system_msg},
            {"role": "user", "content": user_msg},
        ],
    }
    resp = requests.post(
        endpoint_url,
        headers={
            "Content-Type": "application/json",
            "Authorization": f"Bearer {api_key}",
        },
        json=payload,
        timeout=15,
    )
    resp.raise_for_status()
    body = resp.json()
    text = body["choices"][0]["message"]["content"]
    parsed = _parse_ai_json(text)
    if parsed:
        parsed["provider"] = provider_name
    return parsed


def _discover_groq_model(api_key: str, exclude_model: str = "") -> str | None:
    """Query Groq's /models endpoint to pick an active text chat model for this account."""
    resp = requests.get(
        GROQ_MODELS_URL,
        headers={"Authorization": f"Bearer {api_key}"},
        timeout=10,
    )
    resp.raise_for_status()
    ids = [
        m.get("id")
        for m in (resp.json().get("data") or [])
        if m.get("id") and m.get("id") != exclude_model
    ]
    for candidate in GROQ_PREFERRED_MODELS:
        if candidate in ids:
            return candidate
    for model_id in ids:
        low = model_id.lower()
        if any(skip in low for skip in ("whisper", "orpheus", "guard", "tts", "stt")):
            continue
        return model_id
    return None


def _call_groq_api(query: str, api_key: str) -> dict | None:
    """Call Groq Chat Completions API, falling back to an available model if 404."""
    model = _get_secret_or_env("GROQ_MODEL") or GROQ_MODEL
    try:
        return _call_openai_compatible_api(query, api_key, GROQ_API_URL, model, "Groq")
    except requests.exceptions.HTTPError as exc:
        if exc.response is None or exc.response.status_code != 404:
            raise
        fallback_model = _discover_groq_model(api_key, exclude_model=model)
        if not fallback_model:
            raise
        return _call_openai_compatible_api(query, api_key, GROQ_API_URL, fallback_model, "Groq")


@st.cache_data(ttl=3600, show_spinner=False)
def fetch_ai_explanation(query: str, custom_key: str = "") -> tuple[str, dict | str]:
    """Fetch a cached contextual AI explanation via Groq, Gemini, or OpenAI REST APIs."""
    cleaned = " ".join(query.strip().split())
    if not cleaned:
        return "error", "No query provided."

    groq_key = _get_secret_or_env("GROQ_API_KEY")
    gemini_key = _get_secret_or_env("GEMINI_API_KEY")
    openai_key = _get_secret_or_env("OPENAI_API_KEY")

    custom = custom_key.strip()
    if custom:
        if custom.startswith("gsk_"):
            groq_key = custom
        elif custom.startswith("AIza"):
            gemini_key = custom
        else:
            openai_key = custom

    # Auto-detect Groq key if placed in OPENAI_API_KEY
    if openai_key.startswith("gsk_") and not groq_key:
        groq_key = openai_key
        openai_key = ""

    providers = []
    if groq_key:
        providers.append(("Groq", lambda: _call_groq_api(cleaned, groq_key)))
    if gemini_key:
        providers.append(("Gemini", lambda: _call_gemini_api(cleaned, gemini_key)))
    if openai_key:
        providers.append(
            ("OpenAI", lambda: _call_openai_compatible_api(cleaned, openai_key, OPENAI_API_URL, OPENAI_MODEL, "OpenAI"))
        )

    if not providers:
        return (
            "missing_key",
            "Add GROQ_API_KEY, GEMINI_API_KEY, or OPENAI_API_KEY in .env or Streamlit Secrets to unlock AI Smart Explanations.",
        )

    last_error = "Unable to generate AI explanation."
    for provider_name, caller in providers:
        try:
            result = caller()
            if result:
                return "success", result
            last_error = f"{provider_name} returned an empty or malformed JSON response."
        except requests.exceptions.Timeout:
            last_error = f"{provider_name} request timed out. Please try again."
        except requests.exceptions.ConnectionError:
            last_error = f"Could not reach {provider_name} API. Check your internet connection."
        except requests.exceptions.HTTPError as exc:
            status_code = exc.response.status_code if exc.response is not None else None
            detail = ""
            if exc.response is not None:
                try:
                    err_obj = exc.response.json().get("error") or {}
                    detail = str(err_obj.get("message") or "").strip()
                except (ValueError, AttributeError):
                    detail = ""
            if status_code in (401, 403):
                last_error = f"{provider_name} API key was rejected (HTTP {status_code}). Check your key."
            elif status_code == 429:
                last_error = f"{provider_name} rate limit reached (HTTP 429). Try again shortly."
            else:
                suffix = f": {detail}" if detail else "."
                last_error = f"{provider_name} API error (HTTP {status_code or 'unknown'}){suffix}"
        except requests.exceptions.RequestException as exc:
            last_error = f"{provider_name} request failed: {exc}"
        except (ValueError, KeyError, IndexError, TypeError):
            last_error = f"Unable to parse structured response from {provider_name}."

    return "error", last_error


def render_ai_explanation(query: str) -> None:
    """Render the AI Smart Explanation section inside the main glass shell."""
    if not st.session_state.get("show_ai", True):
        return

    custom_key = st.session_state.get("custom_ai_key", "")
    with st.spinner("Generating AI smart explanation..."):
        ai_status, ai_data = fetch_ai_explanation(query, custom_key)

    if ai_status == "missing_key":
        st.html(
            f'<div class="status-card ai-notice-card">{AI_BADGE_SVG}'
            '<div class="status-body">'
            '<div class="result-header"><p class="result-title">AI Smart Explanation</p>'
            '<span class="phonetic-pill">API key optional</span></div>'
            f'<p class="def-text">{html.escape(str(ai_data))}</p>'
            "</div></div>"
        )
        with st.expander("🔑 Paste Groq / Gemini / OpenAI API Key (for this session)", expanded=False):
            st.text_input(
                "API Key",
                key="custom_ai_key",
                type="password",
                placeholder="gsk_... or AIza... or sk-...",
                help="Stored only in your current browser session. For permanent deployment on Streamlit Cloud, add GROQ_API_KEY in App settings -> Secrets.",
            )
        return

    if ai_status == "error":
        st.html(
            f'<div class="status-card ai-notice-card">{AI_BADGE_SVG}'
            '<div class="status-body">'
            '<div class="result-header"><p class="result-title">AI Smart Explanation unavailable</p></div>'
            f'<p class="def-text">{html.escape(str(ai_data))}</p>'
            "</div></div>"
        )
        return

    examples_html = "".join(f"<li>“{html.escape(ex)}”</li>" for ex in ai_data.get("examples", []))
    examples_block = (
        '<p class="ai-section-label">Usage Examples</p>'
        f'<ul class="ai-examples">{examples_html}</ul>'
        if examples_html
        else ""
    )

    st.html(
        f'<div class="status-card ai-card">{AI_BADGE_SVG}'
        '<div class="status-body">'
        '<div class="result-header">'
        '<p class="result-title">AI Smart Explanation</p>'
        f'<span class="tone-tag">{html.escape(ai_data["tone_note"])}</span>'
        f'<span class="phonetic-pill">{html.escape(ai_data.get("provider", "LLM"))}</span>'
        "</div>"
        '<p class="ai-section-label">Contextual / Idiomatic Meaning</p>'
        f'<p class="def-text">{html.escape(ai_data["contextual_meaning"])}</p>'
        '<p class="ai-section-label">Simplified Definition</p>'
        f'<p class="def-text">{html.escape(ai_data["simplified_definition"])}</p>'
        f"{examples_block}"
        "</div></div>"
    )


def render_speech_button(text: str, label: str = "🔊 Pronounce") -> None:
    """Render a browser Web Speech API button for reliable word/phrase/sentence pronunciation."""
    js_text = json.dumps(text)
    safe_label = html.escape(label)
    speech_html = f"""
        <!DOCTYPE html>
        <html>
        <head>
        <style>
            html, body {{
                margin: 0;
                padding: 0;
                background: transparent;
                overflow: hidden;
                font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif;
            }}
            .speak-wrap {{
                display: flex;
                align-items: center;
                gap: 10px;
            }}
            .speak-btn {{
                background: linear-gradient(100deg, #1b3b77 0%, #2655ad 100%);
                color: #eef5ff;
                border: 1px solid rgba(74, 168, 255, 0.45);
                border-radius: 10px;
                padding: 7px 14px;
                font-size: 13.5px;
                font-weight: 600;
                cursor: pointer;
                transition: filter 0.15s ease, transform 0.15s ease;
            }}
            .speak-btn:hover {{
                filter: brightness(1.15);
                transform: translateY(-1px);
            }}
            .speak-status {{
                color: #9bb4e0;
                font-size: 12.5px;
            }}
        </style>
        </head>
        <body>
            <div class="speak-wrap">
                <button class="speak-btn" onclick="speakText()">{safe_label}</button>
                <span id="status" class="speak-status"></span>
            </div>
            <script>
                function speakText() {{
                    const statusEl = document.getElementById('status');
                    if (!('speechSynthesis' in window)) {{
                        statusEl.textContent = 'Browser voice not supported.';
                        return;
                    }}
                    window.speechSynthesis.cancel();
                    const utterance = new SpeechSynthesisUtterance({js_text});
                    utterance.lang = 'en-US';
                    utterance.rate = 0.95;
                    utterance.onstart = () => {{ statusEl.textContent = 'Speaking...'; }};
                    utterance.onend = () => {{ statusEl.textContent = ''; }};
                    utterance.onerror = () => {{ statusEl.textContent = 'Unable to play voice.'; }};
                    window.speechSynthesis.speak(utterance);
                }}
            </script>
        </body>
        </html>
        """
    if hasattr(st, "iframe"):
        st.iframe(speech_html, height=44)
    else:
        import streamlit.components.v1 as components

        components.html(speech_html, height=44)


def render_audio_controls(spoken_text: str, audio_urls: list[tuple[str, str]]) -> None:
    """Render MP3 audio player(s) from downloaded bytes plus browser voice pronunciation."""
    rendered_mp3 = False
    for label, url in audio_urls:
        audio_bytes = fetch_audio_bytes(url)
        if audio_bytes:
            st.caption(label)
            st.audio(audio_bytes, format="audio/mp3")
            rendered_mp3 = True
        else:
            st.caption(f"{label} (direct stream)")
            st.audio(url, format="audio/mp3")
            rendered_mp3 = True

    voice_label = "🔊 Pronounce (Voice)" if rendered_mp3 else "🔊 Pronounce"
    render_speech_button(spoken_text, label=voice_label)


def render_word_tabs(meanings: list[dict], key_prefix: str) -> None:
    """Render part-of-speech tabs with definitions, examples, synonyms, and antonyms."""
    if not meanings:
        return
    tabs = st.tabs([m["pos"].title() for m in meanings])
    for idx, group in enumerate(meanings):
        with tabs[idx]:
            for i, d in enumerate(group["definitions"], start=1):
                st.markdown(f"**Meaning {i}:** {d['definition']}")
                if d["example"]:
                    st.caption(f'Example: "{d["example"]}"')

            if group["synonyms"]:
                st.caption("Synonyms (click to search)")
                st.pills(
                    f"Synonyms ({group['pos']})",
                    options=group["synonyms"],
                    key=f"{key_prefix}_syn_{idx}",
                    on_change=select_word_from_pill,
                    args=(f"{key_prefix}_syn_{idx}",),
                    label_visibility="collapsed",
                )
            else:
                st.caption("Synonyms: Not available")

            if group["antonyms"]:
                st.caption("Antonyms (click to search)")
                st.pills(
                    f"Antonyms ({group['pos']})",
                    options=group["antonyms"],
                    key=f"{key_prefix}_ant_{idx}",
                    on_change=select_word_from_pill,
                    args=(f"{key_prefix}_ant_{idx}",),
                    label_visibility="collapsed",
                )
            else:
                st.caption("Antonyms: Not available")


def select_word_from_pill(pill_key: str) -> None:
    """Sync input and run search when user clicks a sample, synonym, antonym, or history pill."""
    chosen = st.session_state.get(pill_key)
    if not chosen:
        return
    st.session_state["word_input"] = chosen
    st.session_state["active_query"] = chosen
    st.session_state["has_searched"] = True
    st.session_state[pill_key] = None


def record_history(query: str) -> None:
    """Store up to 6 recent words/phrases without duplicates."""
    clean = " ".join(query.strip().lower().split())
    if not clean:
        return
    st.session_state["history"] = [clean] + [w for w in st.session_state["history"] if w != clean][:5]


def init_state() -> None:
    """Initialize Streamlit session state keys once per session."""
    if "word_input" not in st.session_state:
        st.session_state["word_input"] = ""
    if "active_query" not in st.session_state:
        st.session_state["active_query"] = ""
    if "has_searched" not in st.session_state:
        st.session_state["has_searched"] = False
    if "history" not in st.session_state:
        st.session_state["history"] = []
    if "custom_ai_key" not in st.session_state:
        st.session_state["custom_ai_key"] = ""


def render_ui() -> None:
    """Render the Streamlit Dictionary UI."""
    st.set_page_config(
        page_title="Dictionary API",
        page_icon="📖",
        layout="centered",
        initial_sidebar_state="collapsed",
    )
    st.html(GLOBAL_CSS)
    init_state()

    # -------------------- HEADER --------------------
    st.html(
        f'<div class="hero">'
        f'<div class="book-wrap">{BOOK_SVG}</div>'
        f'<div class="hero-title-row">'
        f'<div class="hero-line-left"></div>'
        f"<h1>Dictionary <span>API</span></h1>"
        f'<div class="hero-line-right"></div>'
        f"</div>"
        f"<p>Search any word, phrase, or sentence and get its meaning!</p>"
        f"</div>"
    )

    # -------------------- MAIN INTERACTIVE UI --------------------
    with st.container(border=True, key="search_shell"):
        with st.form("search_form", border=False, enter_to_submit=True):
            col_input, col_btn = st.columns([5, 1.4], vertical_alignment="center")
            with col_input:
                word_value = st.text_input(
                    "Enter a word, phrase, or sentence",
                    key="word_input",
                    placeholder="Enter a word, phrase, or sentence (e.g. python, ice cream, break a leg...)",
                    label_visibility="collapsed",
                )
            with col_btn:
                submitted = st.form_submit_button(
                    "Search",
                    icon=":material/search:",
                    type="primary",
                    width="stretch",
                )

        if submitted:
            st.session_state["active_query"] = " ".join(word_value.strip().split())
            st.session_state["has_searched"] = True

        col_pills, col_img_toggle, col_ai_toggle = st.columns([3.6, 1.3, 1.3], vertical_alignment="center")
        with col_pills:
            st.pills(
                "Sample searches",
                options=SAMPLE_QUERIES,
                key="sample_pills",
                on_change=select_word_from_pill,
                args=("sample_pills",),
                label_visibility="collapsed",
            )
        with col_img_toggle:
            st.toggle("Show images", value=True, key="show_images")
        with col_ai_toggle:
            st.toggle("AI Insights", value=True, key="show_ai")

        if st.session_state["has_searched"]:
            query = st.session_state["active_query"]

            if not query:
                st.html(
                    f'<div class="status-card error-card">{ERROR_BADGE_SVG}'
                    '<div class="status-body">'
                    '<p class="error-title">Please enter a word, phrase, or sentence!</p>'
                    '<p class="error-sub">Type something in the search box and press Enter or Search.</p>'
                    "</div></div>"
                )
            else:
                with st.spinner(f'Searching for "{query}"...'):
                    kind, payload = lookup_query(query)

                if kind == "not_found":
                    st.html(
                        f'<div class="status-card error-card">{ERROR_BADGE_SVG}'
                        '<div class="status-body">'
                        '<p class="error-title">Word or phrase not found!</p>'
                        '<p class="error-sub">Please check spelling.</p>'
                        "</div></div>"
                    )
                    render_ai_explanation(query)
                elif kind == "error":
                    st.html(
                        f'<div class="status-card error-card">{ERROR_BADGE_SVG}'
                        '<div class="status-body">'
                        '<p class="error-title">Unable to search!</p>'
                        f'<p class="error-sub">{html.escape(payload["message"])}</p>'
                        "</div></div>"
                    )
                elif kind == "single":
                    entries = payload["entries"]
                    searched_word = entries[0].get("word", query)
                    record_history(searched_word)
                    pronunciation, audio_urls = extract_phonetics(entries)
                    meanings = extract_meanings(entries)

                    phonetic_html = (
                        f'<span class="phonetic-pill">{html.escape(pronunciation)}</span>'
                        if pronunciation and pronunciation != "Not available"
                        else '<span class="phonetic-pill">Pronunciation: Voice ready</span>'
                    )

                    if meanings:
                        first_pos = meanings[0]["pos"]
                        first_def = meanings[0]["definitions"][0]
                        primary_html = (
                            f'<p class="def-text">'
                            f'<span class="pos-tag">{html.escape(first_pos)}</span>'
                            f'{html.escape(first_def["definition"])}</p>'
                        )
                        if first_def["example"]:
                            primary_html += (
                                f'<p class="example-text">Example: “{html.escape(first_def["example"])}”</p>'
                            )
                    else:
                        primary_html = '<p class="def-text">No definitions were provided for this entry.</p>'

                    st.html(
                        f'<div class="status-card result-card">{SUCCESS_BADGE_SVG}'
                        '<div class="status-body">'
                        '<div class="result-header">'
                        f'<p class="result-title">Meaning of <span class="word-highlight">"{html.escape(searched_word)}"</span>:</p>'
                        f"{phonetic_html}"
                        "</div>"
                        f"{primary_html}"
                        "</div></div>"
                    )

                    render_audio_controls(searched_word, audio_urls)
                    render_visual_gallery(searched_word, tokenize_phrase(query))
                    render_ai_explanation(query)
                    render_word_tabs(meanings, key_prefix="single")

                else:
                    # Multi-word phrase / sentence breakdown
                    matched = payload["matched"]
                    missing = payload["missing"]
                    record_history(query)

                    summary_items = []
                    for item in matched:
                        word_entries = item["entries"]
                        word_label = word_entries[0].get("word", item["token"])
                        word_meanings = extract_meanings(word_entries)
                        if word_meanings:
                            pos = word_meanings[0]["pos"]
                            defn = word_meanings[0]["definitions"][0]["definition"]
                            summary_items.append(
                                f'<p class="def-text">'
                                f'<span class="word-chip-label">{html.escape(word_label)}</span>'
                                f'<span class="pos-tag">{html.escape(pos)}</span>'
                                f'{html.escape(defn)}</p>'
                            )

                    missing_html = (
                        f'<p class="example-text">Not found in dictionary: {html.escape(", ".join(missing))}</p>'
                        if missing
                        else ""
                    )

                    st.html(
                        f'<div class="status-card result-card">{SUCCESS_BADGE_SVG}'
                        '<div class="status-body">'
                        '<div class="result-header">'
                        f'<p class="result-title">Phrase / Sentence Meaning for <span class="word-highlight">"{html.escape(query)}"</span>:</p>'
                        f'<span class="phonetic-pill">{len(matched)} word(s) matched</span>'
                        "</div>"
                        f'{"".join(summary_items) or "<p class=def-text>No definitions found.</p>"}'
                        f"{missing_html}"
                        "</div></div>"
                    )

                    render_speech_button(query, label="🔊 Pronounce Phrase / Sentence")
                    render_visual_gallery(query, [m["token"] for m in matched])
                    render_ai_explanation(query)

                    word_tabs = st.tabs([m["entries"][0].get("word", m["token"]) for m in matched])
                    for w_idx, item in enumerate(matched):
                        with word_tabs[w_idx]:
                            w_entries = item["entries"]
                            w_label = w_entries[0].get("word", item["token"])
                            w_pron, w_audio = extract_phonetics(w_entries)
                            if w_pron != "Not available":
                                st.caption(f"Pronunciation: {w_pron}")
                            render_audio_controls(w_label, w_audio)
                            render_word_tabs(extract_meanings(w_entries), key_prefix=f"w{w_idx}")

        if st.session_state["history"]:
            st.caption("Recent searches")
            st.pills(
                "Recent searches",
                options=st.session_state["history"],
                key="history_pills",
                on_change=select_word_from_pill,
                args=("history_pills",),
                label_visibility="collapsed",
            )

    # -------------------- FOOTER --------------------
    st.html(
        '<div class="footer">'
        '<div class="footer-line-left"></div>'
        '<div><span class="footer-brand">&lt;/&gt;</span> Powered by <span class="footer-brand">Dictionary API</span> · Wikipedia · AI</div>'
        '<div class="footer-line-right"></div>'
        "</div>"
    )


if st.runtime.exists():
    render_ui()
elif __name__ == "__main__":
    script_path = os.path.abspath(__file__)
    raise SystemExit(
        subprocess.call(
            [sys.executable, "-m", "streamlit", "run", script_path, *sys.argv[1:]],
            cwd=os.path.dirname(script_path),
        )
    )
