import argparse
import html
import json
import math
import os
import urllib.request
from datetime import datetime
from pathlib import Path

SANS_FONT = "'Segoe UI', -apple-system, BlinkMacSystemFont, Roboto, Helvetica, Arial, sans-serif"
MONO_FONT = "'JetBrains Mono', ui-monospace, SFMono-Regular, Menlo, Consolas, monospace"

GRAPHQL_QUERY = """
query($login: String!) {
  user(login: $login) {
    contributionsCollection {
      contributionCalendar {
        totalContributions
        weeks {
          firstDay
          contributionDays {
            contributionCount
          }
        }
      }
    }
  }
}
"""


def fetch_calendar_weeks(login: str = "XLaiHuy"):
    token = os.environ.get("GITHUB_TOKEN", "").strip()
    if not token:
        raise RuntimeError("GITHUB_TOKEN environment variable is required for GitHub GraphQL API.")

    payload = json.dumps({"query": GRAPHQL_QUERY, "variables": {"login": login}}).encode("utf-8")
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=payload,
        headers={
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
            "Accept": "application/vnd.github+json",
            "User-Agent": "XLaiHuy-Activity-Wave",
        },
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=15) as resp:
        data = json.loads(resp.read().decode("utf-8"))

    if "errors" in data:
        raise RuntimeError(f"GraphQL error: {data['errors']}")

    cal = data["data"]["user"]["contributionsCollection"]["contributionCalendar"]
    weeks = cal["weeks"][-16:]
    series = [
        {
            "week": w["firstDay"],
            "sum": sum(int(d["contributionCount"]) for d in w["contributionDays"]),
        }
        for w in weeks
    ]
    return series


def monotone_cubic_path(points, plot_top: float, plot_bottom: float) -> str:
    n = len(points)
    if n == 0:
        return ""
    if n == 1:
        return f"M {points[0][0]:.1f},{points[0][1]:.1f}"

    xs = [p[0] for p in points]
    ys = [p[1] for p in points]

    deltas = [(ys[i + 1] - ys[i]) / (xs[i + 1] - xs[i]) for i in range(n - 1)]
    m = [0.0] * n
    m[0] = deltas[0]
    m[-1] = deltas[-1]
    for i in range(1, n - 1):
        if deltas[i - 1] * deltas[i] <= 0:
            m[i] = 0.0
        else:
            m[i] = 0.5 * (deltas[i - 1] + deltas[i])

    for i in range(n - 1):
        d = deltas[i]
        if abs(d) < 1e-9:
            m[i] = 0.0
            m[i + 1] = 0.0
        else:
            a = m[i] / d
            b = m[i + 1] / d
            sq = a * a + b * b
            if sq > 9.0:
                tau = 3.0 / math.sqrt(sq)
                m[i] = tau * a * d
                m[i + 1] = tau * b * d

    def clamp_y(val: float) -> float:
        return max(plot_top, min(plot_bottom, val))

    parts = [f"M {xs[0]:.1f},{ys[0]:.1f}"]
    for i in range(n - 1):
        dx = (xs[i + 1] - xs[i]) / 3.0
        cx1 = xs[i] + dx
        cy1 = clamp_y(ys[i] + m[i] * dx)
        cx2 = xs[i + 1] - dx
        cy2 = clamp_y(ys[i + 1] - m[i + 1] * dx)
        parts.append(f"C {cx1:.1f},{cy1:.1f} {cx2:.1f},{cy2:.1f} {xs[i + 1]:.1f},{ys[i + 1]:.1f}")
    return " ".join(parts)


