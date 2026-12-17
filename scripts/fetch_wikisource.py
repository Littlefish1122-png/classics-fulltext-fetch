#!/usr/bin/env python3
"""维基文库抓取：页面树探测 + 两种取法（wikitext / 渲染 HTML）。

关键教训：
- 同一书可能有多套独立页面树（「三命通會/卷一」vs「三命通會 (四庫全書本)/卷01」），
  必须用 list=search 探测后再对各前缀分别 allpages，否则误判「残本」。
- 四库全书本的 {{SKchar|NNNN}}、{{SK notes}} 必须走 action=parse&prop=text 取渲染 HTML。

用法：
    python fetch_wikisource.py --probe '三命通會'
    python fetch_wikisource.py --title '三命通會 (四庫全書本)' --mode html \
        --prefix '三命通會 (四庫全書本)/卷' --out ./raw/smhj_siku
"""
from __future__ import annotations

import argparse
import html as htmlmod
import json
import re
import time
import urllib.parse
import urllib.request
from pathlib import Path


def _write(path, text: str) -> None:
    with open(path, "w", encoding="utf-8", newline="") as f:
        f.write(text)


API = "https://zh.wikisource.org/w/api.php"
UA = {"User-Agent": "Mozilla/5.0 (compatible; classics-fetch/1.0)"}
POEM = re.compile(r'<div class="poem">(.*?)</div>', re.S)
SPAN_ID = re.compile(r'<span id="([^"]+)">')
TAG = re.compile(r"<[^>]+>")
BR = re.compile(r"<br\s*/?>", re.I)


def api(params: dict) -> dict:
    params = {**params, "format": "json", "formatversion": "2"}
    url = API + "?" + urllib.parse.urlencode(params)
    req = urllib.request.Request(url, headers=UA)
    for attempt in range(3):
        try:
            return json.loads(urllib.request.urlopen(req, timeout=40).read().decode("utf-8"))
        except Exception:  # noqa: BLE001
            if attempt == 2:
                raise
            time.sleep(2 * (attempt + 1))
    raise RuntimeError("unreachable")


def probe(title: str) -> list[str]:
    """列出该书所有页面前缀，防止把多页面树误判为残本。"""
    found = api({"action": "query", "list": "search", "srsearch": title, "srlimit": "50"})
    titles = [h["title"] for h in found.get("query", {}).get("search", [])]
    prefixes: set[str] = set()
    for t in titles:
        if "/" in t:
            prefixes.add(t.split("/")[0])
        elif t.startswith(title):
            prefixes.add(t)
    return sorted(prefixes)


def all_pages(prefix: str) -> list[str]:
    out: list[str] = []
    cont: dict = {}
    while True:
        p = {"action": "query", "list": "allpages", "apprefix": prefix,
             "aplimit": "500", **cont}
        d = api(p)
        out.extend(x["title"] for x in d.get("query", {}).get("allpages", []))
        if "continue" not in d:
            break
        cont = d["continue"]
    return out


def html_to_text(page_html: str) -> str:
    """从 action=parse 的渲染 HTML 里剥出正文，保留 poem 段内换行。"""
    body = page_html
    blocks = POEM.findall(body)
    if blocks:
        body = "\n".join(blocks)
    body = BR.sub("\n", body)
    body = re.sub(r"</(p|div|li|h[1-6])>", "\n", body, flags=re.I)
    body = TAG.sub("", body)
    body = htmlmod.unescape(body)
    body = re.sub(r"\n{3,}", "\n\n", body)
    return body.strip() + "\n"


def fetch_page(title: str, mode: str) -> str:
    if mode == "html":
        d = api({"action": "parse", "page": title, "prop": "text"})
        return html_to_text(d["parse"]["text"]["*"])
    d = api({"action": "query", "prop": "revisions", "rvprop": "content",
             "rvslots": "main", "titles": title})
    page = next(iter(d["query"]["pages"].values()))
    return page["revisions"][0]["slots"]["main"]["*"]


def main() -> int:
    ap = argparse.ArgumentParser(description="维基文库抓取")
    ap.add_argument("--probe", help="探测该书的页面树前缀")
    ap.add_argument("--title", help="精确书名（探测后选定）")
    ap.add_argument("--prefix", help="卷页前缀，如 三命通會 (四庫全書本)/卷")
    ap.add_argument("--mode", choices=["html", "wikitext"], default="html")
    ap.add_argument("--out", help="输出目录")
    ap.add_argument("--limit", type=int, default=0, help="只取前 N 页，0=全部")
    args = ap.parse_args()

    if args.probe:
        print(json.dumps({"title": args.probe, "prefixes": probe(args.probe)},
                         ensure_ascii=False, indent=2))
        return 0
    if not args.prefix or not args.out:
        ap.error("抓取需要 --prefix 与 --out")

    pages = all_pages(args.prefix)
    if args.limit:
        pages = pages[: args.limit]
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    manifest = []
    for i, title in enumerate(pages, 1):
        text = fetch_page(title, args.mode)
        name = re.sub(r'[\\/:*?"<>|]', "_", title.split("/")[-1]) + ".txt"
        _write(out / name, text)
        manifest.append({"title": title, "file": name, "chars": len(text)})
        print(f"{i:03d} {title} -> {name} ({len(text)})", flush=True)
        time.sleep(0.3)
    (out / "manifest.json").write_text(
        json.dumps({"source": "wikisource", "prefix": args.prefix, "mode": args.mode,
                    "pages": manifest}, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
