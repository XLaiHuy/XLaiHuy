import argparse
import html
import json
import os
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path

MONO_FONT = "'JetBrains Mono', ui-monospace, SFMono-Regular, Menlo, Consolas, monospace"
SANS_FONT = "'Segoe UI', -apple-system, BlinkMacSystemFont, Roboto, Helvetica, Arial, sans-serif"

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
    if code in (51, 53, 55, 56, 57, 61, 63, 65, 80, 81, 82):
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
    return f"{now.strftime('%H:%M')} ICT · {mood}"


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
            if r.get("fork"):
                continue
            name = (r.get("name") or "").strip()
            if not name or name.lower() == "xlaihuy":
                continue
            display_overrides = {"porfolio": "Portfolio"}
            name = display_overrides.get(name.lower(), name)
            if len(name) > 17:
                name = name[:16] + "…"
            lang = (r.get("language") or "Code").strip()
            return name, f"{lang} · Recently active"
    except Exception:
        pass
    return "Side Projects", "Python & TypeScript"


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
            f'    <text x="{tx + 28}" y="29" font-family="{MONO_FONT}" font-size="10.5" font-weight="700" letter-spacing="0.8">'
            f'<tspan fill="{accent}">{num}</tspan>'
            f'<tspan dx="6" fill="{muted}">/ {label}</tspan>'
            f'</text>\n'
            f'    <text x="{tx}" y="68" font-family="{SANS_FONT}" font-size="20.5" font-weight="700" letter-spacing="-0.3" fill="{ink}">{value}</text>\n'
            f'    <text x="{tx}" y="94" font-family="{MONO_FONT}" font-size="11" font-weight="500" fill="{muted}">{sub}</text>'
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
    args = parser.parse_args()

    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    weather_val, weather_code = fetch_weather()
    time_sub = get_ict_status()
    repo_val, repo_sub = fetch_latest_repo()

    (out_dir / "now-dark.svg").write_text(
        render_now_svg("dark", weather_val, weather_code, time_sub, repo_val, repo_sub),
        encoding="utf-8",
    )
    (out_dir / "now-light.svg").write_text(
        render_now_svg("light", weather_val, weather_code, time_sub, repo_val, repo_sub),
        encoding="utf-8",
    )
    print(f"Updated Pixel Life & Now SVGs in {out_dir}: weather='{weather_val}' (code={weather_code}), time='{time_sub}', repo='{repo_val}'")


if __name__ == "__main__":
    main()
