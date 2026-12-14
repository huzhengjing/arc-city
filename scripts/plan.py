#!/usr/bin/env python3
"""Create an arc-city shooting plan. Standard library only, Python 3.10+."""
import argparse
import json
from pathlib import Path

FPS = 30
CUTS = (0, 39, 76, 101, 126, 151, 176, 201, 213, 226, 238, 251, 263,
        276, 288, 301, 313, 326, 339, 351, 363, 376, 389, 401, 413, 426,
        439, 451, 464, 476, 600)

def brief(city):
    return (
        f"为《一弧一城·{city}》准备 30 镜。先查证当地地标、饮食、工艺与自然物的名称和外形，"
        "剔除存疑项目。只输出 UTF-8 JSON 数组，恰好 30 个三元数组，"
        '每项为 ["中文短题", "English Caption", "地点、具体弧边、材质、光线和局部动作"]，不用序号、注释或 Markdown。'
        "第 1 项写一眼可辨的城市地标，片头另叠城市书法。第 2–7 项从全城转向一处街区，"
        "第 8–24 项快速交替当地器物、风物、食物的鲜明细节，"
        "第 25–29 项回到标志性建筑或自然景观，第29镜为日出铺垫，第30镜用城市标志物的弧顶承托左侧日出。"
        "每个主体须能取局部拍出向上拱起的连续圆弧，避免重复。"
        "第 30 项前两栏用简短的中英文诗意片名，第三栏写具体实景，英文自然传意。"
        "将数组保存为 shots.json，用 --shots shots.json 生成项目。"
    )


def clean(value, field):
    if not isinstance(value, str) or not value.strip() or not value.strip().isprintable():
        raise ValueError(f"{field}须为非空单行文字")
    return value.strip()


def load_story(city, path):
    if path is None:
        raise ValueError(brief(city))
    pairs = json.loads(path.read_text(encoding="utf-8-sig"))
    if not isinstance(pairs, list) or len(pairs) != 30:
        raise ValueError("--shots 须提供含 30 组中英文短题的 JSON 数组")
    rows = []
    for i, pair in enumerate(pairs, 1):
        if not isinstance(pair, list) or len(pair) != 3:
            raise ValueError(f"第 {i} 项须为 [中文短题, 英文短题, 具体取景]")
        zh = clean(pair[0], f"第 {i} 项中文短题")
        en = clean(pair[1], f"第 {i} 项英文短题")
        detail = clean(pair[2], f"第 {i} 项取景")
        rows.append((zh, en, detail))
    return rows


def photo(city, i, detail):
    light = ("晨曦从左侧擦过，淡雾中保留材质纹理。" if i in (1, 29)
             else "自然侧光，天空由浅蓝灰过渡到象牙白，保留真实的材质纹理。")
    if i == 30:
        light = ("日出首帧。太阳位于画面左侧约四分之一宽处，在主体弧线以下，日轮完全遮住，"
                 "只露出一线橙金，天空上部保持清淡。")
    return (
        f"{city}，{detail}。{light}\n"
        "写实摄影，单张 16:9 横幅，1920×1080。固定机位，长焦或微距截取实物局部，"
        "让主体自身的上轮廓从左到右形成饱满、平滑、向上拱起的连续圆弧。"
        "以左上角为原点，左端 (0,708)，弧顶 (960,540)，右端 (1919,708)。"
        "主体填满弧线以下区域，左右出画。弧线上方为干净明亮的天空或同色虚化背景，"
        "上半幅中央留白。克制的饱和度，细腻胶片颗粒，边缘清晰自然。"
        "避免鱼眼畸变、额外圆框、图形弧线、拼图、文字、印章、商标和水印。\n"
    )


def sunrise(city, detail):
    return (
        f"以 {city} 的第 30 镜静帧为首帧。{detail}。\n"
        "16:9，1920×1080，30 fps，至少 124 帧，建议生成 5 秒单镜头。"
        "锁定三脚架，锁定焦距、焦点与构图。实物上缘弧顶 (960,540)，左右两端 y=708，"
        "轮廓逐帧静止。太阳从画面左侧 x≈480 的弧后缓慢向上升起，"
        "在前 4.13 秒内从一线暖光升至完整日轮，暖色沿表面轻轻铺开。"
        "天空中央留白。避免平移、推拉、摇镜、变焦、抖动、闪烁、跳切、主体变形、文字或水印。\n"
    )


