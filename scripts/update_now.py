import argparse
import base64
import html
import json
import os
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCENES_DIR = ROOT / "assets" / "scenes"

MONO_FONT = "'JetBrains Mono', ui-monospace, SFMono-Regular, Menlo, Consolas, monospace"
SANS_FONT = "'Segoe UI', -apple-system, BlinkMacSystemFont, Roboto, Helvetica, Arial, sans-serif"

RAIN_CODES = {51, 53, 55, 56, 57, 61, 63, 65, 80, 81, 82, 95, 96, 99}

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
        "badge": "MORNING BREW",
        "badge_col": "#7fa676",
        "steam_x": 596,
        "steam_y": 420,
        "spire_x": 748,
        "spire_y": 11,
        "scrim_op_start": "0.86",
        "scrim_op_mid": "0.70",
        "scrim_op_tail": "0.26",
    },
    "sunset": {
        "file": "saigon-sunset.jpg",
        "badge": "GOLDEN HOUR",
        "badge_col": "#f4b860",
        "steam_x": 611,
        "steam_y": 417,
        "spire_x": 1045,
        "spire_y": 8,
        "scrim_op_start": "0.84",
        "scrim_op_mid": "0.66",
        "scrim_op_tail": "0.22",
    },
    "night": {
        "file": "saigon-night.jpg",
        "badge": "RAINY NIGHT",
        "badge_col": "#e06c3a",
        "steam_x": 1031,
        "steam_y": 452,
        "spire_x": 664,
        "spire_y": 120,
        "scrim_op_start": "0.76",
        "scrim_op_mid": "0.52",
        "scrim_op_tail": "0.14",
    },
}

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


def merge_row_rects(rows: list[str], ox: int, oy: int, px: int, color_map: dict[str, str], indent: str = "    ") -> list[str]:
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
                    f'{indent}<rect x="{ox + start * px}" y="{oy + r_idx * px}" width="{(c - start) * px}" height="{px}" fill="{color_map[ch]}"/>'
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


def fetch_weather():
    url = (
        "https://api.open-meteo.com/v1/forecast"
        "?latitude=10.8231&longitude=106.6297"
        "&current=temperature_2m,weather_code&timezone=Asia%2FHo_Chi_Minh"
    )
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "XLaiHuy-Profile-Bot"})
        with urllib.request.urlopen(req, timeout=10) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        cur = data["current"]
        temp = round(float(cur["temperature_2m"]))
        code = int(cur["weather_code"])
        label = WMO_LABELS.get(code, "Warm & Humid")
        return f"{temp}°C · {label}", code
    except Exception:
        return "Saigon · UTC+7", 2


def pick_weather_sprite(code: int) -> list[str]:
    if code in (0, 1):
        return SUN_10
    if code in (95, 96, 99):
        return STORM_10
    if code in RAIN_CODES:
        return RAIN_10
    return CLOUD_10


def get_ict_status():
    ict = timezone(timedelta(hours=7))
    now = datetime.now(ict)
    h = now.hour
    if 5 <= h <= 10:
        mood = "Morning coffee"
    elif 11 <= h <= 16:
        mood = "Building & tinkering"
    elif 17 <= h <= 20:
        mood = "Court time?"
    else:
        mood = "Late-night coding"
    time_str = now.strftime("%H:%M") + " ICT"
    return f"{time_str} · {mood}", time_str, mood, h


def choose_scene(ict_hour: int, weather_code: int, force_scene: str, force_rain: bool) -> tuple[str, bool]:
    is_rain = force_rain or (weather_code in RAIN_CODES)
    if force_scene != "auto":
        return force_scene, is_rain
    if is_rain or ict_hour >= 19 or ict_hour < 5:
        return "night", is_rain
    if 16 <= ict_hour <= 18:
        return "sunset", is_rain
    return "morning", is_rain


def fetch_latest_repo():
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
    p = SCENES_DIR / filename
    return base64.b64encode(p.read_bytes()).decode("ascii")


