#!/usr/bin/env python3
"""Store app/index.html as parts under 60 KB (GitHub connector limit), split on line breaks.
Run after editing app/index.html:  python3 build/split_app.py"""
import os, glob
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
src = os.path.join(ROOT, 'app', 'index.html')
for f in glob.glob(os.path.join(ROOT, 'app', 'parts', 'index.html.*')): os.remove(f)
os.makedirs(os.path.join(ROOT, 'app', 'parts'), exist_ok=True)
lines = open(src, encoding='utf-8').read().splitlines(keepends=True)
parts, cur, size = [], [], 0
for l in lines:
    b = len(l.encode('utf-8'))
    if cur and size + b > 58000: parts.append(''.join(cur)); cur, size = [], 0
    cur.append(l); size += b
if cur: parts.append(''.join(cur))
for i, p in enumerate(parts):
    open(os.path.join(ROOT, 'app', 'parts', f'index.html.{i:02d}'), 'w', encoding='utf-8').write(p)
print(len(parts), 'parts', [len(p.encode()) for p in parts])
