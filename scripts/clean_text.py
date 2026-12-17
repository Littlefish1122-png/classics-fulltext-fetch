#!/usr/bin/env python3
"""标准古籍清理流水线：剥 frontmatter、去标签、还原转义、删噪声、问号判定。

用法：
    python clean_text.py <input> <output> [--report report.json]
    python clean_text.py --stdin > output.txt
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path


def _read(path) -> str:
    with open(path, "r", encoding="utf-8", newline="") as f:
        return f.read()


def _write(path, text: str) -> None:
    with open(path, "w", encoding="utf-8", newline="") as f:
        f.write(text)


FRONTMATTER = re.compile(r"\A---\s*\n(.*?)\n---\s*\n", re.S)
TAG = re.compile(r"</?[A-Za-z][^<>]*?>")
ESC = re.compile(r"\\([\\`*_{}\[\]()#+\-.!=~<>|])")
COMMENT = re.compile(r"<!--.*?-->", re.S)
SIKU_HEADER = re.compile(r"<史部[^<>]*>")
URL = re.compile(r"https?://[^\s<>）)】\]]+")
QUESTION_IN_TITLE = re.compile(r"(《[^《》\n]{0,15})\?([^《》\n]{0,15}》)")
TRAILING_WS = re.compile(r"[ \t]+$", re.M)
BLANKS = re.compile(r"\n{3,}")


def clean_text(raw: str) -> tuple[str, dict]:
    report: dict[str, int] = {}

    m = FRONTMATTER.match(raw.lstrip())
    if m:
        raw = raw.lstrip()[m.end():]
        report["frontmatter_removed"] = 1

    raw, n = TAG.subn("", raw)
    report["html_tags_removed"] = n

    raw, n = ESC.subn(r"\1", raw)
    report["escapes_restored"] = n

    raw, n = COMMENT.subn("", raw)
    report["comments_removed"] = n

    raw, n = SIKU_HEADER.subn("", raw)
    report["siku_headers_removed"] = n

    raw, n = URL.subn("", raw)
    report["urls_removed"] = n

    raw, n = QUESTION_IN_TITLE.subn(r"\1·\2", raw)
    report["question_to_middot"] = n

    raw = raw.replace("\r\n", "\n").replace("\r", "\n")
    raw, n = TRAILING_WS.subn("", raw)
    report["trailing_ws_lines"] = n

    raw, n = BLANKS.subn("\n\n", raw)
    report["blank_runs_folded"] = n

    return raw.strip() + "\n", report


def main() -> int:
    ap = argparse.ArgumentParser(description="清理古籍文本")
    ap.add_argument("input", nargs="?", help="输入文件；省略时读 stdin")
    ap.add_argument("output", nargs="?", help="输出文件；省略时写 stdout")
    ap.add_argument("--report", help="清理统计 JSON 路径")
    ap.add_argument("--stdin", action="store_true", help="显式从 stdin 读取")
    args = ap.parse_args()

    if args.stdin or args.input is None:
        raw = sys.stdin.read()
    else:
        raw = _read(args.input)

    clean, report = clean_text(raw)
    if args.output:
        _write(args.output, clean)
    else:
        sys.stdout.write(clean)

    if args.report:
        Path(args.report).write_text(
            json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