def render_hero_svg(
    theme: str,
    scene: str,
    is_rain: bool,
    weather_val: str,
    time_str: str,
) -> str:
    is_dark = theme == "dark"
    border = "#4a3c34" if is_dark else "#5c4d42"
    bevel = "#332924" if is_dark else "#ffffff"
    bg_outer = "#171312" if is_dark else "#f5efe4"

    meta = SCENE_META[scene]
    scene_b64 = load_scene_b64(meta["file"])
    badge_label = (
        "RAINY NIGHT"
        if (scene == "night" and is_rain)
        else ("RAINY SAIGON" if is_rain else ("SAIGON NIGHT" if scene == "night" else meta["badge"]))
    )
    badge_col = meta["badge_col"]

    sx = meta["steam_x"]
    sy = meta["steam_y"]
    bx = meta["spire_x"]
    by = meta["spire_y"]

    # Time-of-day atmospheric CSS animations (SVG-only @keyframes, GitHub safe)
    atmosphere_elems = []
    if is_rain:
        drops = [
            (46, -40, 14, 0.28, "r1"),
            (118, 80, 18, 0.34, "r2"),
            (184, 10, 12, 0.24, "r3"),
            (258, 150, 16, 0.32, "r1"),
            (334, 40, 14, 0.26, "r2"),
            (412, 190, 18, 0.30, "r3"),
            (498, 20, 14, 0.28, "r1"),
            (580, 120, 16, 0.24, "r2"),
            (668, 50, 14, 0.22, "r3"),
            (748, 160, 16, 0.26, "r1"),
            (830, 30, 12, 0.24, "r2"),
            (920, 110, 16, 0.22, "r3"),
            (1010, 70, 14, 0.20, "r1"),
        ]
        rain_lines = "\n".join(
            f'      <rect class="{cls}" x="{dx}" y="{dy}" width="2" height="{dh}" fill="#dce6f2" opacity="{op}"/>'
            for dx, dy, dh, op, cls in drops
        )
        atmosphere_elems.append(f'    <g transform="rotate(13 600 306)">\n{rain_lines}\n    </g>')
    elif scene == "morning":
        atmosphere_elems.append('''    <g class="cloud-a" opacity="0.34">
      <rect x="598" y="64" width="28" height="4" fill="#fffdf8"/>
      <rect x="590" y="68" width="44" height="4" fill="#fffdf8"/>
      <rect x="594" y="72" width="36" height="4" fill="#f5efe4"/>
    </g>
    <g class="cloud-b" opacity="0.28">
      <rect x="942" y="88" width="24" height="4" fill="#fffdf8"/>
      <rect x="934" y="92" width="40" height="4" fill="#fffdf8"/>
      <rect x="938" y="96" width="30" height="4" fill="#f5efe4"/>
    </g>
    <g>
      <rect class="mote-a" x="596" y="318" width="3" height="3" fill="#f7d894"/>
      <rect class="mote-b" x="668" y="294" width="3" height="3" fill="#fff3dc"/>
      <rect class="mote-a" x="762" y="346" width="3" height="3" fill="#f7d894"/>
      <rect class="mote-b" x="844" y="312" width="3" height="3" fill="#f4b860"/>
      <rect class="mote-a" x="936" y="356" width="3" height="3" fill="#f7d894"/>
      <rect class="mote-b" x="1042" y="328" width="3" height="3" fill="#fff3dc"/>
    </g>''')
    elif scene == "sunset":
        atmosphere_elems.append('''    <g>
      <rect class="mote-a" x="608" y="310" width="3" height="3" fill="#f4b860"/>
      <rect class="mote-b" x="720" y="338" width="3" height="3" fill="#f7d894"/>
      <rect class="mote-a" x="850" y="298" width="3" height="3" fill="#e06c3a"/>
      <rect class="mote-b" x="980" y="326" width="3" height="3" fill="#f4b860"/>
      <rect class="win-a" x="742" y="196" width="4" height="4" fill="#f7d894"/>
      <rect class="win-b" x="752" y="224" width="4" height="4" fill="#f4b860"/>
      <rect class="win-a" x="886" y="182" width="4" height="4" fill="#f7d894"/>
      <rect class="win-b" x="902" y="210" width="4" height="4" fill="#f4b860"/>
      <rect class="win-a" x="1042" y="168" width="4" height="4" fill="#f7d894"/>
      <rect class="win-b" x="1050" y="204" width="4" height="4" fill="#f4b860"/>
    </g>''')
    else:
        atmosphere_elems.append('''    <g>
      <rect class="star-a" x="592" y="48" width="3" height="3" fill="#f7d894"/>
      <rect class="star-b" x="646" y="76" width="3" height="3" fill="#dce6f2"/>
      <rect class="star-a" x="714" y="38" width="3" height="3" fill="#fff3dc"/>
      <rect class="star-b" x="788" y="64" width="3" height="3" fill="#f7d894"/>
      <rect class="star-a" x="862" y="42" width="3" height="3" fill="#dce6f2"/>
      <rect class="star-b" x="944" y="72" width="3" height="3" fill="#fff3dc"/>
      <rect class="star-a" x="1028" y="46" width="3" height="3" fill="#f7d894"/>
      <rect class="star-b" x="1104" y="84" width="3" height="3" fill="#dce6f2"/>
      <rect class="win-a" x="660" y="218" width="4" height="4" fill="#f7d894"/>
      <rect class="win-b" x="670" y="246" width="4" height="4" fill="#f4b860"/>
      <rect class="win-a" x="794" y="230" width="4" height="4" fill="#f7d894"/>
      <rect class="win-b" x="872" y="206" width="4" height="4" fill="#f4b860"/>
      <rect class="win-a" x="954" y="236" width="4" height="4" fill="#f7d894"/>
      <rect class="win-b" x="1086" y="220" width="4" height="4" fill="#f4b860"/>
    </g>''')

    rain_block = "\n".join(atmosphere_elems)

    # Coffee phin steam puffs centered above each scene's phin cup
    steam_block = f'''    <g>
      <rect class="steam-a" x="{sx - 4}" y="{sy}" width="4" height="4" fill="#f5efe4"/>
      <rect class="steam-a" x="{sx}" y="{sy - 6}" width="4" height="4" fill="#e8ddd0"/>
      <rect class="steam-b" x="{sx + 2}" y="{sy - 4}" width="4" height="4" fill="#f5efe4"/>
      <rect class="steam-b" x="{sx - 2}" y="{sy - 10}" width="4" height="4" fill="#e8ddd0"/>
      <rect class="steam-c" x="{sx - 1}" y="{sy - 8}" width="4" height="4" fill="#f5efe4"/>
    </g>'''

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
    live_line = html.escape(f"SAIGON · {weather_val} · {time_str}")

    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1200 612" width="100%" shape-rendering="crispEdges" role="img" aria-label="Phan Cao Huy — Saigon Rooftop Hi-Bit Panorama">
  <defs>
    <clipPath id="hero-clip">
      <rect x="4" y="4" width="1192" height="604"/>
    </clipPath>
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
      .steam-a {{ animation: steamUp 3.2s steps(6) infinite; }}
      .steam-b {{ animation: steamUp 3.2s steps(6) 1.0s infinite; }}
      .steam-c {{ animation: steamUp 3.2s steps(6) 2.1s infinite; }}
      .r1 {{ animation: rainA 1.1s linear infinite; }}
      .r2 {{ animation: rainB 1.3s linear infinite; }}
      .r3 {{ animation: rainC 0.95s linear infinite; }}
      .cloud-a {{ animation: cloudDriftA 22s linear infinite; }}
      .cloud-b {{ animation: cloudDriftB 28s linear infinite; }}
      .mote-a {{ animation: moteFloat 4.8s steps(6) infinite; }}
      .mote-b {{ animation: moteFloat 5.6s steps(6) 1.8s infinite; }}
      .star-a {{ animation: twinkleSoft 2.4s steps(2) infinite; }}
      .star-b {{ animation: twinkleSoft 3.1s steps(2) 1.1s infinite; }}
      .win-a {{ animation: winBlink 3.4s steps(2) infinite; }}
      .win-b {{ animation: winBlink 4.2s steps(2) 1.4s infinite; }}
      @keyframes cloudDriftA {{
        0% {{ transform: translateX(-18px); }}
        50% {{ transform: translateX(26px); }}
        100% {{ transform: translateX(-18px); }}
      }}
      @keyframes cloudDriftB {{
        0% {{ transform: translateX(20px); }}
        50% {{ transform: translateX(-24px); }}
        100% {{ transform: translateX(20px); }}
      }}
      @keyframes moteFloat {{
        0%, 100% {{ transform: translateY(0px); opacity: 0.25; }}
        50% {{ transform: translateY(-10px); opacity: 0.85; }}
      }}
      @keyframes twinkleSoft {{
        0%, 100% {{ opacity: 0.25; }}
        50% {{ opacity: 0.95; }}
      }}
      @keyframes winBlink {{
        0%, 60% {{ opacity: 0.85; }}
        61%, 100% {{ opacity: 0.22; }}
      }}
      @keyframes stepPulse {{
        0%, 54% {{ opacity: 1; }}
        55%, 100% {{ opacity: 0.25; }}
      }}
      @keyframes stepBeacon {{
        0%, 30% {{ opacity: 1; }}
        31%, 100% {{ opacity: 0.1; }}
      }}
      @keyframes steamUp {{
        0% {{ transform: translateY(0px); opacity: 0; }}
        25% {{ opacity: 0.65; }}
        75% {{ opacity: 0.35; }}
        100% {{ transform: translateY(-28px); opacity: 0; }}
      }}
      @keyframes rainA {{
        0% {{ transform: translateY(-60px); }}
        100% {{ transform: translateY(420px); }}
      }}
      @keyframes rainB {{
        0% {{ transform: translateY(-100px); }}
        100% {{ transform: translateY(390px); }}
      }}
      @keyframes rainC {{
        0% {{ transform: translateY(-40px); }}
        100% {{ transform: translateY(440px); }}
      }}
    </style>
  </defs>

