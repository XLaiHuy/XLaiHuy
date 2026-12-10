import argparse
import base64
import html
import json
import os
import random
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA_PATH = ROOT / "data" / "court-duel.json"
ASSETS_DIR = ROOT / "assets"
COURT_BG_PATH = ASSETS_DIR / "scenes" / "rooftop-court.jpg"

MONO_FONT = "'JetBrains Mono', ui-monospace, SFMono-Regular, Menlo, Consolas, monospace"
SANS_FONT = "'Segoe UI', -apple-system, BlinkMacSystemFont, Roboto, Helvetica, Arial, sans-serif"

DIGITS_5X7 = {
    "0": ["01110", "10001", "10011", "10101", "11001", "10001", "01110"],
    "1": ["00100", "01100", "00100", "00100", "00100", "00100", "01110"],
    "2": ["01110", "10001", "00001", "00110", "01000", "10000", "11111"],
    "3": ["11110", "00001", "00001", "01110", "00001", "00001", "11110"],
    "4": ["00010", "00110", "01010", "10010", "11111", "00010", "00010"],
    "5": ["11111", "10000", "11110", "00001", "00001", "10001", "01110"],
    "6": ["01110", "10000", "11110", "10001", "10001", "10001", "01110"],
    "7": ["11111", "00001", "00010", "00100", "01000", "01000", "01000"],
    "8": ["01110", "10001", "10001", "01110", "10001", "10001", "01110"],
    "9": ["01110", "10001", "10001", "01111", "00001", "00001", "01110"],
}

BASKETBALL_15 = [
    ".....OOOOO.....",
    "...OOtttttOO...",
    "..OttttKttttO..",
    ".OttKKtKtKKttO.",
    ".OtKtKtKtKtKtO.",
    "OStKtttKtttKtSO",
    "OKKKKKKKKKKKKKO",
    "OStKtttKtttKtSO",
    ".OtKtKtKtKtKtO.",
    ".OttKKtKtKKttO.",
    "..OTTTTKTtttO..",
    "...OOTTTTTOO...",
    ".....OOOOO.....",
]

VOLLEYBALL_15 = [
    ".....OOOOO.....",
    "...OOcccccOO...",
    "..OccSScccSSc..",
    ".OcSScSSSSccSO.",
    ".OSSccSSccSSSO.",
    "OcccSSccSScccSO",
    "OcSSccSSccSSccO",
    "OSScccSSccSScSO",
    ".OSSccSSccSSSO.",
    ".OcSScSSSSccSO.",
    "..OccSScccSSc..",
    "...OOSSSSSOO...",
    ".....OOOOO.....",
]

MOVES = {
    "court:layup": {
        "team": "basketball",
        "pts": 2,
        "prob": 0.82,
        "label": "Layup",
        "hits": ["Smooth finger roll off the glass!", "Easy two in the paint!"],
        "misses": ["Swatted at the rim!", "Rolls right off the iron!"],
    },
    "court:3pt": {
        "team": "basketball",
        "pts": 3,
        "prob": 0.52,
        "label": "Downtown 3PT",
        "hits": ["SWISH! Nothing but net from downtown!", "Splash from way behind the arc!"],
        "misses": ["Back iron — tough bounce!", "Just short from deep!"],
    },
    "court:serve": {
        "team": "volleyball",
        "pts": 2,
        "prob": 0.76,
        "label": "Jump Serve",
        "hits": ["Untouchable jump serve — ACE!", "Paints the back line for an ace!"],
        "misses": ["Clips the tape and drops short!", "Just long past the baseline!"],
    },
    "court:spike": {
        "team": "volleyball",
        "pts": 3,
        "prob": 0.56,
        "label": "Cross-Court Spike",
        "hits": ["MONSTER cross-court spike! Floor is shaking!", "Tool off the block — unstoppable kill!"],
        "misses": ["Stuffed by a huge double block!", "Dug up cleanly by the defense!"],
    },
}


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


