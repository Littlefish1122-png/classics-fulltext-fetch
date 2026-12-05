# 数据源与版权红线

## 首选：殆知阁 daizhige

仓库 `https://github.com/daizhige-org/daizhigev20`，分支 `data`。

- 按四部分卷：`经藏/` `史藏/` `子藏/` `集藏/`，正史在 `史藏/正史/`
- 文件为 Markdown、简体，开头 YAML frontmatter（`title.zh-hans`）
- 顶层 12 藏：佛藏 儒藏 医藏 史藏 四庫全書 子藏 易藏 现代作品 艺藏 诗藏 道藏 集藏
- `史藏/` 14 子目：传记 别史 史评 地理 志存记录 政书 正史 目录 纪事本末 经世文编 编年 职官 诏令奏议 载记
- `子藏/` 无「小说」目录；`集藏/演义/` 为历史演义小说

### 列目录：不耗 API 额度

GitHub API 未认证限 60 次/小时，批量列目录极易 403。改抓 tree 页面内嵌 JSON（见 `scripts/fetch_daizhige.py::list_tree`）：

- `fileTree` 的键是**完整路径字符串**（如 `"史藏/编年"`），不是嵌套 dict
- 务必 `ft.get(path.strip("/"))`；写成 `ft.get("")` 会永远返回根目录

### raw 下载要点

- 直链 `https://raw.githubusercontent.com/<repo>/<branch>/<URL编码路径>`
- 大部头按卷拆目录：先探测 `XXX.md` 是否只有几十 KB 而同级有 `XXX/` 目录
- `ThreadPoolExecutor` 6–10 并发，本地缓存可断点续跑
- raw 速度约 150 KB/s，500+ 文件约 3–5 分钟

## 备选源

| 源 | 特点 | 注意 |
|---|---|---|
| `ussturn/chtxt` | 繁体精校，覆盖经史子集与诗词 | 繁体，需转换 |
| `hunterhug/china-history` | 简体网文版，含白话译文 | 部分书不完整，宜作校勘参照 |
| 维基文库 API | `https://zh.wikisource.org/w/api.php` | 页面结构因书而异；`prop=extracts` 有时返回空 |

## 维基文库两种取法

1. `action=query&prop=revisions&rvslots=main` → wikitext。含 `{{*|注}}` 等模板，需要自清洗。
2. `action=parse&prop=text` → **渲染后 HTML**。`{{SKchar|NNNN}}` 缺字、`{{SK notes}}` 小字注自动展开，处理**四库全书本必须用这个**。poem 扩展渲染为 `<div class="poem">`，段内 `<br/>` 换行，篇题是 `<span id="…">`。

### ⚠️ 同一书可能存在多个独立页面树

如「三命通會/卷一」与「三命通會 (四庫全書本)/卷01」并存，`allpages&apprefix` 枚举前者只得 9 卷，后者才是 12 卷全帙。抓书前**必须**用 `list=search` 探测（见 `scripts/fetch_wikisource.py::probe`），或对多个前缀各枚举一次，否则会误判「残本」。

## 版权红线（必查）

**殆知阁只收公有领域古籍。近人著作（民国、当代）通常不在库内，且仍受著作权保护。**

- 判断依据：作者卒年 + 50 年；仍在保护期且非官方开放，一律不下
- 卒年届 50 年也不等于安全：后世**整理校本**的校勘注释部分仍受保护
- 现代点校本有著作权（中华书局诉国学网案），不可整篇移植标点
- 网络标点本（国学迷／查古诗词／tangqie 等）多属点校成果，只能比对参考
- 处置：不做无授权抓取；如实说明版权状态 + 给正规渠道 + 提供公有领域替代
