#!/usr/bin/env python3
import json
from pathlib import Path
from datetime import datetime

p = Path('comments.json')
if not p.exists():
    raise SystemExit('comments.json not found')

bak = p.with_suffix('.json.bak')
# keep a timestamped backup
ts = datetime.now().strftime('%Y%m%d%H%M%S')
backup = p.with_name(f'comments.json.bak.{ts}')
backup.write_bytes(p.read_bytes())

comments = json.loads(p.read_text(encoding='utf-8'))
changed = 0
for c in comments:
    proc = str(c.get('processed', '')).strip().lower()
    if proc == 'yes':
        for k in ('sentiment', 'reason', 'confidence'):
            if k in c:
                del c[k]
                changed += 1
    elif proc == 'no' or proc == '':
        # remove the processed key entirely
        if 'processed' in c:
            del c['processed']
            changed += 1

p.write_text(json.dumps(comments, ensure_ascii=False, indent=2), encoding='utf-8')
print(f'Updated {p} — fields removed or cleaned, edits: {changed}, backup: {backup.name}')
