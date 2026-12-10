import argparse
import base64
import html
import json
import os
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCENES_DIR = ROOT / "assets" / "scenes"

MONO_FONT = "'JetBrains Mono', ui-monospace, SFMono-Regular, Menlo, Consolas, monospace"
SANS_FONT = "'Segoe UI', -apple-system, BlinkMacSystemFont, Roboto, Helvetica, Arial, sans-serif"

STORM_CODES = {95, 96, 99}
FOG_CODES = {45, 48}
RAIN_CODES = {51, 53, 55, 56, 57, 61, 63, 65, 66, 67, 80, 81, 82} | STORM_CODES

WMO_LABELS = {
    0: "Clear",
    1: "Mostly Clear",
    2: "Partly Cloudy",
    3: "Overcast",
    45: "Fog",
    48: "Fog",
    51: "Light Drizzle",
    53: "Drizzle",
    55: "Heavy Drizzle",
    56: "Freezing Drizzle",
    57: "Freezing Drizzle",
    61: "Light Rain",
    63: "Rain",
    65: "Heavy Rain",
    80: "Showers",
    81: "Showers",
    82: "Heavy Showers",
    95: "Thunderstorm",
    96: "Thunderstorm",
    99: "Thunderstorm",
}

FONT_5X7 = {
    "A": ["01110", "10001", "10001", "11111", "10001", "10001", "10001"],
    "C": ["01111", "10000", "10000", "10000", "10000", "10000", "01111"],
    "H": ["10001", "10001", "10001", "11111", "10001", "10001", "10001"],
    "N": ["10001", "11001", "10101", "10011", "10001", "10001", "10001"],
    "O": ["01110", "10001", "10001", "10001", "10001", "10001", "01110"],
    "P": ["11110", "10001", "10001", "11110", "10000", "10000", "10000"],
    "U": ["10001", "10001", "10001", "10001", "10001", "10001", "01110"],
    "Y": ["10001", "10001", "01010", "00100", "00100", "00100", "00100"],
    " ": ["00000", "00000", "00000", "00000", "00000", "00000", "00000"],
}

SCENE_META = {
    "morning": {
        "file": "saigon-morning.jpg",
        "steam_x": 1028,
        "steam_y": 332,
        "spire_x": 938,
        "spire_y": 63,
        "bitexco_x": 1106,
        "bitexco_y": 124,
        "lamp": None,
        "scrim_op_start": "0.86",
        "scrim_op_mid": "0.62",
        "scrim_op_tail": "0.18",
        "boxes": {
            "landmark": (902, 60, 74, 158),
            "jetson": (590, 444, 196, 102),
            "coffee": (990, 336, 76, 128),
        },
    },
    "sunset": {
        "file": "saigon-sunset.jpg",
        "steam_x": 1036,
        "steam_y": 334,
        "spire_x": 662,
        "spire_y": 22,
        "bitexco_x": 948,
        "bitexco_y": 90,
        "lamp": None,
        "scrim_op_start": "0.84",
        "scrim_op_mid": "0.60",
        "scrim_op_tail": "0.16",
        "boxes": {
            "landmark": (624, 48, 84, 162),
            "jetson": (686, 412, 184, 106),
            "coffee": (1006, 338, 66, 112),
        },
    },
    "night_clear": {
        "file": "saigon-night-clear.jpg",
        "steam_x": 668,
        "steam_y": 348,
        "spire_x": 854,
        "spire_y": 44,
        "bitexco_x": 1082,
        "bitexco_y": 98,
        "lamp": (678, 250),
        "scrim_op_start": "0.78",
        "scrim_op_mid": "0.52",
        "scrim_op_tail": "0.12",
        "boxes": {
            "landmark": (814, 44, 82, 174),
            "jetson": (774, 410, 192, 104),
            "coffee": (636, 352, 62, 106),
        },
    },
    "night_rain": {
        "file": "saigon-night.jpg",
        "steam_x": 1140,
        "steam_y": 368,
        "spire_x": 618,
        "spire_y": 44,
        "bitexco_x": 876,
        "bitexco_y": 116,
        "lamp": (750, 290),
        "scrim_op_start": "0.80",
        "scrim_op_mid": "0.54",
        "scrim_op_tail": "0.14",
        "boxes": {
            "landmark": (586, 72, 78, 152),
            "jetson": (716, 442, 178, 96),
            "coffee": (1106, 386, 68, 114),
        },
    },
}

# Sun geometry for the 5 daytime phases (cx, cy, core_color, ray_color, tint_color, tint_opacity, ray_targets_x)
SUN_PHASES = {
    "dawn": {
        "cx": 1086,
        "cy": 152,
        "core": "#ffcf9e",
        "halo": "#ff9e70",
        "ray": "#ffd8b0",
        "wash": "#ff9868",
        "wash_op": 0.10,
        "targets": [(560, 740), (760, 960), (960, 1140)],
        "max_op": 0.20,
    },
    "morning": {
        "cx": 1038,
        "cy": 88,
        "core": "#fff4cc",
        "halo": "#f7cf76",
        "ray": "#ffeeb8",
        "wash": "#ffd98a",
        "wash_op": 0.06,
        "targets": [(540, 720), (740, 940), (960, 1160)],
        "max_op": 0.19,
    },
    "noon": {
        "cx": 864,
        "cy": 36,
        "core": "#fffdf0",
        "halo": "#ffe68c",
        "ray": "#fff8d6",
        "wash": "#fff2bd",
        "wash_op": 0.04,
        "targets": [(630, 780), (800, 960), (990, 1160)],
        "max_op": 0.17,
    },
    "afternoon": {
        "cx": 692,
        "cy": 74,
        "core": "#ffe7a3",
        "halo": "#f4b860",
        "ray": "#ffda91",
        "wash": "#ffb85c",
        "wash_op": 0.08,
        "targets": [(680, 860), (880, 1060), (1080, 1200)],
        "max_op": 0.21,
    },
    "sunset": {
        "cx": 642,
        "cy": 134,
        "core": "#ffd08c",
        "halo": "#e06c3a",
        "ray": "#ffb56b",
        "wash": "#e86e38",
        "wash_op": 0.09,
        "targets": [(720, 910), (930, 1120), (1120, 1200)],
        "max_op": 0.22,
    },
}

CLOUD_SPRITE_LG = [
    "......CCCCCC......",
    "....CCCCCCCCCC....",
    "..CCCCCCCCCCCCCC..",
    ".HHHHHHHHCCCCCCCC.",
    "HHHHHHHHHHHHHHHHHH",
    "SSSSSSSSSSSSSSSSSS",
    ".SSSSSSSSSSSSSSSS.",
]

CLOUD_SPRITE_MD = [
    "....CCCCC.....",
    "..CCCCCCCCC...",
    ".HHHHHHHHCCC..",
    "HHHHHHHHHHHHHH",
    ".SSSSSSSSSSSS.",
]

MOON_CRESCENT_14 = [
    "....YYYYYY....",
    "..YYYYYYYYYY..",
    ".YYYYYYYY.....",
    "YYYYYY........",
    "YYYYY.........",
    "YYYY..........",
    "YYYY..........",
    "YYYY..........",
    "YYYYY.........",
    "YYYYYY........",
    ".YYYYYYYY.....",
    "..YYYYYYYYYY..",
    "....YYYYYY....",
]

SUN_10 = [
    "....AA....",
    ".A..AA..A.",
    "..AAAAAA..",
    ".AAYYYYAA.",
    "AAYYYYYYAA",
    "AAYYYYYYAA",
    ".AAYYYYAA.",
    "..AAAAAA..",
    ".A..AA..A.",
    "....AA....",
]

