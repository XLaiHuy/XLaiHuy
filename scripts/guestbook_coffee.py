import argparse
import base64
import html
import json
import os
import re
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA_PATH = ROOT / "data" / "guestbook.json"
ASSETS_DIR = ROOT / "assets"
CAFE_BG_PATH = ASSETS_DIR / "scenes" / "saigon-cafe.jpg"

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

ACTIONS = {
    "cafe:caphe": {
        "key": "caphe",
        "tag": "CAFÉ",
        "label": "Cà Phê Sữa Đá",
        "color": "#e06c3a",
        "default_note": "Dropped by for an iced Saigon milk coffee!",
        "reply": "☕ Cảm ơn bạn đã ghé quán làm ly **Cà Phê Sữa Đá**!",
    },
    "cafe:trada": {
        "key": "trada",
        "tag": "TRÀ",
        "label": "Trà Đá",
        "color": "#7fa676",
        "default_note": "Chilling at the sidewalk stall with iced tea!",
        "reply": "🍵 Mời bạn ly **Trà Đá** mát lạnh — cảm ơn đã ghé thăm!",
    },
    "cafe:nakama": {
        "key": "nakama",
        "tag": "OP",
        "label": "Nakama Say Hi",
        "color": "#f4b860",
        "default_note": "Ahoy nakama! Set sail for the Grand Line!",
        "reply": "🏴‍☠️ Yo nakama! Đã ghi tên lên bảng gỗ quán cà phê Sài Gòn!",
    },
    "cafe:work": {
        "key": "work",
        "tag": "WORK",
        "label": "Let's Connect",
        "color": "#d6cab8",
        "default_note": "Open to collaborating on AI systems & builds!",
        "reply": "💼 Cảm ơn đã kết nối — Huy sẽ phản hồi bạn sớm qua email/LinkedIn!",
    },
}

KIND_COLORS = {
    "caphe": "#e06c3a",
    "trada": "#7fa676",
    "nakama": "#f4b860",
    "work": "#d6cab8",
}

KIND_TAGS = {
    "caphe": "CAFÉ",
    "trada": "TRÀ",
    "nakama": "OP",
    "work": "WORK",
}

PLACEHOLDER_PATTERNS = (
    r"^\s*write a short guestbook note",
    r"^\s*say hi or leave a note",
    r"^\s*optional note",
    r"^\s*type your message here",
)


def merge_row_rects(
    rows: list[str], ox: int, oy: int, px: int, color_map: dict[str, str], indent: str = "    "
) -> list[str]:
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
                    f'{indent}<rect x="{ox + start * px}" y="{oy + r_idx * px}" '
                    f'width="{(c - start) * px}" height="{px}" fill="{color_map[ch]}"/>'
                )
            else:
                c += 1
    return rects


def draw_pixel_digits(num_str: str, x: int, y: int, scale: int, fill: str, shadow_fill: str) -> tuple[str, int]:
    parts = []
    cx = x
    for ch in num_str:
        glyph = DIGITS_5X7.get(ch, DIGITS_5X7["0"])
        parts.extend(merge_row_rects(glyph, cx + 2, y + 2, scale, {"1": shadow_fill}, "    "))
        parts.extend(merge_row_rects(glyph, cx, y, scale, {"1": fill}, "    "))
        cx += 6 * scale
    return "\n".join(parts), max(0, cx - x - scale)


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


def sanitize_note(raw: str, default_note: str) -> str:
    text = (raw or "").replace("\r", " ").replace("\n", " ").strip()
    # Strip markdown image/link syntax -> keep label if safe
    text = re.sub(r"!\[[^\]]*\]\([^)]*\)", "", text)
    text = re.sub(r"\[([^\]]+)\]\([^)]*\)", r"\1", text)
    # Strip URLs & HTML tags & control characters
    text = re.sub(r"https?://\S+|www\.\S+", "", text, flags=re.IGNORECASE)
    text = re.sub(r"<[^>]+>", "", text)
    text = re.sub(r"[\x00-\x1f\x7f<>`]", "", text)
    text = re.sub(r"\s+", " ", text).strip()
    for pat in PLACEHOLDER_PATTERNS:
        if re.match(pat, text, flags=re.IGNORECASE):
            text = ""
            break
    if not text:
        return default_note[:58]
    if len(text) > 58:
        return text[:57].rstrip() + "…"
    return text


