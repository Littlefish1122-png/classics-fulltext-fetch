#!/usr/bin/env python3
"""殆知阁 daizhige 批量抓取：零 API 列目录 + raw 并发下载 + 本地缓存续跑。

用法：
    python fetch_daizhige.py --path 史藏/正史/宋史 --out ./raw/宋史 \
        --pattern '卷*.md' --cache ./_cache/tree.json
    python fetch_daizhige.py --probe 史藏/正史/宋史   # 只列目录，不下载
"""
from __future__ import annotations

import argparse
import concurrent.futures as cf
import html
import json
import re
import time
import urllib.parse
import urllib.request
from pathlib import Path

REPO = "daizhige-org/daizhigev20"
BRANCH = "data"
EMBED = re.compile(
    r'<script type="application/json" data-target="react-app.embeddedData">(.*?)</script>', re.S
)
UA = {"User-Agent": "Mozilla/5.0 (compatible; classics-fetch/1.0)"}


def list_tree(path: str, cache: Path | None = None) -> list[dict]:
    """抓 GitHub tree 页面内嵌 JSON，零 API 额度。fileTree 键是完整路径字符串。"""
    if cache and cache.exists():
        blob = json.loads(cache.read_text(encoding="utf-8"))
        if path in blob:
            return blob[path]
    url = f"https://github.com/{REPO}/tree/{BRANCH}/{urllib.parse.quote(path, safe='')}"
    req = urllib.request.Request(url, headers=UA)
    page = urllib.request.urlopen(req, timeout=30).read().decode("utf-8", "replace")
    m = EMBED.search(page)
    if not m:
        raise RuntimeError("未找到 embeddedData，GitHub 页面结构可能已变")
    data = json.loads(html.unescape(m.group(1)))
    ft = data["payload"]["codeViewFileTreeLayoutRoute"]["fileTree"]
    node = ft.get(path.strip("/")) or ft.get("")
    if node is None:
        raise RuntimeError(f"fileTree 中无路径键：{path}（可用键示例：{list(ft)[:5]}）")
    items = node["items"]
    if cache:
        cache.parent.mkdir(parents=True, exist_ok=True)
        blob = json.loads(cache.read_text(encoding="utf-8")) if cache.exists() else {}
        blob[path] = items
        cache.write_text(json.dumps(blob, ensure_ascii=False, indent=2), encoding="utf-8")
    return items


def raw_url(path: str) -> str:
    quoted = urllib.parse.quote(path, safe="/")
    return f"https://raw.githubusercontent.com/{REPO}/{BRANCH}/{quoted}"


def download(item: tuple[str, Path]) -> str:
    rel, dest = item
    if dest.exists() and dest.stat().st_size > 0:
        return f"skip {dest.name}"
    dest.parent.mkdir(parents=True, exist_ok=True)
    last = None
    for attempt in range(3):
        try:
            req = urllib.request.Request(raw_url(rel), headers=UA)
            data = urllib.request.urlopen(req, timeout=60).read()
            dest.write_bytes(data)
            return f"ok   {dest.name} ({len(data)}B)"
        except Exception as exc:  # noqa: BLE001
            last = exc
            time.sleep(1 + attempt)
    return f"FAIL {dest.name}: {last}"


def main() -> int:
    ap = argparse.ArgumentParser(description="殆知阁批量抓取")
    ap.add_argument("--path", help="仓库内目录，如 史藏/正史/宋史")
    ap.add_argument("--probe", help="只列该目录，不下载")
    ap.add_argument("--out", help="输出目录")
    ap.add_argument("--pattern", default="*", help="文件名通配，默认全部")
    ap.add_argument("--cache", help="tree 缓存 JSON")
    ap.add_argument("--workers", type=int, default=8)
    args = ap.parse_args()

    target = args.probe or args.path
    if not target:
        ap.error("需要 --path 或 --probe")
    items = list_tree(target, Path(args.cache) if args.cache else None)
    import fnmatch

    names = [i["name"] for i in items if fnmatch.fnmatch(i["name"], args.pattern)]
    print(json.dumps({"path": target, "count": len(names), "names": names[:200]},
                     ensure_ascii=False, indent=2))
    if args.probe:
        return 0
    if not args.out:
        ap.error("下载需要 --out")

    tasks = [(f"{target}/{n}", Path(args.out) / n) for n in names]
    with cf.ThreadPoolExecutor(max_workers=args.workers) as pool:
        for line in pool.map(download, tasks):
            print(line, flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