def render_wave_svg(theme: str, series: list) -> str:
    is_dark = theme == "dark"
    if is_dark:
        bg_stops = ("#05051f", "#080830")
        card_stroke = "#23266a"
        grid_dots = "rgba(56,189,248,0.065)"
        hairline_a, hairline_b = "#38bdf8", "#818cf8"
        eyebrow_color = "#7dd3fc"
        pill_fill, pill_stroke, pill_text = "#142258", "rgba(56,189,248,0.34)", "#bae6fd"
        grid_line = "rgba(164,174,203,0.16)"
        axis_text = "#7c88ab"
        wave_a, wave_b = "#38bdf8", "#818cf8"
        area_top, area_mid = ("#38bdf8", "0.34"), ("#6366f1", "0.10")
        glow_stroke = "rgba(56,189,248,0.16)"
        dot_fill, dot_ring = "#eef2fb", "#38bdf8"
        beacon_color = "#38bdf8"
        pulse_color = "#e0f2fe"
    else:
        bg_stops = ("#eef4fb", "#e6eff9")
        card_stroke = "#c7daf0"
        grid_dots = "rgba(10,112,184,0.06)"
        hairline_a, hairline_b = "#0a70b8", "#6366f1"
        eyebrow_color = "#0a5a96"
        pill_fill, pill_stroke, pill_text = "#dff0fc", "#b3d9f4", "#0a5a96"
        grid_line = "rgba(71,83,117,0.16)"
        axis_text = "#5b6789"
        wave_a, wave_b = "#0a70b8", "#4f46e5"
        area_top, area_mid = ("#0a70b8", "0.24"), ("#6366f1", "0.07")
        glow_stroke = "rgba(10,112,184,0.14)"
        dot_fill, dot_ring = "#ffffff", "#0a70b8"
        beacon_color = "#0a70b8"
        pulse_color = "#38bdf8"

    plot_left, plot_right = 54.0, 1152.0
    plot_top, plot_bottom = 64.0, 166.0
    plot_w = plot_right - plot_left
    plot_h = plot_bottom - plot_top

    total_16w = sum(item["sum"] for item in series)
    raw_max = max((item["sum"] for item in series), default=0)
    y_max = max(4, int(math.ceil(max(raw_max, 4) / 2.0) * 2))
    y_mid = y_max // 2

    n = len(series)
    points = []
    for i, item in enumerate(series):
        x = plot_left + (i / max(1, n - 1)) * plot_w
        y = plot_bottom - (item["sum"] / y_max) * plot_h
        points.append((round(x, 1), round(y, 1)))

    wave_d = monotone_cubic_path(points, plot_top, plot_bottom)
    area_d = f"{wave_d} L {points[-1][0]:.1f},{plot_bottom:.1f} L {points[0][0]:.1f},{plot_bottom:.1f} Z"

    # Horizontal grid lines & y-axis labels
    y_mid_px = round(plot_bottom - 0.5 * plot_h, 1)
    grid_elems = [
        f'    <line x1="{plot_left}" y1="{plot_top}" x2="{plot_right}" y2="{plot_top}" stroke="{grid_line}" stroke-width="1" stroke-dasharray="4 5"/>',
        f'    <line x1="{plot_left}" y1="{y_mid_px}" x2="{plot_right}" y2="{y_mid_px}" stroke="{grid_line}" stroke-width="1" stroke-dasharray="4 5"/>',
        f'    <line x1="{plot_left}" y1="{plot_bottom}" x2="{plot_right}" y2="{plot_bottom}" stroke="{grid_line}" stroke-width="1"/>',
        f'    <text x="42" y="{plot_top + 4}" text-anchor="end" font-family="{MONO_FONT}" font-size="10" fill="{axis_text}">{y_max}</text>',
        f'    <text x="42" y="{y_mid_px + 4}" text-anchor="end" font-family="{MONO_FONT}" font-size="10" fill="{axis_text}">{y_mid}</text>',
        f'    <text x="42" y="{plot_bottom + 4}" text-anchor="end" font-family="{MONO_FONT}" font-size="10" fill="{axis_text}">0</text>',
    ]

    # X-axis clean month labels
    month_elems = []
    last_month = None
    last_x = -999.0
    for i, item in enumerate(series):
        dt = datetime.strptime(item["week"], "%Y-%m-%d")
        m_label = dt.strftime("%b")
        x = points[i][0]
        if m_label != last_month and (x - last_x) >= 68:
            anchor = "start" if i == 0 else ("end" if i == n - 1 else "middle")
            month_elems.append(
                f'    <text x="{x}" y="188" text-anchor="{anchor}" font-family="{MONO_FONT}" font-size="10.5" font-weight="600" fill="{axis_text}">{html.escape(m_label)}</text>'
            )
            last_month = m_label
            last_x = x

    # Data dots (non-zero weeks + pulsing beacon on latest week)
    dot_elems = []
    for i, (x, y) in enumerate(points):
        cnt = series[i]["sum"]
        if i == n - 1:
            dot_elems.append(f'    <circle class="beacon-ring" cx="{x}" cy="{y}" r="10" fill="{beacon_color}" opacity="0.28"/>')
            dot_elems.append(f'    <circle cx="{x}" cy="{y}" r="4.5" fill="{dot_fill}" stroke="{dot_ring}" stroke-width="2.2"/>')
        elif cnt > 0:
            dot_elems.append(f'    <circle cx="{x}" cy="{y}" r="3.2" fill="{dot_fill}" stroke="{dot_ring}" stroke-width="1.6"/>')

    badge_text = html.escape(f"{total_16w} CONTRIBUTIONS · WEEKLY PULSE")

    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1200 210" width="100%" role="img" aria-label="16-Week Contribution Activity Wave">
  <defs>
    <clipPath id="wave-clip">
      <rect x="1" y="1" width="1198" height="208" rx="16"/>
    </clipPath>
    <linearGradient id="wave-bg" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="{bg_stops[0]}"/>
      <stop offset="100%" stop-color="{bg_stops[1]}"/>
    </linearGradient>
    <linearGradient id="wave-hairline" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="{hairline_a}" stop-opacity="0.95"/>
      <stop offset="50%" stop-color="{hairline_b}" stop-opacity="0.75"/>
      <stop offset="100%" stop-color="{hairline_b}" stop-opacity="0"/>
    </linearGradient>
    <pattern id="wave-dots" width="24" height="24" patternUnits="userSpaceOnUse">
      <circle cx="1.5" cy="1.5" r="1.05" fill="{grid_dots}"/>
    </pattern>
    <linearGradient id="wave-stroke" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="{wave_a}"/>
      <stop offset="100%" stop-color="{wave_b}"/>
    </linearGradient>
    <linearGradient id="wave-area" x1="0%" y1="0%" x2="0%" y2="100%">
      <stop offset="0%" stop-color="{area_top[0]}" stop-opacity="{area_top[1]}"/>
      <stop offset="58%" stop-color="{area_mid[0]}" stop-opacity="{area_mid[1]}"/>
      <stop offset="100%" stop-color="{area_mid[0]}" stop-opacity="0"/>
    </linearGradient>
    <style>
      .beacon-ring {{
        transform-box: fill-box;
        transform-origin: center;
        animation: beaconPulse 2.6s ease-out infinite;
      }}
      .wave-light {{
        animation: wavePulseFlow 3.2s linear infinite;
      }}
      @keyframes beaconPulse {{
        0% {{ transform: scale(0.75); opacity: 0.65; }}
        75% {{ transform: scale(1.65); opacity: 0; }}
        100% {{ transform: scale(1.65); opacity: 0; }}
      }}
      @keyframes wavePulseFlow {{
        from {{ stroke-dashoffset: 316; }}
        to {{ stroke-dashoffset: 0; }}
      }}
    </style>
  </defs>

  <g clip-path="url(#wave-clip)">
    <rect x="1" y="1" width="1198" height="208" rx="16" fill="url(#wave-bg)"/>
    <rect x="1" y="1" width="1198" height="208" fill="url(#wave-dots)"/>
    <rect x="28" y="1" width="420" height="2.5" fill="url(#wave-hairline)"/>

    <!-- Header -->
    <text x="32" y="34" font-family="{MONO_FONT}" font-size="11.5" font-weight="700" letter-spacing="1.0" fill="{eyebrow_color}">ACTIVITY WAVE · LAST 16 WEEKS</text>
    <rect x="858" y="16" width="310" height="26" rx="13" fill="{pill_fill}" stroke="{pill_stroke}" stroke-width="1"/>
    <text x="1013" y="33" text-anchor="middle" font-family="{MONO_FONT}" font-size="10.5" font-weight="600" letter-spacing="0.6" fill="{pill_text}">{badge_text}</text>

    <!-- Grid & Axis -->
{chr(10).join(grid_elems)}
{chr(10).join(month_elems)}

    <!-- Clamped Smooth Area & Waveform -->
    <path d="{area_d}" fill="url(#wave-area)"/>
    <path d="{wave_d}" fill="none" stroke="{glow_stroke}" stroke-width="6" stroke-linecap="round"/>
    <path d="{wave_d}" fill="none" stroke="url(#wave-stroke)" stroke-width="2.5" stroke-linecap="round"/>
    <path d="{wave_d}" class="wave-light" fill="none" stroke="{pulse_color}" stroke-width="3" stroke-dasharray="56 260" stroke-linecap="round" opacity="0.9"/>

    <!-- Week Nodes -->
{chr(10).join(dot_elems)}
  </g>

  <rect x="1" y="1" width="1198" height="208" rx="16" fill="none" stroke="{card_stroke}" stroke-width="1.5"/>
</svg>
'''


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--out-dir", default="dist")
    parser.add_argument("--data-json", default="")
    args = parser.parse_args()

    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    if args.data_json:
        series = json.loads(Path(args.data_json).read_text(encoding="utf-8"))
    else:
        series = fetch_calendar_weeks("XLaiHuy")

    (out_dir / "activity-wave-dark.svg").write_text(render_wave_svg("dark", series), encoding="utf-8")
    (out_dir / "activity-wave-light.svg").write_text(render_wave_svg("light", series), encoding="utf-8")
    print(f"Generated Activity Wave SVGs in {out_dir} ({len(series)} weeks, {sum(s['sum'] for s in series)} total)")


if __name__ == "__main__":
    main()