def render_guestbook_svg(theme: str, state: dict) -> str:
    is_dark = theme == "dark"
    bg = "#171312" if is_dark else "#f5efe4"
    strip_bg = "#1c1614" if is_dark else "#ece3d3"
    border = "#4a3c34" if is_dark else "#5c4d42"
    bevel = "#332924" if is_dark else "#ffffff"
    ink = "#faf3e8" if is_dark else "#1e1815"
    muted = "#b8ab9d" if is_dark else "#63584f"
    accent = "#e06c3a" if is_dark else "#c85424"
    sage = "#7fa676" if is_dark else "#4f7348"

    cafe_b64 = base64.b64encode(CAFE_BG_PATH.read_bytes()).decode("ascii")
    counts = state.get("counts") or {}
    total_visits = int(state.get("total_visits", 0))
    entries = list(state.get("entries") or [])[:4]

    counter_specs = [
        ("CÀ PHÊ", int(counts.get("caphe", 0)), "#e06c3a", 44),
        ("TRÀ ĐÁ", int(counts.get("trada", 0)), "#7fa676", 168),
        ("NAKAMA", int(counts.get("nakama", 0)), "#f4b860", 292),
        ("CONNECT", int(counts.get("work", 0)), "#d6cab8", 416),
    ]
    counter_elems = []
    for label, val, col, cx in counter_specs:
        digits_svg, _ = draw_pixel_digits(str(val), cx + 12, 162, 3, col, "#0d0908")
        counter_elems.append(
            f'    <rect x="{cx}" y="128" width="110" height="88" fill="#120d0b" opacity="0.90"/>\n'
            f'    <rect x="{cx}" y="128" width="110" height="2" fill="{col}"/>\n'
            f'    <rect x="{cx}" y="214" width="110" height="2" fill="#4a3c34"/>\n'
            f'    <rect x="{cx}" y="128" width="2" height="88" fill="#4a3c34"/>\n'
            f'    <rect x="{cx + 108}" y="128" width="2" height="88" fill="#4a3c34"/>\n'
            f'    <text x="{cx + 12}" y="148" font-family="{MONO_FONT}" font-size="10.5" font-weight="700" letter-spacing="0.5" fill="{col}">{html.escape(label)}</text>\n'
            f'{digits_svg}'
        )

    entry_elems = []
    for i in range(4):
        ey = 132 + i * 24
        entry_elems.append(f'    <rect x="592" y="{ey + 7}" width="566" height="1" fill="#3a2f29" opacity="0.55"/>')
        if i < len(entries):
            entry = entries[i]
            kind = entry.get("kind", "caphe")
            tag = KIND_TAGS.get(kind, "CAFÉ")
            tcol = KIND_COLORS.get(kind, "#e06c3a")
            user = html.escape(sanitize_author(str(entry.get("user", "guest"))))
            note = html.escape(sanitize_note(str(entry.get("note", "")), "Dropped by!"))
            date_mmdd = html.escape(str(entry.get("date", ""))[-5:])
            entry_elems.append(
                f'    <rect x="592" y="{ey - 11}" width="44" height="16" fill="{tcol}" opacity="0.22"/>\n'
                f'    <text x="614" y="{ey}" text-anchor="middle" font-family="{MONO_FONT}" font-size="9.5" font-weight="700" fill="{tcol}">{tag}</text>\n'
                f'    <text x="646" y="{ey}" font-family="{MONO_FONT}" font-size="11" font-weight="700" fill="#f5efe4">@{user}</text>\n'
                f'    <text x="760" y="{ey}" font-family="{SANS_FONT}" font-size="11.5" font-weight="500" fill="#dfd4c5">{note}</text>\n'
                f'    <text x="1158" y="{ey}" text-anchor="end" font-family="{MONO_FONT}" font-size="10" font-weight="600" fill="#9d9082">{date_mmdd}</text>'
            )
        else:
            slot_hint = "empty chalk line — click any drink button below to sign!" if i == len(entries) else "awaiting next visitor..."
            entry_elems.append(
                f'    <text x="596" y="{ey}" font-family="{MONO_FONT}" font-size="10.5" fill="#6b5e54">[{i + 1}] {slot_hint}</text>'
            )

    bulbs = [
        (82, 66, "bulb-a"),
        (184, 58, "bulb-b"),
        (308, 60, "bulb-a"),
        (486, 56, "bulb-b"),
        (648, 62, "bulb-a"),
        (812, 54, "bulb-b"),
        (968, 56, "bulb-a"),
        (1118, 58, "bulb-b"),
    ]
    bulb_elems = "\n".join(
        f'    <rect class="{cls}" x="{bx}" y="{by}" width="10" height="10" fill="#f7d894"/>'
        for bx, by, cls in bulbs
    )

    visit_label = "VISITOR" if total_visits == 1 else "VISITORS"
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1200 550" width="100%" shape-rendering="crispEdges" role="img" aria-label="Saigon Coffee and Guestbook Board">
  <defs>
    <clipPath id="cafe-clip">
      <rect x="4" y="4" width="1192" height="500"/>
    </clipPath>
    <style>
      .bulb-a {{ animation: bulbGlow 2.8s steps(2) infinite; }}
      .bulb-b {{ animation: bulbGlow 3.4s steps(2) 1.3s infinite; }}
      .steam-a {{ animation: steamUp 3.2s steps(6) infinite; }}
      .steam-b {{ animation: steamUp 3.2s steps(6) 1.1s infinite; }}
      .steam-c {{ animation: steamUp 3.2s steps(6) 2.2s infinite; }}
      @keyframes bulbGlow {{
        0%, 100% {{ opacity: 0.30; }}
        50% {{ opacity: 0.72; }}
      }}
      @keyframes steamUp {{
        0% {{ transform: translateY(0px); opacity: 0; }}
        30% {{ opacity: 0.65; }}
        80% {{ opacity: 0.30; }}
        100% {{ transform: translateY(-26px); opacity: 0; }}
      }}
    </style>
  </defs>

