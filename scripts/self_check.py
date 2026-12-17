#!/usr/bin/env python3
"""技能自检：对 fixtures 跑全流程，验证机器可读产物与关键不变量。

用法：
    python scripts/self_check.py            # 从技能根目录运行
    python scripts/self_check.py --json     # 机器可读 PASS/FAIL
退出码：0=全绿，1=有失败项
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import sys
from pathlib import Path

# Windows 控制台默认 charmap，中文检查项会触发 UnicodeEncodeError
for _stream in (sys.stdout, sys.stderr):
    if hasattr(_stream, "reconfigure"):
        _stream.reconfigure(encoding="utf-8")


def _read(path) -> str:
    with open(path, "r", encoding="utf-8", newline="") as f:
        return f.read()


ROOT = Path(__file__).resolve().parent.parent
FIX = ROOT / "tests" / "fixtures"


def load(name: str):
    path = ROOT / "scripts" / f"{name}.py"
    spec = importlib.util.spec_from_file_location(f"sc_{name}", path)
    mod = importlib.util.module_from_spec(spec)
    assert spec.loader
    spec.loader.exec_module(mod)
    return mod


def run() -> list[dict]:
    checks: list[dict] = []

    def record(name: str, ok: bool, detail: str = "") -> None:
        checks.append({"name": name, "status": "PASS" if ok else "FAIL", "detail": detail})

    # 1. 清理流水线
    clean = load("clean_text")
    raw = _read(FIX / "dirty_sample.md")
    out, report = clean.clean_text(raw)
    expected = _read(FIX / "expected_clean.txt")
    record("clean_text 输出一致", out.strip() == expected.strip(),
           f"got {len(out)} chars / want {len(expected)} chars")
    record("clean_text 去除 HTML 标签", "<cn-era" not in out)
    record("clean_text 书名问号改间隔号", "春秋公羊传·注疏" in out)
    record("clean_text 保留疑问语气问号", "岂有此理乎？" in out)
    record("clean_text 产出统计", report.get("question_to_middot") == 1, str(report))

    # 2. 体检产物
    audit = load("audit_text")
    res = audit.audit_one(FIX / "dirty_sample.md")
    record("audit 产出 schema 字段", {"counts", "ratios", "flags", "verdict"} <= set(res))
    record("audit 识别四库字形码", res["counts"]["siku_code"] >= 1,
           str(res["counts"]))
    record("audit verdict 为 WARN/FAIL", res["verdict"] in ("WARN", "FAIL"), res["verdict"])

    # 3. 对校覆盖率
    collate = load("collate")
    a = "天地玄黄，宇宙洪荒。日月盈昃，辰宿列张。"
    b = "天地玄黄宇宙洪荒日月盈昃辰宿列张"
    cov = collate.coverage(a, b, strip_notes=False)
    record("collate 覆盖率 = 1.0", cov["coverage"] == 1.0, str(cov))

    # 4. 归正表结构（不依赖 opencc）
    norm = load("normalize_text")
    table = norm.load_variants(str(ROOT / "assets" / "variant_table.json"))
    record("variant_table 非空且键值均为单字",
           bool(table) and all(len(k) == 1 and len(v) == 1 for k, v in table.items()),
           f"{len(table)} 条")

    # 5. 抓取脚本可导入且关键常量正确
    fetch = load("fetch_wikisource")
    txt = fetch.html_to_text('<div class="poem">甲<br/>乙</div>')
    record("wikisource HTML 换行保留", "甲\n乙" in txt, repr(txt))
    dz = load("fetch_daizhige")
    record("daizhige raw URL 构造", "raw.githubusercontent.com" in dz.raw_url("史藏/正史/卷001.md"))

    # 6. 全部脚本可编译
    import py_compile
    for p in sorted((ROOT / "scripts").glob("*.py")):
        try:
            py_compile.compile(str(p), doraise=True)
            ok, detail = True, ""
        except Exception as exc:  # noqa: BLE001
            ok, detail = False, str(exc)
        record(f"编译 {p.name}", ok, detail)

    return checks


def main() -> int:
    ap = argparse.ArgumentParser(description="古籍整理 Skill 自检")
    ap.add_argument("--json", action="store_true", help="输出机器可读 JSON")
    args = ap.parse_args()
    checks = run()
    npass = sum(c["status"] == "PASS" for c in checks)
    payload = {"skill": "classics-fulltext-fetch", "checks": checks,
               "summary": {"total": len(checks), "pass": npass,
                           "fail": len(checks) - npass}}
    if args.json:
        print(json.dumps(payload, ensure_ascii=False, indent=2))
    else:
        for c in checks:
            print(f"[{c['status']}] {c['name']}" + (f" — {c['detail']}" if c["detail"] else ""))
        print(f"\n{npass}/{len(checks)} PASS")
    return 0 if payload["summary"]["fail"] == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
