# Dictionary API — Multi-API Streamlit App

An interactive, single-file Streamlit dictionary application that combines three REST APIs inside a dark glassmorphic UI:

1. **Free Dictionary REST API** (`https://api.dictionaryapi.dev/api/v2/entries/en/`) — Look up single words, exact phrases, or multi-word sentence breakdowns with parts of speech, definitions, examples, phonetics, synonyms, antonyms, and pronunciation MP3s.
2. **Wikipedia Action API** (`https://en.wikipedia.org/w/api.php`) — Fetches illustrative visual images (`Visual Meaning` gallery) for words, phrases, and key content words in sentences.
3. **LLM REST API (Groq / Gemini / OpenAI)** — Optional **AI Smart Explanation** powered via `requests.post` (`@st.cache_data`) returning structured JSON with:
   - **Contextual / Idiomatic Meaning** (explaining idioms like *"break a leg"* or full sentences as a whole)
   - **Simplified Definition**
   - **2 Fresh Usage Examples**
   - **Tone / Grammar Note**

---

## Key Features

- **Word, Phrase & Sentence Lookup**: Supports single words, multi-word dictionary entries (`"ice cream"`), and concurrent word-by-word breakdowns for full sentences/idioms.
- **Pronunciation Audio**: Downloads MP3 audio server-side for reliable playback (`st.audio`) alongside a browser Web Speech API button (`🔊 Pronounce`) that works for any word, phrase, or sentence.
- **Visual Meaning Gallery**: Toggleable image gallery (`Show images`) backed by Wikipedia `pageimages`.
- **AI Smart Explanation**: Toggleable (`AI Insights`) structured insights from Groq (`openai/gpt-oss-20b` with automatic account model discovery), Gemini (`gemini-2.5-flash`), or OpenAI (`gpt-4o-mini`) with graceful handling when no key is set or requests fail.
- **Interactive Navigation**: Sample pills, clickable synonym/antonym pills, and recent search history.

---

## Local Setup

1. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

2. **(Optional) Configure an LLM API Key** using either a `.env` file or `.streamlit/secrets.toml`:

   **Option A — `.env` file** (placed next to `main.py`, loaded via `python-dotenv`):
   ```env
   GROQ_API_KEY=your_groq_api_key_here
   # or
   GEMINI_API_KEY=your_gemini_api_key_here
   # or
   OPENAI_API_KEY=your_openai_api_key_here
   ```

   **Option B — `.streamlit/secrets.toml`**:
   ```toml
   GROQ_API_KEY = "your_groq_api_key_here"
   # or
   GEMINI_API_KEY = "your_gemini_api_key_here"
   # or
   OPENAI_API_KEY = "your_openai_api_key_here"
   ```

   > If no key is set, the dictionary, audio pronunciation, and Wikipedia visual gallery still work normally, and the AI section displays a non-blocking setup notice.

3. Run the app:
   ```bash
   streamlit run main.py
   ```
   *(You can also run `python main.py`, which automatically launches `streamlit run main.py`.)*

---

## Deploy on Streamlit Community Cloud

1. Push the repository containing `main.py`, `requirements.txt`, and `.streamlit/config.toml` to GitHub.
2. In [Streamlit Community Cloud](https://share.streamlit.io/), create a new app and set **Main file path** to `dictionary_project/main.py` (or `main.py` if `dictionary_project` is the repository root).
3. Under **App settings → Secrets**, add `GROQ_API_KEY`, `GEMINI_API_KEY`, or `OPENAI_API_KEY`:
   ```toml
   GROQ_API_KEY = "your_groq_api_key_here"
   ```
4. Deploy — the app uses only `requests`, `streamlit`, and `python-dotenv`, with `@st.cache_data(ttl=3600)` caching API responses.