{pixel_frame(2, 2, 1196, 546, 4, 2, bg, border, bevel)}

  <!-- Native 1:1 HD Saigon Sidewalk Cafe Scene (1200x500) -->
  <g clip-path="url(#cafe-clip)">
    <image href="data:image/jpeg;base64,{cafe_b64}" x="0" y="4" width="1200" height="500" preserveAspectRatio="xMidYMid slice"/>
{bulb_elems}
    <!-- Animated Phin Coffee & Mug Steam -->
    <g>
      <rect class="steam-a" x="276" y="256" width="4" height="4" fill="#f5efe4"/>
      <rect class="steam-b" x="282" y="250" width="4" height="4" fill="#e8ddd0"/>
      <rect class="steam-c" x="358" y="274" width="4" height="4" fill="#f5efe4"/>
      <rect class="steam-a" x="452" y="302" width="4" height="4" fill="#f5efe4"/>
    </g>
  </g>

  <!-- Left HUD Panel: Sidewalk Drink Counters -->
  <g>
    <rect x="30" y="76" width="516" height="158" fill="#0c0807" opacity="0.72"/>
    <rect x="26" y="72" width="516" height="158" fill="#171312" opacity="0.93"/>
    <rect x="26" y="72" width="516" height="28" fill="#221b18"/>
    <rect x="26" y="72" width="516" height="2" fill="#e06c3a"/>
    <rect x="26" y="100" width="516" height="2" fill="#4a3c34"/>
    <rect x="26" y="228" width="516" height="2" fill="#4a3c34"/>
    <rect x="26" y="72" width="2" height="158" fill="#4a3c34"/>
    <rect x="540" y="72" width="2" height="158" fill="#4a3c34"/>
    <text x="44" y="90" font-family="{MONO_FONT}" font-size="11.5" font-weight="700" letter-spacing="0.8" fill="#f5efe4">SAIGON SIDEWALK BAR // COUNTER</text>
    <text x="524" y="90" text-anchor="end" font-family="{MONO_FONT}" font-size="11" font-weight="700" fill="#f4b860">{total_visits} {visit_label}</text>
{chr(10).join(counter_elems)}
  </g>

  <!-- Right Chalkboard Panel: Guestbook Notes -->
  <g>
    <rect x="578" y="76" width="598" height="158" fill="#0c0807" opacity="0.72"/>
    <rect x="574" y="72" width="598" height="158" fill="#171312" opacity="0.93"/>
    <rect x="574" y="72" width="598" height="28" fill="#221b18"/>
    <rect x="574" y="72" width="598" height="2" fill="#7fa676"/>
    <rect x="574" y="100" width="598" height="2" fill="#4a3c34"/>
    <rect x="574" y="228" width="598" height="2" fill="#4a3c34"/>
    <rect x="574" y="72" width="2" height="158" fill="#4a3c34"/>
    <rect x="1170" y="72" width="2" height="158" fill="#4a3c34"/>
    <text x="592" y="90" font-family="{MONO_FONT}" font-size="11.5" font-weight="700" letter-spacing="0.8" fill="#f5efe4">CHALKBOARD // RECENT GUESTS</text>
    <text x="1156" y="90" text-anchor="end" font-family="{MONO_FONT}" font-size="10.5" font-weight="600" fill="#b0a496">LIVE VIA ISSUES</text>
{chr(10).join(entry_elems)}
  </g>

  <!-- Bottom Strip -->
  <rect x="4" y="504" width="1192" height="2" fill="{border}"/>
  <rect x="4" y="506" width="1192" height="40" fill="{strip_bg}"/>
  <text x="24" y="531" font-family="{MONO_FONT}" font-size="11.5" font-weight="700" fill="{accent}">ROOFTOP CAFÉ:</text>
  <text x="142" y="531" font-family="{SANS_FONT}" font-size="13" font-weight="500" fill="{ink}">Click any button below to pour a drink &amp; sign the chalkboard in ~15s via GitHub Actions.</text>
  <text x="1176" y="531" text-anchor="end" font-family="{MONO_FONT}" font-size="11" font-weight="700" fill="{sage}">OPEN 24/7 · SAIGON</text>