CLOUD_10 = [
    "..........",
    "...CCCC...",
    "..CCCCCC..",
    ".CCCCCCCC.",
    "CCCCCCCCCC",
    "CCCCCCCCCC",
    ".CCCCCCCC.",
    "..........",
    "..........",
    "..........",
]

RAIN_10 = [
    "...CCCC...",
    "..CCCCCC..",
    ".CCCCCCCC.",
    "CCCCCCCCCC",
    "CCCCCCCCCC",
    ".CCCCCCCC.",
    "..S..S..S.",
    ".S..S..S..",
    "..S..S..S.",
    "..........",
]

STORM_10 = [
    "...CCCC...",
    "..CCCCCC..",
    "CCCCCCCCCC",
    "CCCCCCCCCC",
    ".CCCCCCCC.",
    "....AA....",
    "...AA.....",
    "..AAAA....",
    "....AA....",
    "...A......",
]

LAPTOP_10 = [
    "..........",
    ".MMMMMMMM.",
    ".MSSSSSSM.",
    ".MSGGGGSM.",
    ".MSAAAASM.",
    ".MMMMMMMM.",
    "MMMMMMMMMM",
    "DDDDDDDDDD",
    "..........",
    "..........",
]

SPARK_10 = [
    "....AA....",
    "....AA....",
    "..A.YY.A..",
    "...AYYA...",
    "AAYYYYYYAA",
    "AAYYYYYYAA",
    "...AYYA...",
    "..A.YY.A..",
    "....AA....",
    "....AA....",
]

BALL_10 = [
    "...OOOO...",
    "..OOTTOO..",
    ".OOTKKTOO.",
    "OOTKTKTKOO",
    "OKKKKKKKKO",
    "OKKKKKKKKO",
    "OOTKTKTKOO",
    ".OOTKKTOO.",
    "..OOTTOO..",
    "...OOOO...",
]


def merge_row_rects(
    rows: list[str], ox: int, oy: int, px: int, color_map: dict[str, str], indent: str = "    "
) -> list[str]:
    rects = []
    for r_idx, row in enumerate(rows):
        c = 0
        n = len(row)
        while c < n:
            ch = row[c]
            if ch in color_map:
                start = c
                while c < n and row[c] == ch:
                    c += 1
                rects.append(
                    f'{indent}<rect x="{ox + start * px}" y="{oy + r_idx * px}" '
                    f'width="{(c - start) * px}" height="{px}" fill="{color_map[ch]}"/>'
                )
            else:
                c += 1
    return rects


def draw_pixel_text(text: str, x: int, y: int, scale: int, fill: str, shadow_fill: str) -> str:
    parts = []
    cx = x
    for ch in text.upper():
        glyph = FONT_5X7.get(ch)
        if glyph and ch != " ":
            parts.extend(merge_row_rects(glyph, cx + 4, y + 4, scale, {"1": shadow_fill}, "    "))
            parts.extend(merge_row_rects(glyph, cx, y, scale, {"1": fill}, "    "))
        cx += (4 if ch == " " else 6) * scale
    return "\n".join(parts)


def pixel_frame(x: int, y: int, w: int, h: int, step: int, bw: int, bg: str, border: str, bevel_hi: str) -> str:
    pts = (
        f"{x + step},{y} {x + w - step},{y} {x + w - step},{y + step} {x + w},{y + step} "
        f"{x + w},{y + h - step} {x + w - step},{y + h - step} {x + w - step},{y + h} "
        f"{x + step},{y + h} {x + step},{y + h - step} {x},{y + h - step} {x},{y + step} {x + step},{y + step}"
    )
    elems = [
        f'  <polygon points="{pts}" fill="{bg}"/>',
        f'  <rect x="{x + step}" y="{y}" width="{w - 2 * step}" height="{bw}" fill="{border}"/>',
        f'  <rect x="{x + step}" y="{y + h - bw}" width="{w - 2 * step}" height="{bw}" fill="{border}"/>',
        f'  <rect x="{x}" y="{y + step}" width="{bw}" height="{h - 2 * step}" fill="{border}"/>',
        f'  <rect x="{x + w - bw}" y="{y + step}" width="{bw}" height="{h - 2 * step}" fill="{border}"/>',
        f'  <rect x="{x + bw}" y="{y + bw}" width="{step - bw if step > bw else bw}" height="{bw}" fill="{border}"/>',
        f'  <rect x="{x + w - step}" y="{y + bw}" width="{step - bw if step > bw else bw}" height="{bw}" fill="{border}"/>',
        f'  <rect x="{x + bw}" y="{y + h - step}" width="{step - bw if step > bw else bw}" height="{bw}" fill="{border}"/>',
        f'  <rect x="{x + w - step}" y="{y + h - step}" width="{step - bw if step > bw else bw}" height="{bw}" fill="{border}"/>',
        f'  <rect x="{x + step}" y="{y + bw}" width="{w - 2 * step}" height="{bw}" fill="{bevel_hi}" opacity="0.5"/>',
    ]
    return "\n".join(elems)


def fetch_weather() -> dict:
    url = (
        "https://api.open-meteo.com/v1/forecast"
        "?latitude=10.8231&longitude=106.6297"
        "&current=temperature_2m,weather_code,cloud_cover,wind_speed_10m,is_day"
        "&timezone=Asia%2FHo_Chi_Minh"
    )
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "XLaiHuy-Profile-Bot"})
        with urllib.request.urlopen(req, timeout=10) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        cur = data["current"]
        temp = round(float(cur["temperature_2m"]))
        code = int(cur["weather_code"])
        cloud = max(0, min(100, int(round(float(cur.get("cloud_cover", 25))))))
        wind = max(0.0, float(cur.get("wind_speed_10m", 8.0)))
        label = WMO_LABELS.get(code, "Warm & Humid")
        return {
            "text": f"{temp}°C · {label}",
            "code": code,
            "cloud": cloud,
            "wind": wind,
            "is_day": bool(cur.get("is_day", 1)),
        }
    except Exception:
        return {
            "text": "Saigon · UTC+7",
            "code": 2,
            "cloud": 35,
            "wind": 8.0,
            "is_day": True,
        }


def pick_weather_sprite(code: int) -> list[str]:
    if code in (0, 1):
        return SUN_10
    if code in STORM_CODES:
        return STORM_10
    if code in RAIN_CODES:
        return RAIN_10
    return CLOUD_10


def get_ict_status() -> tuple[str, str, str, int]:
    ict = timezone(timedelta(hours=7))
    now = datetime.now(ict)
    h = now.hour
    if 5 <= h <= 7:
        mood = "Dawn brew"
    elif 8 <= h <= 10:
        mood = "Morning coffee"
    elif 11 <= h <= 15:
        mood = "Building & tinkering"
    elif 16 <= h <= 20:
        mood = "Court time?"
    else:
        mood = "Late-night coding"
    time_str = now.strftime("%H:%M") + " ICT"
    return f"{time_str} · {mood}", time_str, mood, h


