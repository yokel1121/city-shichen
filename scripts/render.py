"""Twelve watches, local assets. Run from the directory containing board.json."""

import json, zipfile, subprocess as sp, os, sys, math, shutil
from pathlib import Path
import numpy as np, cv2 as c
from PIL import Image, ImageFont, ImageDraw
from plan import terms, prepare

c.setNumThreads(2)
cfg = prepare(json.loads(Path("city.json").read_text(encoding="utf8")))
if cfg != json.loads(Path("board.json").read_text(encoding="utf8")):
    sys.exit("Run plan.py after changing city.json")
shots = cfg["shots"]
name = cfg["city"] + "十二时辰"
if any(i in name for i in "/\\\0"):
    raise ValueError(name)
dest = name + ".mp4"
cuts = cfg.get("cuts", list(range(0, 721, 60)))
assert (
    len(cuts) == 13
    and cuts[0] == 0
    and cuts[-1] == 720
    and all(type(i) == int for i in cuts)
    and min(np.diff(cuts)) >= 24
)
titles = [s["title"] for s in shots]


def asset(f):
    p = Path(f).resolve()
    if not p.is_relative_to(Path.cwd()) or not p.is_file():
        raise ValueError(f)
    return p


def run(*cmd):
    sp.run(cmd, check=True)


def verify():
    meta = json.loads(
        sp.check_output(
            ["ffprobe", "-v", "error", "-show_streams", "-of", "json", dest]
        )
    )
    v = next(s for s in meta["streams"] if s["codec_type"] == "video")
    a = next(s for s in meta["streams"] if s["codec_type"] == "audio")
    assert (v["width"], v["height"], int(v["nb_frames"])) == (1920, 1080, 720)
    assert (
        abs(float(a["duration"]) - 24) < 0.08 and abs(float(v["duration"]) - 24) < 0.04
    )
    run("ffmpeg", "-v", "error", "-xerror", "-i", dest, "-f", "null", "-")


if sys.argv[1] == "pack":
    verify()
    with zipfile.ZipFile(name + "工程.zip", "w", zipfile.ZIP_DEFLATED) as z:
        for f in sorted(
            {"master.wav", "city.json", "board.json", "check.jpg", "clean.jpg"}
            | {s["file"] for s in shots}
        ):
            path = asset(f)
            z.write(path, path.relative_to(Path.cwd()))
        for f in ("render.py", "plan.py", "beats.py"):
            z.write(Path(__file__).with_name(f), f)
        z.writestr(
            "使用说明.txt",
            "安装 Python 3.10+、FFmpeg、Noto Serif CJK Bold。运行 python -m pip install numpy opencv-python-headless pillow astral tzdata\n在解压目录调整 city.json 后依次执行 python plan.py、python render.py preview、python render.py movie。字体可设置 FONT 和 FONT_INDEX。画面为艺术化重构。",
        )
    sys.exit()
