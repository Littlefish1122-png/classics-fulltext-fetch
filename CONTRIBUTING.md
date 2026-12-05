# 贡献指南

欢迎 PR。本 Skill 的核心价值是**把实测踩过的坑固化成规则**，所以最有价值的贡献是
真实语料里发现的新例外，而不是泛化的"优化"。

## 三条硬约束

1. **不变量优先**：「乾」不能被并成「干」；问号只有书名间隔讹字该改；四库本必须走渲染 HTML；
   自动断句一律不交付。任何 PR 不得放宽这些规则。
2. **先证据后规则**：新增异体字/讹写映射必须给出处（书名 + 卷次 + 原文片段）或可复现的比对，
   不接受「看起来应该这样」。
3. **零外部服务**：脚本不得引入需要联网鉴权或付费的依赖；`opencc` / `zhconv` 是仅有的可选依赖，
   且必须能在缺依赖时给出明确报错。

## 一、提异体字 / 形近讹写（最欢迎）

编辑 `assets/variant_table.json`：

- `variants` 只收 **OpenCC t2s + zhconv 之后仍残留**、且**无条件可替换**的单字→单字映射。
  有上下文依赖的不要放进这里。
- `rules.keep_chars` 列出不可归并的人名/本字用字（如 乾、昺、㴶、竑、㭿、橐、籥、亶、尪）。
- `rules.context_overrides` 写形近讹写的判据，格式：

```json
{"pattern": "[乂㐅](云|曰)", "replacement": "又", "note": "乂云/乂曰 -> 又云/又曰"}
```

  `note` 必须说明为什么不是保留本字。

**反面教材**：Unihan `kSemanticVariant` 会把「奇」改成「畸」，不可直接导入；
「王昺、沈㴶、焦竑、林廷㭿」这类人名用字不可归并。

## 二、提清理规则

编辑 `scripts/clean_text.py` 与 `references/cleaning.md`，必须同时满足：

- 在 `tests/fixtures/dirty_sample.md` 加一条语料；
- 在 `tests/fixtures/expected_clean.txt` 写期望输出；
- 在 `scripts/self_check.py` 加一条断言；
- 跑 `python scripts/self_check.py` 全绿。

问号四判是红线：真问号、校勘异文标记、成对缺字 `??` 一律保留，只有 `《某某?某某》` 改 `·`。
任何试图"把所有 ? 归一化"的 PR 会被拒。

## 三、提抓取器 / 数据源

- 新数据源须说明版权状态（作者卒年 + 50 年）与是否官方开放；仍在保护期的不收。
- 维基文库相关改动要区分 wikitext 与渲染 HTML 两条取法，四库本 `{{SKchar|NNNN}}` 不得退回 wikitext。
- 抓整本书前必须探测多页面树，禁止假设 `<书名>/卷N` 是唯一前缀。

## 四、提文档

`SKILL.md` 保持精简（工作流 + 不变量 + 资源索引），详细知识放进 `references/`。
避免同一条规则在两处各写一遍——只在一处维护，另一处用链接指向。

## 验证清单（提交前必跑）

```bash
PY="C:/Users/Administrator/.workbuddy/binaries/python/envs/default/Scripts/python.exe"
$PY scripts/self_check.py            # 19+ 项全绿
$PY scripts/clean_text.py tests/fixtures/dirty_sample.md /tmp/out.txt --report /tmp/clean.json
$PY scripts/audit_text.py /tmp/out.txt --report /tmp/audit.json --strict
$PY scripts/normalize_text.py /tmp/in.txt /tmp/norm.txt --variants assets/variant_table.json --report /tmp/norm.json
```

归正脚本必须用带 opencc/zhconv 的解释器；裸托管 Python 会报
`ModuleNotFoundError: No module named 'opencc'`。

## 提交格式

```
<类型>: <一句话说明>（<书名/卷次>）

类型：fix(规则) / feat(源) / docs / test
例：fix(异体): 补 㫑->助（四库全书本 卷三）
```