def resolve_sky_state(
    ict_hour: int,
    weather: dict,
    force_phase: str = "auto",
    force_cloud: int | None = None,
    force_wind: float | None = None,
    force_rain: bool = False,
    force_storm: bool = False,
) -> dict:
    code = int(weather["code"])
    cloud = force_cloud if force_cloud is not None else int(weather["cloud"])
    wind = force_wind if force_wind is not None else float(weather["wind"])

    if force_phase != "auto":
        phase = force_phase
    elif 5 <= ict_hour <= 7:
        phase = "dawn"
    elif 8 <= ict_hour <= 10:
        phase = "morning"
    elif 11 <= ict_hour <= 13:
        phase = "noon"
    elif 14 <= ict_hour <= 15:
        phase = "afternoon"
    elif 16 <= ict_hour <= 18:
        phase = "sunset"
    else:
        phase = "night"

    is_storm = force_storm or (code in STORM_CODES)
    is_rain = is_storm or force_rain or (code in RAIN_CODES)
    is_fog = (not is_rain) and (code in FOG_CODES)

    if is_rain or cloud >= 70 or (force_cloud is None and code == 3):
        cloud_tier = "overcast"
    elif cloud >= 25 or (force_cloud is None and code == 2):
        cloud_tier = "partly"
    else:
        cloud_tier = "clear"

    if phase == "night":
        scene_key = "night_rain" if is_rain else "night_clear"
    elif phase == "sunset":
        scene_key = "sunset"
    else:
        scene_key = "morning"

    if is_storm and phase == "night":
        badge_label, badge_col = "STORM NIGHT", "#e06c3a"
    elif is_storm:
        badge_label, badge_col = "SAIGON STORM", "#e06c3a"
    elif is_rain and phase == "night":
        badge_label, badge_col = "RAINY NIGHT", "#e06c3a"
    elif is_rain:
        badge_label, badge_col = "RAINY SAIGON", "#7ea8be"
    elif is_fog:
        badge_label, badge_col = "MISTY SAIGON", "#b8c0cc"
    elif phase == "night" and cloud_tier == "overcast":
        badge_label, badge_col = "CLOUDY NIGHT", "#9ba8ba"
    elif phase == "night" and cloud_tier == "partly":
        badge_label, badge_col = "MOONLIT NIGHT", "#f4b860"
    elif phase == "night":
        badge_label, badge_col = "STARRY NIGHT", "#f7d894"
    elif cloud_tier == "overcast":
        badge_label, badge_col = "OVERCAST SKY", "#9ba8ba"
    elif phase == "dawn":
        badge_label, badge_col = "DAWN GLOW", "#f49d6e"
    elif phase == "morning":
        badge_label, badge_col = "MORNING SUN", "#f4b860"
    elif phase == "noon":
        badge_label, badge_col = "HIGH NOON", "#ffd269"
    elif phase == "afternoon":
        badge_label, badge_col = "WARM AFTERNOON", "#e8a850"
    else:
        badge_label, badge_col = "GOLDEN HOUR", "#e06c3a"

    return {
        "phase": phase,
        "scene_key": scene_key,
        "cloud": max(0, min(100, cloud)),
        "cloud_tier": cloud_tier,
        "wind": round(wind, 1),
        "is_rain": is_rain,
        "is_storm": is_storm,
        "is_fog": is_fog,
        "badge_label": badge_label,
        "badge_col": badge_col,
    }


def fetch_latest_repo() -> tuple[str, str]:
    url = "https://api.github.com/users/XLaiHuy/repos?sort=pushed&per_page=10"
    headers = {"User-Agent": "XLaiHuy-Profile-Bot", "Accept": "application/vnd.github+json"}
    token = os.environ.get("GITHUB_TOKEN", "").strip()
    if token:
        headers["Authorization"] = f"Bearer {token}"
    try:
        req = urllib.request.Request(url, headers=headers)
        with urllib.request.urlopen(req, timeout=10) as resp:
            repos = json.loads(resp.read().decode("utf-8"))
        for r in repos:
            if r.get("fork") or r.get("archived"):
                continue
            name = (r.get("name") or "").strip()
            if not name or name.lower() == "xlaihuy":
                continue
            display_overrides = {
                "porfolio": "Portfolio",
                "-gips-dora": "GIPS-DoRA",
                "gips-dora": "GIPS-DoRA",
                "efficientnet-hybrid-fer": "EffNet-FER",
                "smart-llm-optimizer": "Smart LLM Opt.",
                "multi-agent-rag": "Multi-Agent RAG",
            }
            name = display_overrides.get(name.lower(), name)
            if len(name) > 17:
                name = name[:16] + "…"
            lang = (r.get("language") or "Code").strip()
            return name, f"{lang} · Recently active"
    except Exception:
        pass
    return "Side Projects", "Python & TypeScript"


def load_scene_b64(filename: str) -> str:
    return base64.b64encode((SCENES_DIR / filename).read_bytes()).decode("ascii")