{pixel_frame(2, 2, 1196, 608, 4, 2, bg_outer, border, bevel)}

  <!-- Native 1:1 HD Hi-Bit Pixel Scene (1200x612) + Time-of-Day Animated Atmosphere -->
  <g clip-path="url(#hero-clip)">
    <image href="data:image/jpeg;base64,{scene_b64}" x="0" y="0" width="1200" height="612" preserveAspectRatio="xMidYMid slice"/>
{rain_block}
{steam_block}
    <rect class="beacon-blink" x="{bx}" y="{by}" width="3" height="3" fill="#ff5a36"/>
    <rect x="4" y="4" width="1192" height="604" fill="url(#left-scrim)"/>
  </g>

  <!-- Live Saigon Status Pill -->
  <g>
    <rect x="44" y="38" width="500" height="30" fill="#120d0b" opacity="0.72"/>
    <rect x="42" y="36" width="500" height="30" fill="#171312" opacity="0.92"/>
    <rect x="42" y="36" width="500" height="2" fill="#e06c3a"/>
    <rect x="42" y="64" width="500" height="2" fill="#4a3c34"/>
    <rect x="42" y="36" width="2" height="30" fill="#4a3c34"/>
    <rect x="540" y="36" width="2" height="30" fill="#4a3c34"/>
    <rect class="dot-pulse" x="54" y="47" width="8" height="8" fill="{badge_col}"/>
    <text x="70" y="55" font-family="{MONO_FONT}" font-size="11" font-weight="700" letter-spacing="0.2" fill="#f5efe4">{live_line}</text>
    <rect x="426" y="41" width="106" height="20" fill="{badge_col}" opacity="0.18"/>
    <text x="479" y="55" text-anchor="middle" font-family="{MONO_FONT}" font-size="10.5" font-weight="700" letter-spacing="0.6" fill="{badge_col}">{badge_label}</text>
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


