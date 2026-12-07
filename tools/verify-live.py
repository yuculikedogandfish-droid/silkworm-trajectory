#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""线上逐字节核验：把本地 docs 下的文件与 GitHub Pages 上的同名文件按 Range 抽样比对。

用法：
    python tools\\verify-live.py                    # 默认核对 index.html / 使用说明.html / figs 下全部图
    python tools\\verify-live.py docs/index.html    # 只核对指定文件（路径相对仓库根）
    python tools\\verify-live.py --full docs/index.html   # 不分段，整档比对（慢，大文件别用）

为什么不用整档下载：Pages 会返回 gzip / 缓存副本，断点续传拼整档很容易拼出「假 DIFF」。
所以只做两种比较：① 总量（Content-Range 里的总长度）② 首 / 中 / 尾三段的逐字节。
"""
import os
import sys
import time
import urllib.parse
import urllib.request

BASE = 'https://yuculikedogandfish-droid.github.io/silkworm-trajectory/'
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DEFAULT = ['docs/index.html', 'docs/使用说明.html',
           'docs/figs/fig-01-ui.webp', 'docs/figs/fig-02-menu.webp',
           'docs/figs/fig-03-edit.webp', 'docs/figs/fig-04-layer-panel.png']
SEG = 40000


def fetch(url, rng=None, tries=5):
    """返回 (status, body_bytes, total_len)。失败返回 ('ERR', b'', 0)。"""
    last = None
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers={
                'User-Agent': 'curl/8', 'Cache-Control': 'no-cache', 'Accept-Encoding': 'identity'})
            if rng:
                req.add_header('Range', rng)
            with urllib.request.urlopen(req, timeout=60) as r:
                body = r.read()
                cr = r.headers.get('Content-Range') or ''
                total = int(cr.split('/')[-1]) if '/' in cr else len(body)
                return r.status, body, total
        except Exception as e:      # noqa: BLE001 —— 网络抖，重试即可
            last = e
            time.sleep(2 + 2 * i)
    print('   网络错误：%s' % last)
    return 'ERR', b'', 0


def check(rel, full=False):
    path = os.path.join(ROOT, rel.replace('/', os.sep))
    if not os.path.exists(path):
        print('  ✗ %-34s 本地不存在' % rel)
        return False
    local = open(path, 'rb').read()
    # Pages 把 docs/ 当站点根目录发布，所以 URL 里要去掉 docs/ 前缀
    web = rel[5:] if rel.startswith('docs/') else rel
    url = BASE + urllib.parse.quote(web.replace('\\', '/'))
    _, _, total = fetch(url, 'bytes=0-0')
    if total == 0:
        print('  ✗ %-34s 取不到线上长度' % rel)
        return False
    size_ok = total == len(local)
    segs = [(0, len(local))] if full else [
        (0, min(SEG, len(local))),
        (max(0, len(local) // 2), min(SEG, len(local) // 2)),
        (max(0, len(local) - SEG), min(SEG, len(local))),
    ]
    byte_ok = True
    for off, n in segs:
        if n <= 0:
            continue
        _, body, _ = fetch(url, 'bytes=%d-%d' % (off, off + n - 1))
        if body != local[off:off + n]:
            byte_ok = False
            print('     段 %d-%d 不一致（线上 %d B / 本地 %d B）' % (off, off + n, len(body), n))
    ok = size_ok and byte_ok
    print('  %s %-34s 线上 %s B / 本地 %s B  %s' % (
        '✓' if ok else '✗', rel, '{:,}'.format(total), '{:,}'.format(len(local)),
        'PASS' if ok else 'DIFF'))
    return ok


def main():
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    full = '--full' in sys.argv
    targets = [a.replace('\\', '/') for a in args] or DEFAULT
    print('核验 %d 个文件（分段 %d B）' % (len(targets), SEG))
    results = [check(t, full) for t in targets]
    allok = all(results)
    print('\n结果：%s（%d/%d PASS）' % ('PASS' if allok else 'FAIL', sum(results), len(results)))
    if not allok:
        print('提示：Pages 更新有延迟，等 30 s 重跑；仍 DIFF 就先对齐 blob sha（git rev-parse HEAD:<path>）。')
    return 0 if allok else 1


if __name__ == '__main__':
    sys.exit(main())
