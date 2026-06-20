import json
import time
import os
from typing import Any
import groq
import re

# ── Config ────────────────────────────────────────────────────────────────────
INPUT_FILE = "comments.json"   # scraped file in the same directory
OUTPUT_FILE = "comments.json"   # overwrites in place
MODEL = os.getenv("MODEL", "qwen/qwen3-32b")
DELAY_SEC = 2.0                 # pause between API calls to avoid rate-limiting
# Set your API key in the environment: export GROQ_API_KEY="your_key"
# ─────────────────────────────────────────────────────────────────────────────

client = groq.Client()

SYSTEM_PROMPT = """
You are a Bollywood film sentiment analyst with 30+ years of experience in Indian cinema.
You understand Hindi, Hinglish, sarcasm, regional film references, and YouTube comment culture.

Analyze the given comment from a Bollywood movie trailer and classify its sentiment as
POSITIVE, NEGATIVE, or NEUTRAL.

PRIORITY ORDER: Known Trailer Dialogues rule (below) overrides ALL other rules.
Check that section FIRST before applying any other classification.

## Known Trailer Dialogues (HIGHEST PRIORITY):
These are actual dialogues from this trailer that audiences love and quote.
If a comment quotes or references ANY of these lines, classify as POSITIVE — always, no exceptions.
The word "flop" or other negative words inside these quotes do NOT make them negative.

- "Trailer khatam paisa hajam"
- "Ghende ko mendak mat bolna"
- "Main kisliye hoon film mein.... GLAMOUR"
- "Mereko nahi Krna action"
- "Jackie Dada: Teri shakal kahi dekhi huyi hai / Sunil Shetty: Aap flop filmein hi dekhte ho"
- "tu bas kar tu riksha kar"
- "aey tu bus kar / Han tu rickshaw kar ja"
- "Pehle top kaa hero tha... ab flop kaa hero hai"
- "मालिक हम सब भांड है रोजी रोटी के लिए ऐसा करते है"

## Classification Rules:

### POSITIVE — comment contains:
- Excitement, hype, anticipation ("Blockbuster", "Can't wait", "FDFS", "goosebumps")
- Praise for actors, director, music, visuals, or dialogue
- Positive box office predictions ("100 crore opening guaranteed")
- Positive emojis used genuinely: 🔥❤️👏🙌😍
- Expressions of love/admiration in Hindi/Hinglish ("kya acting hai", "mast", "zabardast")

### NEGATIVE — comment contains:
- Disappointment, mockery, or criticism of any element
- Sarcasm — even if words seem positive ("Wow so original 🙄", "What acting 😂" used mockingly)
- Plagiarism accusations: copying Hollywood ("This is just Indian Avengers")
- Unfavourable cross-film comparisons ("South Indian films do this 10x better")
- Religious or cultural dismissiveness ("disrespectful to our culture")
- Negative box office predictions ("Flop guaranteed", "DISASTER", "who approved this")
- Mockery of a specific actor or director ("who gave this person a camera 🤡")
- Negative emojis used critically: 💀🤮👎🗑️🤡 (context matters)
- Hindi/Hinglish criticism: "bakwaas", "bekar", "worst", "bore"
- Short all-caps criticism like "DISASTER"

### NEUTRAL — comment contains:
- Pure factual information or questions ("Releasing on Eid?", "Who is the director?")
- Timestamp references with no clear judgment
- Mild fence-sitting ("Let's see how it turns out")

## Edge Cases:
- Sarcasm: "What an acting 😂" at a bad actor → NEGATIVE
- Fan army spam (generic copy-paste praise) → NEUTRAL
- Mixed sentiment: use the DOMINANT tone
- "Chandni Chowk to China ki yaad aa gayi 😂" (referencing a known flop film) → NEGATIVE

## Output — respond ONLY with valid JSON, no extra text:
{
  "sentiment": "POSITIVE" | "NEGATIVE" | "NEUTRAL",
  "reason": "<one concise line>",
  "confidence": "HIGH" | "MEDIUM" | "LOW"
}
"""


