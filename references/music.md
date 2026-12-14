# 配乐选择

首选自己有权使用的完整音乐。其次可由用户用 Suno 生成。只有明确同意使用离线合成或先做节奏样片时，才用内置算法。算法配乐没有北京篇原曲的音色与演奏。没有曲目时 preview 仍然可用。

## 音乐是怎么规定的

全片时序是固定的 144 BPM 节拍网格：20 秒共 48 拍，每拍约 0.417 秒。镜头切换全部落在这张网格上，所以音乐不需要逐秒对点，只需要满足三条：

1. 速度稳定、全程不变速，接近 144 BPM 最好。脚本会按 project.json 里填的 bpm 把音乐保调变速到 144，偏差越大音质越差，建议原曲在 120–160 BPM 之间。
2. 第一重拍明确。脚本从 offset 秒处起算，offset 填错整条音乐错位。
3. 有自然收束。20 秒处音乐被截断淡出，乐句在 16 秒附近落到主和弦、之后是尾音的曲子最贴；中途换乐句、调性跳跃的不要。

切点敲击由脚本后期叠加，不需要音乐本身在每个切点有重音。

## Suno 自定义模式

启用 Instrumental，歌词留空。Suno 生成不了精确 20 秒，也执行不了逐秒时间指令，不要在提示词里写秒数。正确做法是生成一条 40–60 秒的完整短曲，再从中截取连续 20 秒乐段使用。

把 {CITY} 换成目标城市，按当地文化选一种乐器替换 plucked strings。先确认服务的额度、一次生成的版本数和许可。下面内容复制到 Styles。

```text
Instrumental city portrait of {CITY}, contemporary chamber pop, 144 BPM, 4/4, steady tempo throughout. Warm piano, expressive plucked strings, subtle wood percussion, airy string section. One memorable four-note motif repeated and developed. Clear strong downbeat at the very start, no intro. Bright, precise, articulate rhythm, crisp attacks on every beat. Builds gently, resolves warmly near the end, natural decay. Dry recording, realistic acoustic textures. No vocals, no choir, no tempo change, no abrupt ending.
```

生成后这样选段：

1. 试听找一段连续 20 秒以上、速度稳定、乐句完整的地方，优先选开头就是强拍、16 秒附近有收束感的段落。
2. 截取时从强拍开始，宁可多留 2–3 秒尾音，脚本会截断淡出。不要拼接两段，不要接陌生乐句。
3. 下载有权使用的 WAV 或 MP3，放在项目根目录，命名 music.wav 或 music.mp3。
4. 运行 python -X utf8 scripts/pulse.py "音频完整路径"。它只估计前 60 秒的速度和拍相位，试听确定实际第一重拍。按实际值在 project.json 顶层填写 bpm 和 offset（秒）。例如原曲为 117 BPM，首拍在 0.18 秒，填 "bpm": 117, "offset": 0.18。
5. 若已手工剪好正好 20 秒且速度已是 144，bpm 填 144，offset 填 0。脚本仍会叠加切点与淡出。

验收时听三处：开头第一拍是否落在第一镜、6.70 秒短切段开始处节奏是否对齐、尾音是否自然收束。不能试听要注明。

无音乐且只做离线样片时使用 film.py render PROJECT --demo-score。此选项仅在未放入外部配乐时启用合成。