def draw_pixel_digits(num_str: str, x: int, y: int, scale: int, fill: str, shadow_fill: str, right_align: bool = False) -> tuple[str, int]:
    total_w = len(num_str) * 6 * scale - scale
    start_x = (x - total_w) if right_align else x
    parts = []
    cx = start_x
    for ch in num_str:
        glyph = DIGITS_5X7.get(ch, DIGITS_5X7["0"])
        parts.extend(merge_row_rects(glyph, cx + 3, y + 3, scale, {"1": shadow_fill}, "    "))
        parts.extend(merge_row_rects(glyph, cx, y, scale, {"1": fill}, "    "))
        cx += 6 * scale
    return "\n".join(parts), total_w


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


def sanitize_author(raw: str) -> str:
    candidate = (raw or "").strip()
    if re.match(r"^[A-Za-z0-9-]+$", candidate):
        return candidate[:24]
    return "guest"


def truncate(text: str, max_len: int) -> str:
    if len(text) <= max_len:
        return text
    return text[: max_len - 1] + "…"


def render_scoreboard_svg(theme: str, state: dict) -> str:
    is_dark = theme == "dark"
    if is_dark:
        bg = "#171312"
        strip_bg = "#1c1614"
        border = "#4a3c34"
        bevel = "#332924"
        ink = "#f5efe4"
        muted = "#b0a496"
        b_col, b_hi = "#e06c3a", "#f29366"
        v_col, v_hi = "#7fa676", "#a6c79e"
    else:
        bg = "#f5efe4"
        strip_bg = "#ece3d3"
        border = "#5c4d42"
        bevel = "#ffffff"
        ink = "#1e1815"
        muted = "#63584f"
        b_col, b_hi = "#c85424", "#e06c3a"
        v_col, v_hi = "#4f7348", "#7fa676"

    court_b64 = base64.b64encode(COURT_BG_PATH.read_bytes()).decode("ascii")

    b_pts = int(state.get("basketball_pts", 0))
    v_pts = int(state.get("volleyball_pts", 0))
    total_plays = int(state.get("total_plays", 0))
    cur_streak = int(state.get("current_streak", 0))
    best_streak = int(state.get("best_streak", 0))

    total_pts = b_pts + v_pts
    n_leds = 20
    if total_plays == 0:
        b_leds = 10
        lead_text = "Tied 0 – 0 · Tip-off awaits"
    elif total_pts == 0:
        b_leds = 10
        lead_text = "Still 0 – 0 · Next play breaks the ice"
    else:
        b_leds = round(n_leds * (b_pts / total_pts))
        if b_pts > v_pts:
            lead_text = f"Basketball leads by {b_pts - v_pts} pts ({round(100 * b_pts / total_pts)}%)"
        elif v_pts > b_pts:
            lead_text = f"Volleyball leads by {v_pts - b_pts} pts ({round(100 * v_pts / total_pts)}%)"
        else:
            lead_text = f"All tied at {b_pts} – {v_pts}"

    # 20 LED blocks centered at x=600 (10px wide + 2px gap = 238px total -> start 481)
    led_elems = []
    led_x0 = 481
    for i in range(n_leds):
        lx = led_x0 + i * 12
        if i < b_leds:
            fill, hi = "#e06c3a", "#f4b860"
        else:
            fill, hi = "#7fa676", "#a6c79e"
        led_elems.append(f'    <rect x="{lx}" y="106" width="10" height="12" fill="{fill}"/>')
        led_elems.append(f'    <rect x="{lx}" y="106" width="10" height="3" fill="{hi}"/>')

    # Floating Stadium LED Scoreboard Cabinet sits centered in the open sky (x=265..935, y=18..182)
    bball_svg = "\n".join(
        merge_row_rects(
            BASKETBALL_15,
            284,
            96,
            2,
            {"O": "#3d180b", "t": "#e06c3a", "T": "#993f1a", "S": "#f29366", "K": "#241610"},
        )
    )
    vball_svg = "\n".join(
        merge_row_rects(
            VOLLEYBALL_15,
            886,
            96,
            2,
            {"O": "#243820", "c": "#f5efe4", "S": "#7fa676"},
        )
    )

    b_digits_svg, b_w = draw_pixel_digits(str(b_pts), 332, 98, 5, "#f28552", "#0d0908", right_align=False)
    v_digits_svg, v_w = draw_pixel_digits(str(v_pts), 868, 98, 5, "#8fc284", "#0d0908", right_align=True)

    last_play = state.get("last_play")
    if last_play:
        outcome = f"+{last_play['pts']}" if last_play.get("made") else "MISS"
        raw_last = f"@{last_play['player']} — {last_play['move']} ({outcome}) · {last_play['line']}"
        last_text = html.escape(truncate(raw_last, 65))
    else:
        last_text = "No plays yet — pick a move below to tip off."

    players = state.get("players") or {}
    ranked = sorted(
        ((name, int(info.get("pts", 0)), int(info.get("plays", 0))) for name, info in players.items()),
        key=lambda item: (-item[1], -item[2], item[0].lower()),
    )[:3]
    if ranked:
        top_str = " · ".join(f"#{i + 1} @{name} ({pts})" for i, (name, pts, _) in enumerate(ranked))
        top_text = html.escape(truncate(top_str, 40))
    else:
        top_text = "Waiting for first bucket"

    play_word = "PLAY" if total_plays == 1 else "PLAYS"
    streak_badge = html.escape(f"STREAK {cur_streak} · BEST {best_streak} · {total_plays} {play_word}")

    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1200 620" width="100%" role="img" aria-label="Court Duel Saigon Rooftop Arena">
  <defs>
    <clipPath id="court-clip">
      <rect x="4" y="4" width="1192" height="562"/>
    </clipPath>
    <style>
      .arc-bball {{ stroke-dasharray: 7 7; animation: arcPulse 2.8s ease-in-out infinite; }}
      .arc-vball {{ stroke-dasharray: 7 7; animation: arcPulse 3.1s ease-in-out 0.8s infinite; }}
      .orb-bball {{ animation: orbRim 2.4s ease-in-out infinite; will-change: transform; }}
      .orb-vball {{ animation: orbNet 2.6s ease-in-out 0.6s infinite; will-change: transform; }}
      .lamp-glow {{ animation: lampPulse 2.8s ease-in-out infinite; }}
      @keyframes arcPulse {{
        0%, 100% {{ opacity: 0.48; }}
        50% {{ opacity: 0.86; }}
      }}
      @keyframes orbRim {{
        0%, 100% {{ transform: translate3d(0, 0, 0); opacity: 0.9; }}
        50% {{ transform: translate3d(-12px, -8px, 0); opacity: 1; }}
      }}
      @keyframes orbNet {{
        0%, 100% {{ transform: translate3d(0, 0, 0); opacity: 0.85; }}
        50% {{ transform: translate3d(10px, -7px, 0); opacity: 1; }}
      }}
      @keyframes lampPulse {{
        0%, 100% {{ opacity: 0.30; }}
        50% {{ opacity: 0.56; }}
      }}
    </style>
  </defs>

