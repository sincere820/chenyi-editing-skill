# chenI-editing

把口播原片剪成竖屏成片：语义分句、自然气口、白黄标题、胸口字幕、匹配且尽量不重复的 B-roll、身份与 AI 标识。默认本地 MP4 + 字幕 + 渲染源，需要可视化剪辑台时再使用 ChatCut。

完整源码位于 [`skills/chenyi-editing/`](skills/chenyi-editing/)。当前版本 **2.3.0（2026-12-21）**，八套正式风格按名称直接调用，默认V1风格。

## v2.3.0 本次更新

- 八套正式风格：V1风格、V1升级版、V2风格、V2升级版风格、V3风格、V3升级版风格、V4风格、V5风格；包含真实渲染效果图、字体指纹、标签、阴影和原图框。
- 多字体渲染与Windows64一键迁移工具：固定Python/Pillow环境、严格字体匹配、八图像素校验，缺字体停止而不替换。
- 超过0.2秒气口必查处理，剪后复扫残留；保护有效发音，不把检测当听审。
- 保留此前BGM、首帧封面、备份、交付统计及多版本B-roll去重全部规则。

[八套完整索引](skills/chenyi-editing/styles/风格索引.md) · [效果图库](skills/chenyi-editing/styles/index.html) · [换机说明](skills/chenyi-editing/references/windows-style-migration.md)

### 其他电脑如何同步相同效果

1. 克隆或执行`git pull --ff-only`，将`skills/chenyi-editing`同步到Agent实际加载的技能目录；已有本地配置先备份并合并。
2. 首次换机另外传输用户私有的`chenyi-editing-八套风格迁移包-Windows64-v2.3.0.zip`，解压运行`一键迁移并验证.cmd`。它包含13份字体文件、八套资源与固定运行环境。已有同名技能时安装器保留旧文件并停止，先`--check-only`再合并，保留local-config.json。
3. 八张参考图像素验证通过后使用；原片、B-roll、BGM、封面底图、ASR服务及剪映客户端另外配置。

**仅拉GitHub可获得完整技能代码和规则，但不能取得私有字体与运行环境，因此不能单靠git pull保证相同效果。** 本仓库不公开分发私人字体或账号资源。首次安装私有包后，后续拉源码更新时保留local-config.json；若字体/渲染器版本变化需重新迁移并校验。同一固定环境已通过目录隔离模拟验证，不宣称所有电脑或剪映原生逐像素一致。

以下为历史更新记录，以本段2.3.0说明为准。

## v2.2.2 气口补扫（本地更新）

超过0.2秒气口必须处理。初筛扩大到0.18秒，取消小于0.15秒不动的漏口门槛；实剪后输出超过0.2秒残留清单。有声呼吸与真实发音另复核，未核查不当完成。原风格迁移包仍冻结2.2.1；换机时另同步最新技能规则，保留local-config.json。

## v2.2.1 Windows64风格迁移（本地更新）

增加私有迁移包构建、一键离线验证与安装。字体从用户本地缓存/文件导出，运行环境固定，禁用旧盘符回退并比较四套渲染像素。[迁移规则](skills/chenyi-editing/references/windows-style-migration.md) · [模拟验证](validation/v2.2.1-migration-local.md)。公开GitHub不包含字体二进制；仅拉取技能不足以取得完整私有资源。

## v2.2.0 四套正式风格（本地更新）

按用户确认名称直接调用真实字体和模板；新增多字体渲染入口、原图框、阴影UI参数和实际效果图。[新风格索引](skills/chenyi-editing/styles/index.html) · [四套规则](skills/chenyi-editing/references/four-confirmed-styles.md) · [本地验证](validation/v2.2.0-local.md)。当前本地更新尚未发布，GitHub main/旧版本ZIP不自动包含这次修改。

## v2.1.0 历史完整升级

本次将去气口与微停顿、Auto-Editor、指定变速、白黄柔阴影封面、实测BGM、首帧封面、无BGM无封面备份、热点证据与时间口径、联系方式水印、单文案多版本去重统一入库。原片不动；正式目录只放MP4，每条交付说明B-roll段数和覆盖率。新工具支持封面生成和混音/备份，渲染器增加人物构图、横屏完整主体、缓存完整性与视频流帧数检查。

[更新记录](CHANGELOG.md) · [一键同步提示词](一键同步提示词.md) · [同步与维护规则](skills/chenyi-editing/references/maintenance-and-sync.md) · [当前版本校验清单](release-manifest.json) · [v2.1验证报告](validation/v2.1.0.md)

已有克隆先保留本地改动，在克隆目录运行 `git pull --ff-only`，再同步 `skills/chenyi-editing/` 到agent实际使用的技能目录；只拉源码不会自动更新已安装副本。大更新以仓库版本为准，小更新可先发可复制补丁，下一次大更新统一合并。更新目录、工具和字体按接收环境配置，不继承别人的专属目录权限。

