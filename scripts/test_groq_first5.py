#!/usr/bin/env python3
import os, json, sys
from pathlib import Path

# Ensure project root is importable when running from /scripts
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

if not os.getenv('GROQ_API_KEY'):
    print('GROQ_API_KEY not set in environment. Export it and rerun this script.')
    sys.exit(2)

from sentiment_analysis import analyze_comment

p = ROOT / 'comments.json'
if not p.exists():
    print('comments.json not found')
    sys.exit(1)

comments = json.loads(p.read_text(encoding='utf-8'))

for i, c in enumerate(comments[:5], start=1):
    text = c.get('text','').strip()
    print(f'--- Comment {i} ---')
    print(text)
    if not text:
        print(' Empty — skipping')
        continue
    try:
        out = analyze_comment(text)
    except Exception as e:
        print('ERROR:', e)
    else:
        print(json.dumps(out, ensure_ascii=False, indent=2))
print('\nDone')
