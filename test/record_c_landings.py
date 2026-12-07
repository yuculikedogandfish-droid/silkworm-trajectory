# -*- coding: utf-8 -*-
"""C 落点实测：按与 block-motion-core.js 相同的只平移规则渲图、出视频。"""
from __future__ import annotations

import math
import shutil
import subprocess
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "out-c-landings"
W, H = 960, 540
CX, CY = W // 2, H // 2
SCALE = 1.05
TILE = 72
GAP = 8
SEAM_HOME = TILE + GAP
DUR = 5.0
FPS = 24
COL = [
    (94, 182, 168),
    (94, 182, 168),
    (94, 182, 168),
    (232, 160, 76),
    (232, 160, 76),
    (107, 127, 215),
    (107, 127, 215),
    (196, 123, 176),
    (196, 123, 176),
]
G1 = [0, 1, 2]
SEAM = [3, 4]


def grid_pose():
    o = -(3 * TILE + 2 * GAP) / 2 + TILE / 2
    return [
        {"x": o + c * (TILE + GAP), "y": o + r * (TILE + GAP)}
        for r in range(3)
        for c in range(3)
    ]


HOME = grid_pose()
END = [
    {"x": -160, "y": -170},
    {"x": -80, "y": -170},
    {"x": 50, "y": -90},
    {"x": -200, "y": -40},
    {"x": 180, "y": 80},
    {"x": 160, "y": -110},
    {"x": -40, "y": 140},
    {"x": 160, "y": 160},
    {"x": -150, "y": 90},
]


def lerp(a, b, u):
    return a + (b - a) * u


def ease(u, kind):
    u = max(0.0, min(1.0, u))
    return u if kind == "linear" else u * u * (3 - 2 * u)


def centroid(idxs, pose):
    return {
        "x": sum(pose[i]["x"] for i in idxs) / len(idxs),
        "y": sum(pose[i]["y"] for i in idxs) / len(idxs),
    }


def copy_pose(pose):
    return [{"x": p["x"], "y": p["y"]} for p in pose]


def apply_rigid_keep(base, from_pose, to_pose, idxs, u):
    c0 = centroid(idxs, from_pose)
    c1 = centroid(idxs, to_pose)
    cx = lerp(c0["x"], c1["x"], u)
    cy = lerp(c0["y"], c1["y"], u)
    for i in idxs:
        base[i] = {
            "x": cx + (from_pose[i]["x"] - c0["x"]),
            "y": cy + (from_pose[i]["y"] - c0["y"]),
        }


def apply_per(base, from_pose, to_pose, idxs, u):
    for i in idxs:
        base[i] = {
            "x": lerp(from_pose[i]["x"], to_pose[i]["x"], u),
            "y": lerp(from_pose[i]["y"], to_pose[i]["y"], u),
        }


def interp_pair(from_pose, to_pose, u, mode, land):
    out = copy_pose(from_pose)
    rest = list(range(9))
    used = set()
    if mode == "perBlock":
        apply_per(out, from_pose, to_pose, rest, u)
        return out
    if mode in ("groupRigid", "groupAndSeam"):
        if land == "honorEnd":
            apply_per(out, from_pose, to_pose, G1, u)
        else:
            apply_rigid_keep(out, from_pose, to_pose, G1, u)
        used.update(G1)
    if mode in ("seamRigid", "groupAndSeam"):
        if land == "honorEnd":
            apply_per(out, from_pose, to_pose, SEAM, u)
        else:
            apply_rigid_keep(out, from_pose, to_pose, SEAM, u)
        used.update(SEAM)
    leftover = [i for i in rest if i not in used]
    apply_per(out, from_pose, to_pose, leftover, u)
    return out


def sample_c(t, mode, land, ease_kind="smooth"):
    u = ease(t / DUR, ease_kind)
    return interp_pair(HOME, END, u, mode, land)


def overlap(pose):
    n = 0
    area = 0.0
    for i in range(9):
        for j in range(i + 1, 9):
            ax0 = pose[i]["x"] - TILE / 2
            ay0 = pose[i]["y"] - TILE / 2
            bx0 = pose[j]["x"] - TILE / 2
            by0 = pose[j]["y"] - TILE / 2
            ix = max(0.0, min(ax0 + TILE, bx0 + TILE) - max(ax0, bx0))
            iy = max(0.0, min(ay0 + TILE, by0 + TILE) - max(ay0, by0))
            a = ix * iy
            if a > 1:
                n += 1
                area += a
    return n, round(area)