def score(city):
    timbre = "用具有本地特色的音色承载短促的木质敲击、拨弦和低鼓，尾声留出空气感。"
    return (
        f"为{city}的 20 秒城市短片创作原创纯音乐，4/4 拍，约 144 BPM，无人声。{timbre}\n"
        "首帧落音，两次舒展的起拍后逐渐加密。第 201 帧起每镜一拍，"
        "第 476 帧重拍落定，撤去密集打击，延音托住日出，在第 600 帧前自然收尽。\n"
        "后期对齐以 30 fps 的以下切点为准，首帧为 0，600 是结束边界。\n"
        + ", ".join(map(str, CUTS)) + "\n"
    )


def create_project(city, project, story, vertical=False):
    shots = []
    music = (Path(__file__).resolve().parents[1]/'references'/'music.md').read_text('utf8')
    files = {"music.txt": score(city)+"\n"+music.replace("{CITY}",city)}
    for i, ((zh, en, detail), start, end) in enumerate(
        zip(story, CUTS[:-1], CUTS[1:], strict=True), 1
    ):
        prompt = f"prompts/{i:02}.txt"
        files[prompt] = photo(city, i, detail)
        shot = dict(id=i, zh=zh, en=en, subject=detail, start_frame=start,
                    end_frame=end, media=f"media/{i:02}.png", prompt=prompt)
        if i == 30:
            shot.update(media="media/30.mp4", first_frame="media/30.png",
                        video_prompt="prompts/30-video.txt")
            files[shot["video_prompt"]] = sunrise(city, detail)
        shots.append(shot)
    data = dict(city=city, fps=FPS, width=1080 if vertical else 1920, height=1920 if vertical else 1080, shots=shots)
    if vertical:
        for name,txt in files.items():
            files[name]=txt.replace('16:9','9:16').replace('横幅','竖幅').replace('1920×1080','1080×1920').replace('(0,708)','(0,1128)').replace('(960,540)','(540,960)').replace('(1919,708)','(1079,1128)').replace('y=708','y=1128').replace('x≈480','x≈270')
    files["project.json"] = json.dumps(data, ensure_ascii=False, indent=2) + "\n"

    project.mkdir(exist_ok=True, parents=True)
    if any(project.iterdir()):
        raise ValueError(f"项目目录非空，未覆盖任何文件，请改用新目录。{project}")
    (project / "media").mkdir()
    (project / "prompts").mkdir()
    for name, contents in files.items():
        with (project / name).open("x", encoding="utf-8", newline="\n") as output:
            output.write(contents)


def main():
    parser = argparse.ArgumentParser(description="生成一弧一城的摄影分镜、提示词与音乐方案")
    parser.add_argument("city", metavar="CITY", help="城市名")
    parser.add_argument("project", metavar="PROJECT", type=Path, nargs="?", help="新目录或空目录")
    parser.add_argument('--vertical',action='store_true',help='原生 9:16 竖版')
    options = parser.add_mutually_exclusive_group()
    options.add_argument("--shots", type=Path, help="自定义 JSON，恰好 30 组 [中文, 英文, 具体取景]")
    options.add_argument("--brief", action="store_true", help="仅输出供模型填写分镜表的指令")
    args = parser.parse_args()
    try:
        city = clean(args.city, "城市名")
        if args.brief:
            print(brief(city))
            return
        if args.project is None:
            parser.error("需要 PROJECT 项目目录")
        story = load_story(city, args.shots)
        create_project(city, args.project, story, args.vertical)
    except (ValueError, OSError) as error:
        parser.error(str(error))
    print(f"已写入 {args.project / 'project.json'}，共 30 镜、600 帧。")
    print("先按 prompts/01.txt 至 30.txt 生成无字底图，再用 30-video.txt 让日出动起来。")
    print("素材放入 media/，首镜仅在后期叠城市书法，末镜叠中英文片名。配乐方案见 music.txt。")


if __name__ == "__main__":
    main()