def build_sky_atmosphere(sky: dict, meta: dict) -> list[str]:
    phase = sky["phase"]
    cloud = sky["cloud"]
    cloud_tier = sky["cloud_tier"]
    wind = sky["wind"]
    is_rain = sky["is_rain"]
    is_storm = sky["is_storm"]
    is_fog = sky["is_fog"]
    is_night = phase == "night"

    layers: list[str] = []

    # 1. Atmospheric Grade Wash + Volumetric Sun & God-Rays (5 Daytime Phases)
    if (not is_night) and (not is_rain) and (not is_fog) and cloud_tier != "overcast":
        sp = SUN_PHASES[phase]
        dim = 0.58 if cloud_tier == "partly" else 1.0
        cx, cy = sp["cx"], sp["cy"]
        # Subtle phase temperature tint over daytime backdrop
        layers.append(f'    <rect x="4" y="4" width="1192" height="604" fill="{sp["wash"]}" opacity="{sp["wash_op"] * dim:.3f}"/>')
        # Soft radial solar bloom (blends naturally into sky without hard polygon edges)
        layers.append(f'    <circle class="sun-pulse" cx="{cx}" cy="{cy}" r="96" fill="url(#sun-bloom)" opacity="{0.68 * dim:.3f}"/>')
        layers.append(f'    <circle cx="{cx}" cy="{cy}" r="18" fill="{sp["core"]}" opacity="{0.36 * dim:.3f}"/>')
        # Wide feathered volumetric light shafts (god-rays)
        for idx, (x_lo, x_hi) in enumerate(sp["targets"]):
            cls = "ray-a" if idx % 2 == 0 else "ray-b"
            op = sp["max_op"] * dim * (0.95 - idx * 0.14)
            top_l = cx - 34 + idx * 14
            top_r = cx + 34 + idx * 14
            pts = f"{top_l},{cy - 4} {top_r},{cy - 4} {x_hi},610 {x_lo},610"
            layers.append(f'    <polygon class="{cls}" points="{pts}" fill="url(#sun-ray-grad)" opacity="{op:.3f}"/>')
    elif (not is_night) and (is_rain or is_fog or cloud_tier == "overcast"):
        wash_col = "#1f2a38" if is_rain else ("#4a5562" if is_fog else "#283444")
        wash_op = 0.28 if is_rain else (0.24 if is_fog else 0.19)
        layers.append(f'    <rect x="4" y="4" width="1192" height="604" fill="{wash_col}" opacity="{wash_op}"/>')
    elif is_night and cloud_tier == "overcast" and not is_rain:
        layers.append('    <rect x="4" y="4" width="1192" height="604" fill="#101520" opacity="0.34"/>')

    # 2. Night Stars & Shooting Star framed cleanly inside the right glass window (ONLY when dry & not overcast)
    if is_night and (not is_rain) and (not is_fog) and cloud_tier != "overcast":
        star_pool = [
            (748, 38, "star-a", "#fff6d8"),
            (784, 72, "star-b", "#dce8f8"),
            (818, 46, "star-c", "#f7d894"),
            (922, 42, "star-a", "#ffffff"),
            (958, 86, "star-b", "#fff6d8"),
            (994, 52, "star-c", "#dce8f8"),
            (1036, 74, "star-a", "#f7d894"),
            (1082, 40, "star-b", "#ffffff"),
            (1132, 68, "star-c", "#fff6d8"),
            (1158, 118, "star-a", "#dce8f8"),
            (766, 118, "star-b", "#fff6d8"),
            (936, 114, "star-c", "#dce8f8"),
        ]
        n_stars = len(star_pool) if cloud_tier == "clear" else 6
        layers.append("    <g>")
        for sx, sy, cls, scol in star_pool[:n_stars]:
            layers.append(f'      <rect class="{cls}" x="{sx}" y="{sy}" width="3" height="3" fill="{scol}"/>')
        if cloud_tier == "clear":
            # GPU-composited shooting star streak inside right window sky
            layers.append(
                '      <g class="shoot-star">\n'
                '        <line x1="1080" y1="32" x2="1052" y2="44" stroke="#fff7d6" stroke-width="2" stroke-linecap="round"/>\n'
                '      </g>'
            )
        layers.append("    </g>")

    # 3. Twinkling City Skyline Windows (sunset + night)
    if is_night or phase == "sunset":
        win_pts = [
            (meta["spire_x"] - 4, meta["spire_y"] + 94, "win-a", "#f7d894"),
            (meta["spire_x"] + 5, meta["spire_y"] + 124, "win-b", "#f4b860"),
            (meta["spire_x"] - 6, meta["spire_y"] + 158, "win-a", "#fff3dc"),
            (meta["bitexco_x"] - 8, meta["bitexco_y"] + 62, "win-b", "#f7d894"),
            (meta["bitexco_x"] + 6, meta["bitexco_y"] + 92, "win-a", "#f4b860"),
            (meta["bitexco_x"] - 2, meta["bitexco_y"] + 120, "win-b", "#fff3dc"),
            (meta["spire_x"] + 78, meta["spire_y"] + 168, "win-a", "#f7d894"),
            (meta["spire_x"] - 92, meta["spire_y"] + 186, "win-b", "#f4b860"),
        ]
        layers.append("    <g>")
        for wx, wy, cls, wcol in win_pts:
            layers.append(f'      <rect class="{cls}" x="{wx}" y="{wy}" width="4" height="4" fill="{wcol}"/>')
        layers.append("    </g>")

    # 4. Cloud-Cover-Driven Multi-Layer Drifting Pixel Clouds
    if cloud >= 75 or is_rain:
        n_clouds = 6
    elif cloud >= 45:
        n_clouds = 4
    elif cloud >= 15:
        n_clouds = 2
    else:
        n_clouds = 0

    if n_clouds > 0:
        if is_night or is_rain:
            cloud_cmap = {"H": "#58667a", "C": "#3f4b5c", "S": "#2b3544"}
            c_op = 0.72 if is_rain else 0.62
        elif cloud_tier == "overcast":
            cloud_cmap = {"H": "#cbd2dc", "C": "#a3aebc", "S": "#7d8898"}
            c_op = 0.68
        elif phase == "sunset":
            cloud_cmap = {"H": "#ffd49e", "C": "#e89f6b", "S": "#b86d4f"}
            c_op = 0.56
        elif phase == "dawn":
            cloud_cmap = {"H": "#ffe5cf", "C": "#f0c2a8", "S": "#c49482"}
            c_op = 0.54
        else:
            cloud_cmap = {"H": "#ffffff", "C": "#f2ece2", "S": "#cfc5b8"}
            c_op = 0.58

        cloud_slots = [
            (586, 46, 3, CLOUD_SPRITE_LG, "cloud-a"),
            (912, 74, 3, CLOUD_SPRITE_LG, "cloud-b"),
            (736, 36, 2, CLOUD_SPRITE_MD, "cloud-c"),
            (504, 88, 3, CLOUD_SPRITE_MD, "cloud-a"),
            (612, 114, 3, CLOUD_SPRITE_MD, "cloud-b"),
            (1024, 128, 3, CLOUD_SPRITE_LG, "cloud-c"),
        ]
        layers.append(f'    <g opacity="{c_op:.2f}">')
        for cx0, cy0, px, sprite, cls in cloud_slots[:n_clouds]:
            layers.append(f'      <g class="{cls}">')
            layers.extend(merge_row_rects(sprite, cx0, cy0, px, cloud_cmap, "        "))
            layers.append("      </g>")
        layers.append("    </g>")

    # 5. Wind-Speed-Driven GPU Wind Streaks & Fluttering Balcony Leaves (zero stroke-dashoffset)
    if wind >= 6.0:
        wind_col = "#dce6f2" if (is_night or is_rain) else "#fffdf8"
        layers.append('    <g>')
        layers.append(f'      <rect class="wind-a" x="1140" y="198" width="44" height="2" rx="1" fill="{wind_col}" opacity="0.34"/>')
        layers.append(f'      <rect class="wind-b" x="1120" y="274" width="34" height="1.5" rx="1" fill="{wind_col}" opacity="0.28"/>')
        if wind >= 14.0:
            layers.append(f'      <rect class="wind-a" x="1150" y="142" width="50" height="1.8" rx="1" fill="{wind_col}" opacity="0.30"/>')
        layers.append("    </g>")
    if wind >= 10.0:
        layers.append('''    <g>
      <rect class="leaf-a" x="1080" y="210" width="5" height="3" fill="#7fa676"/>
      <rect class="leaf-b" x="960" y="175" width="4" height="3" fill="#a6c79e"/>''')
        if wind >= 18.0:
            layers.append('      <rect class="leaf-a" x="1130" y="158" width="5" height="3" fill="#7fa676"/>')
        layers.append("    </g>")

    # 6. 3-Layer Seamless GPU Parallax Rain (60fps translate3d) & Distant Lightning
    if is_rain:
        tilt = min(20, max(10, round(10 + wind * 0.35)))
        rain_specs = {
            "rain-far": [
                (80, 40, 14, 1.4, 0.22), (170, 210, 12, 1.4, 0.20), (260, 110, 15, 1.4, 0.24),
                (350, 340, 13, 1.4, 0.20), (440, 75, 14, 1.4, 0.22), (530, 270, 12, 1.4, 0.20),
                (620, 155, 15, 1.4, 0.24), (710, 410, 13, 1.4, 0.22), (800, 95, 14, 1.4, 0.20),
                (890, 310, 12, 1.4, 0.24), (980, 185, 15, 1.4, 0.22), (1070, 460, 14, 1.4, 0.20),
                (1150, 125, 13, 1.4, 0.22), (1220, 370, 15, 1.4, 0.20),
            ],
            "rain-mid": [
                (110, 90, 18, 1.8, 0.32), (215, 290, 20, 1.8, 0.34), (320, 50, 17, 1.8, 0.30),
                (425, 420, 19, 1.8, 0.32), (535, 175, 18, 1.8, 0.34), (640, 360, 20, 1.8, 0.30),
                (745, 120, 17, 1.8, 0.34), (850, 480, 19, 1.8, 0.32), (955, 230, 18, 1.8, 0.34),
                (1060, 65, 20, 1.8, 0.30), (1165, 340, 17, 1.8, 0.32), (1245, 200, 19, 1.8, 0.30),
            ],
            "rain-near": [
                (150, 140, 24, 2.2, 0.44), (295, 390, 26, 2.2, 0.46), (455, 190, 22, 2.2, 0.42),
                (605, 510, 25, 2.2, 0.45), (760, 260, 24, 2.2, 0.46), (915, 80, 26, 2.2, 0.44),
                (1045, 430, 23, 2.2, 0.46), (1185, 275, 25, 2.2, 0.44),
            ],
        }
        rain_groups = []
        for cls, items in rain_specs.items():
            tile = []
            for dx, dy, dh, dw, op in items:
                tile.append(f'        <rect x="{dx}" y="{dy}" width="{dw}" height="{dh}" rx="0.8" fill="#dce6f2" opacity="{op}"/>')
                tile.append(f'        <rect x="{dx}" y="{dy - 620}" width="{dw}" height="{dh}" rx="0.8" fill="#dce6f2" opacity="{op}"/>')
            rain_groups.append(f'      <g class="{cls}">\n' + "\n".join(tile) + "\n      </g>")
        layers.append(f'    <g transform="rotate({tilt} 600 306)">\n' + "\n".join(rain_groups) + "\n    </g>")

        # Subtle desk/sill water splashes
        splashes = [(584, 514, "sp-a"), (724, 536, "sp-b"), (916, 518, "sp-a"), (1048, 524, "sp-b")]
        layers.append("    <g>")
        for spx, spy, cls in splashes:
            layers.append(f'      <rect class="{cls}" x="{spx}" y="{spy}" width="4" height="3" fill="#dce6f2"/>')
        layers.append("    </g>")

    if is_storm:
        bx = meta["spire_x"] + 92
        layers.append(
            f'    <g>\n'
            f'      <rect class="storm-flash" x="4" y="4" width="1192" height="604" fill="#d8e8ff"/>\n'
            f'      <path class="storm-bolt" d="M {bx} 12 L {bx - 16} 76 L {bx - 2} 84 L {bx - 24} 162" fill="none" stroke="#f0f7ff" stroke-width="3" stroke-linecap="square"/>\n'
            f'    </g>'
        )

    # 7. Daytime Gliding Birds & Workspace Details
    if (not is_night) and (not is_rain) and (not is_fog):
        layers.append('''    <g class="birds">
      <path d="M 804 128 L 809 132 L 814 128" fill="none" stroke="#2d2622" stroke-width="1.6" opacity="0.55"/>
      <path d="M 822 120 L 826 123 L 830 120" fill="none" stroke="#2d2622" stroke-width="1.5" opacity="0.48"/>
      <path d="M 838 134 L 842 137 L 846 134" fill="none" stroke="#2d2622" stroke-width="1.4" opacity="0.45"/>
    </g>''')

    if meta["lamp"] is not None:
        lx, ly = meta["lamp"]
        layers.append(
            f'    <circle class="lamp-warm" cx="{lx}" cy="{ly}" r="68" fill="url(#lamp-halo)" opacity="0.62"/>'
        )

    # Phin coffee steam + tower beacons
    sx, sy = meta["steam_x"], meta["steam_y"]
    sp_x, sp_y = meta["spire_x"], meta["spire_y"]
    bx_x, bx_y = meta["bitexco_x"], meta["bitexco_y"]
    layers.append(f'''    <g>
      <rect class="steam-a" x="{sx - 5}" y="{sy}" width="4" height="4" fill="#f5efe4"/>
      <rect class="steam-a" x="{sx + 1}" y="{sy - 6}" width="4" height="4" fill="#e8ddd0"/>
      <rect class="steam-b" x="{sx + 3}" y="{sy - 3}" width="4" height="4" fill="#f5efe4"/>
      <rect class="steam-b" x="{sx - 3}" y="{sy - 11}" width="4" height="4" fill="#e8ddd0"/>
      <rect class="steam-c" x="{sx - 1}" y="{sy - 7}" width="4" height="4" fill="#f5efe4"/>
    </g>
    <rect class="beacon-blink" x="{sp_x}" y="{sp_y}" width="3" height="3" fill="#ff5a36"/>
    <rect class="beacon-blink" x="{bx_x}" y="{bx_y}" width="3" height="3" fill="#ff5a36"/>''')

    # 8. Tactical Computer Vision HUD Overlay (3 clean corner-bracket boxes + 60fps scanline)
    boxes = meta.get("boxes", {})
    hud_specs = [
        ("landmark", "LANDMARK_81 0.99", "#f4b860"),
        ("jetson", "JETSON_ORIN 30FPS", "#4ade80"),
        ("coffee", "PHIN_BREW 0.98", "#67e8f9"),
    ]
    hud_elems = ['    <rect class="cv-scan" x="500" y="-12" width="690" height="3" fill="url(#scan-grad)"/>']
    for key, lbl, col in hud_specs:
        if key not in boxes:
            continue
        bx, by, bw, bh = boxes[key]
        ck = 10
        tw = len(lbl) * 6 + 10
        hud_elems.append(
            f'    <g opacity="0.88">\n'
            f'      <path d="M {bx} {by + ck} L {bx} {by} L {bx + ck} {by} '
            f'M {bx + bw - ck} {by} L {bx + bw} {by} L {bx + bw} {by + ck} '
            f'M {bx} {by + bh - ck} L {bx} {by + bh} L {bx + ck} {by + bh} '
            f'M {bx + bw - ck} {by + bh} L {bx + bw} {by + bh} L {bx + bw} {by + bh - ck}" '
            f'fill="none" stroke="{col}" stroke-width="1.6"/>\n'
            f'      <rect x="{bx}" y="{max(8, by - 14)}" width="{tw}" height="13" fill="#120d0b" opacity="0.82"/>\n'
            f'      <text x="{bx + 5}" y="{max(18, by - 4)}" font-family="{MONO_FONT}" font-size="9" font-weight="700" fill="{col}">{lbl}</text>\n'
            f'    </g>'
        )
    layers.append("\n".join(hud_elems))

    return layers


