import argparse
import html
import json
import os
import random
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA_PATH = ROOT / "data" / "court-duel.json"
ASSETS_DIR = ROOT / "assets"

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
        strip_bg = "#221b18"
        border = "#4a3c34"
        bevel = "#332924"
        shadow = "#0e0b0a"
        ink = "#f5efe4"
        muted = "#b0a496"
        b_col, b_hi = "#e06c3a", "#f29366"
        v_col, v_hi = "#7fa676", "#a6c79e"
    else:
        bg = "#f5efe4"
        strip_bg = "#ece3d3"
        border = "#5c4d42"
        bevel = "#ffffff"
        shadow = "#d6cab8"
        ink = "#1e1815"
        muted = "#63584f"
        b_col, b_hi = "#c85424", "#e06c3a"
        v_col, v_hi = "#4f7348", "#7fa676"

    b_pts = int(state.get("basketball_pts", 0))
    v_pts = int(state.get("volleyball_pts", 0))
    total_plays = int(state.get("total_plays", 0))
    cur_streak = int(state.get("current_streak", 0))
    best_streak = int(state.get("best_streak", 0))

    total_pts = b_pts + v_pts
    n_leds = 26
    if total_plays == 0:
        b_leds = 13
        lead_text = "Tied 0 – 0 · Tip-off awaits"
    elif total_pts == 0:
        b_leds = 13
        lead_text = "Still 0 – 0 · Next bucket breaks the ice"
    else:
        b_leds = round(n_leds * (b_pts / total_pts))
        if b_pts > v_pts:
            lead_text = f"Basketball leads by {b_pts - v_pts} pts ({round(100 * b_pts / total_pts)}%)"
        elif v_pts > b_pts:
            lead_text = f"Volleyball leads by {v_pts - b_pts} pts ({round(100 * v_pts / total_pts)}%)"
        else:
            lead_text = f"All tied at {b_pts} – {v_pts}"

    # 26 discrete chunky pixel LED blocks centered at x=600 (each 16px wide + 4px gap = 516px)
    led_elems = []
    led_x0 = 342
    for i in range(n_leds):
        lx = led_x0 + i * 20
        if i < b_leds:
            fill, hi = b_col, b_hi
        else:
            fill, hi = v_col, v_hi
        led_elems.append(f'    <rect x="{lx}" y="98" width="16" height="14" fill="{fill}"/>')
        led_elems.append(f'    <rect x="{lx}" y="98" width="16" height="3" fill="{hi}"/>')

    # 15x15 pixel sports sprites (px=2 -> 30x26)
    bball_svg = "\n".join(
        merge_row_rects(
            BASKETBALL_15,
            34,
            90,
            2,
            {"O": "#3d180b", "t": b_col, "T": "#993f1a", "S": b_hi, "K": "#241610"},
        )
    )
    vball_svg = "\n".join(
        merge_row_rects(
            VOLLEYBALL_15,
            1134,
            90,
            2,
            {"O": "#243820", "c": "#f5efe4" if is_dark else "#ffffff", "S": v_col},
        )
    )

    # Pixel Arcade Score Digits (scale=5 -> 35px tall)
    b_digits_svg, b_w = draw_pixel_digits(str(b_pts), 86, 94, 5, b_col, shadow, right_align=False)
    v_digits_svg, v_w = draw_pixel_digits(str(v_pts), 1114, 94, 5, v_col, shadow, right_align=True)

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

    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1200 224" width="100%" shape-rendering="crispEdges" role="img" aria-label="Court Duel Arcade Scoreboard">
{pixel_frame(2, 2, 1196, 220, 4, 2, bg, border, bevel)}
  <rect x="4" y="4" width="1192" height="36" fill="{strip_bg}"/>
  <rect x="4" y="170" width="1192" height="50" fill="{strip_bg}"/>
  <rect x="4" y="40" width="1192" height="2" fill="{border}"/>
  <rect x="4" y="170" width="1192" height="2" fill="{border}"/>
  <rect x="708" y="172" width="2" height="48" fill="{border}"/>

  <!-- Arcade Header -->
  <text x="28" y="26" font-family="{MONO_FONT}" font-size="11" font-weight="700" letter-spacing="1.0" fill="{muted}">COURT DUEL // 16-BIT SCOREBOARD</text>
  <text x="1172" y="26" text-anchor="end" font-family="{MONO_FONT}" font-size="11" font-weight="700" letter-spacing="0.8" fill="{muted}">{streak_badge}</text>

  <!-- Team Basketball (Left) -->
{bball_svg}
  <text x="86" y="78" font-family="{MONO_FONT}" font-size="11" font-weight="700" letter-spacing="0.9" fill="{muted}">TEAM BASKETBALL</text>
{b_digits_svg}
  <text x="{86 + b_w + 10}" y="129" font-family="{MONO_FONT}" font-size="11" font-weight="700" fill="{muted}">PTS</text>

  <!-- Center Pixel LED Ratio Bar -->
  <text x="600" y="80" text-anchor="middle" font-family="{MONO_FONT}" font-size="10.5" font-weight="700" letter-spacing="1.0" fill="{muted}">BASKETBALL  VS  VOLLEYBALL</text>
{chr(10).join(led_elems)}
  <text x="600" y="138" text-anchor="middle" font-family="{MONO_FONT}" font-size="12" font-weight="700" fill="{ink}">{html.escape(lead_text)}</text>

  <!-- Team Volleyball (Right) -->
  <text x="1114" y="78" text-anchor="end" font-family="{MONO_FONT}" font-size="11" font-weight="700" letter-spacing="0.9" fill="{muted}">TEAM VOLLEYBALL</text>
  <text x="{1114 - v_w - 10}" y="129" text-anchor="end" font-family="{MONO_FONT}" font-size="11" font-weight="700" fill="{muted}">PTS</text>
{v_digits_svg}
{vball_svg}

  <!-- Bottom Pixel RPG Ledger Row -->
  <text x="28" y="200" font-family="{MONO_FONT}" font-size="10.5" font-weight="700" fill="{b_col}">LAST PLAY:</text>
  <text x="114" y="200" font-family="{SANS_FONT}" font-size="12.5" font-weight="500" fill="{ink}">{last_text}</text>

  <text x="732" y="200" font-family="{MONO_FONT}" font-size="10.5" font-weight="700" fill="{v_col}">TOP SCORERS:</text>
  <text x="836" y="200" font-family="{SANS_FONT}" font-size="12.5" font-weight="500" fill="{muted}">{top_text}</text>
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
        readme_path.write_text(updated, encoding="utf-8")


def write_svgs(state: dict):
    ASSETS_DIR.mkdir(parents=True, exist_ok=True)
    (ASSETS_DIR / "court-duel-dark.svg").write_text(render_scoreboard_svg("dark", state), encoding="utf-8")
    (ASSETS_DIR / "court-duel-light.svg").write_text(render_scoreboard_svg("light", state), encoding="utf-8")
    update_readme_cache_buster(int(state.get("total_plays", 0)))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--render-only", action="store_true")
    args = parser.parse_args()

    state = json.loads(DATA_PATH.read_text(encoding="utf-8"))

    if args.render_only:
        write_svgs(state)
        print("Rendered pixel court-duel SVGs from existing state.")
        return

    event_name = os.environ.get("EVENT_NAME", "").strip()
    raw_title = os.environ.get("ISSUE_TITLE", "").strip().lower()
    reply_file = os.environ.get("REPLY_FILE", "").strip()

    if event_name == "workflow_dispatch" and not raw_title:
        write_svgs(state)
        print("Re-rendered pixel court-duel SVGs on manual dispatch.")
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

    DATA_PATH.write_text(json.dumps(state, indent=2) + "\n", encoding="utf-8")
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
