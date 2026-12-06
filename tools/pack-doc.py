#!/usr/bin/env python
# -*- coding: utf-8 -*-
r"""把 docs/使用说明.html 的图重新内联，产出一份可以单独发送的「打包版」。
用法：python tools\pack-doc.py            -> 生成 docs\使用说明-单文件版.html
      python tools\pack-doc.py 输出路径    -> 指定输出文件
说明：源文件仍然是 docs\使用说明.html（图在 docs\figs\ 下，加载快、可缓存）。
      需要发给别人只有一个文件时，再跑这个脚本生成内联版。
"""
import base64
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DOCS = os.path.join(ROOT, 'docs')
SRC = os.path.join(DOCS, '使用说明.html')
OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(DOCS, '使用说明-单文件版.html')

MIME = {'.webp': 'image/webp', '.png': 'image/png', '.jpg': 'image/jpeg'}

html = open(SRC, encoding='utf-8').read()
missing = []


def inline(m):
    url = m.group(1)
    path = os.path.join(DOCS, url.replace('/', os.sep))
    if not os.path.exists(path):
        missing.append(url)
        return m.group(0)
    ext = os.path.splitext(path)[1].lower()
    b64 = base64.b64encode(open(path, 'rb').read()).decode('ascii')
    return 'src="data:%s;base64,%s"' % (MIME.get(ext, 'image/png'), b64)


out = re.sub(r'src="(figs/[^"]+)"', inline, html)
if missing:
    print('缺少图片，已跳过：', ', '.join(missing))
open(OUT, 'w', encoding='utf-8').write(out)
print('源 %d KB -> 打包版 %d KB  %s' % (len(html.encode('utf-8')) / 1024,
                                    len(out.encode('utf-8')) / 1024, OUT))