def render_hero_svg(theme: str, sky: dict, weather_text: str, time_str: str) -> str:
    is_dark = theme == "dark"
    border = "#4a3c34" if is_dark else "#5c4d42"
    bevel = "#332924" if is_dark else "#ffffff"
    bg_outer = "#171312" if is_dark else "#f5efe4"

    meta = SCENE_META[sky["scene_key"]]
    scene_b64 = load_scene_b64(meta["file"])
    wind_ms = max(6.0, sky["wind"])
    cloud_dur = max(9.0, round(30.0 - wind_ms * 0.55, 1))
    wind_dur = max(2.2, round(6.5 - wind_ms * 0.14, 2))

    # Left HUD: 2x2 pixel chips kept strictly left (x=42..474)
    chips = [
        (42, 272, "[VLM]", "Vision-Language", "#e06c3a"),
        (264, 272, "[LLM]", "Multi-Agent RAG", "#f4b860"),
        (42, 316, "[EDG]", "Jetson Edge AI", "#7fa676"),
        (264, 316, "[WEB]", "Full-Stack Apps", "#d6cab8"),
    ]
    chip_elems = []
    for cx, cy, tag, label, tcol in chips:
        chip_elems.append(
            f'''    <g>
      <rect x="{cx + 2}" y="{cy + 2}" width="208" height="34" fill="#0d0a09" opacity="0.72"/>
      <rect x="{cx}" y="{cy}" width="208" height="34" fill="#171312" opacity="0.90"/>
      <rect x="{cx}" y="{cy}" width="208" height="2" fill="#4a3c34"/>
      <rect x="{cx}" y="{cy + 32}" width="208" height="2" fill="#4a3c34"/>
      <rect x="{cx}" y="{cy}" width="2" height="34" fill="#4a3c34"/>
      <rect x="{cx + 206}" y="{cy}" width="2" height="34" fill="#4a3c34"/>
      <rect x="{cx + 2}" y="{cy + 2}" width="4" height="30" fill="{tcol}"/>
      <text x="{cx + 16}" y="{cy + 21}" font-family="{MONO_FONT}" font-size="12" font-weight="700" fill="{tcol}">{tag}</text>
      <text x="{cx + 62}" y="{cy + 21}" font-family="{SANS_FONT}" font-size="13" font-weight="600" fill="#f5efe4">{label}</text>
    </g>'''
        )

    title_pixels = draw_pixel_text("PHAN CAO HUY", 42, 92, 6, "#faf3e8", "#120d0b")
    wind_int = round(sky["wind"])
    live_line = html.escape(f"SAIGON · {weather_text} · {wind_int}km/h · {time_str}")
    atmosphere_svg = "\n".join(build_sky_atmosphere(sky, meta))

    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1200 612" width="100%" role="img" aria-label="Phan Cao Huy — Saigon AI Engineer's Lab">
  <defs>
    <clipPath id="hero-clip">
      <rect x="4" y="4" width="1192" height="604"/>
    </clipPath>
    <linearGradient id="scan-grad" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="#4ade80" stop-opacity="0"/>
      <stop offset="25%" stop-color="#67e8f9" stop-opacity="0.32"/>
      <stop offset="75%" stop-color="#4ade80" stop-opacity="0.32"/>
      <stop offset="100%" stop-color="#4ade80" stop-opacity="0"/>
    </linearGradient>
    <radialGradient id="sun-bloom" cx="50%" cy="50%" r="50%">
      <stop offset="0%" stop-color="#fffdf0" stop-opacity="0.95"/>
      <stop offset="35%" stop-color="#ffe098" stop-opacity="0.48"/>
      <stop offset="70%" stop-color="#ffb868" stop-opacity="0.16"/>
      <stop offset="100%" stop-color="#ffb868" stop-opacity="0"/>
    </radialGradient>
    <radialGradient id="lamp-halo" cx="50%" cy="50%" r="50%">
      <stop offset="0%" stop-color="#fff2c2" stop-opacity="0.72"/>
      <stop offset="40%" stop-color="#f7c873" stop-opacity="0.30"/>
      <stop offset="100%" stop-color="#f4b860" stop-opacity="0"/>
    </radialGradient>
    <linearGradient id="sun-ray-grad" x1="0%" y1="0%" x2="0%" y2="100%">
      <stop offset="0%" stop-color="#fff8d6" stop-opacity="0.12"/>
      <stop offset="28%" stop-color="#fff4c4" stop-opacity="0.58"/>
      <stop offset="68%" stop-color="#ffe09e" stop-opacity="0.26"/>
      <stop offset="100%" stop-color="#ffcf86" stop-opacity="0"/>
    </linearGradient>
    <linearGradient id="left-scrim" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="#14100e" stop-opacity="{meta['scrim_op_start']}"/>
      <stop offset="32%" stop-color="#14100e" stop-opacity="{meta['scrim_op_mid']}"/>
      <stop offset="48%" stop-color="#14100e" stop-opacity="{meta['scrim_op_tail']}"/>
      <stop offset="62%" stop-color="#14100e" stop-opacity="0"/>
    </linearGradient>
    <style>
      .dot-pulse {{ animation: stepPulse 1.4s steps(1) infinite; }}
      .cursor-blink {{ animation: stepPulse 1.1s steps(1) infinite; }}
      .beacon-blink {{ animation: stepBeacon 1.8s steps(1) infinite; }}
      .steam-a {{ animation: steamUp 3.2s linear infinite; }}
      .steam-b {{ animation: steamUp 3.2s linear 1.0s infinite; }}
      .steam-c {{ animation: steamUp 3.2s linear 2.1s infinite; }}
      .sun-pulse {{ animation: sunBreath 6s ease-in-out infinite; transform-origin: center; }}
      .ray-a {{ animation: rayShimmer 6.5s ease-in-out infinite; }}
      .ray-b {{ animation: rayShimmer 8s ease-in-out 2s infinite; }}
      .cloud-a {{ animation: cloudDrift {cloud_dur}s ease-in-out infinite; }}
      .cloud-b {{ animation: cloudDrift {cloud_dur * 1.25:.1f}s ease-in-out infinite reverse; }}
      .cloud-c {{ animation: cloudDrift {cloud_dur * 0.85:.1f}s ease-in-out 3s infinite; }}
      .wind-a {{ animation: windSweep {wind_dur}s linear infinite; }}
      .wind-b {{ animation: windSweep {wind_dur * 1.35:.2f}s linear 1.4s infinite; }}
      .leaf-a {{ animation: leafBlow {wind_dur * 1.6:.2f}s linear infinite; }}
      .leaf-b {{ animation: leafBlow {wind_dur * 1.9:.2f}s linear 1.8s infinite; }}
      .birds {{ animation: birdGlide 24s linear infinite; }}
      .lamp-warm {{ animation: lampGlow 4.5s ease-in-out infinite; }}
      .star-a {{ animation: twinkleSoft 2.4s ease-in-out infinite; }}
      .star-b {{ animation: twinkleSoft 3.1s ease-in-out 1.1s infinite; }}
      .star-c {{ animation: twinkleSoft 2.7s ease-in-out 0.5s infinite; }}
      .shoot-star {{ animation: starShoot 10s linear infinite; }}
      .win-a {{ animation: winBlink 3.4s ease-in-out infinite; }}
      .win-b {{ animation: winBlink 4.2s ease-in-out 1.4s infinite; }}
      .rain-far {{ animation: rainTile 1.55s linear infinite; will-change: transform; }}
      .rain-mid {{ animation: rainTile 1.02s linear infinite; will-change: transform; }}
      .rain-near {{ animation: rainTile 0.68s linear infinite; will-change: transform; }}
      .cv-scan {{ animation: scanSweep 7.5s linear infinite; will-change: transform; }}
      .sp-a {{ animation: splashPop 0.9s ease-out infinite; }}
      .sp-b {{ animation: splashPop 1.1s ease-out 0.45s infinite; }}
      .storm-flash {{ opacity: 0; animation: stormFlash 8.5s ease-in-out infinite; }}
      .storm-bolt {{ opacity: 0; animation: stormBolt 8.5s steps(1) infinite; }}
      @keyframes stepPulse {{
        0%, 54% {{ opacity: 1; }}
        55%, 100% {{ opacity: 0.22; }}
      }}
      @keyframes stepBeacon {{
        0%, 30% {{ opacity: 1; }}
        31%, 100% {{ opacity: 0.1; }}
      }}
      @keyframes steamUp {{
        0% {{ transform: translate3d(0, 0, 0); opacity: 0; }}
        25% {{ opacity: 0.68; }}
        75% {{ opacity: 0.35; }}
        100% {{ transform: translate3d(0, -28px, 0); opacity: 0; }}
      }}
      @keyframes sunBreath {{
        0%, 100% {{ opacity: 0.65; }}
        50% {{ opacity: 0.92; }}
      }}
      @keyframes rayShimmer {{
        0%, 100% {{ opacity: 0.72; }}
        50% {{ opacity: 1; }}
      }}
      @keyframes cloudDrift {{
        0% {{ transform: translate3d(-28px, 0, 0); }}
        50% {{ transform: translate3d(36px, 0, 0); }}
        100% {{ transform: translate3d(-28px, 0, 0); }}
      }}
      @keyframes windSweep {{
        0% {{ transform: translate3d(0, 0, 0); opacity: 0; }}
        18% {{ opacity: 0.36; }}
        82% {{ opacity: 0.28; }}
        100% {{ transform: translate3d(-440px, 14px, 0); opacity: 0; }}
      }}
      @keyframes leafBlow {{
        0% {{ transform: translate3d(0, 0, 0); opacity: 0; }}
        15% {{ opacity: 0.85; }}
        85% {{ opacity: 0.75; }}
        100% {{ transform: translate3d(-260px, 46px, 0); opacity: 0; }}
      }}
      @keyframes birdGlide {{
        0% {{ transform: translate3d(-40px, 6px, 0); opacity: 0; }}
        12% {{ opacity: 0.85; }}
        88% {{ opacity: 0.75; }}
        100% {{ transform: translate3d(190px, -18px, 0); opacity: 0; }}
      }}
      @keyframes lampGlow {{
        0%, 100% {{ opacity: 0.86; }}
        50% {{ opacity: 1; }}
      }}
      @keyframes twinkleSoft {{
        0%, 100% {{ opacity: 0.25; }}
        50% {{ opacity: 0.98; }}
      }}
      @keyframes starShoot {{
        0%, 78% {{ transform: translate3d(0, 0, 0); opacity: 0; }}
        81% {{ opacity: 0.95; }}
        91% {{ transform: translate3d(-230px, 95px, 0); opacity: 0; }}
        100% {{ opacity: 0; }}
      }}
      @keyframes winBlink {{
        0%, 100% {{ opacity: 0.88; }}
        50% {{ opacity: 0.28; }}
      }}
      @keyframes rainTile {{
        from {{ transform: translate3d(0, 0, 0); }}
        to {{ transform: translate3d(0, 620px, 0); }}
      }}
      @keyframes scanSweep {{
        0% {{ transform: translate3d(0, 0, 0); opacity: 0; }}
        10% {{ opacity: 0.85; }}
        90% {{ opacity: 0.85; }}
        100% {{ transform: translate3d(0, 610px, 0); opacity: 0; }}
      }}
      @keyframes splashPop {{
        0%, 100% {{ transform: translate3d(0, 0, 0); opacity: 0.2; }}
        45% {{ transform: translate3d(0, -5px, 0); opacity: 0.85; }}
      }}
      @keyframes stormFlash {{
        0%, 72%, 78%, 100% {{ opacity: 0; }}
        74% {{ opacity: 0.22; }}
        75% {{ opacity: 0.06; }}
        76% {{ opacity: 0.16; }}
      }}
      @keyframes stormBolt {{
        0%, 73%, 77%, 100% {{ opacity: 0; }}
        74%, 76% {{ opacity: 0.95; }}
      }}
    </style>
  </defs>