font = os.environ.get("FONT", "/usr/share/fonts/opentype/noto/NotoSerifCJK-Bold.ttc")
fi = int(os.environ.get("FONT_INDEX", 2 if font.lower().endswith(".ttc") else 0))
scenes = []
for s in shots:
    img = c.imread(str(asset(s["file"])))
    if img is None:
        raise ValueError(s["file"])
    h, w = img.shape[:2]
    panel = s["panel"]
    if panel == "left":
        img = img[:, : w // 2]
    elif panel == "right":
        img = img[:, w // 2 :]
    elif panel != "full":
        raise ValueError(panel)
    h, w = img.shape[:2]
    if abs(w / h - 1) > 0.08 or h < 440:
        raise ValueError("Need square panels at least 440px: " + s["file"])
    margin = max(3, round(h * 0.006))
    img = img[margin:-margin, margin:-margin]
    scenes.append(
        c.convertScaleAbs(img.astype("f") * np.array(s["light"]["tone"], dtype="f"))
    )


def point(a, r):
    return round(960 + r * math.sin(math.radians(a))), round(
        540 - r * math.cos(math.radians(a))
    )


def smooth(x):
    x = max(0, min(1, x))
    return x * x * (3 - 2 * x)


def glyph(t, size):
    m = Image.new("L", (560, 340))
    d = ImageDraw.Draw(m)
    f = ImageFont.truetype(font, size * 4, index=fi)
    for j, s in enumerate(t):
        d.text((280 + (j - 0.5) * size * 4.65, 170), s, font=f, fill=255, anchor="mm")
    b = m.getbbox()
    return c.resize(
        np.array(m.crop(b)),
        (round((b[2] - b[0]) / 4), round((b[3] - b[1]) / 4)),
        interpolation=c.INTER_AREA,
    )


letters = [[glyph(t, size) for size in (28, 46)] for t in terms]
Y, X = np.mgrid[-73:74, -95:96].astype("f")
halo = np.exp(-((X / 58) ** 2 + (Y / 36) ** 2) * 1.65)[:, :, None]
R = 350
dial = np.zeros((806, 806), np.uint8)
c.circle(dial, (403, 403), R, 64, 1, c.LINE_AA)
for j in range(120):

    def local(r):
        x, y = point(j * 3, r)
        return x - 557, y - 137

    c.line(
        dial,
        local(R - 1),
        local(R - (15 if j % 10 == 0 else 9 if j % 5 == 0 else 5)),
        155 if j % 10 == 0 else 86 if j % 5 == 0 else 47,
        1,
        c.LINE_AA,
    )
    if j % 10 == 0:
        c.circle(dial, local(R), 2, 190, -1, c.LINE_AA)


def captions(k):
    tile = Image.new("RGBA", (340, 600))
    d = ImageDraw.Draw(tile)

    def f(z):
        return ImageFont.truetype(font, z, index=fi)

    d.rounded_rectangle((135, 47, 205, 117), radius=6, fill=(155, 39, 25, 232))
    d.rounded_rectangle(
        (140, 52, 200, 112), radius=4, outline=(253, 207, 152, 190), width=1
    )
    for j, u in enumerate(cfg["seal"]):
        d.text(
            (
                170,
                82 + (j - (len(cfg["seal"]) - 1) / 2) * min(29, 58 / len(cfg["seal"])),
            ),
            u,
            font=f(min(27, 55 // len(cfg["seal"]))),
            anchor="mm",
            fill=(255, 236, 201),
        )
    d.line((170, 135, 170, 171), fill=(242, 202, 142, 185), width=1)
    for j, u in enumerate(titles[k]):
        d.text(
            (170, 212 + min(66, 246 // (len(titles[k]) - 1)) * j),
            u,
            font=f(50),
            anchor="mm",
            fill=(255, 244, 215),
        )
    bottom = 212 + min(246, 66 * (len(titles[k]) - 1))
    d.line((148, bottom + 57, 192, bottom + 57), fill=(255, 214, 153), width=2)
    d.text(
        (170, bottom + 99),
        "%02d:00 – %02d:00" % ((2 * k - 1) % 24, 2 * k + 1),
        font=f(24),
        anchor="mm",
        fill=(251, 216, 165),
    )
    return np.array(tile)[:, :, [2, 1, 0, 3]]


tiles = [captions(k) for k in range(12)]
xx, yy = np.meshgrid(np.arange(-576, 576, dtype="f"), np.arange(-324, 324, dtype="f"))
rad = np.hypot(xx, yy)
vign = (
    0.27
    + 0.77 * np.exp(-((xx / 458) ** 2 + (yy / 338) ** 2) * 1.35)
    - 0.16 * np.exp(-(((rad - 236) / 46) ** 2))
)
leftshade = 1 - 0.61 * np.exp(-(((xx + 426) / 90) ** 2) - (yy / 242) ** 4)
rng = np.random.default_rng(354)
particles = rng.random((280, 5)).tolist()


def scene(k, p, q):
    img = scenes[k]
    H, W = img.shape[:2]
    shot = shots[k]
    fxname = shot["fx"]
    ax, ay, bx, by = shot["axis"]
    theta = np.deg2rad(k * 30 - 90) - np.arctan2((by - ay) * H, (bx - ax) * W)
    u = p / (p + q)
    t = p / 30
    zoom = 1 + 0.080 * u + 0.026 * math.exp(-p / 2.6) + 0.014 * math.exp(-q / 1.8)
    scale = min(W, H) / 720 / shot["zoom"] / zoom
    x = (xx * math.cos(theta) + yy * math.sin(theta)) * scale
    y = (-xx * math.sin(theta) + yy * math.cos(theta)) * scale
    if shot["flip"]:
        y = -y
    if fxname in ("water", "wake"):
        gate = (
            np.clip((abs(y) - 74) / 54, 0, 1)
            if fxname == "water"
            else np.clip((rad - 69) / 70, 0, 1)
        )
        y += np.sin(x * 0.115 - t * 5 + np.sin(y * 0.04)) * gate * 1.8
        x += np.cos(y * 0.16 + t * 4 + np.sin(x * 0.09)) * gate * 1.7
    if fxname == "boil":
        y += (
            np.sin(x * 0.28 + t * 7)
            * np.sin(y * 0.23 + t * 5)
            * np.clip((rad - 99) / 40, 0, 1)
            * np.clip((256 - rad) / 20, 0, 1)
            * 1.35
        )
    if fxname == "tea":
        r = np.hypot(x - 61, y)
        x += np.cos(r * 0.22 - t * 13) * np.clip((94 - rad) / 22, 0, 1) * 1.2
    x += ax * W
    y += ay * H
    border = np.minimum(np.minimum(x, W - x), np.minimum(y, H - y))

    # soft optical falloff at outer perimeter
    def bend(z, w):
        return np.where(
            z < 70,
            70 + 66 * np.tanh((z - 70) / 66),
            np.where(z > w - 70, w - 70 + 66 * np.tanh((z - w + 70) / 66), z),
        )

    x = bend(x, W)
    y = bend(y, H)
    bg = c.remap(img, x, y, c.INTER_CUBIC, borderMode=c.BORDER_REFLECT_101)
    fall = np.clip((border + 45) / 145, 0, 1)
    blurred = c.resize(
        c.GaussianBlur(c.resize(bg, (144, 81)), (13, 13), 3), (1152, 648)
    )
    mix = (1 - fall)[:, :, None]
    bg = c.convertScaleAbs(
        (bg * (1 - mix) + blurred * mix)
        * ((0.62 + 0.38 * fall) * vign * leftshade * (1 + 0.13 * math.exp(-p / 3)))[
            :, :, None
        ]
    )
    fx = np.zeros_like(bg)
    if fxname in ("steam", "boil", "tea"):
        mist = np.zeros((324, 576), np.uint8)
        for i, (a, b, d, e, f) in enumerate(particles[:120]):
            u = (b + t * (0.35 + d * 0.1)) % 1
            sx = (
                288
                + (a - 0.5) * (120 if fxname == "boil" else 64)
                + 14 * math.sin(4 * u + 6 * f + t)
            )
            sy = 170 - u * 145
            c.circle(
                mist,
                (int(sx), int(sy)),
                int(5 + 11 * u),
                int(54 * math.sin(u * math.pi) * e),
                -1,
            )
        smoke = c.resize(c.GaussianBlur(mist, (41, 41), 9), (1152, 648))
        fx[:] = smoke[:, :, None]
    if fxname in ("water", "wake", "dust", "lantern"):
        for i, (a, b, d, e, f) in enumerate(particles[:88]):
            px = int(a * 1152 + 6 * math.sin(t * 2 + f * 6))
            py = int((b * 648 - 17 * t) % 648)
            c.circle(
                fx,
                (px, py),
                1 + int(d**4 * 2),
                tuple(np.array([54, 165, 242]) * (0.3 + 0.3 * math.sin(t * 4 + e * 6))),
                -1,
                c.LINE_AA,
            )
    if fxname == "lantern":
        for j in range(7):
            px, py = point(k * 30, round((58 + 49 * j) * 1.38 * zoom))
            c.circle(
                fx,
                (int(0.6 * px), int(0.6 * py)),
                11,
                (4, 24 + 19 * math.sin(t * 6 - j), 59 + 40 * math.sin(t * 6 - j)),
                -1,
                c.LINE_AA,
            )
    if fxname == "boil":
        for a, b, d, e, f in particles[:180]:
            r = 113 + a * 102
            u = (b + t * (1.2 + f)) % 1
            px = int(576 + r * math.cos(6.28 * e))
            py = int(324 + r * math.sin(6.28 * e))
            c.circle(
                fx,
                (px, py),
                int(2 + u * 5),
                tuple(np.array([41, 100, 150]) * math.sin(u * 3.14)),
                1,
                c.LINE_AA,
            )
    fx = c.GaussianBlur(fx, (7, 7), 0.85)
    if fxname == "lantern":
        fx = c.addWeighted(fx, 1.5, c.GaussianBlur(fx, (19, 19), 4), 3, 0)
    return c.resize(c.add(bg, fx), (1920, 1080), interpolation=c.INTER_CUBIC)


def make(img, k, n):
    p = n - cuts[k]
    q = cuts[k + 1] - n
    fade = smooth((n + 1) / 6) * smooth((718 - n) / 17)
    col = np.array(shots[k]["light"]["beam"], dtype="f")
    tint = col / 255
    im = scene(k, p, q)
    if n > 700 or n < 4:
        im = c.convertScaleAbs(im, alpha=smooth((n + 2) / 6) * smooth((719 - n) / 18))
    if not fade:
        return im
    a = k * 30
    if k and p < 5:
        a -= 14 * (1 - p / 5) ** 2.5
    if k < 11 and q <= 5:
        a += 16 * (1 - q / 5) ** 2
    sweep = abs(a - k * 30) / 16
    ring = dial.copy()
    deg = a % 360
    if deg > 0:
        c.ellipse(ring, (403, 403), (350, 350), 0, -90, deg, 124, 1, c.LINE_AA)
    for i in range(24):
        c.ellipse(
            ring,
            (403, 403),
            (350, 350),
            0,
            a - 91 - i,
            a - 90 - i,
            255 - 6 * i,
            1,
            c.LINE_AA,
        )
    roi = im[137:943, 557:1363]
    c.add(roi, (ring[:, :, None] * (tint * 0.88 * fade)).astype("uint8"), dst=roi)
    beam = np.zeros((910, 910), np.uint8)

    def bp(r, offset=0):
        x, y = point(a + offset, r)
        return x - 505, y - 85

    if sweep:
        for j in range(48):
            c.line(
                beam,
                bp(0),
                bp(443 - j * 2, -j * 0.24),
                int(sweep * (90 - j * 1.85)),
                3,
                c.LINE_AA,
            )
        c.line(beam, bp(0), bp(425, -11.5), int(122 * sweep), 1, c.LINE_AA)
    pulse = math.exp(-p / 6)
    c.line(beam, bp(0), bp(354), int(108 + 130 * pulse), 2, c.LINE_AA)
    c.line(beam, bp(354), bp(447), int(52 + 60 * pulse), 1, c.LINE_AA)
    c.circle(beam, bp(350), 4, 255, -1, c.LINE_AA)
    c.circle(beam, (455, 455), 4, 255, -1, c.LINE_AA)
    c.circle(beam, (455, 455), 10, 147, 1, c.LINE_AA)
    hit = int(348 * (1 - (1 - min(p / 11, 1)) ** 2))
    c.circle(beam, bp(hit), 5, 255, -1, c.LINE_AA)
    sm = c.resize(beam, (227, 227), interpolation=c.INTER_AREA)
    glow = c.resize(c.GaussianBlur(sm, (17, 17), 2.1), (910, 910))
    bloom = c.resize(c.GaussianBlur(sm, (37, 37), 6), (910, 910))
    roi = im[85:995, 505:1415]
    c.add(
        roi,
        np.clip(
            (beam.astype("f") + glow * 1.95 + bloom * 2.3)[:, :, None] * tint * fade,
            0,
            255,
        ).astype("uint8"),
        dst=roi,
    )
    for j in range(12):
        active = j == k % 12
        x, y = point(30 * j, 392)
        zone = im[y - 73 : y + 74, x - 95 : x + 96]
        g = letters[12 * (k // 12) + j][int(active)]
        if active:
            scale = 1 + 0.12 * math.exp(-p / 4) * math.sin(p * 0.7) - 0.09 * sweep
            g = c.resize(g, None, fx=scale, fy=scale, interpolation=c.INTER_CUBIC)
        h, w = g.shape
        mask = np.zeros((147, 191), np.uint8)
        mask[73 - h // 2 : 73 - h // 2 + h, 95 - w // 2 : 95 - w // 2 + w] = g
        temp = zone.astype("f") * (1 - halo * (0.98 if active else 0.65) * fade)
        if active:
            temp += halo * col * (0.065 + 0.16 * math.exp(-p / 5)) * fade
            temp += c.GaussianBlur(mask, (25, 25), 5)[:, :, None] * tint * 0.62 * fade
        alpha = mask[:, :, None] * (fade * (1 if active else 0.77) / 255)
        zone[:] = np.minimum(
            255,
            temp * (1 - alpha)
            + alpha * ([247, 254, 255] if active else [215, 225, 229]),
        )
    tile = tiles[k]
    tx = 80
    ty = 235 + round(12 * (1 - smooth(p / 12)))
    roi = im[ty : ty + 600, tx : tx + 340]
    opacity = tile[:, :, 3:4] * (
        fade * smooth((p + 3) / 10) * smooth((q + 2) / 8) / 255
    )
    roi[:] = roi * (1 - opacity) + tile[:, :, :3] * opacity
    return im


def grid(arr, n, size):
    a = [c.resize(im, size, interpolation=c.INTER_AREA) for im in arr]
    return np.vstack([np.hstack(a[i : i + n]) for i in range(0, len(a), n)])


mode = sys.argv[1]
if mode == "preview":
    for clean in (True, False):
        samples = [
            (
                scene(k, 24, cuts[k + 1] - cuts[k] - 24)
                if clean
                else make(None, k, cuts[k] + 24)
            )
            for k in range(12)
        ]
        c.imwrite("clean.jpg" if clean else "check.jpg", grid(samples, 4, (480, 270)))
elif mode == "inspect":
    k = int(sys.argv[2])
    assert 0 <= k < 12
    c.imwrite(
        "inspect-%02d.jpg" % k,
        grid(
            [
                make(None, k, n)
                for n in (cuts[k] + 2, (cuts[k] + cuts[k + 1]) // 2, cuts[k + 1] - 4)
            ],
            1,
            (960, 540),
        ),
    )
elif mode == "movie":
    audio = asset("master.wav")
    duration = float(
        sp.check_output(
            [
                "ffprobe",
                "-v",
                "error",
                "-show_entries",
                "format=duration",
                "-of",
                "csv=p=0",
                audio,
            ]
        )
    )
    if duration < 23.8:
        raise ValueError("Score too short")
    with sp.Popen(
        [
            "ffmpeg",
            "-y",
            "-loglevel",
            "error",
            "-f",
            "rawvideo",
            "-pix_fmt",
            "bgr24",
            "-s",
            "1920x1080",
            "-r",
            "30",
            "-i",
            "-",
            "-i",
            str(audio),
            "-map",
            "0:v",
            "-map",
            "1:a",
            "-af",
            "apad,atrim=duration=24,afade=t=out:st=23.72:d=0.28",
            "-c:a",
            "aac",
            "-b:a",
            "256k",
            "-c:v",
            "libx264",
            "-threads",
            "5",
            "-crf",
            "16",
            "-preset",
            "veryfast",
            "-pix_fmt",
            "yuv420p",
            "-movflags",
            "+faststart",
            dest,
        ],
        stdin=sp.PIPE,
    ) as proc:
        for k in range(12):
            for n in range(cuts[k], cuts[k + 1]):
                proc.stdin.write(make(None, k, n).tobytes())
        proc.stdin.close()
        if proc.wait():
            raise RuntimeError("encode failed")
    verify()
else:
    sys.exit("Use preview, inspect N, movie, or pack")
