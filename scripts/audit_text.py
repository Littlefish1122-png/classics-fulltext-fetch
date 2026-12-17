#!/usr/bin/env python3
"""交付前质量体检：异常字符统计 + 阈值判定，输出机器可读 JSON。

用法：
    python audit_text.py <input> [<input2> ...] --report audit.json
    python audit_text.py <input> --strict   # WARN/FAIL 时退出码 1
"""
from __future__ import annotations

import argparse
import json
import re
from pathlib import Path


def _read(path) -> str:
    # Path.read_text(newline=) 仅 3.13+；用 open() 保持 3.9-3.12 兼容且换行不被改写
    with open(path, "r", encoding="utf-8", newline="") as f:
        return f.read()


CHECKS = {
    "latin_letters": re.compile(r"[A-Za-z]"),
    "html_brackets": re.compile(r"<[^<>]{0,80}>"),
    "backslash_escape": re.compile(r"\\"),
    "replacement_char": re.compile("\ufffd"),
    "missing_glyph_box": re.compile(r"[□▯◻▢]"),
    "private_use": re.compile(r"[\ue000-\uf8ff]"),
    "siku_code": re.compile(r"[A-Z][A-Z0-9]{1,5}"),
    "question_mark": re.compile(r"\?"),
}


def audit_one(path: Path) -> dict:
    text = _read(path)
    nchar = max(len(text), 1)
    counts = {name: len(rx.findall(text)) for name, rx in CHECKS.items()}
    ratios = {name: round(count / nchar, 6) for name, count in counts.items()}

    flags: list[dict] = []
    if ratios["replacement_char"] > 0:
        flags.append({"level": "FAIL", "item": "replacement_char",
                      "msg": "出现 U+FFFD，源文件可能损坏"})
    if ratios["html_brackets"] > 0:
        flags.append({"level": "WARN", "item": "html_brackets",
                      "msg": "残留尖括号，需人工看是否为合法生僻字拼合标记"})
    if ratios["latin_letters"] > 0.002:
        flags.append({"level": "WARN", "item": "latin_letters",
                      "msg": "拉丁字母占比 >0.2%，可能有字符替换讹误"})
    if ratios["backslash_escape"] > 0.002:
        flags.append({"level": "WARN", "item": "backslash_escape",
                      "msg": "反斜杠占比 >0.2%，可能未还原 Markdown 转义"})
    if counts["siku_code"] > 0:
        flags.append({"level": "INFO", "item": "siku_code",
                      "msg": "四库全书电子版字形码，无对照表则保留"})

    verdict = "FAIL" if any(f["level"] == "FAIL" for f in flags) else (
        "WARN" if any(f["level"] == "WARN" for f in flags) else "PASS"
    )
    return {"file": str(path), "chars": len(text), "counts": counts,
            "ratios": ratios, "flags": flags, "verdict": verdict}


def main() -> int:
    ap = argparse.ArgumentParser(description="古籍文本质量体检")
    ap.add_argument("inputs", nargs="+")
    ap.add_argument("--report", help="输出 JSON 路径；省略则写 stdout")
    ap.add_argument("--strict", action="store_true", help="非 PASS 时退出码 1")
    args = ap.parse_args()

    results = [audit_one(Path(p)) for p in args.inputs]
    payload = {
        "schema": "classics-text-audit/1",
        "summary": {
            "files": len(results),
            "pass": sum(r["verdict"] == "PASS" for r in results),
            "warn": sum(r["verdict"] == "WARN" for r in results),
            "fail": sum(r["verdict"] == "FAIL" for r in results),
        },
        "results": results,
    }
    text = json.dumps(payload, ensure_ascii=False, indent=2) + "\n"
    if args.report:
        Path(args.report).write_text(text, encoding="utf-8")
    else:
        import sys
        sys.stdout.write(text)

    return 1 if args.strict and payload["summary"]["pass"] != len(results) else 0


if __name__ == "__main__":
    raise SystemExit(main())
