"""Build and verify the production manifest; derive a local light cue for every shot."""

import json, sys, datetime as dt
from pathlib import Path
from zoneinfo import ZoneInfo
from astral import Observer
from astral.sun import elevation, azimuth

terms = [x + "时" for x in "子丑寅卯辰巳午未申酉戌亥"]
kinds = "地标 街巷 美食 技艺 器物 服饰 生态 交通 表演 生活".split()
effects = "water wake steam boil tea lantern dust none".split()


def light(obs, t):
    h = elevation(obs, t)
    az = azimuth(obs, t)
    rising = elevation(obs, t + dt.timedelta(minutes=10)) > h
    if h < -12:
        mode = (
            ["午夜靛蓝，零星暖灯", "深夜低调冷光，局部灯火", "黎明前深蓝，檐下微光"][
                min(t.hour // 2, 2)
            ]
            if t.hour < 9
            else "深蓝夜色，局部暖灯与反光"
        )
        tone = [1.09, 0.97, 0.94]
        beam = [235, 212, 166]
    elif h < -3:
        mode = "黎明蓝调，柔和天光" if rising else "暮蓝初灯，冷暖交错"
        tone = [1.09, 1, 0.98]
        beam = [237, 223, 200]
    elif h < 10:
        mode = "低角度金色晨光，细长投影" if rising else "落日逆光，橘红边缘与长影"
        tone = [0.88, 0.99, 1.09]
        beam = [130, 199, 255]
    elif h < 33:
        mode = "清晨斜光，通透柔亮" if rising else "午后暖斜光，纹理清晰"
        tone = [0.95, 1, 1.045]
        beam = [154, 219, 255]
    else:
        mode = "上午明亮自然光" if rising and t.hour < 12 else "高位日光，影子短而清楚"
        tone = [1, 1.01, 1.01]
        beam = [194, 237, 255]
    start = elevation(obs, t - dt.timedelta(minutes=59))
    end = elevation(obs, t + dt.timedelta(minutes=59))
    if start < 0 <= end:
        mode = "日出过渡，冷蓝天光沿天际渐暖，保留街灯余亮"
        tone = [1.035, 1, 1.02]
        beam = [171, 219, 255]
    elif end < 0 <= start:
        mode = "日落过渡，余晖渐退，蓝色阴影和暖灯并存"
        tone = [0.97, 0.99, 1.055]
        beam = [140, 187, 255]
    return dict(
        elevation=round(h, 1), azimuth=round(az, 1), cue=mode, tone=tone, beam=beam
    )


def prepare(p):
    assert 1 <= len(p["city"]) <= 16 and 1 <= len(p["seal"]) <= 4
    assert -90 <= p["lat"] <= 90 and -180 <= p["lon"] <= 180
    obs = Observer(p["lat"], p["lon"])
    day = dt.date.fromisoformat(p["date"])
    tz = ZoneInfo(p["zone"])
    shots = p["shots"]
    assert (
        len(shots) == 12 and len({s["title"] for s in shots}) == 12
    ), "需要十二个不同意象"
    assert len({s["kind"] for s in shots}) >= 4, "至少四类意象"
    for k, s in enumerate(shots):
        assert s["term"] == terms[k] and 2 <= len(s["title"]) <= 5, (k, s)
        assert (
            s["kind"] in kinds
            and s["fx"] in effects
            and s["scene"].strip()
            and s["line"].strip()
        ), s
        assert s["source"].startswith(("https://", "http://", "用户提供:")), s
        t = dt.datetime.combine(day, dt.time(2 * k), tz)
        s["light"] = light(obs, t)
        s["angle"] = k * 30
        s["period"] = "%02d:00–%02d:00" % ((k * 2 - 1) % 24, k * 2 + 1)
        x, y, X, Y = s["axis"]
        assert (
            all(0 <= a <= 1 for a in s["axis"])
            and ((x - X) ** 2 + (y - Y) ** 2) > 0.025
        )
        assert 0.55 <= s["zoom"] <= 1.65
        s["prompt"] = (
            f"""Create a square fine-art documentary photograph of {p['city']}. {s['scene']}. {s['light']['cue']}. 时段 {s['period']}，表现当地环境光，室内以实际光源为主。Natural texture, deep edge shadows, crisp center. {s['line']}. The single dominant real linear feature starts precisely at frame center, extends toward {s['aim']} for 45% of picture width. Keep the point of contact unobstructed. Physically correct overlaps. No graphic lines, clock, text, signs, watermark, border or collage."""
        )
    return p


def write(p, path):
    path.write_text(json.dumps(p, ensure_ascii=False, indent=2) + "\n", encoding="utf8")


if __name__ == "__main__":
    path = Path("city.json")
    if sys.argv[1:] == ["--light"]:
        p = json.loads(path.read_text(encoding="utf8"))
        obs = Observer(p["lat"], p["lon"])
        for k, term in enumerate(terms):
            t = dt.datetime.combine(
                dt.date.fromisoformat(p["date"]), dt.time(2 * k), ZoneInfo(p["zone"])
            )
            print(term, light(obs, t)["cue"])
    elif len(sys.argv) == 2:
        if path.exists():
            sys.exit("city.json already exists")
        city = sys.argv[1].strip()
        write(
            dict(
                city=city,
                seal=city[:4],
                date=str(dt.date.today().year) + "-09-23",
                lat=None,
                lon=None,
                zone="",
                shots=[
                    dict(
                        term=term,
                        title="",
                        kind="",
                        scene="",
                        line="",
                        source="",
                        fx="none",
                        file=f"{k:02}.png",
                        panel="full",
                        axis=[0.5, 0.5, 0.96, 0.5],
                        aim="the right edge horizontally",
                        zoom=1.0,
                        flip=False,
                    )
                    for k, term in enumerate(terms)
                ],
            ),
            path,
        )
    else:
        p = prepare(json.loads(path.read_text(encoding="utf8")))
        write(p, Path("board.json"))
        for s in p["shots"]:
            print(s["term"], s["title"], s["light"]["cue"], s["angle"])