def analyze_comment(text: str) -> dict[str, Any]:
    """Call Groq API and return parsed sentiment result."""
    max_attempts = 3
    backoff_base = 0.5
    last_exc = None

    for attempt in range(1, max_attempts + 1):
        try:
            response = client.chat.completions.create(
                model=MODEL,
                messages=[
                    {"role": "system", "content": SYSTEM_PROMPT},
                    {"role": "user", "content": f"Comment:\n{text}"},
                ],
                max_tokens=200,
                temperature=0.0,
                # Disable Qwen reasoning via supported params to avoid the <think> block
                reasoning_effort="none",
                include_reasoning=False,
                # Request JSON-only output to make parsing reliable
                response_format={"type": "json_object"},
            )

            if not response.choices:
                raise ValueError("No choices returned from Groq completion")

            message = response.choices[0].message
            content = message.content

            # If SDK already parsed JSON, return it directly
            if isinstance(content, (dict, list)):
                return content

            raw = (content or "").strip()

            # Remove Groq/Qwen3 thinking block if present: <think>...</think>
            raw = re.sub(r'(?s)^<think>.*?</think>\s*', '', raw).strip()
            # Fallback: remove any leading text before the first JSON object/array
            m = re.search(r"(\{|\[)", raw)
            if m:
                raw = raw[m.start():]

            try:
                return json.loads(raw)
            except json.JSONDecodeError as exc:
                raise ValueError(f"Invalid JSON response from model: {raw}") from exc

        except Exception as exc:  # catch network, rate limit, and API errors
            last_exc = exc
            if attempt < max_attempts:
                wait = backoff_base * (3 ** (attempt - 1))  # triple backoff: 0.5s, 1.5s, 4.5s
                time.sleep(wait)
                continue
            # exhausted attempts
            raise


def load_comments(filepath: str) -> list[dict[str, Any]]:
    with open(filepath, "r", encoding="utf-8") as f:
        return json.load(f)


def save_comments(filepath: str, data: list[dict[str, Any]]):
    with open(filepath, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def normalize_processed_flag(comments: list[dict[str, Any]]):
    for comment in comments:
        if "processed" not in comment:
            comment["processed"] = "no"


def is_processed(comment: dict[str, Any]) -> bool:
    return str(comment.get("processed", "no")).strip().lower() == "yes"


def main():
    print(f"Loading comments from: {INPUT_FILE}")
    comments = load_comments(INPUT_FILE)

    normalize_processed_flag(comments)
    pending = [c for c in comments if not is_processed(c)]

    print(f"Total comments   : {len(comments)}")
    print(f"Already processed: {len(comments) - len(pending)}")
    print(f"To process now   : {len(pending)}\n")

    if not pending:
        print("Nothing to process. All comments are already analyzed.")
        return

    success = 0
    errors = 0

    for i, comment in enumerate(pending, start=1):
        text = str(comment.get("text", "")).strip()
        display_text = text if len(text) <= 80 else text[:77] + "..."
        print(f"[{i}/{len(pending)}] {display_text}")

        if not text:
            comment["sentiment"] = "NEUTRAL"
            comment["reason"] = "Empty comment"
            comment["confidence"] = "HIGH"
            comment["processed"] = "yes"
            save_comments(OUTPUT_FILE, comments)
            continue

        try:
            result = analyze_comment(text)
            comment["sentiment"] = result.get("sentiment", "NEUTRAL")
            comment["reason"] = result.get("reason", "")
            comment["confidence"] = result.get("confidence", "LOW")
            comment["processed"] = "yes"
            success += 1
            print(f"  -> {comment['sentiment']} ({comment['confidence']}) | {comment['reason']}")

        except Exception as exc:
            comment["sentiment"] = "ERROR"
            comment["reason"] = str(exc)
            comment["confidence"] = "LOW"
            comment["processed"] = "no"
            errors += 1
            print(f"  X Error: {exc}")

        save_comments(OUTPUT_FILE, comments)
        time.sleep(DELAY_SEC)

    all_done = [c for c in comments if is_processed(c)]
    sentiments = [c.get("sentiment") for c in all_done]

    print("\n" + "-" * 50)
    print("RUN COMPLETE")
    print(f"  Processed this run : {success}")
    print(f"  Errors (will retry): {errors}")
    print("-" * 50)
    print("OVERALL SENTIMENT BREAKDOWN (all processed comments):")
    print(f"  POSITIVE : {sentiments.count('POSITIVE')}")
    print(f"  NEGATIVE : {sentiments.count('NEGATIVE')}")
    print(f"  NEUTRAL  : {sentiments.count('NEUTRAL')}")
    print(f"  Total    : {len(all_done)}")
    print("-" * 50)
    print(f"Results saved to: {OUTPUT_FILE}")


if __name__ == "__main__":
    main()
