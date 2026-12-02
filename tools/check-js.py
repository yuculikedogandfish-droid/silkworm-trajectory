# -*- coding: utf-8 -*-
"""语法体检：把 docs/index.html 里每个 <script> 块拆出来跑 node --check。
用法： python tools/check-js.py
期望： blocks 13 / bad 0
"""
import io, re, subprocess, os, tempfile, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
P = os.path.join(ROOT, 'docs', 'index.html')
s = io.open(P, encoding='utf-8').read()
blocks = re.findall(r'<script(?:[^>]*)>(.*?)</script>', s, re.S)
print('blocks', len(blocks))
bad = 0
for i, b in enumerate(blocks):
    if len(b.strip()) < 10:
        continue
    f = os.path.join(tempfile.gettempdir(), 'chk_%d.js' % i)
    io.open(f, 'w', encoding='utf-8').write(b)
    r = subprocess.run(['node', '--check', f], capture_output=True, text=True)
    if r.returncode != 0:
        bad += 1
        print('BLOCK %d FAIL' % i)
        print(r.stderr[:800])
print('bad', bad)
sys.exit(1 if bad else 0)
