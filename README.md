# 一弧一城 | Arc City 1.1.0

给 AI 一个城市名，让它用 30 个固定机位镜头，把桥、建筑、器物和小吃的弧线接在一起。成片 20 秒，30 fps，带中英文字幕、音乐和两张封面。**仅限非商业用途，可免费分享、修改。**

![《北京》最终剪辑的三十个镜头](examples/beijing/board.jpg)

从左到右、从上到下看。第一格是雪中故宫，最后两格从汉白玉台切到祈年殿日出。打开 [原尺寸拼图](examples/beijing/board.jpg) · [30 镜分镜](examples/beijing/shots.json) · [项目配置](examples/beijing/project.json)。分镜根据定稿整理，拼图取自真实导出的最终视频。示例不含原始镜头、音乐、成片和商业授权，不能直接重建原片。

## 三步开始

1. 解压到一个空文件夹。Windows 双击 **install-windows.cmd**，先看缺少什么，再决定是否安装 Python 包和复制技能。Mac / Linux、手动安装及故障排查见 [安装说明](references/install.md)。无需安装也能直接查看示例。
2. 在支持本地文件及命令执行的 AI 助手里选用 arc-city，或让它读取本目录 SKILL.md。试说 **“用一弧一城做个厦门的，竖屏，先给我预算，我自备音乐。”**
3. 核对报价和额度后再同意生成。可先看 3 镜。生成完先看红线预览、标题和日出，再导出。每次导出都建新目录。film.mp4 是成片，cover-4x3.png 与 cover-3x4.png 是封面。

## 需要什么

Python 3.10+、NumPy、Pillow、含 libx264 和 AAC 的 FFmpeg 与 FFprobe、中文字体。无 OpenCV 依赖。用自己的 30 份素材可本机离线合成。要 AI 生成新画面，助手须能调用相应工具，或由你在外部平台生成后放回 media。只有文本能力时可得到分镜和提示词。安装包不含订阅或额度。

## 费用从哪里来

本地脚本不调用付费 API。外部生成与助手订阅可能计费。若没有现成素材，基础方案约 **30 张图 + 1 段 5 秒视频**，音乐另计。前三镜试做计入 30 张，每次返工另计。按服务商实际输出数、套餐、分辨率和当前单价核算。举例，假设每张 2 积分，视频每秒 8 积分，自带音乐，一次通过共 100 积分。这是算例，不是平台报价。助手须先报用量和上限，等你确认后才调用生成服务。

## 选画幅和配乐

横屏 1920×1080 保留整条屋脊与两端弧线。抖音竖屏可在建档时选 1080×1920，按新坐标生成素材，避免后裁切掉日轮。优先使用有权使用的音乐，或按 [Suno 模板](references/music.md) 制作。算法曲仅供试节奏。

## 不用 AI 也能试

从解压目录运行以下命令。最后一条生成北京示例的项目和提示词，目标目录需为空。要竖屏，在最后加 --vertical。

```text
python -X utf8 scripts/setup.py
python -X utf8 scripts/smoke.py
python -X utf8 scripts/plan.py 北京 ../beijing-demo --shots examples/beijing/shots.json
```

将无字图片或视频按 01–30 编号放入项目的 media 文件夹，配乐放入项目根目录并命名 music.wav 或 music.mp3。运行 python -X utf8 scripts/film.py preview ../beijing-demo，核对后将 preview 换成 render。无音乐时可追加 --demo-score 试节奏。

[制作与验收](references/production.md) · [许可全文](LICENSE) · [更新记录](CHANGELOG.md)

禁止转售、收费代做、广告推广和成片商用。第三方资源另遵守原许可。
