---
name: 古籍全文抓取与整理
description: 把公开中文古籍（二十四史、诸子、全唐诗、四书五经、资治通鉴、命理原典等）整理为可分册、可检索、可核对的纯文本，并做版本对校、繁简归正与交付前质量体检。当用户要求「下载/整理/校勘某部古籍全文」「要二十四史电子版」「把某古籍做成 txt」「四库本和通行本怎么对校」「这段标点能不能移植」时使用。也用于诊断 daizhige 系文本的字符损坏（汉字被替换为拉丁字母）与避免「乾」被误并。
agent_created: true
---

# 古籍全文抓取与整理

把公开的古籍数字化文本整理成**可读、可检索、可核对**的纯文本，交付时附机器可读体检报告与如实说明。

## 五步工作流

按顺序执行，每步的产物是下一步的输入：

1. **选源 + 版权核查** — 读 `references/sources.md`。殆知阁为首选；维基文库用 `action=parse` 取渲染 HTML（四库本必须用这个）。**同一书可能有多套页面树**，先探测再抓，否则误判残本。卒年 + 50 年内的近人著作及其点校本不抓。
2. **抓取** — `scripts/fetch_daizhige.py --probe <目录>` 列目录（零 API 额度），确认后 `--path ... --out ...` 并发下载；维基文库用 `scripts/fetch_wikisource.py --probe <书名>` 探测前缀，再 `--prefix ... --mode html --out ...`。
3. **清理** — `scripts/clean_text.py <in> <out> --report clean.json`。固定顺序：剥 frontmatter → 去标签（正则写宽松）→ 还原转义 → 删噪声 → 问号四判 → 折叠空行。**只有书名内的 `?` 改 `·`，其余问号保留**。细节见 `references/cleaning.md`。
4. **归正 / 对校（按需）** — 繁简+异体用 `scripts/normalize_text.py`（必须用带 opencc 的 venv，见 `references/delivery.md`；「乾」受保护）。判断标点能否移植用 `scripts/collate.py --base <通行本> --target <四库本> --strip-notes --report coverage.json`，覆盖率低时**不要移植**，规则见 `references/normalization.md`。
5. **体检 + 交付** — `scripts/audit_text.py *.txt --report audit.json`。按 `assets/delivery_note_template.md` 写 `说明.txt`，列出已知瑕疵的处数与占比。UTF-8 无 BOM、LF 换行。上传资料库走 library 的 drive 模块，详见 `references/delivery.md`。

## 关键不变量（违反即返工）

- **「乾」不能变「干」**：归正时用私用区占位保护，最后还原。
- **问号不能一律替换**：四种含义只有书名间隔讹字该动。
- **四库本必须走渲染 HTML**：`{{SKchar|NNNN}}`、`{{SK notes}}` 在 wikitext 里不会展开。
- **多页面树先探测**：`三命通會/卷一` 与 `三命通會 (四庫全書本)/卷01` 是两套，后者才是 12 卷全帙。
- **不自动断句**：命理类文本实测样本外精确率高、召回 <0.01，宁可留白不可错断。移植（照录）可以，推断不可以。
- **点校本标点有著作权**：只能比对参考，不可整篇移植。
- **瑕疵如实量化**：缺字/乱码写进说明，不粉饰。

## 交互约定

- 批量抓取前先 `--probe`，把探测结果（卷数、前缀、字数）报给用户确认，再全量下载。
- 遇到疑似字符替换讹字（如《南史》`F`→众）：先抽样 5–10 处确认映射，再批量替换；无一致映射者保留原样。
- 用户要求「整理成 txt / 上传到资料库 / 做播客」是三个独立交付物，不要混为一步。

## 资源索引

| 类型 | 文件 | 何时读 |
|---|---|---|
| 参考 | `references/sources.md` | 选源、版权判断、维基 API、多页面树 |
| 参考 | `references/cleaning.md` | 清理细节、问号四判、字符损坏修复 |
| 参考 | `references/normalization.md` | 归正三步、形近讹写、覆盖率上限、断句结论 |
| 参考 | `references/delivery.md` | 交付规范、资料库上传、TTS 播客、Windows 环境 |
| 脚本 | `scripts/fetch_daizhige.py` | 列目录 / 下载殆知阁 |
| 脚本 | `scripts/fetch_wikisource.py` | 探测页面树 / 抓维基文库 |
| 脚本 | `scripts/clean_text.py` | 清理流水线 |
| 脚本 | `scripts/normalize_text.py` | 繁简+异体归正（乾保护） |
| 脚本 | `scripts/collate.py` | 标点移植覆盖率 |
| 脚本 | `scripts/audit_text.py` | 质量体检 → JSON |
| 脚本 | `scripts/self_check.py` | 全流程自检（19 项） |
| 资产 | `assets/variant_table.json` | 归正表（含保留字与上下文规则） |
| 资产 | `assets/delivery_note_template.md` | 交付说明模板 |

## 自检

修改任何脚本或参考文件后运行：

```bash
python scripts/self_check.py          # 人类可读
python scripts/self_check.py --json   # 机器可读 PASS/FAIL
```

**产品化说明与 before/after 示例见 `README.md`。**