{pixel_frame(2, 2, 1196, 616, 4, 2, bg, border, bevel)}

  <!-- Native 1:1 HD Saigon Rooftop Night Court Backdrop (1200x570) -->
  <g clip-path="url(#court-clip)">
    <image href="data:image/jpeg;base64,{court_b64}" x="0" y="0" width="1200" height="570" preserveAspectRatio="xMidYMid slice"/>
    <rect class="lamp-glow" x="192" y="54" width="44" height="18" fill="#f7d894"/>
    <rect class="lamp-glow" x="962" y="54" width="44" height="18" fill="#f7d894"/>

    <!-- Smooth 60fps Trajectory Arcs & Glowing Shot Orbs (zero stroke-dashoffset) -->
    <path class="arc-bball" d="M 432 452 Q 318 190 212 246" fill="none" stroke="#f4b860" stroke-width="2.5"/>
    <circle class="orb-bball" cx="212" cy="246" r="4" fill="#f4b860"/>

    <path class="arc-vball" d="M 762 392 Q 920 206 1106 442" fill="none" stroke="#a6c79e" stroke-width="2.5"/>
    <circle class="orb-vball" cx="920" cy="296" r="4" fill="#a6c79e"/>
  </g>

  <!-- Floating Stadium Pixel LED Scoreboard in Upper Open Sky -->
  <g>
    <rect x="270" y="22" width="668" height="162" fill="#0c0807" opacity="0.76"/>
    <rect x="266" y="18" width="668" height="162" fill="#171312" opacity="0.94"/>
    <rect x="266" y="18" width="668" height="30" fill="#221b18"/>
    <rect x="266" y="18" width="668" height="2" fill="#5c4a3f"/>
    <rect x="266" y="48" width="668" height="2" fill="#4a3c34"/>
    <rect x="266" y="178" width="668" height="2" fill="#4a3c34"/>
    <rect x="266" y="18" width="2" height="162" fill="#4a3c34"/>
    <rect x="932" y="18" width="2" height="162" fill="#4a3c34"/>
    <!-- Corner Pixel Bolts -->
    <rect x="272" y="24" width="4" height="4" fill="#756254"/>
    <rect x="924" y="24" width="4" height="4" fill="#756254"/>
    <rect x="272" y="170" width="4" height="4" fill="#756254"/>
    <rect x="924" y="170" width="4" height="4" fill="#756254"/>

    <text x="286" y="37" font-family="{MONO_FONT}" font-size="11.5" font-weight="700" letter-spacing="0.8" fill="#d6cab8">COURT DUEL // SAIGON ROOFTOP ARENA</text>
    <text x="914" y="37" text-anchor="end" font-family="{MONO_FONT}" font-size="11.5" font-weight="700" letter-spacing="0.6" fill="#b0a496">{streak_badge}</text>

    <!-- Left: Basketball -->
{bball_svg}
    <text x="332" y="80" font-family="{MONO_FONT}" font-size="11.5" font-weight="700" letter-spacing="0.7" fill="#d6cab8">BASKETBALL</text>
{b_digits_svg}
    <text x="{332 + b_w + 8}" y="133" font-family="{MONO_FONT}" font-size="11" font-weight="700" fill="#b0a496">PTS</text>

    <!-- Center: VS & Pixel LED Ratio Bar -->
    <text x="600" y="84" text-anchor="middle" font-family="{MONO_FONT}" font-size="11" font-weight="700" letter-spacing="1.0" fill="#b0a496">BASKETBALL  VS  VOLLEYBALL</text>
{chr(10).join(led_elems)}
    <text x="600" y="148" text-anchor="middle" font-family="{MONO_FONT}" font-size="12" font-weight="700" fill="#f5efe4">{html.escape(lead_text)}</text>

    <!-- Right: Volleyball -->
    <text x="868" y="80" text-anchor="end" font-family="{MONO_FONT}" font-size="11.5" font-weight="700" letter-spacing="0.7" fill="#d6cab8">VOLLEYBALL</text>
    <text x="{868 - v_w - 8}" y="133" text-anchor="end" font-family="{MONO_FONT}" font-size="11" font-weight="700" fill="#b0a496">PTS</text>
{v_digits_svg}
{vball_svg}
  </g>

  <!-- Solid Bottom Broadcast Ticker Bar -->
  <rect x="4" y="566" width="1192" height="2" fill="{border}"/>
  <rect x="4" y="568" width="1192" height="48" fill="{strip_bg}"/>
  <rect x="708" y="568" width="2" height="48" fill="{border}"/>

  <text x="26" y="596" font-family="{MONO_FONT}" font-size="11.5" font-weight="700" fill="{b_col}">LAST PLAY:</text>
  <text x="118" y="596" font-family="{SANS_FONT}" font-size="13" font-weight="500" fill="{ink}">{last_text}</text>

  <text x="732" y="596" font-family="{MONO_FONT}" font-size="11.5" font-weight="700" fill="{v_col}">TOP SCORERS:</text>
  <text x="842" y="596" font-family="{SANS_FONT}" font-size="13" font-weight="500" fill="{muted}">{top_text}</text>
