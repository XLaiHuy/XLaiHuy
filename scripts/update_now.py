import argparse
import html
import json
import os
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path

SANS_FONT = "'Segoe UI', -apple-system, BlinkMacSystemFont, Roboto, Helvetica, Arial, sans-serif"
MONO_FONT = "'JetBrains Mono', ui-monospace, SFMono-Regular, Menlo, Consolas, monospace"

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
        return f"{temp}°C · {label}"
    except Exception:
        return "Saigon · UTC+7"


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


def render_now_svg(theme: str, weather_val: str, time_sub: str, repo_val: str, repo_sub: str) -> str:
    is_dark = theme == "dark"
    if is_dark:
        card_fill, card_stroke = "#0d0e3b", "#23266a"
        val_color, sub_color = "#eef2fb", "#a4aecb"
        accents = ["#38bdf8", "#818cf8", "#0ea5e9", "#3e9bdc"]
        eyebrow_colors = ["#7dd3fc", "#a5b4fc", "#7dd3fc", "#7cbdea"]
    else:
        card_fill, card_stroke = "#ffffff", "#d1dfee"
        val_color, sub_color = "#0b0c2b", "#475375"
        accents = ["#0a70b8", "#6366f1", "#0284c7", "#1a82c8"]
        eyebrow_colors = ["#0a5a96", "#4338ca", "#0369a1", "#0d4a7a"]

    cards = [
        ("SAIGON NOW", html.escape(weather_val), html.escape(time_sub)),
        ("TINKERING WITH", html.escape(repo_val), html.escape(repo_sub)),
        ("DIRECTION", "Papers → Products", "LLMs, Vision &amp; Edge AI"),
        ("OFF THE KEYBOARD", "Volleyball &amp; Hoops", "One Piece · Late-night coffee"),
    ]

    xs = [0, 306, 612, 918]
    card_elems = []
    for idx, (eyebrow, value, sub) in enumerate(cards):
        x = xs[idx]
        tx = x + 22
        card_elems.append(
            f'  <rect x="{x}" y="4" width="282" height="108" rx="14" fill="{card_fill}" stroke="{card_stroke}" stroke-width="1.25"/>\n'
            f'  <rect x="{tx}" y="4" width="52" height="3" rx="1.5" fill="{accents[idx]}"/>\n'
            f'  <text x="{tx}" y="32" font-family="{MONO_FONT}" font-size="10.5" font-weight="600" letter-spacing="0.9" fill="{eyebrow_colors[idx]}">{eyebrow}</text>\n'
            f'  <text x="{tx}" y="66" font-family="{SANS_FONT}" font-size="22" font-weight="800" letter-spacing="-0.3" fill="{val_color}">{value}</text>\n'
            f'  <text x="{tx}" y="92" font-family="{SANS_FONT}" font-size="12" font-weight="500" fill="{sub_color}">{sub}</text>'
        )

    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1200 116" width="100%" role="img" aria-label="Life and Now Status Cards">
{chr(10).join(card_elems)}
</svg>
'''


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--out-dir", default="dist")
    args = parser.parse_args()

    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    weather_val = fetch_weather()
    time_sub = get_ict_status()
    repo_val, repo_sub = fetch_latest_repo()

    (out_dir / "now-dark.svg").write_text(
        render_now_svg("dark", weather_val, time_sub, repo_val, repo_sub),
        encoding="utf-8",
    )
    (out_dir / "now-light.svg").write_text(
        render_now_svg("light", weather_val, time_sub, repo_val, repo_sub),
        encoding="utf-8",
    )
    print(f"Updated Life & Now SVGs in {out_dir}: weather='{weather_val}', time='{time_sub}', repo='{repo_val}'")


if __name__ == "__main__":
    main()
