# 交付规范、资料库上传与衍生流程

## 交付

- 输出目录按「书名 + 格式」命名，如 `二十五史_TXT/`
- 文件按史书顺序编号 `01_史记.txt` … `25_清史稿.txt`，保证排序正确
- **必须附一份 `说明.txt`**（模板见 `assets/delivery_note_template.md`）：数据来源、文件清单、已做清理、已知瑕疵（量化到具体处数与占比）、使用建议
- 体检报告用 `scripts/audit_text.py --report audit.json` 生成机器可读 JSON，随包交付
- 编码 UTF-8 无 BOM、换行 `\n`、段首全角空格缩进
- 交付后清理下载缓存与中间备份，但保留构建脚本以便重跑
- 如实交代缺字/乱码，不要粉饰；用户核对引文时会用到

## 上传到资料库

用户要求「上传到资料库 / 知识点 / 网盘」时，走 library 技能的 **drive** 模块（txt 是网盘文件，不是 doc）：

1. 鉴权前置（本机 client 模式）：`ToolSearch {"tool_names":["connect_open_platform"]}` → `DeferExecuteTool {"toolName":"connect_open_platform","params":{"skill_id":"library"}}`，token 作 **stdin 首行** + `--token-stdin` 传入
2. 列空间 `space.workspace.list-user-spaces` 找 `category=personal`；列子节点确认目标文件夹，不存在则 `manage/create_folder.py --title "历史文献"` 新建
3. 逐个上传：

```bash
printf '%s' "<token>" | python <skills>/library/drive/upload_drive_file.py --token-stdin \
    "<本地绝对路径>" --space-id "<sp_>" --parent-id "<blk_文件夹>" --file-name "<批次>_<原名>.txt"
```

要点：

- 单文件上限 **100 MiB**，超限直接失败、不分片
- 传 `--parent-id` 时必须**同时**传其所属 `--space-id`
- 多批次加文件名前缀（如 `二十五史_01_史记.txt`），避免同名冲突
- 我的文档（personal）写入由用户原始请求直接授权，无需二次确认；团队空间才须停下确认
- 串行约 4.5s/文件；批量脚本要**边跑边写 result.json**（管道输出会被缓冲吞掉）
- 建议再建一篇索引 doc 列书目、来源、版权与瑕疵说明
- 网盘文件无法经 API 删除，须请用户在前端手动删；重命名可用 `space.workspace.rename-node`
- 就地替换正文而非重传：`drive/upload_drive_file.py --node-id <旧ID> --file-name "<原名>"`，节点 ID 与分享链接不变

## 衍生：古籍内容做成儿童音频（TTS）

1. **先落口播稿，再合成**：纯文本、去 Markdown/括号说明、顿号书名号改逗号
2. `pip install edge-tts`（用隔离 venv），音色 `zh-CN-XiaoxiaoNeural`（温柔）/ `zh-CN-XiaoyiNeural`（活泼），儿童内容 rate -8% ~ -12%；24kHz≈48kbps，时长≈字节数/6000 秒
3. 每集 1.5–3 分钟（低龄）或 10 分钟（系列），另出「完整版」连播
4. 合并 mp3：本机无系统 ffmpeg，用 `pip install imageio-ffmpeg`，先 `-f concat -c copy` 无损拼接，再统一转码 `-ac 1 -ar 24000 -b:a 48k`（否则部分播放器进度条异常）
5. 合成后用 ffmpeg 校验 Duration/Stream，不能只看字节数
6. 准确性纪律：传说 vs 正史要注明；后人推算值要标注；史料时代性与普遍性要标明；理想制度 ≠ 实际生活；后人追记要标出；等级性史料说明适用范围与立场
7. 人物去重：遍历往期人物；只作词源引子的人物也不展开

## Windows 环境提醒

- Bash 工具先 `export PATH="/usr/bin:/bin:/c/Windows/System32:$PATH"`
- 多行 Python 脚本一律写成 `.py` 再执行，勿用 heredoc
- Python 路径写 `C:/Users/...`（正斜杠），不要写 `/c/Users/...`
- 托管 Python：`C:/Users/Administrator/.workbuddy/binaries/python/versions/3.13.12/python.exe`
- 隔离 venv（已装 edge-tts、imageio-ffmpeg、opencc、zhconv）：`C:/Users/Administrator/.workbuddy/binaries/python/envs/default/Scripts/python.exe`
  - `normalize_text.py` 必须用这个解释器；裸托管解释器会报 `ModuleNotFoundError: No module named 'opencc'`
- 命令别接 `| tail`（本机无 tail 会整条失败）