{pixel_frame(2, 2, 1196, 608, 4, 2, bg_outer, border, bevel)}

  <!-- Native 1:1 HD Hi-Bit Pixel Scene (1200x612) + Dynamic Sky & Weather Engine -->
  <g clip-path="url(#hero-clip)">
    <image href="data:image/jpeg;base64,{scene_b64}" x="0" y="0" width="1200" height="612" preserveAspectRatio="xMidYMid slice"/>
{atmosphere_svg}
    <rect x="4" y="4" width="1192" height="604" fill="url(#left-scrim)"/>
  </g>

  <!-- Live Saigon Telemetry Pill + Dynamic Sky Phase Badge -->
  <g>
    <rect x="44" y="38" width="564" height="30" fill="#120d0b" opacity="0.72"/>
    <rect x="42" y="36" width="564" height="30" fill="#171312" opacity="0.92"/>
    <rect x="42" y="36" width="564" height="2" fill="#e06c3a"/>
    <rect x="42" y="64" width="564" height="2" fill="#4a3c34"/>
    <rect x="42" y="36" width="2" height="30" fill="#4a3c34"/>
    <rect x="604" y="36" width="2" height="30" fill="#4a3c34"/>
    <rect class="dot-pulse" x="54" y="47" width="8" height="8" fill="{sky['badge_col']}"/>
    <text x="70" y="55" font-family="{MONO_FONT}" font-size="11" font-weight="700" letter-spacing="0.2" fill="#f5efe4">{live_line}</text>
    <rect x="478" y="41" width="120" height="20" fill="{sky['badge_col']}" opacity="0.18"/>
    <text x="538" y="55" text-anchor="middle" font-family="{MONO_FONT}" font-size="10" font-weight="700" letter-spacing="0.5" fill="{sky['badge_col']}">{sky['badge_label']}</text>
  </g>

  <!-- 5x7 Pixel Title: PHAN CAO HUY -->
{title_pixels}
  <rect x="42" y="144" width="124" height="4" fill="#e06c3a"/>
  <rect x="172" y="144" width="42" height="4" fill="#f4b860"/>

  <!-- Role & Everyday Developer Tagline -->
  <text x="44" y="182" font-family="{MONO_FONT}" font-size="15.5" font-weight="700" fill="#120d0b">AI Engineer · LLMs, Computer Vision &amp; Edge AI</text>
  <text x="42" y="180" font-family="{MONO_FONT}" font-size="15.5" font-weight="700" fill="#f4b860">AI Engineer · LLMs, Computer Vision &amp; Edge AI</text>

  <text x="43" y="216" font-family="{SANS_FONT}" font-size="15" font-weight="600" fill="#120d0b">Turning AI research into software people actually run —</text>
  <text x="42" y="215" font-family="{SANS_FONT}" font-size="15" font-weight="600" fill="#f5efe4">Turning AI research into software people actually run —</text>

  <text x="43" y="240" font-family="{SANS_FONT}" font-size="15" font-weight="600" fill="#120d0b">from multimodal models &amp; web apps to edge hardware.</text>
  <text x="42" y="239" font-family="{SANS_FONT}" font-size="15" font-weight="600" fill="#e6dccf">from multimodal models &amp; web apps to edge hardware.</text>

  <!-- 2x2 Domain Chips -->
{chr(10).join(chip_elems)}

  <!-- Indie Title-Screen Explore Ribbon (Bottom-Left) -->
  <g>
    <rect x="44" y="546" width="234" height="32" fill="#120d0b" opacity="0.72"/>
    <rect x="42" y="544" width="234" height="32" fill="#171312" opacity="0.92"/>
    <rect x="42" y="544" width="234" height="2" fill="#e06c3a"/>
    <rect x="42" y="574" width="234" height="2" fill="#4a3c34"/>
    <rect x="42" y="544" width="2" height="32" fill="#4a3c34"/>
    <rect x="274" y="544" width="2" height="32" fill="#4a3c34"/>
    <rect x="52" y="555" width="8" height="10" fill="#e06c3a"/>
    <text x="68" y="564" font-family="{MONO_FONT}" font-size="11.5" font-weight="700" letter-spacing="0.6" fill="#f5efe4">PORTFOLIO · CH-PHAN.TECH</text>
    <rect class="cursor-blink" x="256" y="554" width="8" height="12" fill="#f4b860"/>
  </g>