</svg>
'''


def update_readme_cache_buster(total_visits: int) -> None:
    readme_path = ROOT / "README.md"
    if not readme_path.exists():
        return
    txt = readme_path.read_text(encoding="utf-8")
    updated = re.sub(
        r"(guestbook-(?:dark|light)\.svg)(\?v=\d+)?",
        rf"\1?v={total_visits}",
        txt,
    )
    if updated != txt:
        readme_path.write_text(updated, encoding="utf-8", newline="\n")


def write_svgs(state: dict, bump_readme: bool = True) -> None:
    ASSETS_DIR.mkdir(parents=True, exist_ok=True)
    for theme in ("dark", "light"):
        svg_str = render_guestbook_svg(theme, state)
        ET.fromstring(svg_str)
        (ASSETS_DIR / f"guestbook-{theme}.svg").write_text(svg_str, encoding="utf-8", newline="\n")
    if bump_readme:
        update_readme_cache_buster(int(state.get("total_visits", 0)))


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--render-only", action="store_true")
    parser.add_argument("--data-path", type=Path, default=DATA_PATH)
    parser.add_argument("--out-dir", type=Path, default=None)
    args = parser.parse_args()

    state = json.loads(args.data_path.read_text(encoding="utf-8"))

    if args.render_only:
        write_svgs(state, bump_readme=True)
        print("Rendered Saigon Coffee & Guestbook SVGs from existing state.")
        return

    event_name = os.environ.get("EVENT_NAME", "").strip()
    raw_title = os.environ.get("ISSUE_TITLE", "").strip().lower()
    raw_body = os.environ.get("ISSUE_BODY", "")
    reply_file = os.environ.get("REPLY_FILE", "").strip()

    if event_name == "workflow_dispatch" and not raw_title:
        write_svgs(state, bump_readme=True)
        print("Re-rendered Saigon Coffee & Guestbook SVGs on manual dispatch.")
        return

    action = ACTIONS.get(raw_title)
    if not action:
        msg = (
            "Unrecognized guestbook action! Use one of the buttons on the profile README: "
            "`cafe:caphe`, `cafe:trada`, `cafe:nakama`, or `cafe:work`.\n\n"
            "[Back to @XLaiHuy's Profile](https://github.com/XLaiHuy)\n"
        )
        if reply_file:
            Path(reply_file).write_text(msg, encoding="utf-8")
        print(f"Ignored unrecognized guestbook title: {raw_title}")
        return

    author = sanitize_author(os.environ.get("ISSUE_AUTHOR", ""))
    note = sanitize_note(raw_body, action["default_note"])
    ict = timezone(timedelta(hours=7))
    today_ict = datetime.now(ict).strftime("%Y-%m-%d")

    counts = state.setdefault("counts", {"caphe": 0, "trada": 0, "nakama": 0, "work": 0})
    key = action["key"]
    counts[key] = int(counts.get(key, 0)) + 1
    state["total_visits"] = int(state.get("total_visits", 0)) + 1

    entries = list(state.get("entries") or [])
    entries.insert(0, {"user": author, "kind": key, "note": note, "date": today_ict})
    state["entries"] = entries[:20]

    args.data_path.write_text(json.dumps(state, indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
    if args.out_dir is not None:
        args.out_dir.mkdir(parents=True, exist_ok=True)
        for theme in ("dark", "light"):
            svg_str = render_guestbook_svg(theme, state)
            ET.fromstring(svg_str)
            (args.out_dir / f"guestbook-{theme}.svg").write_text(svg_str, encoding="utf-8", newline="\n")
    else:
        write_svgs(state, bump_readme=True)

    reply_md = (
        f"### {action['reply']}\n\n"
        f"> **@{author}**: \"{note}\"\n\n"
        f"| ☕ Cà Phê | 🍵 Trà Đá | 🏴‍☠️ Nakama | 💼 Connect | Total Visits |\n"
        f"| :---: | :---: | :---: | :---: | :---: |\n"
        f"| **{counts.get('caphe', 0)}** | **{counts.get('trada', 0)}** | **{counts.get('nakama', 0)}** | **{counts.get('work', 0)}** | **{state['total_visits']}** |\n\n"
        f"[Back to @XLaiHuy's Profile](https://github.com/XLaiHuy)\n"
    )
    if reply_file:
        Path(reply_file).write_text(reply_md, encoding="utf-8")

    print(f"Processed {raw_title} by @{author}: total_visits={state['total_visits']}")


if __name__ == "__main__":
    main()
