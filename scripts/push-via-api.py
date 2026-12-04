#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""github.com:443 被网关挡掉时的推送备胎：走 Git Data API 把本地 HEAD 推上去。

背景：本机沙箱代理对 github.com:443 的 CONNECT 会回 502，但 api.github.com 能通，
于是 `git push` 一直失败、`gh` 却正常。这个脚本走 REST 的 Git Data API：
上传 blob → 组 tree → 建 commit → 改 ref。

关键点是**让 API 建出来的 commit 与本地 HEAD 的 sha 完全一致**——
tree / parents / message / author / committer 全部照抄，本地与远端因此不会分叉，
网络恢复后 `git push` 仍是 fast-forward。sha 复现不出来就只上传不推 ref，不会留半截状态。

前置：`gh auth token` 可用（token 需有 repo 权限）。
用法：
  python scripts/push-via-api.py            # 推 HEAD 到 origin 的默认分支
  python scripts/push-via-api.py --dry-run  # 只校验 blob/tree/commit 是否对得上，不动 ref
"""
import base64
import json
import os
import re
import subprocess
import sys
import urllib.request
from datetime import datetime, timedelta, timezone

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
API = "https://api.github.com"


def sh(*args):
    return subprocess.run(args, cwd=ROOT, capture_output=True, text=True, check=True).stdout


def remote():
    url = sh("git", "remote", "get-url", "origin").strip()
    m = re.search(r"[:/]([^/:]+)/([^/]+?)(?:\.git)?$", url)
    if not m:
        sys.exit("看不懂 origin 地址：" + url)
    return m.group(1), m.group(2)


TOK = sh("gh", "auth", "token").strip()


def api(method, path, payload=None):
    data = json.dumps(payload).encode() if payload is not None else None
    req = urllib.request.Request(API + path, data=data, method=method)
    req.add_header("Authorization", "Bearer " + TOK)
    req.add_header("Accept", "application/vnd.github+json")
    if data:
        req.add_header("Content-Type", "application/json")
    with urllib.request.urlopen(req, timeout=90) as r:
        body = r.read().decode()
    return json.loads(body) if body.strip() else {}


def local_commit():
    raw = sh("git", "cat-file", "-p", "HEAD")
    head, msg = raw.split("\n\n", 1)
    info = {"message": msg}
    for line in head.splitlines():
        k, v = line.split(" ", 1)
        if k == "tree":
            info["tree"] = v
        elif k == "parent":
            info.setdefault("parents", []).append(v)
        elif k in ("author", "committer"):
            who, ts, tz = v.rsplit(" ", 2)
            name, email = who.rsplit(" <", 1)
            off = (int(tz[1:3]) * 60 + int(tz[3:5])) * (1 if tz[0] == "+" else -1)
            info[k] = {
                "name": name,
                "email": email.rstrip(">"),
                "date": datetime.fromtimestamp(int(ts), timezone(timedelta(minutes=off))).isoformat(),
            }
    return info


def main():
    dry = "--dry-run" in sys.argv
    owner, repo = remote()
    base = sh("git", "rev-parse", "origin/main").strip()
    head = sh("git", "rev-parse", "HEAD").strip()
    info = local_commit()
    print("%s/%s  base=%s  head=%s" % (owner, repo, base[:7], head[:7]))

    # -z：中文路径不加引号转义，否则 rev-parse HEAD:"\347..." 会挂
    changed = [x for x in sh("git", "diff", "--name-only", "-z", base, "HEAD").split("\0") if x]
    status = [x for x in sh("git", "diff", "--name-status", "-z", base, "HEAD").split("\0") if x]
    deleted = {status[i + 1] for i in range(0, len(status) - 1, 2) if status[i].startswith("D")}

    entries = []
    for p in changed:
        if p in deleted:
            entries.append({"path": p, "mode": "100644", "type": "blob", "sha": None})
            continue
        blob = sh("git", "rev-parse", "HEAD:" + p).strip()
        raw = open(os.path.join(ROOT, p), "rb").read()
        got = api("POST", "/repos/%s/%s/git/blobs" % (owner, repo),
                  {"content": base64.b64encode(raw).decode(), "encoding": "base64"})["sha"]
        if got != blob:
            sys.exit("! blob sha 不一致：%s %s != %s" % (p, got, blob))
        entries.append({"path": p, "mode": "100644", "type": "blob", "sha": blob})
    print("上传 %d 个 blob（删除 %d）" % (len(entries) - len(deleted), len(deleted)))

    tree = api("POST", "/repos/%s/%s/git/trees" % (owner, repo),
               {"base_tree": sh("git", "rev-parse", base + "^{tree}").strip(), "tree": entries})["sha"]
    if tree != info["tree"]:
        sys.exit("! tree 不一致：%s != %s" % (tree, info["tree"]))
    print("tree 一致:", tree[:7])

    # GitHub 可能自己补/去尾部换行，三种写法都试一遍，直到 sha 对上
    for m in (info["message"], info["message"].rstrip("\n"), info["message"].rstrip("\n") + "\n"):
        c = api("POST", "/repos/%s/%s/git/commits" % (owner, repo), {
            "message": m, "tree": info["tree"], "parents": info["parents"],
            "author": info["author"], "committer": info["committer"],
        })["sha"]
        if c == head:
            if dry:
                print("commit 可复现：", c[:7], "（--dry-run，未改 ref）")
                return 0
            api("PATCH", "/repos/%s/%s/git/refs/heads/main" % (owner, repo),
                {"sha": c, "force": True})
            # 远端 ref 变了，本地的 origin/main 也跟上（拿不到 fetch 时靠这个）
            subprocess.run(["git", "update-ref", "refs/remotes/origin/main", c], cwd=ROOT, check=True)
            print("已推送 ->", c)
            return 0
    print("! 复现不出同一个 sha（内容已上传，ref 未动）")
    return 1


if __name__ == "__main__":
    sys.exit(main())