</svg>
'''


def render_now_svg(
    theme: str,
    weather_text: str,
    weather_code: int,
    time_str: str,
    sky: dict,
    repo_val: str,
    repo_sub: str,
) -> str:
    is_dark = theme == "dark"
    if is_dark:
        bg = "#171312"
        header_bg = "#221b18"
        border = "#4a3c34"
        bevel = "#332924"
        ink = "#f5efe4"
        muted = "#b0a496"
        accent = "#e06c3a"
        amber = "#e8b054"
        sage = "#7fa676"
        cloud_col = "#d6cab8"
    else:
        bg = "#f5efe4"
        header_bg = "#ece3d3"
        border = "#5c4d42"
        bevel = "#ffffff"
        ink = "#1e1815"
        muted = "#63584f"
        accent = "#c85424"
        amber = "#c78826"
        sage = "#4f7348"
        cloud_col = "#8c7f72"

    weather_sprite = pick_weather_sprite(weather_code)
    sprite_cmap = {
        "A": amber,
        "Y": "#f7d894" if is_dark else "#e8b054",
        "C": cloud_col,
        "S": sage,
        "M": muted,
        "D": border,
        "G": sage,
        "O": "#5c2712",
        "T": accent,
        "K": "#241610",
    }

    wind_int = round(sky["wind"])
    cloud_pct = sky["cloud"]
    saigon_sub = f"{time_str} · Wind {wind_int}km/h · Cloud {cloud_pct}%"

    cols = [
        ("01", "SAIGON NOW", html.escape(weather_text), html.escape(saigon_sub), weather_sprite),
        ("02", "TINKERING", html.escape(repo_val), html.escape(repo_sub), LAPTOP_10),
        ("03", "DIRECTION", "Papers → Products", "LLMs, Vision &amp; Edge AI", SPARK_10),
        ("04", "OFF KEYBOARD", "Volleyball &amp; Hoops", "One Piece · Coffee", BALL_10),
    ]

    sprite_classes = ["now-wx", "now-lap", "now-spark", "now-ball"]
    col_elems = []
    for idx, (num, label, value, sub, sprite) in enumerate(cols):
        cx = idx * 300
        tx = cx + 22
        col_elems.append(f'    <g class="{sprite_classes[idx]}">')
        col_elems.extend(merge_row_rects(sprite, tx, 15, 2, sprite_cmap, "      "))
        col_elems.append("    </g>")
        col_elems.append(
            f'    <text x="{tx + 28}" y="29" font-family="{MONO_FONT}" font-size="11.5" font-weight="700" letter-spacing="0.6">'
            f'<tspan fill="{accent}">{num}</tspan>'
            f'<tspan dx="6" fill="{muted}">/ {label}</tspan>'
            f'</text>\n'
            f'    <text x="{tx}" y="69" font-family="{SANS_FONT}" font-size="21.5" font-weight="700" letter-spacing="-0.3" fill="{ink}">{value}</text>\n'
            f'    <text x="{tx}" y="95" font-family="{MONO_FONT}" font-size="11.5" font-weight="500" fill="{muted}">{sub}</text>'
        )

    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1200 118" width="100%" shape-rendering="crispEdges" role="img" aria-label="Life and Now Pixel Ledger">
  <defs>
    <style>
      .now-wx {{ animation: nowBob 2.8s ease-in-out infinite; }}
      .now-lap {{ animation: nowBlink 2.2s ease-in-out infinite; }}
      .now-spark {{ animation: nowSpark 2.4s ease-in-out infinite; }}
      .now-ball {{ animation: nowBounce 2.6s ease-in-out 0.6s infinite; }}
      @keyframes nowBob {{
        0%, 100% {{ transform: translate3d(0, 0, 0); }}
        50% {{ transform: translate3d(0, -1.5px, 0); }}
      }}
      @keyframes nowBlink {{
        0%, 100% {{ opacity: 1; }}
        50% {{ opacity: 0.62; }}
      }}
      @keyframes nowSpark {{
        0%, 100% {{ opacity: 1; transform: translate3d(0, 0, 0); }}
        50% {{ opacity: 0.62; transform: translate3d(0, -1.5px, 0); }}
      }}
      @keyframes nowBounce {{
        0%, 100% {{ transform: translate3d(0, 0, 0); }}
        50% {{ transform: translate3d(0, -2px, 0); }}
      }}
    </style>
  </defs>
{pixel_frame(2, 2, 1196, 114, 4, 2, bg, border, bevel)}
  <rect x="4" y="4" width="1192" height="36" fill="{header_bg}"/>
  <rect x="4" y="40" width="1192" height="2" fill="{border}"/>

  <rect x="299" y="4" width="2" height="110" fill="{border}"/>
  <rect x="599" y="4" width="2" height="110" fill="{border}"/>
  <rect x="899" y="4" width="2" height="110" fill="{border}"/>

{chr(10).join(col_elems)}
</svg>
'''


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--out-dir", default="dist")
    parser.add_argument(
        "--force-phase",
        choices=["auto", "dawn", "morning", "noon", "afternoon", "sunset", "night"],
        default="auto",
    )
    parser.add_argument("--force-scene", choices=["auto", "morning", "sunset", "night"], default="auto")
    parser.add_argument("--force-cloud", type=int, default=None)
    parser.add_argument("--force-wind", type=float, default=None)
    parser.add_argument("--force-rain", action="store_true")
    parser.add_argument("--force-storm", action="store_true")
    parser.add_argument("--force-code", type=int, default=None)
    parser.add_argument("--force-weather-label", default=None)
    args = parser.parse_args()

    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    weather = fetch_weather()
    if args.force_storm:
        weather["code"] = 95
        weather["text"] = args.force_weather_label or "26°C · Thunderstorm"
    elif args.force_rain:
        weather["code"] = 63
        weather["text"] = args.force_weather_label or "27°C · Rain"
    elif args.force_code is not None:
        weather["code"] = args.force_code
    elif args.force_cloud is not None:
        weather["code"] = 3 if args.force_cloud >= 70 else (2 if args.force_cloud >= 25 else 0)
    if args.force_weather_label and not (args.force_storm or args.force_rain):
        weather["text"] = args.force_weather_label

    _, time_str, _, ict_hour = get_ict_status()
    effective_phase = args.force_phase if args.force_phase != "auto" else args.force_scene
    sky = resolve_sky_state(
        ict_hour,
        weather,
        force_phase=effective_phase,
        force_cloud=args.force_cloud,
        force_wind=args.force_wind,
        force_rain=args.force_rain,
        force_storm=args.force_storm,
    )
    repo_val, repo_sub = fetch_latest_repo()

    outputs = {
        "hero-dark.svg": render_hero_svg("dark", sky, weather["text"], time_str),
        "hero-light.svg": render_hero_svg("light", sky, weather["text"], time_str),
        "now-dark.svg": render_now_svg("dark", weather["text"], weather["code"], time_str, sky, repo_val, repo_sub),
        "now-light.svg": render_now_svg("light", weather["text"], weather["code"], time_str, sky, repo_val, repo_sub),
    }
    for fname, svg_str in outputs.items():
        ET.fromstring(svg_str)
        (out_dir / fname).write_text(svg_str, encoding="utf-8", newline="\n")

    print(
        f"Updated Hero & Now SVGs in {out_dir}: phase='{sky['phase']}', scene='{sky['scene_key']}', "
        f"cloud={sky['cloud']}% ({sky['cloud_tier']}), wind={sky['wind']}km/h, "
        f"rain={sky['is_rain']}, storm={sky['is_storm']}, badge='{sky['badge_label']}'"
    )


if __name__ == "__main__":
    main()
