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

SANS_FONT = "'Segoe UI', -apple-system, BlinkMacSystemFont, Roboto, Helvetica, Arial, sans-serif"
MONO_FONT = "'JetBrains Mono', ui-monospace, SFMono-Regular, Menlo, Consolas, monospace"

MOVES = {
    "court:layup": {
        "team": "basketball",
        "pts": 2,
        "prob": 0.82,
        "label": "Layup",
        "hits": [
            "Smooth finger roll off the glass!",
            "Easy two in the paint!",
        ],
        "misses": [
            "Swatted at the rim!",
            "Rolls right off the iron!",
        ],
    },
    "court:3pt": {
        "team": "basketball",
        "pts": 3,
        "prob": 0.52,
        "label": "Downtown 3PT",
        "hits": [
            "SWISH! Nothing but net from downtown!",
            "Splash from way behind the arc!",
        ],
        "misses": [
            "Back iron — tough bounce!",
            "Just short from deep!",
        ],
    },
    "court:serve": {
        "team": "volleyball",
        "pts": 2,
        "prob": 0.76,
        "label": "Jump Serve",
        "hits": [
            "Untouchable jump serve — ACE!",
            "Paints the back line for an ace!",
        ],
        "misses": [
            "Clips the tape and drops short!",
            "Just long past the baseline!",
        ],
    },
    "court:spike": {
        "team": "volleyball",
        "pts": 3,
        "prob": 0.56,
        "label": "Cross-Court Spike",
        "hits": [
            "MONSTER cross-court spike! Floor is shaking!",
            "Tool off the block — unstoppable kill!",
        ],
        "misses": [
            "Stuffed by a huge double block!",
            "Dug up cleanly by the defense!",
        ],
    },
}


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
        bg_stops = ("#05051f", "#080830")
        card_stroke = "#23266a"
        grid_color = "rgba(56,189,248,0.065)"
        hairline_a, hairline_b = "#38bdf8", "#818cf8"
        eyebrow_color = "#7dd3fc"
        pill_fill, pill_stroke, pill_text = "#142258", "rgba(56,189,248,0.34)", "#bae6fd"
        bball_color, vball_color = "#38bdf8", "#818cf8"
        label_color, muted_color = "#eef2fb", "#a4aecb"
        bar_bg = "#14154d"
        strip_fill, strip_stroke = "#0d0e3b", "#23266a"
    else:
        bg_stops = ("#eef4fb", "#e6eff9")
        card_stroke = "#c7daf0"
        grid_color = "rgba(10,112,184,0.06)"
        hairline_a, hairline_b = "#0a70b8", "#6366f1"
        eyebrow_color = "#0a5a96"
        pill_fill, pill_stroke, pill_text = "#dff0fc", "#b3d9f4", "#0a5a96"
        bball_color, vball_color = "#0a70b8", "#4f46e5"
        label_color, muted_color = "#0b0c2b", "#475375"
        bar_bg = "#d8e6f5"
        strip_fill, strip_stroke = "#ffffff", "#d1dfee"

    b_pts = int(state.get("basketball_pts", 0))
    v_pts = int(state.get("volleyball_pts", 0))
    total_plays = int(state.get("total_plays", 0))
    cur_streak = int(state.get("current_streak", 0))
    best_streak = int(state.get("best_streak", 0))

    total_pts = b_pts + v_pts
    if total_plays == 0:
        b_ratio = 0.5
        lead_text = "Tied 0 – 0 · Tip-off awaits!"
    elif total_pts == 0:
        b_ratio = 0.5
        lead_text = "Still 0 – 0 · Next make breaks the ice!"
    else:
        b_ratio = max(0.08, min(0.92, b_pts / total_pts))
        if b_pts > v_pts:
            lead_text = f"Basketball leads by {b_pts - v_pts} pts ({round(100 * b_pts / total_pts)}%)"
        elif v_pts > b_pts:
            lead_text = f"Volleyball leads by {v_pts - b_pts} pts ({round(100 * v_pts / total_pts)}%)"
        else:
            lead_text = f"All tied at {b_pts} – {v_pts}!"

    bar_x, bar_y, bar_w, bar_h = 340, 96, 520, 14
    split_w = round(bar_w * b_ratio, 1)

    last_play = state.get("last_play")
    if last_play:
        outcome = f"+{last_play['pts']}" if last_play.get("made") else "MISS"
        raw_last = f"@{last_play['player']} — {last_play['move']} ({outcome}) · {last_play['line']}"
        last_text = html.escape(truncate(raw_last, 64))
    else:
        last_text = "No plays yet — click a move below to tip off!"

    players = state.get("players") or {}
    ranked = sorted(
        ((name, int(info.get("pts", 0)), int(info.get("plays", 0))) for name, info in players.items()),
        key=lambda item: (-item[1], -item[2], item[0].lower()),
    )[:3]
    if ranked:
        top_str = " · ".join(f"#{i + 1} @{name} ({pts})" for i, (name, pts, _) in enumerate(ranked))
        top_text = html.escape(truncate(top_str, 46))
    else:
        top_text = "Waiting for first bucket!"

    streak_badge = html.escape(f"STREAK {cur_streak} · BEST {best_streak} · {total_plays} PLAYS")

    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1200 220" width="100%" role="img" aria-label="Court Duel Live Community Scoreboard">
  <defs>
    <clipPath id="board-clip">
      <rect x="1" y="1" width="1198" height="218" rx="16"/>
    </clipPath>
    <clipPath id="bar-clip">
      <rect x="{bar_x}" y="{bar_y}" width="{bar_w}" height="{bar_h}" rx="7"/>
    </clipPath>
    <linearGradient id="board-bg" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="{bg_stops[0]}"/>
      <stop offset="100%" stop-color="{bg_stops[1]}"/>
    </linearGradient>
    <linearGradient id="board-hairline" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="{hairline_a}" stop-opacity="0.95"/>
      <stop offset="50%" stop-color="{hairline_b}" stop-opacity="0.75"/>
      <stop offset="100%" stop-color="{hairline_b}" stop-opacity="0"/>
    </linearGradient>
    <pattern id="board-dots" width="24" height="24" patternUnits="userSpaceOnUse">
      <circle cx="1.5" cy="1.5" r="1.05" fill="{grid_color}"/>
    </pattern>
  </defs>

  <g clip-path="url(#board-clip)">
    <rect x="1" y="1" width="1198" height="218" rx="16" fill="url(#board-bg)"/>
    <rect x="1" y="1" width="1198" height="218" fill="url(#board-dots)"/>
    <rect x="28" y="1" width="420" height="2.5" fill="url(#board-hairline)"/>

    <!-- Header Row -->
    <text x="32" y="34" font-family="{MONO_FONT}" font-size="11.5" font-weight="700" letter-spacing="1.0" fill="{eyebrow_color}">COURT DUEL · LIVE COMMUNITY SCOREBOARD</text>
    <rect x="858" y="16" width="310" height="26" rx="13" fill="{pill_fill}" stroke="{pill_stroke}" stroke-width="1"/>
    <text x="1013" y="33" text-anchor="middle" font-family="{MONO_FONT}" font-size="10.5" font-weight="600" letter-spacing="0.6" fill="{pill_text}">{streak_badge}</text>

    <!-- Basketball Team (Left) -->
    <g transform="translate(56, 98)">
      <circle cx="0" cy="0" r="19" fill="none" stroke="{bball_color}" stroke-width="2"/>
      <line x1="-19" y1="0" x2="19" y2="0" stroke="{bball_color}" stroke-width="1.4"/>
      <line x1="0" y1="-19" x2="0" y2="19" stroke="{bball_color}" stroke-width="1.4"/>
      <path d="M -13,-13 Q -3,0 -13,13" fill="none" stroke="{bball_color}" stroke-width="1.3"/>
      <path d="M 13,-13 Q 3,0 13,13" fill="none" stroke="{bball_color}" stroke-width="1.3"/>
    </g>
    <text x="90" y="88" font-family="{MONO_FONT}" font-size="11" font-weight="700" letter-spacing="1.0" fill="{muted_color}">TEAM BASKETBALL</text>
    <text x="90" y="124"><tspan font-family="{SANS_FONT}" font-size="36" font-weight="800" fill="{bball_color}">{b_pts}</tspan><tspan dx="8" font-family="{MONO_FONT}" font-size="11.5" font-weight="600" fill="{muted_color}">PTS</tspan></text>

    <!-- Center Tug-of-War Progress Bar -->
    <rect x="{bar_x}" y="{bar_y}" width="{bar_w}" height="{bar_h}" rx="7" fill="{bar_bg}"/>
    <g clip-path="url(#bar-clip)">
      <rect x="{bar_x}" y="{bar_y}" width="{split_w}" height="{bar_h}" fill="{bball_color}"/>
      <rect x="{bar_x + split_w}" y="{bar_y}" width="{round(bar_w - split_w, 1)}" height="{bar_h}" fill="{vball_color}"/>
      <rect x="{bar_x + split_w - 1.5}" y="{bar_y - 2}" width="3" height="{bar_h + 4}" fill="{label_color}" opacity="0.85"/>
    </g>
    <text x="600" y="82" text-anchor="middle" font-family="{MONO_FONT}" font-size="10.5" font-weight="600" letter-spacing="0.8" fill="{muted_color}">BASKETBALL  VS  VOLLEYBALL</text>
    <text x="600" y="132" text-anchor="middle" font-family="{SANS_FONT}" font-size="12.5" font-weight="600" fill="{label_color}">{html.escape(lead_text)}</text>

    <!-- Volleyball Team (Right) -->
    <text x="1110" y="88" text-anchor="end" font-family="{MONO_FONT}" font-size="11" font-weight="700" letter-spacing="1.0" fill="{muted_color}">TEAM VOLLEYBALL</text>
    <text x="1110" y="124" text-anchor="end"><tspan font-family="{MONO_FONT}" font-size="11.5" font-weight="600" fill="{muted_color}">PTS</tspan><tspan dx="8" font-family="{SANS_FONT}" font-size="36" font-weight="800" fill="{vball_color}">{v_pts}</tspan></text>
    <g transform="translate(1144, 98)">
      <circle cx="0" cy="0" r="19" fill="none" stroke="{vball_color}" stroke-width="2"/>
      <path d="M -17,-7 Q 0,-12 17,-4" fill="none" stroke="{vball_color}" stroke-width="1.35"/>
      <path d="M -17,7 Q 0,0 16,9" fill="none" stroke="{vball_color}" stroke-width="1.35"/>
      <path d="M -3,-19 Q 5,0 -5,18" fill="none" stroke="{vball_color}" stroke-width="1.35"/>
    </g>

    <!-- Bottom Status Strip -->
    <rect x="28" y="158" width="1144" height="42" rx="10" fill="{strip_fill}" stroke="{strip_stroke}" stroke-width="1"/>
    <text x="44" y="183" font-family="{MONO_FONT}" font-size="11" font-weight="700" fill="{eyebrow_color}">LAST PLAY:</text>
    <text x="128" y="183" font-family="{SANS_FONT}" font-size="12.5" font-weight="500" fill="{label_color}">{last_text}</text>

    <text x="720" y="183" font-family="{MONO_FONT}" font-size="11" font-weight="700" fill="{eyebrow_color}">TOP SCORERS:</text>
    <text x="820" y="183" font-family="{SANS_FONT}" font-size="12.5" font-weight="500" fill="{muted_color}">{top_text}</text>
  </g>

  <rect x="1" y="1" width="1198" height="218" rx="16" fill="none" stroke="{card_stroke}" stroke-width="1.5"/>
</svg>
'''


def write_svgs(state: dict):
    ASSETS_DIR.mkdir(parents=True, exist_ok=True)
    (ASSETS_DIR / "court-duel-dark.svg").write_text(render_scoreboard_svg("dark", state), encoding="utf-8")
    (ASSETS_DIR / "court-duel-light.svg").write_text(render_scoreboard_svg("light", state), encoding="utf-8")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--render-only", action="store_true")
    args = parser.parse_args()

    state = json.loads(DATA_PATH.read_text(encoding="utf-8"))

    if args.render_only:
        write_svgs(state)
        print("Rendered court-duel SVGs from existing state.")
        return

    event_name = os.environ.get("EVENT_NAME", "").strip()
    raw_title = os.environ.get("ISSUE_TITLE", "").strip().lower()
    reply_file = os.environ.get("REPLY_FILE", "").strip()

    if event_name == "workflow_dispatch" and not raw_title:
        write_svgs(state)
        print("Re-rendered court-duel SVGs on manual dispatch.")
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
        badge_line = f"**Missed!** *(Streak reset to 0)*"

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
