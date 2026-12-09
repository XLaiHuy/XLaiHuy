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
        bg_main = "#141210"
        line_col = "#2f2923"
        line_soft = "#26211c"
        ink_main = "#f2ede4"
        ink_muted = "#a69d90"
        accent = "#d96b38"
    else:
        bg_main = "#f7f4ee"
        line_col = "#dad2c5"
        line_soft = "#e5ded2"
        ink_main = "#181614"
        ink_muted = "#5c544b"
        accent = "#c25222"

    cols = [
        ("01", "SAIGON NOW", html.escape(weather_val), html.escape(time_sub)),
        ("02", "TINKERING WITH", html.escape(repo_val), html.escape(repo_sub)),
        ("03", "DIRECTION", "Papers → Products", "LLMs, Vision &amp; Edge AI"),
        ("04", "OFF KEYBOARD", "Volleyball &amp; Hoops", "One Piece · Late-night coffee"),
    ]

    col_elems = []
    for idx, (num, label, value, sub) in enumerate(cols):
        tx = idx * 300 + 26
        col_elems.append(
            f'    <text x="{tx}" y="30" font-family="{MONO_FONT}" font-size="10.5" font-weight="600" letter-spacing="0.9">'
            f'<tspan fill="{accent}">{num}</tspan>'
            f'<tspan dx="6" fill="{ink_muted}">/ {label}</tspan>'
            f'</text>\n'
            f'    <text x="{tx}" y="64" font-family="{SANS_FONT}" font-size="21" font-weight="700" letter-spacing="-0.3" fill="{ink_main}">{value}</text>\n'
            f'    <text x="{tx}" y="90" font-family="{SANS_FONT}" font-size="12" font-weight="500" fill="{ink_muted}">{sub}</text>'
        )

    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1200 112" width="100%" role="img" aria-label="Life and Now Editorial Ledger">
  <defs>
    <clipPath id="now-clip">
      <rect x="1" y="1" width="1198" height="110" rx="6"/>
    </clipPath>
  </defs>

  <g clip-path="url(#now-clip)">
    <rect x="1" y="1" width="1198" height="110" fill="{bg_main}"/>
    <line x1="300" y1="14" x2="300" y2="98" stroke="{line_soft}" stroke-width="1"/>
    <line x1="600" y1="14" x2="600" y2="98" stroke="{line_soft}" stroke-width="1"/>
    <line x1="900" y1="14" x2="900" y2="98" stroke="{line_soft}" stroke-width="1"/>
{chr(10).join(col_elems)}
  </g>

  <rect x="1" y="1" width="1198" height="110" rx="6" fill="none" stroke="{line_col}" stroke-width="1.25"/>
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
