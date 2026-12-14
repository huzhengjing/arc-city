# 安装与检查

解压 ZIP 到一个空文件夹（建议名 arc-city），根目录应直接看到 SKILL.md。打开该目录的终端。Windows 使用 python 或 py -3，macOS / Linux 通常使用 python3。调用时始终使用同一个 Python。Windows 也可双击 install-windows.cmd。

1. 安装 Python 3.10 以上版本，推荐 3.12 或 3.13。安装完整 FFmpeg 和 FFprobe 并加入 PATH。Windows 可用 winget install Gyan.FFmpeg，macOS 可用 brew install ffmpeg，Debian/Ubuntu 可用 sudo apt install ffmpeg fonts-noto-cjk python3-pip。缺中文字体时安装 Noto Serif CJK，或设 ARC_FONT 为字体文件绝对路径，ARC_TITLE_FONT 可另指定行楷。
2. 运行 python -X utf8 scripts/setup.py。它测试模块、字体字形、磁盘空间并实际编码一个很短的测试流。缺 Python 包时运行 python -X utf8 scripts/setup.py --deps，仅从配置的 pip 源安装缺少的依赖到技能内 .deps，不改全局库。没有兼容轮子时用 64 位 Python 3.12，或在已有虚拟环境装 numpy 和 Pillow。建议项目盘留 2 GB 以上。生成图片或视频依赖模型工具或外部素材，不随安装提供。
3. 运行 python -X utf8 scripts/setup.py --install codex 或 python -X utf8 scripts/setup.py --install claude。支持 .agents/skills 的宿主用 --install agents。其他宿主可用 --target "技能父目录"。已存在的目标不会被覆盖。更新时先备份旧版并移开旧目录。重启客户端或新建会话。
4. 试说“用一弧一城做个成都的”。不能自动发现时显式指定 $arc-city，或让模型打开解压目录的 SKILL.md，按其中说明执行。纯聊天环境只能做策划。卸载时移走安装目录下的 arc-city，项目请保存在其他位置。
5. 快速自测用 python -X utf8 scripts/smoke.py。只使用临时几何图与短编码流，无需生成模型。依赖按系统和解释器安装，分享原始 ZIP，勿复制已装好的 .deps。