def render_now_svg(theme: str, weather_val: str, weather_code: int, time_sub: str, repo_val: str, repo_sub: str) -> str:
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

    cols = [
        ("01", "SAIGON NOW", html.escape(weather_val), html.escape(time_sub), weather_sprite),
        ("02", "TINKERING", html.escape(repo_val), html.escape(repo_sub), LAPTOP_10),
        ("03", "DIRECTION", "Papers → Products", "LLMs, Vision &amp; Edge AI", SPARK_10),
        ("04", "OFF KEYBOARD", "Volleyball &amp; Hoops", "One Piece · Coffee", BALL_10),
    ]

    col_elems = []
    for idx, (num, label, value, sub, sprite) in enumerate(cols):
        cx = idx * 300
        tx = cx + 22
        col_elems.extend(merge_row_rects(sprite, tx, 15, 2, sprite_cmap, "    "))
        col_elems.append(
            f'    <text x="{tx + 28}" y="29" font-family="{MONO_FONT}" font-size="11.5" font-weight="700" letter-spacing="0.6">'
            f'<tspan fill="{accent}">{num}</tspan>'
            f'<tspan dx="6" fill="{muted}">/ {label}</tspan>'
            f'</text>\n'
            f'    <text x="{tx}" y="69" font-family="{SANS_FONT}" font-size="21.5" font-weight="700" letter-spacing="-0.3" fill="{ink}">{value}</text>\n'
            f'    <text x="{tx}" y="95" font-family="{MONO_FONT}" font-size="11.5" font-weight="500" fill="{muted}">{sub}</text>'
        )

    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1200 118" width="100%" shape-rendering="crispEdges" role="img" aria-label="Life and Now Pixel Ledger">
{pixel_frame(2, 2, 1196, 114, 4, 2, bg, border, bevel)}
  <rect x="4" y="4" width="1192" height="36" fill="{header_bg}"/>
  <rect x="4" y="40" width="1192" height="2" fill="{border}"/>

  <!-- 2px Pixel Column Dividers -->
  <rect x="299" y="4" width="2" height="110" fill="{border}"/>
  <rect x="599" y="4" width="2" height="110" fill="{border}"/>
  <rect x="899" y="4" width="2" height="110" fill="{border}"/>

