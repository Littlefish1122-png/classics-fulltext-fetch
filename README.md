# 古籍全文抓取与整理 · Skill 包

[![ci](https://github.com/Littlefish1122-png/classics-fulltext-fetch/actions/workflows/ci.yml/badge.svg)](https://github.com/Littlefish1122-png/classics-fulltext-fetch/actions/workflows/ci.yml)
[![license](https://img.shields.io/badge/license-MIT-blue)](LICENSE)

把公开中文古籍整理成**可读、可检索、可核对**的纯文本——带机器可读体检报告、版本对校上限判定和 19 项自检。

> **真实语料基准报告**：[docs/benchmark.html](docs/benchmark.html) — 8 部 / 127.9 万字实测，
> 体检 5 PASS / 3 WARN / 0 FAIL，对校覆盖率 96.20%（含注）/ 95.26%（去注）。

## Before / After

**Before** —— 从殆知阁抓到的原始卷页（`dirty_sample.md`）：

```markdown
---
title.zh-hans: 春秋公羊传注疏
source: daizhige
---

<cn-era ce="927">春秋公羊传?注疏</cn-era>

<!-- 这是注释，应删除 -->

《春秋公羊传?注疏》卷一

原文如下\*：岂有此理乎？曰可。

四库页眉 <史部 经部 春秋类> 混入正文。

网址 https://example.com/foo 也应去除。
```

**After** —— 跑 `clean_text.py` 后：

```text
春秋公羊传?注疏

《春秋公羊传·注疏》卷一

原文如下*：岂有此理乎？曰可。

四库页眉  混入正文。

网址  也应去除。
```

注意两个关键判定：书名内的 `?` → `·`，而语气问号 `岂有此理乎？` **保留**。这是本 Skill 最容易被通用脚本做错的地方。

**机器可读产物** —— `audit.json`（schema `classics-text-audit/1`）：

```json
{
  "schema": "classics-text-audit/1",
  "summary": {"files": 1, "pass": 0, "warn": 1, "fail": 0},
  "results": [{
    "counts": {"latin_letters": 62, "html_brackets": 4, "siku_code": 2, "...": 0},
    "ratios": {"latin_letters": 0.258333, "...": 0},
    "flags": [{"level": "INFO", "item": "siku_code",
               "msg": "四库全书电子版字形码，无对照表则保留"}],
    "verdict": "WARN"
  }]
}
```

## 什么时候用

- 「下载《宋史》全文并整理成 txt」
- 「把三命通会四库本和通行本对校，看看标点能不能移植」
- 「这段古籍里有 `F`/`S` 替换讹字，帮我修」
- 「二十四史上传到资料库」
- 「用古籍做一期儿童历史播客」

## 五步流程

```
选源+版权 → 抓取 → 清理 → 归正/对校（按需）→ 体检+交付
```

| 步骤 | 脚本 | 产物 |
|---|---|---|
| 列目录 / 下载 | `fetch_daizhige.py` | `raw/<书名>/卷*.md` |
| 探测页面树 / 抓维基 | `fetch_wikisource.py` | `raw/<书名>/*.txt` + `manifest.json` |
| 清理 | `clean_text.py` | `clean.txt` + `clean.json` |
| 归正 | `normalize_text.py` | `norm.txt` + `norm.json` |
| 对校 | `collate.py` | `coverage.json` |
| 体检 | `audit_text.py` | `audit.json` |
| 自检 | `self_check.py` | 19 项 PASS/FAIL |

## 快速开始

```bash
PY="C:/Users/Administrator/.workbuddy/binaries/python/envs/default/Scripts/python.exe"

# 1. 先看有哪些卷（零 API 额度）
$PY scripts/fetch_daizhige.py --probe 史藏/正史/宋史

# 2. 抓下来
$PY scripts/fetch_daizhige.py --path 史藏/正史/宋史 --out ./raw/宋史 --pattern '卷*.md'

# 3. 清理 + 体检
$PY scripts/clean_text.py ./raw/宋史/卷001.md ./clean/宋史_卷001.txt --report ./clean.json
$PY scripts/audit_text.py ./clean/*.txt --report ./audit.json

# 4. 自检（改过脚本后必跑）
$PY scripts/self_check.py
```

归正步骤需要带 opencc/zhconv 的解释器（上例的 venv 已装），裸托管 Python 会报 `ModuleNotFoundError: No module named 'opencc'`。

## 真实积累（不是玩具示例）

这些规则来自 137 部 / 约 9312 万字古籍的实测，不是通用 NLP 套路：

- **问号四判**：真问号、书名间隔讹字、校勘异文标记、成对缺字——只有第 2 种该改
- **「乾」字保护**：OpenCC t2s 会把乾隆误并成干隆，必须用私用区占位
- **多页面树**：`三命通會/卷一`（9 卷节本）与 `三命通會 (四庫全書本)/卷01`（12 卷全帙）并存，先探测再抓
- **标点移植上限**：节本只覆盖四库本正文 37%（去小字注 52%），这是硬上限，不是对齐算法问题
- **自动断句不可用**：留出集句末精确率 0.75–0.82 但召回 <0.01，宁可留白不可错断
- **系统性讹写**：乂/㐅→又、㫑→助、靑→青、纉→缵；但王昺、沈㴶、焦竑、林廷㭿等人名用字须保留
- **版权红线**：卒年 + 50 年；现代点校本标点有著作权，只能比对参考

## 文件结构

```
classics-fulltext-fetch/
├── SKILL.md                  # 触发元数据 + 五步工作流
├── README.md                 # 本文件
├── scripts/                  # 7 个可执行脚本
│   ├── fetch_daizhige.py
│   ├── fetch_wikisource.py
│   ├── clean_text.py
│   ├── normalize_text.py
│   ├── collate.py
│   ├── audit_text.py
│   └── self_check.py
├── references/               # 按需载入的详细知识
│   ├── sources.md            # 数据源、版权、维基 API
│   ├── cleaning.md           # 清理、问号四判、字符损坏
│   ├── normalization.md      # 归正、对校、断句结论
│   └── delivery.md           # 交付、资料库、播客、环境
├── assets/
│   ├── variant_table.json    # 异体表（含保留字与上下文规则）
│   └── delivery_note_template.md
├── tests/fixtures/           # 自检语料
│   ├── dirty_sample.md
│   └── expected_clean.txt
├── docs/                     # 真实语料 benchmark
│   ├── benchmark.html
│   ├── bench_audit.json
│   └── bench_coverage.json
└── .github/workflows/ci.yml  # 3 OS x 3 Python 自检
```

## 自检结果

`python scripts/self_check.py` → **19/19 PASS**（清理 6 项、体检 3 项、对校 1 项、归正表 1 项、抓取 2 项、编译 6 项）。