</svg>
'''


def update_readme_cache_buster(total_plays: int):
    readme_path = ROOT / "README.md"
    if not readme_path.exists():
        return
    txt = readme_path.read_text(encoding="utf-8")
    updated = re.sub(
        r"(court-duel-(?:dark|light)\.svg)(\?v=\d+)?",
        rf"\1?v={total_plays}",
        txt,
    )
    if updated != txt:
        readme_path.write_text(updated, encoding="utf-8", newline="\n")


def write_svgs(state: dict):
    ASSETS_DIR.mkdir(parents=True, exist_ok=True)
    (ASSETS_DIR / "court-duel-dark.svg").write_text(render_scoreboard_svg("dark", state), encoding="utf-8", newline="\n")
    (ASSETS_DIR / "court-duel-light.svg").write_text(render_scoreboard_svg("light", state), encoding="utf-8", newline="\n")
    update_readme_cache_buster(int(state.get("total_plays", 0)))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--render-only", action="store_true")
    args = parser.parse_args()

    state = json.loads(DATA_PATH.read_text(encoding="utf-8"))

    if args.render_only:
        write_svgs(state)
        print("Rendered Saigon Rooftop Court Duel SVGs from existing state.")
        return

    event_name = os.environ.get("EVENT_NAME", "").strip()
    raw_title = os.environ.get("ISSUE_TITLE", "").strip().lower()
    reply_file = os.environ.get("REPLY_FILE", "").strip()

    if event_name == "workflow_dispatch" and not raw_title:
        write_svgs(state)
        print("Re-rendered Saigon Rooftop Court Duel SVGs on manual dispatch.")
        return

    move = MOVES.get(raw_title)
    if not move:
        msg = (
            "Unrecognized move title! Use one of the quick-play buttons on the profile README: "
            "`court:layup`, `court:3pt`, `court:serve`, or `court:spike`.\n\n"
            "[Back to @XLaiHuy's Profile](https://github.com/XLaiHuy)"
        )
        if reply_file:
            Path(reply_file).write_text(msg, encoding="utf-8")
        print(f"Ignored unrecognized title: {raw_title}")
        return

    author = sanitize_author(os.environ.get("ISSUE_AUTHOR", ""))
    made = random.random() < move["prob"]
    line = random.choice(move["hits"] if made else move["misses"])
    pts_scored = move["pts"] if made else 0

    state["total_plays"] = int(state.get("total_plays", 0)) + 1
    players = state.setdefault("players", {})
    p_entry = players.setdefault(author, {"pts": 0, "plays": 0})
    p_entry["plays"] = int(p_entry.get("plays", 0)) + 1

    if made:
        if move["team"] == "basketball":
            state["basketball_pts"] = int(state.get("basketball_pts", 0)) + pts_scored
        else:
            state["volleyball_pts"] = int(state.get("volleyball_pts", 0)) + pts_scored
        state["made_plays"] = int(state.get("made_plays", 0)) + 1
        state["current_streak"] = int(state.get("current_streak", 0)) + 1
        state["best_streak"] = max(int(state.get("best_streak", 0)), state["current_streak"])
        p_entry["pts"] = int(p_entry.get("pts", 0)) + pts_scored
        badge_line = f"**+{pts_scored} pts for Team {move['team'].title()}!**"
    else:
        state["current_streak"] = 0
        badge_line = "**Missed!** *(Streak reset to 0)*"

    state["last_play"] = {
        "player": author,
        "move": move["label"],
        "team": move["team"],
        "made": made,
        "pts": pts_scored,
        "line": line,
    }

    DATA_PATH.write_text(json.dumps(state, indent=2) + "\n", encoding="utf-8", newline="\n")
    write_svgs(state)

    icon = "🏀" if move["team"] == "basketball" else "🏐"
    reply_md = (
        f"### {icon} {move['label']} by @{author}\n\n"
        f"> {line} — {badge_line}\n\n"
        f"| Team Basketball | Team Volleyball | Current Streak | Best Streak |\n"
        f"| :---: | :---: | :---: | :---: |\n"
        f"| **{state['basketball_pts']}** | **{state['volleyball_pts']}** | **{state['current_streak']}** | **{state['best_streak']}** |\n\n"
        f"[Back to @XLaiHuy's Profile](https://github.com/XLaiHuy)\n"
    )
    if reply_file:
        Path(reply_file).write_text(reply_md, encoding="utf-8")

    print(f"Processed {raw_title} by @{author}: made={made}, pts={pts_scored}")


if __name__ == "__main__":
    main()