{chr(10).join(col_elems)}
</svg>
'''


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--out-dir", default="dist")
    parser.add_argument("--force-scene", choices=["auto", "morning", "sunset", "night"], default="auto")
    parser.add_argument("--force-rain", action="store_true")
    args = parser.parse_args()

    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    weather_val, weather_code = fetch_weather()
    time_sub, time_str, _mood, ict_hour = get_ict_status()
    scene, is_rain = choose_scene(ict_hour, weather_code, args.force_scene, args.force_rain)
    repo_val, repo_sub = fetch_latest_repo()

    (out_dir / "hero-dark.svg").write_text(
        render_hero_svg("dark", scene, is_rain, weather_val, time_str),
        encoding="utf-8",
        newline="\n",
    )
    (out_dir / "hero-light.svg").write_text(
        render_hero_svg("light", scene, is_rain, weather_val, time_str),
        encoding="utf-8",
        newline="\n",
    )
    (out_dir / "now-dark.svg").write_text(
        render_now_svg("dark", weather_val, weather_code, time_sub, repo_val, repo_sub),
        encoding="utf-8",
        newline="\n",
    )
    (out_dir / "now-light.svg").write_text(
        render_now_svg("light", weather_val, weather_code, time_sub, repo_val, repo_sub),
        encoding="utf-8",
        newline="\n",
    )
    print(
        f"Updated Hero & Now SVGs in {out_dir}: scene='{scene}' (rain={is_rain}), "
        f"weather='{weather_val}' (code={weather_code}), time='{time_sub}', repo='{repo_val}'"
    )


if __name__ == "__main__":
    main()