当前源码：[Download ZIP](https://github.com/sincere820/chenyi-editing-skill/archive/refs/heads/main.zip)。版本包：[v2.1.0 ZIP](https://github.com/sincere820/chenyi-editing-skill/blob/main/chenyi-editing-v2.1.0.zip)。历史v2.0.0 ZIP与旧校验清单保持不动；当前脚本允许经验证后演进，不再把“原脚本逐字节不变”当作升级前提。

## 一键安装到 Codex

先准备 **Node.js ≥22.20.0、npm/npx、Git**，并确保能访问 npm registry 和 GitHub。以下命令从你的项目目录运行：

```sh
npx skills add sincere820/chenyi-editing-skill --skill chenyi-editing --agent codex
```

先查看可发现的技能，不安装：

```sh
npx skills add sincere820/chenyi-editing-skill --list
```

要在所有项目使用，加 `--global`：

```sh
npx skills add sincere820/chenyi-editing-skill --skill chenyi-editing --agent codex --global
```

自动化、无符号链接安装（执行前确保同名技能已备份）：

```sh
npx skills add sincere820/chenyi-editing-skill --skill chenyi-editing --agent codex --copy --yes
```

安装命令来自 [Skills CLI 官方文档](https://github.com/vercel-labs/skills/blob/main/docs/commands.md)。本次验证使用 `skills@1.7.6`；可将上面命令里的 `skills` 替换为 `skills@1.7.6` 来固定版本。未指定版本的 npx 会使用届时版本，其参数和要求可能变化。

Skills CLI 1.7.6 对 Codex 的项目目录是 `.agents/skills/chenyi-editing`，全局目录是 `~/.agents/skills/chenyi-editing`。本机早期手动安装在 `~/.codex/skills` 的副本不会被此次隔离测试覆盖；升级已有安装时先检查同名重复副本，不自动删除。详见 [CLI 的 agent 路径表](https://github.com/vercel-labs/skills/blob/main/docs/agents.md)。

**安装 skill 只复制指导文件与脚本，不会自动装好 Python、FFmpeg、字体、ASR 模型，也不会直接开始剪片。**

## Codex 使用教程

1. 在安装技能的项目中打开 Codex。安装后新开一个会话，使客户端重新发现技能；用 `npx skills list --agent codex` 检查安装结果，全局安装加 `--global`。
2. 输入 `$chenyi-editing` 明确调用。让 agent 先读取 SKILL.md，再检查视频、素材、字体及执行工具是否可用。
3. 提供原片路径、素材目录、输出目录、标题；逐字稿可作为校对依据，不能代替实际音频时间码。桌面本地路径需要在该 agent 的环境里真实可读，云端会话不会自动看见你的 E 盘。
4. 先检查代表段预览，再渲染全片。真实切点、素材来源和验收状态都保存进项目；仅执行有依据且在已授权范围内的裁切，边界不可靠的微停顿保留待审，不宣称未进行的听审。

可直接使用：

> $chenyi-editing 使用 CY-001。原片：[路径]；B-roll：[目录]；输出：[目录]；标题：[标题]。保留原口播，先按音轨证据处理无效气口并保留自然呼吸，记录实际听审范围；素材尽量丰富且不重复。沿用我已确认的身份与AI标识，先出预览，再交付MP4、字幕和渲染源。需要ChatCut剪辑台时我会另说。

Codex 的技能加载方式与可用执行权限以当前客户端为准，参考 [OpenAI 官方技能说明](https://developers.openai.com/codex/skills)。本仓库验证 CLI 安装落盘和可读取性，不把它说成已经在所有 Codex 客户端中自动运行成功。

## 实际剪辑的依赖与前提

| 用途 | 需要 | 是否自动安装 |
|---|---|---|
| Skills CLI 安装 | Node.js ≥22.20、npm/npx、Git、npm/GitHub 网络 | npx 获取 CLI；不升级系统 Node |
| 视频渲染 | Python 3.10+、Pillow `>=10,<13`、numpy `>=1.21,<3`、FFmpeg、ffprobe | 手动或由 agent 在授权范围内准备 |
| 字幕与图像 | FFmpeg 含 libass、libx264、AAC；思源宋体 SC Heavy 独立 OTF | 字体不随包提供 |
| 真实时间码 | 自有带词时间转写，或可选 Faster-Whisper `>=1.1,<2` | 模型首次下载另需网络与空间 |
| 气口复核 | 能理解音频的 agent 或用户听审 | 脚本检测不能替代听审 |
| 在线 B-roll | 允许下载的来源、许可和素材出处 | 不自动购买或绕过限制 |
| ChatCut | 接收方自己的账号、官方插件及实际可用工具 | 可选，默认不需要 |

在**安装后的技能目录**运行（将当前目录切换到包含 SKILL.md 的位置）：

```sh
python -m venv .venv
# Windows: .venv/Scripts/python.exe；macOS/Linux: .venv/bin/python
python -m pip install -r requirements.txt
# 需要跨版本画面指纹时（OpenCV可选）：
python -m pip install -r requirements-audit.txt
# 仅选择本地转写时：
python -m pip install -r requirements-transcription.txt
ffmpeg -version
ffprobe -version
python scripts/style_registry.py list
```

上面的 pip 应使用虚拟环境内的 Python：先激活环境，或将 `python` 换成该环境解释器的完整路径；不会默认修改全局环境。完整前期准备、官方字体与工具下载入口见 [setup.md](skills/chenyi-editing/references/setup.md)。

初始化真实项目（替换所有示例路径）：

```sh
python scripts/init_project.py --source "/media/原片.mp4" --project "/work/新片" --font "/fonts/SourceHanSerifSC-Heavy.otf" --style-id CY-001 --title-top "标题第一行" --title-bottom "标题第二行"
```

工具不在 PATH 时追加 `--ffmpeg` 与 `--ffprobe` 的完整路径。初始化只做探测与配置，字幕、听审、素材选择仍由后续流程完成。[脚本接口](skills/chenyi-editing/references/schema.md)列出完整参数。

## 平台与已知限制

| 环境 | 状态 |
|---|---|
| Windows | 本次 CLI 测试和脚本验证记录见下方报告；中文路径已使用 |
| macOS / Linux | 使用可移植 Python/FFmpeg 路径设计，尚未本次实机验证 |
| 仅聊天、无本地执行权限的 agent | 可以分析文稿，不能实际生成成片 |
| 第三方可视化编辑器 | 需要真实工具连接和图层检查，本次不作连接成功承诺 |

渲染器当前针对 1080×1920 / 30fps 验证；其他帧率先明确生成派生文件。路径中的单引号等 FFmpeg 滤镜特殊字符尚有局限，使用普通输出目录；不重命名或覆盖用户源素材。Faster-Whisper 模型占用内存与下载空间，模型/硬件兼容性需接收方核对。ASS/SRT/JSON 是可重新渲染的源文件，不是剪映或 ChatCut 原生工程。

## 风格索引

默认 **V1风格｜CY-011**，保持原默认视觉。其余主选项为V1升级版（CY-012）、V2风格（CY-013）、V2升级版风格（CY-014），按名称调用。旧CY-001/002保留历史兼容，不覆盖旧项目。

[查看带图风格索引](skills/chenyi-editing/styles/风格索引.md) · [风格参数](skills/chenyi-editing/styles/CY-001-陈一经典口播/profile.json)

<img src="CY-001-preview.jpg" width="300" alt="CY-001 合成背景排版示意">

本地可双击 `styles/index.html` 浏览画册。风格切换保留片名、身份、媒体路径及旧项目快照；具体见 [风格库管理](skills/chenyi-editing/references/style-library.md)。

## ZIP 下载仍可用

[下载原版 v2.0.0 ZIP](chenyi-editing-v2.0.0.zip) · [原版文件校验清单](SHA256SUMS.json)

原 ZIP 不修改；它是 2.0.0历史快照；最新源码和v2.1.0包不追写旧ZIP。仓库 Code → Download ZIP 可下载当前源码；解压后将 `skills/chenyi-editing` 复制到目标 agent 的技能目录。

## 验证结果

[本次安装与迁移验证报告](VALIDATION.md)区分本地发现、远程发现、安装、脚本测试和未测项目。历史脚本行为验证记录见 [validation.md](skills/chenyi-editing/references/validation.md)。

维护者可运行：

```sh
python -m pip install -r requirements-dev.txt
python tools/validate_skill.py
```

结构检查覆盖 YAML、相对文档链接、HTML资源、JSON、Python语法、原ZIP文件完整性以及历史文件保留情况；当前脚本变更另列并执行行为测试。示例 JSON 的 media/fonts 路径有意留作占位；不是缺失的发布资源。

## 版权与授权状态

**尚未添加开源许可证。** 公开仓库和可一键安装不等于获得开源许可。是否采用开源许可证由所有者另行决定；第三方工具、模型、字体与媒体遵循各自条件。详见 [版权与依赖说明](RIGHTS.md)。

仓库不含原片、真人截图、素材库、字体、模型、账号或用户机器配置。

## 八套正式风格（v2.3.0，本地）

2026-12-21用户已确认八套，按名称直接调用，默认V1不变。见[正式调用表](skills/chenyi-editing/references/eight-confirmed-styles.md)、[风格图库](skills/chenyi-editing/styles/index.html)和[Windows64迁移](skills/chenyi-editing/references/windows-style-migration.md)。公开源码不含私有字体；完整换机需要私有八套迁移包。
