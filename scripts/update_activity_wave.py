import argparse
import html
import json
import math
import os
import urllib.request
from datetime import datetime
from pathlib import Path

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
            "User-Agent": "XLaiHuy-Activity-Skyline",
        },
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=15) as resp:
        data = json.loads(resp.read().decode("utf-8"))

    if "errors" in data:
        raise RuntimeError(f"GraphQL error: {data['errors']}")

    cal = data["data"]["user"]["contributionsCollection"]["contributionCalendar"]
    weeks = cal["weeks"][-16:]
    return [
        {
            "week": w["firstDay"],
            "sum": sum(int(d["contributionCount"]) for d in w["contributionDays"]),
        }
        for w in weeks
    ]


def render_wave_svg(theme: str, series: list) -> str:
    is_dark = theme == "dark"
    if is_dark:
        bg = "#171312"
        header_bg = "#221b18"
        border = "#4a3c34"
        bevel = "#332924"
        axis_text = "#b0a496"
        grid_line = "#2c241f"
        empty_brick = "#29211d"
        tier_cols = [
            ("#993f1a", "#c85424"),  # base terracotta
            ("#e06c3a", "#f29366"),  # mid bright terracotta
            ("#e8b054", "#f7d894"),  # peak lamp amber
        ]
        cursor_col = "#7fa676"
    else:
        bg = "#f5efe4"
        header_bg = "#ece3d3"
        border = "#5c4d42"
        bevel = "#ffffff"
        axis_text = "#63584f"
        grid_line = "#ded4c3"
        empty_brick = "#dfd5c5"
        tier_cols = [
            ("#a8441c", "#c85424"),
            ("#c85424", "#e06c3a"),
            ("#d4932a", "#e8b054"),
        ]
        cursor_col = "#4f7348"

    total_16w = sum(item["sum"] for item in series)
    raw_max = max((item["sum"] for item in series), default=0)
    y_max = max(4, int(math.ceil(max(raw_max, 4) / 2.0) * 2))
    y_mid = y_max // 2

    plot_left = 72
    plot_right = 1152
    y_bottom = 168
    brick_h = 7
    brick_gap = 3
    brick_pitch = brick_h + brick_gap  # 10px per brick
    max_bricks = 10
    plot_top = y_bottom - max_bricks * brick_pitch  # 68
    y_mid_px = y_bottom - (max_bricks // 2) * brick_pitch  # 118

    col_w = 48
    col_gap = 20
    pitch_x = col_w + col_gap  # 68px; 16*68 - 20 = 1068 -> 72..1140

    grid_elems = [
        f'  <rect x="{plot_left - 8}" y="{plot_top}" width="{plot_right - plot_left + 8}" height="1" fill="{grid_line}"/>',
        f'  <rect x="{plot_left - 8}" y="{y_mid_px}" width="{plot_right - plot_left + 8}" height="1" fill="{grid_line}"/>',
        f'  <rect x="{plot_left - 8}" y="{y_bottom}" width="{plot_right - plot_left + 8}" height="2" fill="{border}"/>',
        f'  <text x="52" y="{plot_top + 4}" text-anchor="end" font-family="{MONO_FONT}" font-size="10.5" font-weight="600" fill="{axis_text}">{y_max}</text>',
        f'  <text x="52" y="{y_mid_px + 4}" text-anchor="end" font-family="{MONO_FONT}" font-size="10.5" font-weight="600" fill="{axis_text}">{y_mid}</text>',
        f'  <text x="52" y="{y_bottom + 4}" text-anchor="end" font-family="{MONO_FONT}" font-size="10.5" font-weight="600" fill="{axis_text}">0</text>',
    ]

    brick_elems = []
    month_elems = []
    last_month = None
    last_x = -999
    n = len(series)

    for i, item in enumerate(series):
        cx = plot_left + i * pitch_x
        cnt = item["sum"]

        if cnt <= 0:
            brick_elems.append(f'  <rect x="{cx}" y="{y_bottom - 4}" width="{col_w}" height="4" fill="{empty_brick}"/>')
            top_y = y_bottom - 4
        else:
            nb = max(1, min(max_bricks, round((cnt / y_max) * max_bricks)))
            for b in range(nb):
                by = y_bottom - (b + 1) * brick_pitch + brick_gap
                if b <= 2:
                    fill, hi = tier_cols[0]
                elif b <= 6:
                    fill, hi = tier_cols[1]
                else:
                    fill, hi = tier_cols[2]
                brick_elems.append(f'  <rect x="{cx}" y="{by}" width="{col_w}" height="{brick_h}" fill="{fill}"/>')
                brick_elems.append(f'  <rect x="{cx}" y="{by}" width="{col_w}" height="2" fill="{hi}"/>')
            top_y = y_bottom - nb * brick_pitch + brick_gap

        if i == n - 1:
            cursor_y = max(plot_top - 10, top_y - 9)
            brick_elems.append(f'  <rect class="cursor-blink" x="{cx + 12}" y="{cursor_y}" width="{col_w - 24}" height="4" fill="{cursor_col}"/>')

        dt = datetime.strptime(item["week"], "%Y-%m-%d")
        m_label = dt.strftime("%b").upper()
        if m_label != last_month and (cx - last_x) >= 68:
            month_elems.append(
                f'  <text x="{cx}" y="192" font-family="{MONO_FONT}" font-size="10.5" font-weight="700" fill="{axis_text}">{html.escape(m_label)}</text>'
            )
            last_month = m_label
            last_x = cx

    badge_text = html.escape(f"{total_16w} CONTRIBUTIONS · PIXEL SKYLINE")

    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1200 216" width="100%" shape-rendering="crispEdges" role="img" aria-label="16-Week Contribution Pixel Skyline">
  <defs>
    <style>
      .cursor-blink {{ animation: stepCursor 1.2s steps(1) infinite; }}
      @keyframes stepCursor {{
        0%, 49.9% {{ opacity: 1; }}
        50%, 100% {{ opacity: 0; }}
      }}
    </style>
  </defs>

{pixel_frame(2, 2, 1196, 212, 4, 2, bg, border, bevel)}
  <rect x="4" y="4" width="1192" height="36" fill="{header_bg}"/>
  <rect x="4" y="40" width="1192" height="2" fill="{border}"/>

  <!-- Header -->
  <text x="28" y="26" font-family="{MONO_FONT}" font-size="11" font-weight="700" letter-spacing="1.0" fill="{axis_text}">ACTIVITY SKYLINE // LAST 16 WEEKS</text>
  <text x="1172" y="26" text-anchor="end" font-family="{MONO_FONT}" font-size="11" font-weight="700" letter-spacing="0.8" fill="{axis_text}">{badge_text}</text>

  <!-- Grid & Axis -->
{chr(10).join(grid_elems)}
{chr(10).join(month_elems)}

  <!-- 16-Week Pixel Brick Columns -->
{chr(10).join(brick_elems)}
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
    print(f"Generated Pixel Skyline SVGs in {out_dir} ({len(series)} weeks, {sum(s['sum'] for s in series)} total)")


if __name__ == "__main__":
    main()
