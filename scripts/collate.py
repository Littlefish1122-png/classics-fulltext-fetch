#!/usr/bin/env python3
"""两套版本逐字对齐，算「标点移植覆盖率」硬上限。

用途：判断能否把通行标点本的标点移植到无标点的四库本。
实测结论：维基九卷节约占四库本正文 37%（去掉小字注约 52%）——这是上限，非算法问题。

性能：用 N-gram 索引替代 difflib.SequenceMatcher，避免 46 万字文本上的 O(n²) 卡顿。
实测 31 万 vs 46 万字从 >120s 降到 <1s。

用法：
    python collate.py --base popular.txt --target siku.txt \
        --strip-notes --report coverage.json
"""
from __future__ import annotations

import argparse
import json
import re
from pathlib import Path


def _read(path) -> str:
    with open(path, "r", encoding="utf-8", newline="") as f:
        return f.read()


PUNCT = re.compile(r"[\s，。、；：？！「」『』（）《》〈〉·—…\[\]{}（）]")
# 小字注三种常见形态：维基模板、括注、古籍整理本通用的〔〕旧注/双行小字注
SMALL_NOTE = re.compile(r"\{\{SK notes\|.*?\}\}|（小字.*?）|〔[^〕\n]{0,200}〕", re.S)
NGRAM = 12  # 12 字足够在古籍里形成唯一锚点，同时抗零星讹字


def strip_text(text: str, strip_notes: bool) -> str:
    if strip_notes:
        text = SMALL_NOTE.sub("", text)
    return PUNCT.sub("", text)


def coverage(base: str, target: str, strip_notes: bool, n: int = NGRAM) -> dict:
    a = strip_text(base, strip_notes)
    b = strip_text(target, strip_notes)
    result = {"base_chars": len(a), "target_chars": len(b),
              "strip_notes": strip_notes, "ngram": n,
              "algorithm": "ngram-index-bitset"}
    if len(a) < n or len(b) < n:
        result.update(matched_chars=0, coverage=0.0)
        return result

    # 建 target 的 n-gram 索引（O(len(b))）
    tset = {b[i:i + n] for i in range(len(b) - n + 1)}

    # 扫 base：命中即把该 n 字区间标记为可移植；末尾不足 n 字保守计为未命中
    flags = bytearray(len(a))
    one = b"\x01" * n
    for i in range(len(a) - n + 1):
        if a[i:i + n] in tset:
            flags[i:i + n] = one
    matched = sum(flags)

    result.update(matched_chars=matched,
                  coverage=round(matched / max(len(a), 1), 4))
    return result


def main() -> int:
    ap = argparse.ArgumentParser(description="标点移植覆盖率计算")
    ap.add_argument("--base", required=True, help="有标点的通行本")
    ap.add_argument("--target", required=True, help="无标点的目标本（四库本）")
    ap.add_argument("--strip-notes", action="store_true", help="去掉小字注后再算")
    ap.add_argument("--report", help="输出 JSON；省略写 stdout")
    args = ap.parse_args()

    a = _read(args.base)
    b = _read(args.target)
    both = coverage(a, b, strip_notes=False)
    if args.strip_notes:
        both["without_notes"] = coverage(a, b, strip_notes=True)
    text = json.dumps(both, ensure_ascii=False, indent=2) + "\n"
    if args.report:
        Path(args.report).write_text(text, encoding="utf-8")
    else:
        import sys
        sys.stdout.write(text)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
