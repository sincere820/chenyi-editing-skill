# 脚本接口与可重现配置

所有路径都来自当前项目。`edit-plan.json` 的source、asset.path、font_file、fonts_dir可用相对路径（相对JSON目录）或当前机器绝对路径；工具可用PATH命令名。跨机器交付时优先相对路径并把合法可分发素材一起放进项目，否则提供重新链接清单。技能ZIP不含用户视频和字体。

配置示例见 `examples/edit-plan.example.json`。它是结构说明，示例media/font并不存在，不能当成已可渲染工程。用init_project建立真实配置。

- `source/duration/fps/speed`：实际源片（或已粗剪片）、秒数、30、1。
- `tools`：当前FFmpeg/ffprobe路径。
- `style`：模板中的字体、标题、身份、位置；字体路径必须实际存在。
- `captions`：start/end/text/timing_basis。成片秒数，严格有序、不重叠，13字符为常见排版起点、宽幅按所选风格配置，优先完整词组与语义分句；按词时间切，不按字符平均分配冒充精确对齐。
- `assets`：ID映射到path/type及出处；type=image时按指定时长显示，视频不得超出素材源时长。
- `broll`：start/end/asset_id/source_in/focus_x/label/reason。不重叠；focus_x在0–1；固定当前竖屏scale-fill裁切。多版本批次另用 `scene_group_id`（意群编号，跨版本对齐同一内容）与 `special_reuse_reason`（例外复用理由，空为普通镜头）。
- `speed`：本版口播变速倍率，默认 1；`source_time_map`：气口粗剪/变速后附映射，当前source必须改为rough片；不能把原片时钟直接塞入成片配置。

```text
python scripts/transcribe.py "/media/原片.mp4" "/work/项目/analysis/transcript.raw.json" --model small
python scripts/render_edit.py "/work/项目/edit-plan.json" --output "/work/项目/preview/检查版.mp4" --end 20 --check-only
python scripts/render_edit.py "/work/项目/edit-plan.json" --output "/work/项目/preview/检查版.mp4" --end 20
python scripts/render_edit.py "/work/项目/edit-plan.json" --output "/work/项目/preview/完整v1.mp4"
```

20秒只是命令示例，应替换为本片完整句末；不能照抄切断讲话。check-only只检结构和生成字幕，不证明渲染成功。渲染器拒绝覆盖已有输出，修改后使用v2等新名字。Pillow必需，转写依赖可选。

renderer输出：MP4、旁边的review.json、editing/内ASS/SRT、picture-cache中间画面。不要把同名SRT放视频旁让播放器自动叠双字幕。缓存可重建，原素材不可删。ASS/SRT/JSON均可修改再渲染，但不是可拖动的原生NLE时间轴。

当前渲染器：1080×1920/30fps、硬切、源讲话整轨、B-roll覆盖、标题字幕；任意重排/变速不支持。气口删减需先经natural_pause_cut及remap_plan，或由原生编辑器以保留区间完成。删减范围与授权按最新完整精剪/纯去气口规则执行；未实听如实记录，不再用旧的笼统无听审禁剪覆盖用户授权。输出路径建议避免单引号等FFmpeg滤镜特殊字符；不要为绕开路径问题修改源文件名，改用正常的项目输出路径。

仅Python语法通过不足以验证，见测试记录中的真实解码与时间映射检查。参考渲染器已在Windows执行；macOS/Linux仅做便携路径设计，需目标环境预览验证，不宣称所有平台已实测。
# v2.1 完整交付与扩展字段

以下在现有计划字段之上使用：

- `original_source`、`original_speed_multiplier`、`source_time_map`：原片、已执行的速度和时间映射；工作底片已经变速时，渲染器 `speed` 仍为1。
- `host_framing: {"zoom": 1.25, "crop_x": 0.5, "crop_y": 0.92}`：仅在明确要求调整构图时设置；缩放1–3、位置0–1，示例值不是通用预设。先检查真实脸部和手势范围。
- `context_notes: [{"start": 10, "end": 15, "text": "报道日期或数据口径", "y": 1400, "size": 30}]`：需要时添加准确的日期/口径注释，不代替正文校核。
- B-roll `zoom`、`focus_x`、`focus_y` 支持按实际主体裁切。未指定裁切时，横屏视频默认完整宽度置于模糊背景之上；避免将横屏人物硬裁掉。
- `scene_group_id` 与 `special_reuse_reason` 见[多版本去重](multi-version-broll.md)。

生成封面（底图与字体由执行环境提供，不随包分发）：

```text
python scripts/make_cover.py --base "/media/1封面.jpg" --font "/fonts/XiMoSongSC-Heavy.otf" --up "标题上行" --down "标题下行" --out "/work/封面.jpg"
```

包装母版已包含原声、字幕及B-roll，尚无配乐和首帧封面。按实际源帧率输出，再完成交付：

```text
python scripts/finalize_delivery.py --master "/work/master.mp4" --cover "/work/封面.jpg" --music "/music/bgm.wav" --output "/delivery/标题.mp4" --backup "/work/标题_备份_无BGM无封面.mp4" --music-below-db 14
```

可追加 `--ffmpeg` / `--ffprobe` 完整路径；用户指定原曲直加时使用 `--music-mode original`，不执行默认淡入淡出和限幅。音乐长度不足先单独做好并复查循环，脚本不会悄悄硬拼。无配乐省略 `--music`，无首帧封面省略 `--cover`。新文件路径不能与母版或已有输出冲突。

报告中的解码、时长、帧数只是技术检查；实际首两帧、声音峰值、同步与听感仍需检查。备份通过文件链接或复制复用母版，不再次编码。当前辅助工具不创建剪映原生草稿。


v2.4.2：B-roll的label默认仅为内部记录，不渲染。只有show_label=true且有明确披露/用户要求时才绘制，普通素材不得自动设为true。片头声学起点与讲话段响度验收见opening-audio-broll-feedback.md。


v2.5.0：片头`first_sound_seconds`与封面`first_cover_image_diff`分开记录；音频处理保存目标、实测、actual normalization_type、最终混音true_peak。底片→风格与BGM映射存批次配置，不作为通用默认。见batch-workflow-v250.md。
