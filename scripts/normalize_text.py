#!/usr/bin/env python3
"""繁简转换 + 异体字归正，强制保护「乾」不被并入「干」。

三步顺序不可调换：OpenCC t2s -> zhconv zh-hans -> 手工异体表。
缺字保护用私用区字符，最后还原，全程不落盘中间态。

用法：
    python normalize_text.py <input> <output> [--variants assets/variant_table.json] \
        [--report report.json] [--dry-run]
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path


def _read(path) -> str:
    with open(path, "r", encoding="utf-8", newline="") as f:
        return f.read()


def _write(path, text: str) -> None:
    with open(path, "w", encoding="utf-8", newline="") as f:
        f.write(text)


QIAN_GUARD = "\ue000"  # 私用区占位，专门保护「乾」


def load_variants(path: str | None) -> dict[str, str]:
    if not path:
        return {}
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    table = data.get("variants", data) if isinstance(data, dict) else {}
    return {str(k): str(v) for k, v in table.items()}


def normalize(raw: str, variants: dict[str, str]) -> tuple[str, dict]:
    try:
        import opencc  # type: ignore
        import zhconv  # type: ignore
    except ImportError as exc:
        raise SystemExit(
            "缺少依赖：pip install opencc-python-reimplemented zhconv\n"
            f"原始错误：{exc}"
        ) from exc

    report: dict[str, int] = {}
    report["qian_protected"] = raw.count("乾")
    text = raw.replace("乾", QIAN_GUARD)

    converter = opencc.OpenCC("t2s")
    mid = converter.convert(text)
    report["opencc_changed"] = sum(a != b for a, b in zip(text, mid))

    mid = zhconv.convert(mid, "zh-hans")
    report["zhconv_applied"] = 1

    for src, dst in variants.items():
        n = mid.count(src)
        if n:
            mid = mid.replace(src, dst)
            report[f"variant:{src}->{dst}"] = n

    out = mid.replace(QIAN_GUARD, "乾")
    report["qian_restored"] = out.count("乾")
    return out, report


def main() -> int:
    ap = argparse.ArgumentParser(description="繁简转换与异体字归正（乾字保护）")
    ap.add_argument("input")
    ap.add_argument("output")
    ap.add_argument("--variants", help="异体字表 JSON")
    ap.add_argument("--report", help="替换统计 JSON")
    ap.add_argument("--dry-run", action="store_true", help="只输出统计，不写 output")
    args = ap.parse_args()

    raw = _read(args.input)
    out, report = normalize(raw, load_variants(args.variants))

    if not args.dry_run:
        _write(args.output, out)
    if args.report:
        Path(args.report).write_text(
            json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
        )
    else:
        sys.stdout.write(json.dumps(report, ensure_ascii=False) + "\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
