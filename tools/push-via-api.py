# -*- coding: utf-8 -*-
"""当 github.com:443 被重置（git push 报 SSL unexpected eof）时，用 api.github.com 提交。

用法（仓库根目录）：
    python tools\\push-via-api.py [--tunnel http://127.0.0.1:8899] [--repo owner/name]

前提：api.github.com 这条通路能连上（本机习惯用 tools\\gh-tunnel.py 起 8899 端口，把
api.github.com 指到一个能连的 IP，例如 140.82.113.6）。凭据仍走 git credential（GCM 里存的 PAT）。

做的事：把「本地 HEAD 相对它的父提交」的改动，用 REST 依次建 blob → tree → commit → 更新分支，
然后把远端那个 commit 对象原样在本地重建（同样的 tree/parent/message/时间、+0800、结尾不带换行），
让本地分支正好指到远端那个 sha —— 之后两边历史一致，不用 fetch 也不会分叉。
"""
import argparse, base64, datetime, hashlib, json, subprocess, sys, urllib.request


def git(*args, cwd=None, data=None):
    p = subprocess.run(['git'] + list(args), cwd=cwd, input=data, capture_output=True)
    if p.returncode != 0:
        raise SystemExit('git %s 失败: %s' % (' '.join(args), p.stderr.decode('utf-8', 'replace')))
    return p.stdout


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--repo', default='yuculikedogandfish-droid/silkworm-trajectory')
    ap.add_argument('--tunnel', default='http://127.0.0.1:8899')
    ap.add_argument('--dir', default='.')
    a = ap.parse_args()
    cwd = a.dir

    head = git('rev-parse', 'HEAD', cwd=cwd).decode().strip()
    parent = git('rev-parse', 'HEAD^', cwd=cwd).decode().strip()
    # name-status：A/M 上传；D 在树上 sha=null 删除；R 删旧路径再加新路径
    # （只传新增 blob、不删旧路径时，tree sha 对不上，rename 提交推不上去）
    rows = [l.split('\t') for l in
            git('-c', 'core.quotepath=false', 'diff', '--name-status', parent, head,
                cwd=cwd).decode().splitlines() if l.strip()]
    if not rows:
        raise SystemExit('HEAD 相对父提交没有文件变化，不用推。')
    msg = git('log', '-1', '--format=%B', head, cwd=cwd).decode().rstrip('\n')
    tree_local = git('rev-parse', 'HEAD^{tree}', cwd=cwd).decode().strip()
    name = git('config', 'user.name', cwd=cwd).decode().strip() or 'agent'
    email = git('config', 'user.email', cwd=cwd).decode().strip() or 'agent@local'

    cred = git('credential', 'fill', cwd=cwd, data=b'protocol=https\nhost=github.com\n\n').decode()
    token = [l.split('=', 1)[1] for l in cred.splitlines() if l.startswith('password=')][0].strip()
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({'http': a.tunnel, 'https': a.tunnel}))

    def api(method, path, payload=None):
        body = json.dumps(payload).encode() if payload is not None else None
        req = urllib.request.Request('https://api.github.com' + path, data=body, method=method,
                                     headers={'Authorization': 'token ' + token,
                                              'Accept': 'application/vnd.github+json',
                                              'Content-Type': 'application/json',
                                              'User-Agent': 'silkworm-push'})
        with opener.open(req, timeout=180) as r:
            return json.loads(r.read().decode())

    items = []

    def blob_for(path):
        raw = git('cat-file', 'blob', 'HEAD:' + path, cwd=cwd)
        r = api('POST', '/repos/%s/git/blobs' % a.repo,
                {'content': base64.b64encode(raw).decode(), 'encoding': 'base64'})
        print('blob', path, len(raw), r['sha'][:7])
        items.append({'path': path, 'mode': '100644', 'type': 'blob', 'sha': r['sha']})

    def delete_path(path):
        print('delete', path)
        items.append({'path': path, 'mode': '100644', 'type': 'blob', 'sha': None})

    for cols in rows:
        st = cols[0]
        if st.startswith('R'):
            delete_path(cols[1])
            blob_for(cols[2])
        elif st.startswith('D'):
            delete_path(cols[1])
        else:
            blob_for(cols[1])

    tree = api('POST', '/repos/%s/git/trees' % a.repo,
               {'base_tree': git('rev-parse', parent + '^{tree}', cwd=cwd).decode().strip(), 'tree': items})
    assert tree['sha'] == tree_local, 'tree 不一致：%s vs %s' % (tree['sha'], tree_local)
    # 身份和时间都显式传：GitHub 默认会用 token 账号 + 它自己的时区，和本地 git 建出来的
    # commit 对象字节对不上，本地就没法指到同一个 sha（历史会分叉）。
    now = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=8))).replace(microsecond=0)
    ident = {'name': name, 'email': email, 'date': now.isoformat()}
    commit = api('POST', '/repos/%s/git/commits' % a.repo,
                 {'message': msg, 'tree': tree['sha'], 'parents': [parent],
                  'author': ident, 'committer': ident})
    api('PATCH', '/repos/%s/git/refs/heads/main' % a.repo, {'sha': commit['sha'], 'force': False})
    print('remote ->', commit['sha'])

    # 在本地重建同一个 commit 对象（GitHub 记的是 +0800、message 不带结尾换行）
    epoch = int(now.timestamp())
    body = 'tree %s\nparent %s\nauthor %s <%s> %d +0800\ncommitter %s <%s> %d +0800\n\n%s' % (
        tree['sha'], parent, name, email, epoch, name, email, epoch, msg)
    raw = body.encode()
    sha = hashlib.sha1(b'commit %d\x00' % len(raw) + raw).hexdigest()
    if sha != commit['sha']:
        print('注意：本地重建的 sha %s 与远端 %s 不同（作者信息可能不同），本地分支未移动。' % (sha, commit['sha']))
        return
    p = subprocess.run(['git', 'hash-object', '-t', 'commit', '-w', '--stdin'], cwd=cwd, input=raw, capture_output=True)
    if p.returncode != 0:
        raise SystemExit(p.stderr.decode())
    git('update-ref', 'refs/heads/main', sha, cwd=cwd)
    print('local main ->', sha)


if __name__ == '__main__':
    main()