def seam_gap(pose):
    return round(
        math.hypot(pose[3]["x"] - pose[4]["x"], pose[3]["y"] - pose[4]["y"]) * 10
    ) / 10


def font(size):
    for p in (
        r"C:\Windows\Fonts\msyh.ttc",
        r"C:\Windows\Fonts\msyhbd.ttc",
        r"C:\Windows\Fonts\seguiemj.ttf",
        r"C:\Windows\Fonts\arial.ttf",
    ):
        if Path(p).exists():
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()


F_TITLE = font(22)
F_BODY = font(16)
F_NUM = font(18)


def to_px(p):
    return CX + p["x"] * SCALE, CY + p["y"] * SCALE


def draw_frame(pose, title, subtitle, t):
    im = Image.new("RGB", (W, H), (8, 9, 12))
    d = ImageDraw.Draw(im)
    d.rectangle((0, 0, W, 78), fill=(22, 24, 29))
    d.text((16, 10), title, font=F_TITLE, fill=(230, 232, 236))
    d.text((16, 42), subtitle, font=F_BODY, fill=(180, 186, 196))
    n, area = overlap(pose)
    gap = seam_gap(pose)
    d.text(
        (16, H - 36),
        f"t={t:.2f}s   4–5中心距 {gap}px（贴紧={SEAM_HOME}）   重叠 {n}对/{area}px²",
        font=F_BODY,
        fill=(207, 224, 213),
    )
    for i, p in enumerate(pose):
        x, y = to_px(p)
        r = TILE * SCALE / 2
        d.rectangle((x - r, y - r, x + r, y + r), fill=COL[i])
        tw = d.textlength(str(i + 1), font=F_NUM)
        d.text((x - tw / 2, y - 11), str(i + 1), font=F_NUM, fill=(14, 15, 18))
    return im


CASES = [
    {
        "id": "C1-逐块",
        "mode": "perBlock",
        "land": "keepGlue",
        "title": "C1 逐块独立",
        "sub": "每块直线飞向自己的终点。4 和 5 中途必然拆开。",
    },
    {
        "id": "C2-编组刚体-成片",
        "mode": "groupRigid",
        "land": "keepGlue",
        "title": "C2 编组刚体 · 成片优先",
        "sub": "绿 1–3 保持方阵横排间距整体平移。终点里 3 被单独挪开了，成片优先仍不拆这一排。",
    },
    {
        "id": "C3-接缝刚体-成片",
        "mode": "seamRigid",
        "land": "keepGlue",
        "title": "C3 接缝刚体 · 成片优先",
        "sub": "琥珀 4–5 始终贴紧，整片飞向两块终点的中点。终点不落到你拆开的位置。",
    },
    {
        "id": "C4-接缝刚体-摆放",
        "mode": "seamRigid",
        "land": "honorEnd",
        "title": "C4 接缝刚体 · 摆放优先",
        "sub": "终点已经拆开，就各自飞到你摆的位置。接缝在飞行中被撕开。",
    },
    {
        "id": "C5-编组加接缝-成片",
        "mode": "groupAndSeam",
        "land": "keepGlue",
        "title": "C5 编组+接缝 · 成片优先",
        "sub": "绿三块一组飞，琥珀两块贴紧飞，其余逐块。",
    },
    {
        "id": "C6-编组加接缝-摆放",
        "mode": "groupAndSeam",
        "land": "honorEnd",
        "title": "C6 编组+接缝 · 摆放优先",
        "sub": "终点布局优先：组与缝都按各块终点飞，相对位置不锁。",
    },
]


def write_video(frames_dir: Path, mp4: Path):
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        raise SystemExit("需要 ffmpeg")
    cmd = [
        ffmpeg,
        "-y",
        "-framerate",
        str(FPS),
        "-i",
        str(frames_dir / "f%04d.png"),
        "-c:v",
        "libx264",
        "-pix_fmt",
        "yuv420p",
        "-crf",
        "20",
        str(mp4),
    ]
    subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)


