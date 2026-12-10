import argparse
import html
import json
import math
import os
import random
import time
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

MOON_10 = [
    "...YYYY...",
    "..YYYA....",
    ".YYY......",
    "YYYA......",
    "YYY.......",
    "YYY.......",
    "YYYA......",
    ".YYY......",
    "..YYYA....",
    "...YYYY...",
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
            "User-Agent": "XLaiHuy-Saigon-Commit-City",
        },
        method="POST",
    )
    last_err = None
    data = None
    for attempt in range(2):
        try:
            with urllib.request.urlopen(req, timeout=15) as resp:
                data = json.loads(resp.read().decode("utf-8"))
            break
        except Exception as exc:
            last_err = exc
            if attempt == 0:
                time.sleep(2)
    if data is None:
        raise RuntimeError(f"GitHub GraphQL fetch failed after retry: {last_err}")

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
        footer_bg = "#171312"
        border = "#4a3c34"
        bevel = "#332924"
        axis_text = "#b0a496"
        header_ink = "#d6cab8"
    else:
        bg = "#f5efe4"
        header_bg = "#ece3d3"
        footer_bg = "#ece3d3"
        border = "#5c4d42"
        bevel = "#ffffff"
        axis_text = "#63584f"
        header_ink = "#2a211d"

    total_16w = sum(item["sum"] for item in series)
    raw_max = max((item["sum"] for item in series), default=1)
    y_max = max(4, int(math.ceil(max(raw_max, 4) / 2.0) * 2))

    # Stepped nocturnal twilight sky (y=42..210)
    sky_bands = [
        (42, 34, "#120e14"),
        (76, 36, "#171218"),
        (112, 34, "#1d161b"),
        (146, 32, "#251b1d"),
        (178, 32, "#2f211e"),
    ]
    sky_elems = [f'    <rect x="4" y="{sy}" width="1192" height="{sh}" fill="{scol}"/>' for sy, sh, scol in sky_bands]

    # Twinkling pixel stars
    stars = [
        (68, 56, "tw1"), (132, 82, "tw2"), (194, 62, "tw3"), (264, 96, "tw1"),
        (318, 54, "tw2"), (410, 74, "tw3"), (488, 60, "tw1"), (554, 88, "tw2"),
        (634, 52, "tw3"), (704, 78, "tw1"), (774, 58, "tw2"), (836, 90, "tw3"),
        (932, 62, "tw1"), (986, 84, "tw2"), (1114, 58, "tw3"), (1154, 88, "tw1"),
        (102, 108, "tw3"), (442, 106, "tw2"), (674, 104, "tw1"), (954, 110, "tw3"),
    ]
    for sx, sy, cls in stars:
        sky_elems.append(f'    <rect class="{cls}" x="{sx}" y="{sy}" width="2" height="2" fill="#f5e6c8"/>')

    # Crescent moon
    moon_elems = merge_row_rects(MOON_10, 1042, 58, 2, {"Y": "#f7e2ad", "A": "#e8b054"}, "    ")

    # Distant Saigon Landmarks Silhouette Layer (Landmark 81 at x~344, Bitexco at x~864)
    landmark_elems = [
        # Landmark 81 stepped skyscraper silhouette
        '    <rect x="352" y="54" width="2" height="16" fill="#2b2122"/>',
        '    <rect class="beacon-blink" x="352" y="51" width="2" height="3" fill="#ff5a36"/>',
        '    <rect x="348" y="70" width="10" height="18" fill="#1e171b"/>',
        '    <rect x="344" y="88" width="18" height="26" fill="#1d161a"/>',
        '    <rect x="340" y="114" width="26" height="96" fill="#1b1418"/>',
        '    <rect x="364" y="114" width="2" height="96" fill="#3b2b27"/>',
        '    <rect x="344" y="124" width="2" height="2" fill="#f4b860" opacity="0.6"/>',
        '    <rect x="352" y="138" width="2" height="2" fill="#e06c3a" opacity="0.5"/>',
        # Background mid-rise blocks
        '    <rect x="206" y="136" width="38" height="74" fill="#1b1518"/>',
        '    <rect x="520" y="128" width="44" height="82" fill="#1b1518"/>',
        '    <rect x="706" y="138" width="42" height="72" fill="#1b1518"/>',
        # Bitexco Financial Tower silhouette + helipad
        '    <rect x="862" y="78" width="16" height="14" fill="#1f181c"/>',
        '    <rect x="860" y="92" width="24" height="18" fill="#1d161a"/>',
        '    <rect x="878" y="98" width="16" height="3" fill="#3b2b27"/>',
        '    <rect x="858" y="110" width="28" height="100" fill="#1b1418"/>',
        '    <rect x="884" y="110" width="2" height="100" fill="#47332b"/>',
        '    <rect x="864" y="122" width="2" height="2" fill="#f4b860" opacity="0.65"/>',
        '    <rect x="872" y="136" width="2" height="2" fill="#f7d894" opacity="0.55"/>',
    ]

    # 16 Data-Driven Riverside Commit Buildings (y_base = 210)
    y_base = 210
    start_x = 46
    pitch = 70
    col_w = 54
    bld_elems = []
    refl_elems = []
    month_elems = []
    last_month = None
    last_mx = -999

    for i, item in enumerate(series):
        cx = start_x + i * pitch
        cnt = int(item["sum"])
        rng = random.Random(i * 131 + cnt * 19 + 42)
        is_latest = (i == len(series) - 1)

        if cnt <= 0:
            # Cozy low Saigon riverside shophouse
            bh = 18
            by = y_base - bh
            bld_elems.append(f'    <rect x="{cx + 2}" y="{by + 4}" width="{col_w - 4}" height="{bh - 4}" fill="#261d1c"/>')
            bld_elems.append(f'    <rect x="{cx}" y="{by}" width="{col_w}" height="5" fill="#7d361a"/>')
            bld_elems.append(f'    <rect x="{cx}" y="{by}" width="{col_w}" height="2" fill="#a84a26"/>')
            # Warm shopfront glow
            bld_elems.append(f'    <rect x="{cx + 10}" y="{y_base - 8}" width="10" height="8" fill="#e8b054" opacity="0.72"/>')
            bld_elems.append(f'    <rect x="{cx + 28}" y="{y_base - 6}" width="14" height="4" fill="#c85424" opacity="0.55"/>')
            # Soft reflection
            refl_elems.append(f'    <rect class="sh1" x="{cx + 10}" y="228" width="12" height="2" fill="#e8b054" opacity="0.40"/>')
            refl_elems.append(f'    <rect class="sh2" x="{cx + 14}" y="234" width="10" height="2" fill="#c85424" opacity="0.28"/>')
            top_y = by
        else:
            ratio = min(1.0, cnt / y_max)
            bh = int(round(34 + ratio * 92))
            by = y_base - bh
            body_col = "#241c1d" if i % 2 == 0 else "#281f20"
            hi_col = "#3d2f2b"

            # Tower body + roof style
            bld_elems.append(f'    <rect x="{cx}" y="{by}" width="{col_w}" height="{bh}" fill="{body_col}"/>')
            bld_elems.append(f'    <rect x="{cx}" y="{by}" width="2" height="{bh}" fill="{hi_col}"/>')
            bld_elems.append(f'    <rect x="{cx}" y="{by}" width="{col_w}" height="3" fill="{hi_col}"/>')

            roof_type = i % 3
            if roof_type == 0:
                bld_elems.append(f'    <rect x="{cx + 8}" y="{by - 6}" width="{col_w - 16}" height="6" fill="#2e2323"/>')
                bld_elems.append(f'    <rect x="{cx + col_w // 2 - 1}" y="{by - 15}" width="2" height="9" fill="#4a3c34"/>')
                top_y = by - 15
            elif roof_type == 1:
                bld_elems.append(f'    <rect x="{cx + 6}" y="{by - 4}" width="18" height="4" fill="#7d361a"/>')
                bld_elems.append(f'    <rect x="{cx + 34}" y="{by - 5}" width="10" height="5" fill="#4a3c34"/>')
                top_y = by - 5
            else:
                bld_elems.append(f'    <rect x="{cx + 12}" y="{by - 5}" width="{col_w - 24}" height="5" fill="#3b2c27"/>')
                top_y = by - 5

            # Window grid (4x4 windows across 5 columns)
            lit_prob = 0.28 + 0.56 * ratio
            n_floors = max(2, (bh - 10) // 10)
            lit_colors = []
            for fl in range(n_floors):
                wy = by + 6 + fl * 10
                for wc in range(5):
                    wx = cx + 6 + wc * 9
                    if rng.random() < lit_prob:
                        pick = rng.random()
                        if pick < 0.45:
                            wcol = "#f7d894"
                        elif pick < 0.80:
                            wcol = "#e8b054"
                        else:
                            wcol = "#e06c3a"
                        bld_elems.append(f'    <rect x="{wx}" y="{wy}" width="5" height="5" fill="{wcol}"/>')
                        lit_colors.append(wcol)
                    else:
                        bld_elems.append(f'    <rect x="{wx}" y="{wy}" width="5" height="5" fill="#171214"/>')

            # Shimmering Saigon River water reflections below this tower
            refl_depth = max(14, int(round(bh * 0.54)))
            n_ripples = max(3, refl_depth // 6)
            for rp in range(n_ripples):
                ry = 228 + rp * 6
                if ry >= 294:
                    break
                rcol = rng.choice(lit_colors) if lit_colors else "#e8b054"
                rw = max(10, int((col_w - 8) * (1.0 - rp / (n_ripples + 2)) * (0.65 + 0.35 * rng.random())))
                rx = cx + 4 + rng.randint(0, max(0, col_w - 8 - rw))
                op = round(max(0.14, 0.58 - rp * 0.045), 2)
                scls = "sh1" if (rp + i) % 2 == 0 else "sh2"
                refl_elems.append(
                    f'    <rect class="{scls}" x="{rx}" y="{ry}" width="{rw}" height="2" fill="{rcol}" opacity="{op}"/>'
                )

        if is_latest:
            bld_elems.append(
                f'    <rect class="cursor-blink" x="{cx + col_w // 2 - 4}" y="{max(48, top_y - 10)}" width="8" height="4" fill="#7fa676"/>'
            )

        dt = datetime.strptime(item["week"], "%Y-%m-%d")
        m_label = dt.strftime("%b").upper()
        if m_label != last_month and (cx - last_mx) >= 70:
            month_elems.append(
                f'    <text x="{cx + col_w // 2}" y="311" text-anchor="middle" font-family="{MONO_FONT}" font-size="11" font-weight="700" fill="{axis_text}">{html.escape(m_label)}</text>'
            )
            last_month = m_label
            last_mx = cx

    # Riverside promenade, streetlamps & illuminated bridge deck (y=210..222)
    quay_elems = [
        '    <rect x="4" y="210" width="1192" height="5" fill="#2c2220"/>',
        '    <rect x="4" y="215" width="1192" height="5" fill="#1e1718"/>',
        '    <rect x="4" y="220" width="1192" height="2" fill="#3d2f2b"/>',
    ]
    for lx in range(28, 1180, 44):
        quay_elems.append(f'    <rect x="{lx}" y="207" width="3" height="3" fill="#f7d894"/>')
        quay_elems.append(f'    <rect x="{lx - 2}" y="227" width="6" height="2" fill="#e8b054" opacity="0.35"/>')

    # Moving bridge pixel headlights & taillights
    traffic_elems = [
        '    <rect class="car-r1" x="0" y="212" width="8" height="2" fill="#faf0d7"/>',
        '    <rect class="car-r2" x="0" y="212" width="6" height="2" fill="#f7d894"/>',
        '    <rect class="car-l1" x="0" y="213" width="8" height="2" fill="#e06c3a"/>',
        '    <rect class="car-l2" x="0" y="213" width="6" height="2" fill="#ff5a36"/>',
    ]

    # Stepped nocturnal river water base (y=222..298)
    river_elems = [
        '    <rect x="4" y="222" width="1192" height="24" fill="#130f15"/>',
        '    <rect x="4" y="246" width="1192" height="26" fill="#161117"/>',
        '    <rect x="4" y="272" width="1192" height="26" fill="#110d12"/>',
    ]

    badge_text = html.escape(f"{total_16w} CONTRIBUTIONS · PEAK {raw_max}/WK · LIVE SKYLINE")

    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1200 320" width="100%" role="img" aria-label="Saigon Commit City — 16-Week Live Skyline">
  <defs>
    <clipPath id="city-clip">
      <rect x="4" y="42" width="1192" height="256"/>
    </clipPath>
    <style>
      .cursor-blink {{ animation: stepBlink 1.2s steps(1) infinite; }}
      .beacon-blink {{ animation: stepBlink 1.7s steps(1) infinite; }}
      .tw1 {{ animation: twinkle 2.4s ease-in-out infinite; }}
      .tw2 {{ animation: twinkle 3.1s ease-in-out 0.8s infinite; }}
      .tw3 {{ animation: twinkle 2.8s ease-in-out 1.5s infinite; }}
      .sh1 {{ animation: rippleA 2.8s ease-in-out infinite; will-change: transform; }}
      .sh2 {{ animation: rippleB 3.2s ease-in-out 0.9s infinite; will-change: transform; }}
      .car-r1 {{ animation: glideRight 10s linear infinite; will-change: transform; }}
      .car-r2 {{ animation: glideRight 14s linear 4.5s infinite; will-change: transform; }}
      .car-l1 {{ animation: glideLeft 12s linear infinite; will-change: transform; }}
      .car-l2 {{ animation: glideLeft 16s linear 6s infinite; will-change: transform; }}
      @keyframes stepBlink {{
        0%, 52% {{ opacity: 1; }}
        53%, 100% {{ opacity: 0.15; }}
      }}
      @keyframes twinkle {{
        0%, 100% {{ opacity: 0.9; }}
        50% {{ opacity: 0.25; }}
      }}
      @keyframes rippleA {{
        0%, 100% {{ transform: translate3d(0, 0, 0); }}
        50% {{ transform: translate3d(3px, 0, 0); opacity: 0.72; }}
      }}
      @keyframes rippleB {{
        0%, 100% {{ transform: translate3d(0, 0, 0); }}
        50% {{ transform: translate3d(-3px, 0, 0); opacity: 0.65; }}
      }}
      @keyframes glideRight {{
        0% {{ transform: translate3d(-20px, 0, 0); }}
        100% {{ transform: translate3d(1220px, 0, 0); }}
      }}
      @keyframes glideLeft {{
        0% {{ transform: translate3d(1220px, 0, 0); }}
        100% {{ transform: translate3d(-20px, 0, 0); }}
      }}
    </style>
  </defs>

{pixel_frame(2, 2, 1196, 316, 4, 2, bg, border, bevel)}
  <rect x="4" y="4" width="1192" height="36" fill="{header_bg}"/>
  <rect x="4" y="40" width="1192" height="2" fill="{border}"/>

  <!-- Header -->
  <text x="28" y="26" font-family="{MONO_FONT}" font-size="12" font-weight="700" letter-spacing="0.9" fill="{header_ink}">SAIGON COMMIT CITY // LAST 16 WEEKS</text>
  <text x="1172" y="26" text-anchor="end" font-family="{MONO_FONT}" font-size="11.5" font-weight="700" letter-spacing="0.7" fill="{axis_text}">{badge_text}</text>

  <!-- Saigon Night River Diorama -->
  <g clip-path="url(#city-clip)">
{chr(10).join(sky_elems)}
{chr(10).join(moon_elems)}
{chr(10).join(landmark_elems)}
{chr(10).join(bld_elems)}
{chr(10).join(river_elems)}
{chr(10).join(refl_elems)}
{chr(10).join(quay_elems)}
{chr(10).join(traffic_elems)}
  </g>

  <!-- Clean Month Timeline Footer -->
  <rect x="4" y="296" width="1192" height="2" fill="{border}"/>
  <rect x="4" y="298" width="1192" height="18" fill="{footer_bg}"/>
{chr(10).join(month_elems)}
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

    (out_dir / "activity-wave-dark.svg").write_text(render_wave_svg("dark", series), encoding="utf-8", newline="\n")
    (out_dir / "activity-wave-light.svg").write_text(render_wave_svg("light", series), encoding="utf-8", newline="\n")
    print(f"Generated Saigon Commit City SVGs in {out_dir} ({len(series)} weeks, {sum(s['sum'] for s in series)} total)")


if __name__ == "__main__":
    main()
