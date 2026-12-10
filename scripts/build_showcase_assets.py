import base64
import html
import io
import json
import xml.etree.ElementTree as ET
from pathlib import Path

from PIL import Image, ImageFilter, ImageOps

ROOT = Path(__file__).resolve().parent.parent
ASSETS_DIR = ROOT / "assets"
CARDS_DIR = ASSETS_DIR / "cards"
PORFOLIO_IMG_DIR = ROOT.parent / "Porfolio" / "src" / "assets" / "images" / "projects"
GIPS_ARCH_PATH = (
    Path(r"C:\Users\HUY\.gemini\antigravity\brain\1bdaa223-5c13-4dc0-a4f8-d70e32c1396f\scratch\gips-dora-arch.png")
)
GIPS_FIG1_PATH = (
    Path(r"C:\Users\HUY\.gemini\antigravity\brain\1bdaa223-5c13-4dc0-a4f8-d70e32c1396f\scratch\gips-dora-fig1.png")
)

MONO_FONT = "'JetBrains Mono', ui-monospace, SFMono-Regular, Menlo, Consolas, monospace"
SANS_FONT = "'Segoe UI', -apple-system, BlinkMacSystemFont, Roboto, Helvetica, Arial, sans-serif"


def merge_row_rects(
    rows: list[str], ox: int, oy: int, px: int, color_map: dict[str, str], indent: str = "  "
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


def encode_preview_jpeg(src: Path, target_w: int, target_h: int, mode: str = "cover") -> str:
    with Image.open(src) as raw:
        im = raw.convert("RGB")
        if mode == "contain":
            canvas = Image.new("RGB", (target_w, target_h), (247, 243, 235))
            inner = ImageOps.contain(im, (target_w - 16, target_h - 12), Image.Resampling.LANCZOS)
            inner = inner.filter(ImageFilter.UnsharpMask(radius=0.6, percent=70, threshold=2))
            ox = (target_w - inner.width) // 2
            oy = (target_h - inner.height) // 2
            canvas.paste(inner, (ox, oy))
            out_im = canvas
        else:
            out_im = ImageOps.fit(im, (target_w, target_h), method=Image.Resampling.LANCZOS, centering=(0.5, 0.35))
            out_im = out_im.filter(ImageFilter.UnsharpMask(radius=0.6, percent=65, threshold=2))

        buf = io.BytesIO()
        out_im.save(buf, format="JPEG", quality=83, subsampling=0, optimize=True)
        return base64.b64encode(buf.getvalue()).decode("ascii")


PROJECTS = [
    {
        "slug": "gips-dora",
        "title": "GIPS-DoRA",
        "category": "RESEARCH",
        "status": "PAPER · DATA",
        "accent": "#e06c3a",
        "accent_light": "#c85424",
        "desc": "Provenance-guided DoRA for Vietnamese AI-text detection",
        "tags": ["PyTorch", "GIPS Basis", "XLM-R + CRF"],
        "image": GIPS_ARCH_PATH,
        "fit": "contain",
        "image2": GIPS_FIG1_PATH,
        "fit2": "contain",
        "is_live": False,
        "delay": "0s",
    },
    {
        "slug": "acd-clip",
        "title": "ACD-CLIP++",
        "category": "VISION",
        "status": "THESIS",
        "accent": "#f4b860",
        "accent_light": "#b57618",
        "desc": "Cross-domain zero-shot anomaly localization with CLIP",
        "tags": ["OpenCLIP", "Conv-LoRA", "Zero-Shot"],
        "image": PORFOLIO_IMG_DIR / "acdclip-cover.webp",
        "fit": "cover",
        "image2": PORFOLIO_IMG_DIR / "acdclip-arch.webp",
        "fit2": "contain",
        "is_live": False,
        "delay": "-1.5s",
    },
    {
        "slug": "fincopilot",
        "title": "FinCopilot AI",
        "category": "AI APP",
        "status": "LIVE APP",
        "accent": "#7fa676",
        "accent_light": "#4f7348",
        "desc": "Personal finance & anti-scam defense blending AI + rules",
        "tags": ["Next.js 15", "NestJS 11", "Decimal.js"],
        "image": PORFOLIO_IMG_DIR / "fincopilot-cover.webp",
        "fit": "cover",
        "image2": PORFOLIO_IMG_DIR / "fincopilot-radar.webp",
        "fit2": "contain",
        "is_live": True,
        "delay": "-3.0s",
    },
    {
        "slug": "smart-llm",
        "title": "Smart LLM Optimizer",
        "category": "LLM SYS",
        "status": "FULL-STACK",
        "accent": "#e06c3a",
        "accent_light": "#c85424",
        "desc": "Dynamic multi-LLM Pareto routing & context compaction",
        "tags": ["FastAPI", "Next.js", "6-Query ML"],
        "image": PORFOLIO_IMG_DIR / "smartllm-cover.webp",
        "fit": "cover",
        "image2": PORFOLIO_IMG_DIR / "smartllm-pareto.webp",
        "fit2": "contain",
        "is_live": False,
        "delay": "-4.5s",
    },
    {
        "slug": "signemo",
        "title": "SignEmo",
        "category": "EDGE PWA",
        "status": "LIVE PWA",
        "accent": "#7fa676",
        "accent_light": "#4f7348",
        "desc": "100% on-device Vietnamese Sign Language & speech PWA",
        "tags": ["WebGPU", "WASM", "MediaPipe"],
        "image": PORFOLIO_IMG_DIR / "signemo-cover.webp",
        "fit": "cover",
        "image2": PORFOLIO_IMG_DIR / "signemo-conversation.webp",
        "fit2": "contain",
        "is_live": True,
        "delay": "-6.0s",
    },
    {
        "slug": "airsense",
        "title": "AirSense AI",
        "category": "WEB GIS",
        "status": "LIVE GIS",
        "accent": "#f4b860",
        "accent_light": "#b57618",
        "desc": "Urban air quality Web GIS, GraphRAG & clean-route A*",
        "tags": ["MapLibre", "FastAPI", "PostGIS"],
        "image": PORFOLIO_IMG_DIR / "airsense-cover.webp",
        "fit": "cover",
        "image2": PORFOLIO_IMG_DIR / "airsense-secondary.webp",
        "fit2": "contain",
        "is_live": True,
        "delay": "-7.5s",
    },
]


def render_project_card(proj: dict, theme: str, img1_b64: str, img2_b64: str) -> str:
    is_dark = theme == "dark"
    bg = "#171312" if is_dark else "#f5efe4"
    header_bg = "#221b18" if is_dark else "#ece3d3"
    pill_bg = "#251d1a" if is_dark else "#e7dcc9"
    pill_bd = "#4a3c34" if is_dark else "#b5a695"
    border = "#4a3c34" if is_dark else "#5c4d42"
    bevel = "#332924" if is_dark else "#ffffff"
    ink = "#faf3e8" if is_dark else "#1e1815"
    muted = "#c2b5a6" if is_dark else "#5c5047"
    accent = proj["accent"] if is_dark else proj["accent_light"]

    cat = html.escape(proj["category"])
    status = html.escape(proj["status"])
    title = html.escape(proj["title"])
    desc = html.escape(proj["desc"])
    delay = proj["delay"]
    dot_cls = ' class="live-dot"' if proj["is_live"] else ""
    live_css = (
        "\n      .live-dot { animation: liveBlink 1.3s steps(1) infinite; }"
        "\n      @keyframes liveBlink { 0%, 54% { opacity: 1; } 55%, 100% { opacity: 0.2; } }"
        if proj["is_live"]
        else ""
    )

    tag_elems = []
    tx = 16
    for tag in proj["tags"]:
        tw = max(72, len(tag) * 7 + 20)
        tag_elems.append(
            f'  <rect x="{tx}" y="358" width="{tw}" height="24" fill="{pill_bg}"/>\n'
            f'  <rect x="{tx}" y="358" width="{tw}" height="1.5" fill="{pill_bd}"/>\n'
            f'  <rect x="{tx}" y="380.5" width="{tw}" height="1.5" fill="{pill_bd}"/>\n'
            f'  <rect x="{tx}" y="358" width="1.5" height="24" fill="{pill_bd}"/>\n'
            f'  <rect x="{tx + tw - 1.5}" y="358" width="1.5" height="24" fill="{pill_bd}"/>\n'
            f'  <text x="{tx + tw / 2:.1f}" y="374" text-anchor="middle" font-family="{MONO_FONT}" font-size="11" font-weight="600" fill="{ink}">{html.escape(tag)}</text>'
        )
        tx += tw + 8

    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 580 400" width="100%" shape-rendering="crispEdges" role="img" aria-label="{title} Project Card">
  <defs>
    <style>
      .slide2 {{ opacity: 0; animation: cardSwap 9s steps(1) {delay} infinite; }}
      .dot1 {{ opacity: 1; animation: dotOne 9s steps(1) {delay} infinite; }}
      .dot2 {{ opacity: 0.3; animation: dotTwo 9s steps(1) {delay} infinite; }}
      @keyframes cardSwap {{ 0%, 49% {{ opacity: 0; }} 50%, 100% {{ opacity: 1; }} }}
      @keyframes dotOne {{ 0%, 49% {{ opacity: 1; }} 50%, 100% {{ opacity: 0.3; }} }}
      @keyframes dotTwo {{ 0%, 49% {{ opacity: 0.3; }} 50%, 100% {{ opacity: 1; }} }}{live_css}
    </style>
  </defs>
{pixel_frame(2, 2, 576, 396, 4, 2, bg, border, bevel)}
  <rect x="4" y="4" width="572" height="32" fill="{header_bg}"/>
  <rect x="4" y="36" width="572" height="2" fill="{border}"/>
  <rect x="6" y="6" width="6" height="28" fill="{accent}"/>

  <text x="22" y="24" font-family="{MONO_FONT}" font-size="11.5" font-weight="700" letter-spacing="0.8" fill="{accent}">[{cat}]</text>
  <rect{dot_cls} x="552" y="16" width="8" height="8" fill="{accent}"/>
  <text x="544" y="24" text-anchor="end" font-family="{MONO_FONT}" font-size="11" font-weight="700" letter-spacing="0.5" fill="{muted}">{status}</text>

  <!-- Crisp 1:1 544x244 Dual-Slide Preview Viewport -->
  <rect x="16" y="46" width="548" height="248" fill="{border}"/>
  <image href="data:image/jpeg;base64,{img1_b64}" x="18" y="48" width="544" height="244" preserveAspectRatio="xMidYMid slice"/>
  <image class="slide2" href="data:image/jpeg;base64,{img2_b64}" x="18" y="48" width="544" height="244" preserveAspectRatio="xMidYMid slice"/>

  <!-- Card Title, Subtitle, Pixel Stack Tags & 2-Slide Dots -->
  <text x="16" y="320" font-family="{SANS_FONT}" font-size="19.5" font-weight="700" fill="{ink}">{title}</text>
  <text x="16" y="343" font-family="{SANS_FONT}" font-size="13" font-weight="500" fill="{muted}">{desc}</text>
{chr(10).join(tag_elems)}
  <rect class="dot1" x="546" y="367" width="7" height="7" fill="{accent}"/>
  <rect class="dot2" x="557" y="367" width="7" height="7" fill="{accent}"/>
</svg>
'''


SPRITE_LLM = [
    "....AA....",
    "..AAAAAA..",
    ".AAYYYYAA.",
    "AAYAAAAYAA",
    "AYYAAAAYYA",
    "AAYYYYYYAA",
    ".AAYYYYAA.",
    "...AAAA...",
    "..AA..AA..",
    "..........",
]

SPRITE_VISION = [
    "..........",
    "..OOOOOO..",
    ".OOCCCCOO.",
    "OOCYYYYCOO",
    "OCYYKKYYCO",
    "OCYYKKYYCO",
    "OOCYYYYCOO",
    ".OOCCCCOO.",
    "..OOOOOO..",
    "..........",
]

SPRITE_EDGE = [
    "..M....M..",
    ".MMMMMMMM.",
    "MMGGGGGGMM",
    "MGGYYYYGGM",
    "MGYYAAYYGM",
    "MGGYYYYGGM",
    "MMGGGGGGMM",
    ".MMMMMMMM.",
    "..M....M..",
    "..........",
]

SPRITE_WEB = [
    "MMMMMMMMMM",
    "MAAMMMMMMM",
    "MMMMMMMMMM",
    "MGGGGGGGGM",
    "MGGCCCCGGM",
    "MGGCCCCGGM",
    "MGGGGGGGGM",
    "MMMMMMMMMM",
    "..MMMMMM..",
    ".MMMMMMMM.",
]


def render_stack_rpg_svg(theme: str) -> str:
    is_dark = theme == "dark"
    bg = "#171312" if is_dark else "#f5efe4"
    header_bg = "#221b18" if is_dark else "#ece3d3"
    slot_bg = "#1d1715" if is_dark else "#fbf7ef"
    slot_hdr = "#27201d" if is_dark else "#efe7d9"
    pill_bg = "#28201d" if is_dark else "#e7dcc9"
    pill_bd = "#4f4038" if is_dark else "#b5a695"
    border = "#4a3c34" if is_dark else "#5c4d42"
    bevel = "#332924" if is_dark else "#ffffff"
    ink = "#faf3e8" if is_dark else "#1e1815"
    muted = "#b0a496" if is_dark else "#63584f"

    c_terra = "#e06c3a" if is_dark else "#c85424"
    c_amber = "#f4b860" if is_dark else "#b57618"
    c_sage = "#7fa676" if is_dark else "#4f7348"
    c_sand = "#d6cab8" if is_dark else "#6f6052"

    cmap = {
        "A": c_terra,
        "Y": "#f7d894" if is_dark else "#e8b054",
        "O": c_amber,
        "C": "#f5efe4" if is_dark else "#fffdf8",
        "K": "#171312",
        "M": c_sand,
        "G": c_sage,
    }

    slots = [
        {
            "num": "SLOT 01",
            "title": "LLM & RETRIEVAL",
            "color": c_terra,
            "sprite": SPRITE_LLM,
            "rows": [
                ["Multi-LLM Routing", "Hybrid Vector + BM25", "GraphRAG"],
                ["Function Calling", "Guardrails & Eval", "Context Compaction"],
            ],
        },
        {
            "num": "SLOT 02",
            "title": "VISION & MULTIMODAL",
            "color": c_amber,
            "sprite": SPRITE_VISION,
            "rows": [
                ["PyTorch", "OpenCLIP", "YOLOX & ByteTrack"],
                ["OSNet Re-ID", "MediaPipe", "PhoWhisper ASR"],
            ],
        },
        {
            "num": "SLOT 03",
            "title": "EDGE & INFRA",
            "color": c_sage,
            "sprite": SPRITE_EDGE,
            "rows": [
                ["NVIDIA Jetson Orin", "ONNX Runtime", "WebGPU & WASM"],
                ["Multi-Stream RTSP", "Docker", "OCI & GitHub Actions"],
            ],
        },
        {
            "num": "SLOT 04",
            "title": "BACKEND & WEB",
            "color": c_sand,
            "sprite": SPRITE_WEB,
            "rows": [
                ["Python · FastAPI", "TypeScript", "React 19 · Next.js 15"],
                ["PostgreSQL / PostGIS", "Prisma · NestJS", "Redis"],
            ],
        },
    ]

    slot_elems = []
    for idx, slot in enumerate(slots):
        col = idx % 2
        row = idx // 2
        sx = 18 + col * 590
        sy = 58 + row * 160
        sw, sh = 574, 146
        scol = slot["color"]

        slot_elems.append(pixel_frame(sx, sy, sw, sh, 3, 2, slot_bg, border, bevel))
        slot_elems.append(f'  <rect x="{sx + 2}" y="{sy + 2}" width="{sw - 4}" height="34" fill="{slot_hdr}"/>')
        slot_elems.append(f'  <rect x="{sx + 2}" y="{sy + 36}" width="{sw - 4}" height="2" fill="{border}"/>')
        slot_elems.append(f'  <rect x="{sx + 4}" y="{sy + 4}" width="6" height="30" fill="{scol}"/>')
        slot_elems.append(f'  <g class="slot-ico slot-ico-{idx}">')
        slot_elems.extend(merge_row_rects(slot["sprite"], sx + 18, sy + 9, 2, cmap, "    "))
        slot_elems.append("  </g>")
        slot_elems.append(
            f'  <text x="{sx + 46}" y="{sy + 24}" font-family="{MONO_FONT}" font-size="12" font-weight="700" letter-spacing="0.7">'
            f'<tspan fill="{scol}">{slot["num"]}</tspan>'
            f'<tspan dx="8" fill="{ink}">// {html.escape(slot["title"])}</tspan>'
            f'</text>'
        )
        slot_elems.append(f'  <rect x="{sx + sw - 54}" y="{sy + 14}" width="38" height="10" fill="{scol}" opacity="0.22"/>')
        slot_elems.append(f'  <rect x="{sx + sw - 54}" y="{sy + 14}" width="28" height="10" fill="{scol}"/>')
        slot_elems.append(f'  <rect class="xp-a" x="{sx + sw - 26}" y="{sy + 14}" width="5" height="10" fill="{scol}"/>')
        slot_elems.append(f'  <rect class="xp-b" x="{sx + sw - 21}" y="{sy + 14}" width="5" height="10" fill="{scol}"/>')

        for r_i, item_row in enumerate(slot["rows"]):
            px = sx + 18
            py = sy + 52 + r_i * 42
            for item in item_row:
                iw = max(92, len(item) * 7.6 + 22)
                slot_elems.append(
                    f'  <rect x="{px}" y="{py}" width="{iw:.0f}" height="30" fill="{pill_bg}"/>\n'
                    f'  <rect x="{px}" y="{py}" width="{iw:.0f}" height="2" fill="{pill_bd}"/>\n'
                    f'  <rect x="{px}" y="{py + 28}" width="{iw:.0f}" height="2" fill="{pill_bd}"/>\n'
                    f'  <rect x="{px}" y="{py}" width="2" height="30" fill="{pill_bd}"/>\n'
                    f'  <rect x="{px + iw - 2:.0f}" y="{py}" width="2" height="30" fill="{pill_bd}"/>\n'
                    f'  <rect x="{px + 2}" y="{py + 2}" width="3" height="26" fill="{scol}"/>\n'
                    f'  <text x="{px + iw / 2 + 1:.1f}" y="{py + 19}" text-anchor="middle" font-family="{MONO_FONT}" font-size="11.5" font-weight="600" fill="{ink}">{html.escape(item)}</text>'
                )
                px += int(round(iw)) + 10

    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1200 382" width="100%" shape-rendering="crispEdges" role="img" aria-label="Core Stack RPG Equipment Loadout">
  <defs>
    <style>
      .stack-dot {{ animation: stackPulse 1.4s steps(1) infinite; }}
      .slot-ico-0 {{ animation: slotBob 2.6s steps(2) 0s infinite; }}
      .slot-ico-1 {{ animation: slotBob 2.6s steps(2) 0.6s infinite; }}
      .slot-ico-2 {{ animation: slotBob 2.6s steps(2) 1.2s infinite; }}
      .slot-ico-3 {{ animation: slotBob 2.6s steps(2) 1.8s infinite; }}
      .xp-a {{ animation: xpTick 2.4s steps(4) infinite; }}
      .xp-b {{ animation: xpTick 2.4s steps(4) 0.6s infinite; }}
      @keyframes stackPulse {{ 0%, 54% {{ opacity: 1; }} 55%, 100% {{ opacity: 0.25; }} }}
      @keyframes slotBob {{ 0%, 100% {{ transform: translateY(0px); }} 50% {{ transform: translateY(-1px); }} }}
      @keyframes xpTick {{ 0%, 40% {{ opacity: 0.95; }} 41%, 100% {{ opacity: 0.18; }} }}
    </style>
  </defs>
{pixel_frame(2, 2, 1196, 378, 4, 2, bg, border, bevel)}
  <rect x="4" y="4" width="1192" height="38" fill="{header_bg}"/>
  <rect x="4" y="42" width="1192" height="2" fill="{border}"/>
  <rect class="stack-dot" x="16" y="16" width="10" height="10" fill="{c_terra}"/>
  <text x="36" y="27" font-family="{MONO_FONT}" font-size="12" font-weight="700" letter-spacing="0.9" fill="{ink}">EQUIPMENT // CORE STACK</text>
  <text x="1182" y="27" text-anchor="end" font-family="{MONO_FONT}" font-size="11.5" font-weight="700" letter-spacing="0.7" fill="{muted}">CLASS: AI ENGINEER · SAIGON</text>
{chr(10).join(slot_elems)}
</svg>
'''


HEADER_COFFEE = [
    "...S..S...",
    "....S..S..",
    "..........",
    ".CCCCCCCC.",
    "CCCCCCCCCC",
    ".CCCCCCCC.",
    ".CAAAAAAAC",
    ".CAAAAAAC.",
    "..CCCCCC..",
    ".MMMMMMMM.",
]


def render_section_header(title: str, box_w: int, theme: str, sprite: list[str]) -> str:
    is_dark = theme == "dark"
    box_bg = "#171312" if is_dark else "#ece3d3"
    border = "#4a3c34" if is_dark else "#5c4d42"
    ink = "#f5efe4" if is_dark else "#1e1815"
    accent = "#e06c3a" if is_dark else "#c85424"
    amber = "#f4b860" if is_dark else "#c78826"
    muted = "#5c4d42" if is_dark else "#8c7f72"
    cmap = {"A": accent, "C": ink, "S": "#d6cab8" if is_dark else "#756254", "M": accent, "Y": amber}

    rule_x = box_w + 12
    rule_w = 1190 - (rule_x + 52)
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1200 34" width="100%" shape-rendering="crispEdges" role="img" aria-label="{html.escape(title)}">
  <rect x="2" y="2" width="{box_w}" height="30" fill="{box_bg}"/>
  <rect x="2" y="2" width="{box_w}" height="2" fill="{border}"/>
  <rect x="2" y="30" width="{box_w}" height="2" fill="{border}"/>
  <rect x="2" y="2" width="2" height="30" fill="{border}"/>
  <rect x="{box_w}" y="2" width="2" height="30" fill="{border}"/>
  <rect x="4" y="4" width="4" height="26" fill="{accent}"/>
{chr(10).join(merge_row_rects(sprite, 14, 7, 2, cmap, "  "))}
  <text x="44" y="21.5" font-family="{MONO_FONT}" font-size="13" font-weight="700" letter-spacing="0.8" fill="{ink}">{html.escape(title)}</text>
  <rect x="{rule_x}" y="15" width="48" height="4" fill="{accent}"/>
  <rect x="{rule_x + 52}" y="16" width="{rule_w}" height="2" fill="{muted}" opacity="0.65"/>
  <rect x="1192" y="14" width="6" height="6" fill="{accent}"/>
</svg>
'''


BTN_ICON_CAPHE = [
    "...S..S...",
    ".CCCCCCCC.",
    "CCCCCCCCCC",
    ".CCCCCCCC.",
    ".CKKKKKKC.",
    ".CKKKKKKC.",
    ".CAAAAAAAC",
    "..CCCCCC..",
    ".MMMMMMMM.",
    "..........",
]

BTN_ICON_TRADA = [
    "...GGGG...",
    "..GGGGGG..",
    ".GGGGGGGG.",
    ".GYYGGYYG.",
    ".GGGGGGGG.",
    ".GYYGGYYG.",
    ".GGGGGGGG.",
    "..GGGGGG..",
    "..MMMMMM..",
    "..........",
]

BTN_ICON_NAKAMA = [
    "....AA....",
    "...AAAA...",
    "..AAAAAA..",
    ".AAAAAAAA.",
    "YYYYYYYYYY",
    ".CCCCCCCC.",
    "..CCCCCC..",
    "...CCCC...",
    "..........",
    "..........",
]

BTN_ICON_WORK = [
    "...OOOO...",
    "..O....O..",
    "OOOOOOOOOO",
    "OYYYYYYYYO",
    "OYYOOOOYYO",
    "OOOOOOOOOO",
    "OOOOOOOOOO",
    "OOOOOOOOOO",
    "..........",
    "..........",
]


def render_cafe_button(label: str, sub: str, bg: str, hi: str, sh: str, icon: list[str], w: int = 180) -> str:
    cmap = {
        "C": "#fffdf8",
        "K": "#241610",
        "A": "#f4b860",
        "S": "#f7e3c6",
        "M": "#241610",
        "G": "#d8f0cf",
        "Y": "#fff8d6",
        "O": "#241610",
    }
    bw = w - 4
    pts_sh = f"4,2 {w-2},2 {w-2},4 {w},4 {w},40 {w-2},40 {w-2},42 4,42 4,40 2,40 2,4 4,4"
    pts_fg = f"2,0 {w-4},0 {w-4},2 {w-2},2 {w-2},36 {w-4},36 {w-4},38 2,38 2,36 0,36 0,2 2,2"
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} 42" width="{w}" height="42" shape-rendering="crispEdges" role="img" aria-label="{html.escape(label)}">
  <polygon points="{pts_sh}" fill="{sh}"/>
  <polygon points="{pts_fg}" fill="{bg}"/>
  <rect x="2" y="0" width="{bw - 2}" height="2" fill="{hi}"/>
  <rect x="2" y="36" width="{bw - 2}" height="2" fill="{hi}"/>
  <rect x="0" y="2" width="2" height="34" fill="{hi}"/>
  <rect x="{w - 4}" y="2" width="2" height="34" fill="{hi}"/>
  <rect x="2" y="2" width="{bw - 2}" height="2" fill="{hi}" opacity="0.45"/>
{chr(10).join(merge_row_rects(icon, 12, 9, 2, cmap, "  "))}
  <text x="40" y="23" font-family="{SANS_FONT}" font-size="12.5" font-weight="700" fill="#ffffff">{html.escape(label)}</text>
  <text x="{w - 14}" y="23" text-anchor="end" font-family="{MONO_FONT}" font-size="11" font-weight="700" fill="#fff3dc">{html.escape(sub)}</text>
</svg>
'''


def render_ai_pipeline_svg(theme: str) -> str:
    is_dark = theme == "dark"
    bg = "#141110" if is_dark else "#f5efe4"
    header_bg = "#1e1917" if is_dark else "#ece3d3"
    node_bg = "#1a1513" if is_dark else "#fbf7ef"
    node_hdr = "#241d1a" if is_dark else "#efe7d9"
    sub_bg = "#100d0c" if is_dark else "#f0e7d8"
    border = "#4a3c34" if is_dark else "#5c4d42"
    bevel = "#332924" if is_dark else "#ffffff"
    ink = "#f5efe4" if is_dark else "#1e1815"
    muted = "#b0a496" if is_dark else "#63584f"

    c_em = "#4ade80" if is_dark else "#2d7a47"
    c_cyan = "#67e8f9" if is_dark else "#1d6d82"
    c_amber = "#f4b860" if is_dark else "#b57618"
    c_terra = "#e06c3a" if is_dark else "#c85424"

    stages = [
        ("01", "INPUT & EDGE", c_cyan, ["20-Stream RTSP", "Multilingual Docs", "Live Audio / Cam"]),
        ("02", "PERCEPTION & ROUTER", c_amber, ["ACD-CLIP++ · YOLOX", "Multi-LLM Pareto", "GIPS-DoRA Basis"]),
        ("03", "AGENT & GROUNDING", c_em, ["Hybrid Vector+BM25", "Verifier Critic", "ReAct & MCP Tools"]),
        ("04", "SHIPPED RUNTIME", c_terra, ["4GB Jetson Orin", "WebGPU Edge PWA", "FastAPI · Next.js"]),
    ]

    xs = [18, 314, 610, 906]
    nw, nh = 276, 98
    node_elems = []
    for idx, (num, title, col, lines) in enumerate(stages):
        nx = xs[idx]
        ny = 52
        node_elems.append(f'  <rect x="{nx}" y="{ny}" width="{nw}" height="{nh}" fill="{node_bg}" stroke="{border}" stroke-width="2"/>')
        node_elems.append(f'  <rect x="{nx + 1}" y="{ny + 1}" width="{nw - 2}" height="24" fill="{node_hdr}"/>')
        node_elems.append(f'  <rect x="{nx + 1}" y="{ny + 1}" width="{nw - 2}" height="3" fill="{col}"/>')
        node_elems.append(f'  <rect x="{nx + 1}" y="{ny + 25}" width="{nw - 2}" height="1.5" fill="{border}"/>')
        node_elems.append(
            f'  <text x="{nx + 10}" y="{ny + 17}" font-family="{MONO_FONT}" font-size="10.5" font-weight="700" letter-spacing="0.5">'
            f'<tspan fill="{col}">{num}</tspan><tspan dx="6" fill="{ink}">{html.escape(title)}</tspan></text>'
        )
        for li, ltxt in enumerate(lines):
            node_elems.append(
                f'  <circle cx="{nx + 14}" cy="{ny + 41 + li * 19}" r="2.5" fill="{col}"/>\n'
                f'  <text x="{nx + 24}" y="{ny + 45 + li * 19}" font-family="{MONO_FONT}" font-size="11.5" font-weight="600" fill="{muted}">{html.escape(ltxt)}</text>'
            )

    buses = []
    for b_idx in range(3):
        bx1 = xs[b_idx] + nw
        bx2 = xs[b_idx + 1]
        by = 101
        col1 = [c_cyan, c_amber, c_em][b_idx]
        col2 = [c_amber, c_em, c_terra][b_idx]
        buses.append(f'  <line x1="{bx1}" y1="{by - 6}" x2="{bx2}" y2="{by - 6}" stroke="{border}" stroke-width="2"/>')
        buses.append(f'  <line x1="{bx1}" y1="{by + 6}" x2="{bx2}" y2="{by + 6}" stroke="{border}" stroke-width="2"/>')
        buses.append(f'  <rect class="pkt-a" x="{bx1 - 6}" y="{by - 9}" width="10" height="6" rx="2" fill="{col1}"/>')
        buses.append(f'  <rect class="pkt-b" x="{bx1 - 6}" y="{by + 3}" width="10" height="6" rx="2" fill="{col2}"/>')

    # Double-width seamless periodic oscilloscope curves (translate3d(-240px, 0, 0), zero stroke-dashoffset)
    wave1 = "M 0 18 Q 20 4 40 18 T 80 18 T 120 18 T 160 18 T 200 18 T 240 18 T 280 18 T 320 18 T 360 18 T 400 18 T 440 18 T 480 18 T 520 18 T 560 18 T 600 18 T 640 18"
    wave2 = "M 0 24 Q 30 34 60 24 T 120 24 T 180 24 T 240 24 T 300 24 T 360 24 T 420 24 T 480 24 T 540 24 T 600 24 T 660 24"

    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1200 226" width="100%" role="img" aria-label="AI Systems Engine — Live Architecture Pipeline">
  <defs>
    <clipPath id="bus-clip-0"><rect x="294" y="86" width="20" height="30"/></clipPath>
    <clipPath id="bus-clip-1"><rect x="590" y="86" width="20" height="30"/></clipPath>
    <clipPath id="bus-clip-2"><rect x="886" y="86" width="20" height="30"/></clipPath>
    <clipPath id="scope-clip"><rect x="22" y="168" width="380" height="42"/></clipPath>
    <style>
      .led-live {{ animation: ledPulse 1.4s steps(1) infinite; }}
      .pkt-a {{ animation: pktGlide 1.15s linear infinite; will-change: transform; }}
      .pkt-b {{ animation: pktGlide 1.55s linear 0.45s infinite; will-change: transform; }}
      .wave-sig1 {{ animation: waveScope 3.2s linear infinite; will-change: transform; }}
      .wave-sig2 {{ animation: waveScope 4.6s linear infinite reverse; will-change: transform; }}
      @keyframes ledPulse {{ 0%, 54% {{ opacity: 1; }} 55%, 100% {{ opacity: 0.25; }} }}
      @keyframes pktGlide {{
        0% {{ transform: translate3d(0, 0, 0); opacity: 0; }}
        15%, 85% {{ opacity: 1; }}
        100% {{ transform: translate3d(26px, 0, 0); opacity: 0; }}
      }}
      @keyframes waveScope {{
        from {{ transform: translate3d(0, 0, 0); }}
        to {{ transform: translate3d(-160px, 0, 0); }}
      }}
    </style>
  </defs>
{pixel_frame(2, 2, 1196, 222, 4, 2, bg, border, bevel)}
  <rect x="4" y="4" width="1192" height="34" fill="{header_bg}"/>
  <rect x="4" y="38" width="1192" height="2" fill="{border}"/>
  <rect class="led-live" x="18" y="16" width="8" height="8" fill="{c_em}"/>
  <text x="34" y="25" font-family="{MONO_FONT}" font-size="11.5" font-weight="700" letter-spacing="0.8" fill="{ink}">AI SYSTEMS ENGINE // APPLIED LLM · VISION · EDGE PIPELINE</text>
  <rect x="976" y="10" width="206" height="22" fill="{c_em}" opacity="0.14"/>
  <text x="1079" y="25" text-anchor="middle" font-family="{MONO_FONT}" font-size="10.5" font-weight="700" letter-spacing="0.5" fill="{c_em}">60FPS · INFERENCE READY</text>

{chr(10).join(node_elems)}
{chr(10).join(buses)}

  <!-- Bottom Live Telemetry Scope & Capabilities Strip -->
  <rect x="18" y="164" width="1164" height="48" fill="{sub_bg}" stroke="{border}" stroke-width="1.5"/>
  <rect x="22" y="168" width="380" height="40" fill="{bg}" stroke="{border}" stroke-width="1"/>
  <g clip-path="url(#scope-clip)">
    <g transform="translate(22 170)">
      <path class="wave-sig1" d="{wave1}" fill="none" stroke="{c_em}" stroke-width="1.8" opacity="0.88"/>
      <path class="wave-sig2" d="{wave2}" fill="none" stroke="{c_cyan}" stroke-width="1.4" opacity="0.72"/>
    </g>
  </g>
  <text x="30" y="182" font-family="{MONO_FONT}" font-size="9.5" font-weight="700" fill="{c_em}">THROUGHPUT · LOSS CONVERGENCE</text>

  <rect x="418" y="172" width="242" height="32" fill="{node_bg}" stroke="{border}" stroke-width="1.5"/>
  <rect x="418" y="172" width="4" height="32" fill="{c_em}"/>
  <text x="432" y="192" font-family="{MONO_FONT}" font-size="11" font-weight="700" fill="{ink}">EDGE: 4GB JETSON ORIN</text>

  <rect x="674" y="172" width="250" height="32" fill="{node_bg}" stroke="{border}" stroke-width="1.5"/>
  <rect x="674" y="172" width="4" height="32" fill="{c_amber}"/>
  <text x="688" y="192" font-family="{MONO_FONT}" font-size="11" font-weight="700" fill="{ink}">LLM: PARETO + SAFE RAG</text>

  <rect x="938" y="172" width="232" height="32" fill="{node_bg}" stroke="{border}" stroke-width="1.5"/>
  <rect x="938" y="172" width="4" height="32" fill="{c_cyan}"/>
  <text x="952" y="192" font-family="{MONO_FONT}" font-size="11" font-weight="700" fill="{ink}">VISION: ZERO-SHOT CLIP</text>
</svg>
'''


def render_footer_svg(theme: str) -> str:
    is_dark = theme == "dark"
    sky_bg = "#131722" if is_dark else "#f4dec0"
    sky_band = "#1b2232" if is_dark else "#f7c78a"
    horizon_glow = "#2c2427" if is_dark else "#e89c62"
    border = "#4a3c34" if is_dark else "#5c4d42"
    bevel = "#332924" if is_dark else "#ffffff"
    sea_deep = "#14273d" if is_dark else "#234a6b"
    sea_mid = "#1e3c59" if is_dark else "#32648c"
    sea_crest = "#6f9fc4" if is_dark else "#bfe0f2"
    sea_crest2 = "#3b668a" if is_dark else "#6da3c7"
    island_col = "#1a202c" if is_dark else "#8c694a"
    ink = "#faf3e8" if is_dark else "#1e1815"
    muted = "#b0a496" if is_dark else "#5c4d42"
    accent = "#e06c3a" if is_dark else "#c85424"
    amber = "#f4b860" if is_dark else "#b57618"

    celestial = (
        f'<rect x="1116" y="16" width="14" height="14" fill="#f7e2a8"/>'
        f'<rect x="1122" y="18" width="10" height="10" fill="{sky_bg}"/>'
        if is_dark
        else '<rect x="1086" y="54" width="32" height="22" fill="#f0894a"/>'
             '<rect x="1092" y="48" width="20" height="28" fill="#f6b562"/>'
    )
    stars = ""
    if is_dark:
        star_pts = [
            (284, 18, "star-a"), (360, 28, "star-b"), (448, 16, "star-a"),
            (536, 30, "star-b"), (694, 18, "star-a"), (790, 26, "star-b"),
            (896, 16, "star-a"), (984, 30, "star-b"), (1052, 20, "star-a"),
        ]
        stars = "\n  ".join(
            f'<rect class="f-{cls}" x="{sx}" y="{sy}" width="3" height="3" fill="#f7e8c8"/>'
            for sx, sy, cls in star_pts
        )

    wave_segs_a = " ".join(
        f'<rect x="{wx}" y="78" width="22" height="4" fill="{sea_crest}"/>'
        for wx in range(14, 1180, 48)
    )
    wave_segs_b = " ".join(
        f'<rect x="{wx}" y="94" width="26" height="4" fill="{sea_crest2}"/>'
        for wx in range(32, 1180, 52)
    )

    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1200 126" width="100%" role="img" aria-label="One Piece Grand Line Pixel Ocean Footer">
  <defs>
    <clipPath id="footer-clip">
      <rect x="4" y="4" width="1192" height="118"/>
    </clipPath>
    <style>
      .f-star-a {{ animation: fTwinkle 2.4s ease-in-out infinite; }}
      .f-star-b {{ animation: fTwinkle 3.2s ease-in-out 1.0s infinite; }}
      .wave-a {{ animation: waveSlideA 3.6s ease-in-out infinite; will-change: transform; }}
      .wave-b {{ animation: waveSlideB 4.4s ease-in-out infinite; will-change: transform; }}
      .ship-bob {{ animation: shipBob 2.8s ease-in-out infinite; will-change: transform; }}
      .gull-a {{ animation: gullGlide 22s linear infinite; will-change: transform; }}
      .gull-b {{ animation: gullGlide 28s linear 9s infinite; will-change: transform; }}
      @keyframes fTwinkle {{ 0%, 100% {{ opacity: 0.25; }} 50% {{ opacity: 0.95; }} }}
      @keyframes waveSlideA {{
        0%, 100% {{ transform: translate3d(0, 0, 0); }}
        50% {{ transform: translate3d(-8px, 1px, 0); }}
      }}
      @keyframes waveSlideB {{
        0%, 100% {{ transform: translate3d(0, 0, 0); }}
        50% {{ transform: translate3d(8px, -1px, 0); }}
      }}
      @keyframes shipBob {{
        0%, 100% {{ transform: translate3d(0, 0, 0); }}
        50% {{ transform: translate3d(0, -3px, 0); }}
      }}
      @keyframes gullGlide {{
        0% {{ transform: translate3d(-80px, 0, 0); opacity: 0; }}
        10%, 90% {{ opacity: 0.85; }}
        100% {{ transform: translate3d(460px, -6px, 0); opacity: 0; }}
      }}
    </style>
  </defs>
{pixel_frame(2, 2, 1196, 122, 4, 2, sky_bg, border, bevel)}
  <g clip-path="url(#footer-clip)" shape-rendering="crispEdges">
    <rect x="4" y="4" width="1192" height="74" fill="{sky_bg}"/>
    <rect x="4" y="44" width="1192" height="20" fill="{sky_band}"/>
    <rect x="4" y="64" width="1192" height="14" fill="{horizon_glow}"/>
    {celestial}
    {stars}

    <!-- Distant Islands -->
    <polygon points="940,78 968,54 994,64 1020,50 1052,78" fill="{island_col}"/>
    <polygon points="220,78 242,60 264,78" fill="{island_col}"/>

    <!-- Gliding Pixel Seagulls -->
    <g class="gull-a">
      <rect x="430" y="24" width="5" height="2" fill="{ink}"/>
      <rect x="435" y="26" width="4" height="2" fill="{ink}"/>
      <rect x="439" y="24" width="5" height="2" fill="{ink}"/>
    </g>
    <g class="gull-b">
      <rect x="520" y="34" width="4" height="2" fill="{ink}"/>
      <rect x="524" y="36" width="4" height="2" fill="{ink}"/>
      <rect x="528" y="34" width="4" height="2" fill="{ink}"/>
    </g>

    <!-- Ocean Water -->
    <rect x="4" y="78" width="1192" height="44" fill="{sea_deep}"/>
    <rect x="4" y="78" width="1192" height="16" fill="{sea_mid}"/>

    <!-- Pixel Pirate Ship (Thousand Sunny Homage) -->
    <g class="ship-bob">
      <!-- Masts & Pennant -->
      <rect x="614" y="20" width="4" height="46" fill="#4a2e1b"/>
      <rect x="594" y="30" width="3" height="36" fill="#4a2e1b"/>
      <rect x="618" y="20" width="10" height="5" fill="{accent}"/>
      <!-- Mainsail + Straw Hat Jolly Roger -->
      <rect x="602" y="28" width="28" height="28" fill="#f7efe2"/>
      <rect x="602" y="28" width="28" height="2" fill="#d8cbb8"/>
      <rect x="610" y="35" width="12" height="4" fill="#e8b054"/>
      <rect x="607" y="39" width="18" height="3" fill="{accent}"/>
      <rect x="611" y="42" width="10" height="8" fill="#1e1815"/>
      <rect x="613" y="44" width="2" height="2" fill="#f7efe2"/>
      <rect x="617" y="44" width="2" height="2" fill="#f7efe2"/>
      <!-- Fore Jib Sail -->
      <rect x="586" y="36" width="12" height="20" fill="#efe3cf"/>
      <!-- Hull & Cabin -->
      <rect x="626" y="56" width="16" height="10" fill="#b86b3a"/>
      <rect x="630" y="58" width="5" height="4" fill="#f7d894"/>
      <rect x="576" y="64" width="68" height="10" fill="#8f4c27"/>
      <rect x="582" y="74" width="56" height="6" fill="#5e3018"/>
      <rect x="570" y="62" width="8" height="4" fill="#f4b860"/>
      <rect x="574" y="66" width="70" height="2" fill="#f4b860"/>
    </g>

    <!-- Animated Wave Crests -->
    <g class="wave-a">{wave_segs_a}</g>
    <g class="wave-b">{wave_segs_b}</g>

    <!-- Sign-Off & Coordinates -->
    <rect x="16" y="16" width="8" height="38" fill="{accent}"/>
    <text x="34" y="31" font-family="{MONO_FONT}" font-size="13" font-weight="700" letter-spacing="1.0" fill="{ink}">SAIGON · BUILT BY PHAN CAO HUY</text>
    <text x="34" y="50" font-family="{MONO_FONT}" font-size="11" font-weight="600" letter-spacing="0.6" fill="{muted}">GRAND LINE LOG POSE · ONE PIECE FAN · COFFEE &amp; CODE</text>
    <rect x="920" y="96" width="262" height="18" fill="{sky_bg}" opacity="0.72"/>
    <text x="1174" y="109" text-anchor="end" font-family="{MONO_FONT}" font-size="10.5" font-weight="700" letter-spacing="0.6" fill="{amber}">10.82°N 106.62°E · PIXEL V11</text>
  </g>
</svg>
'''


def main() -> None:
    CARDS_DIR.mkdir(parents=True, exist_ok=True)
    for proj in PROJECTS:
        assert proj["image"].exists(), f"Missing image source: {proj['image']}"
        assert proj["image2"].exists(), f"Missing second slide source: {proj['image2']}"
        img1_b64 = encode_preview_jpeg(proj["image"], 544, 244, mode=proj["fit"])
        img2_b64 = encode_preview_jpeg(proj["image2"], 544, 244, mode=proj["fit2"])
        for theme in ("dark", "light"):
            svg_str = render_project_card(proj, theme, img1_b64, img2_b64)
            ET.fromstring(svg_str)
            out = CARDS_DIR / f"card-{proj['slug']}-{theme}.svg"
            out.write_text(svg_str, encoding="utf-8", newline="\n")
            print(f"[card] {out.name}: {out.stat().st_size:,} bytes")

    for theme in ("dark", "light"):
        pipe_svg = render_ai_pipeline_svg(theme)
        ET.fromstring(pipe_svg)
        out = ASSETS_DIR / f"ai-pipeline-{theme}.svg"
        out.write_text(pipe_svg, encoding="utf-8", newline="\n")
        print(f"[pipe] {out.name}: {out.stat().st_size:,} bytes")

    for theme in ("dark", "light"):
        stack_svg = render_stack_rpg_svg(theme)
        ET.fromstring(stack_svg)
        out = ASSETS_DIR / f"stack-{theme}.svg"
        out.write_text(stack_svg, encoding="utf-8", newline="\n")
        print(f"[stack] {out.name}: {out.stat().st_size:,} bytes")

    for theme in ("dark", "light"):
        footer_svg = render_footer_svg(theme)
        ET.fromstring(footer_svg)
        out = ASSETS_DIR / f"footer-{theme}.svg"
        out.write_text(footer_svg, encoding="utf-8", newline="\n")
        print(f"[footer] {out.name}: {out.stat().st_size:,} bytes")

    headers = [
        ("hdr-ai-engine", "AI SYSTEMS ENGINE — LIVE ARCHITECTURE", 448, SPRITE_LLM),
        ("hdr-featured", "FEATURED WORK — RESEARCH & BUILDS", 418, SPRITE_LLM),
        ("hdr-guestbook", "SAIGON COFFEE & GUESTBOOK", 336, HEADER_COFFEE),
    ]
    for stem, title, box_w, sprite in headers:
        for theme in ("dark", "light"):
            suffix = "" if theme == "dark" else "-light"
            svg_str = render_section_header(title, box_w, theme, sprite)
            ET.fromstring(svg_str)
            out = ASSETS_DIR / f"{stem}{suffix}.svg"
            out.write_text(svg_str, encoding="utf-8", newline="\n")
            print(f"[hdr] {out.name}: {out.stat().st_size:,} bytes")

    buttons = [
        ("btn-caphe.svg", "Cà Phê", "+1", "#c85424", "#f29366", "#5c2712", BTN_ICON_CAPHE, 146),
        ("btn-trada.svg", "Trà Đá", "+1", "#4f7348", "#8fc284", "#243820", BTN_ICON_TRADA, 146),
        ("btn-nakama.svg", "Nakama Hi", "+1", "#b8741e", "#f4b860", "#59350b", BTN_ICON_NAKAMA, 158),
        ("btn-work.svg", "Connect", "HI", "#5c4d42", "#9e8e7e", "#2b221c", BTN_ICON_WORK, 146),
    ]
    for fname, label, sub, bg, hi, sh, icon, w in buttons:
        svg_str = render_cafe_button(label, sub, bg, hi, sh, icon, w)
        ET.fromstring(svg_str)
        out = ASSETS_DIR / fname
        out.write_text(svg_str, encoding="utf-8", newline="\n")
        print(f"[btn] {out.name}: {out.stat().st_size:,} bytes")


if __name__ == "__main__":
    main()