def main():
    if OUT.exists():
        shutil.rmtree(OUT)
    OUT.mkdir(parents=True)
    rows = []
    n_frames = int(DUR * FPS) + 1
    still_ts = [0.0, 2.5, 5.0]
    for case in CASES:
        case_dir = OUT / case["id"]
        frames_dir = case_dir / "frames"
        frames_dir.mkdir(parents=True)
        metrics = []
        for fi in range(n_frames):
            t = min(DUR, fi / FPS)
            pose = sample_c(t, case["mode"], case["land"])
            n, area = overlap(pose)
            gap = seam_gap(pose)
            metrics.append((t, gap, n, area))
            im = draw_frame(pose, case["title"], case["sub"], t)
            im.save(frames_dir / f"f{fi:04d}.png")
        for st in still_ts:
            pose = sample_c(st, case["mode"], case["land"])
            draw_frame(pose, case["title"] + f"  t={st:.1f}s", case["sub"], st).save(
                case_dir / f"still_t{st:.1f}.png"
            )
        mp4 = case_dir / "play.mp4"
        write_video(frames_dir, mp4)
        shutil.rmtree(frames_dir)
        mid = next(m for m in metrics if abs(m[0] - 2.5) < 1e-6 or m[0] == 2.5)
        # nearest 2.5
        mid = min(metrics, key=lambda m: abs(m[0] - 2.5))
        end = metrics[-1]
        start = metrics[0]
        rows.append(
            {
                "id": case["id"],
                "title": case["title"],
                "sub": case["sub"],
                "start": start,
                "mid": mid,
                "end": end,
                "mp4": mp4.relative_to(ROOT).as_posix(),
            }
        )
        print(case["id"], "start", start, "mid", mid, "end", end, flush=True)

    md = ["# C 落点实测操作记录", "", "规则：只平移，不旋转、不改尺寸。时长 5 秒，smoothstep。方阵贴紧时 4–5 中心距 = 80px。终点把 4 和 5 拆到约 398px。", ""]
    md.append("## 接缝刚体是什么")
    md.append("")
    md.append("不是物理引擎里的刚体组件。就是：**已经贴在一起的两块，飞的时候相对位置不许变**——像一块硬纸板，只能整体平移。")
    md.append("")
    md.append("- **成片优先**：硬纸板一直不拆。终点就算你把两块拉开摆了，片子仍落在「两块终点的中点」附近，缝还是贴着的。")
    md.append("- **摆放优先**：你终点拆开了，就尊重终点，各自飞过去。接缝会被撕开。")
    md.append("- **编组刚体**：绿 1–3 也是同一套，整行当一张硬纸板平移。")
    md.append("")
    md.append("## 操作步骤（每一种都相同）")
    md.append("")
    md.append("1. 打开 `test/block-motion-sandbox.html`（本地，不上线）。")
    md.append("2. 「生成」选 C；「怎么飞 / C 的落点」选下表那一行。")
    md.append("3. 点播放，看 0s → 2.5s → 5s。下列静帧与 mp4 是同一套算法按 24fps 录的。")
    md.append("")
    for r in rows:
        md.append(f"## {r['title']}")
        md.append("")
        md.append(r["sub"])
        md.append("")
        md.append(
            f"| 时刻 | 4–5 中心距 | 重叠对数 | 重叠面积 |\n|---|---|---|---|\n"
            f"| t=0 | {r['start'][1]} | {r['start'][2]} | {r['start'][3]} |\n"
            f"| t=2.5 | {r['mid'][1]} | {r['mid'][2]} | {r['mid'][3]} |\n"
            f"| t=5 | {r['end'][1]} | {r['end'][2]} | {r['end'][3]} |"
        )
        md.append("")
        cid = r["id"]
        md.append(f"t=0：")
        md.append("")
        md.append(f"![](out-c-landings/{cid}/still_t0.0.png)")
        md.append("")
        md.append(f"t=2.5：")
        md.append("")
        md.append(f"![](out-c-landings/{cid}/still_t2.5.png)")
        md.append("")
        md.append(f"t=5：")
        md.append("")
        md.append(f"![](out-c-landings/{cid}/still_t5.0.png)")
        md.append("")
        md.append(f"视频：[{cid}/play.mp4](out-c-landings/{cid}/play.mp4)")
        md.append("")
    (OUT / "README.md").write_text("\n".join(md), encoding="utf-8")
    (ROOT / "C落地实测.md").write_text("\n".join(md), encoding="utf-8")
    print("wrote", OUT / "README.md")


if __name__ == "__main__":
    sys.exit(main() or 0)
