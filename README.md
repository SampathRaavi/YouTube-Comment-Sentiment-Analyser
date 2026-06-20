# YouTube Comment Sentiment Analyser

Scrapes comments from a YouTube video and classifies each one as **POSITIVE**, **NEGATIVE**, or **NEUTRAL** using the Groq LLM API.

Built for Bollywood trailer comments — understands Hindi, Hinglish, sarcasm, and YouTube comment culture.

---

## How it works

1. **Scrape** — `test_script.py` downloads up to 20,000 comments from a YouTube video and saves them to `comments.json`.
2. **Analyse** — `sentiment_analysis.py` iterates over unprocessed comments, calls the Groq API (Qwen3-32b by default), and writes `sentiment`, `reason`, and `confidence` back into the same file. Resumes automatically if interrupted.
3. **Reset** — `scripts/clean_comments.py` strips all sentiment fields and resets the file so you can re-run the analysis with a different model or prompt.

---

## Setup

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

Copy the example env file and fill in your key:

```bash
cp .env.example .env
# edit .env and set GROQ_API_KEY
```

Get a free Groq API key at <https://console.groq.com>.

---

## Usage

### 1. Scrape comments

Edit `YOUTUBE_VIDEO_URL` in `.env` or directly in `test_script.py`, then:

```bash
python test_script.py
```

Output: `comments.json`

### 2. Run sentiment analysis

```bash
python sentiment_analysis.py
```

Progress is printed per comment. The file is saved after every comment, so you can safely interrupt and resume.

### 3. Smoke-test with first 5 comments

```bash
python scripts/test_groq_first5.py
```

### 4. Reset analysis (re-run from scratch)

```bash
python scripts/clean_comments.py
```

Creates a timestamped backup before modifying the file.

---

## Configuration (`.env`)

| Variable | Default | Description |
|---|---|---|
| `GROQ_API_KEY` | — | **Required.** Your Groq API key. |
| `MODEL` | `qwen/qwen3-32b` | Any model available on Groq. |
| `YOUTUBE_VIDEO_URL` | — | Video to scrape comments from. |

---

## Output format

Each entry in `comments.json` gets three extra fields after processing:

```json
{
  "text": "Blockbuster confirmed 🔥",
  "sentiment": "POSITIVE",
  "reason": "Expresses strong excitement and positive box-office prediction",
  "confidence": "HIGH",
  "processed": "yes"
}
```

---

## Project structure

```
yt_comments/
├── comments.json          # scraped + analysed comments (gitignored if large)
├── sentiment_analysis.py  # main analysis script
├── test_script.py         # comment scraper
├── scripts/
│   ├── clean_comments.py  # reset sentiment fields
│   └── test_groq_first5.py# quick smoke test
├── .env                   # secrets — never commit this
├── .env.example           # safe template to commit
└── .gitignore
```
