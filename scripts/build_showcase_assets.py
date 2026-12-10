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
        out_im.save(buf, format="JPEG", quality=87, subsampling=0, optimize=True)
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
    },
]


def render_project_card(proj: dict, theme: str, img_b64: str) -> str:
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
{pixel_frame(2, 2, 576, 396, 4, 2, bg, border, bevel)}
  <rect x="4" y="4" width="572" height="32" fill="{header_bg}"/>
  <rect x="4" y="36" width="572" height="2" fill="{border}"/>
  <rect x="6" y="6" width="6" height="28" fill="{accent}"/>

  <text x="22" y="24" font-family="{MONO_FONT}" font-size="11.5" font-weight="700" letter-spacing="0.8" fill="{accent}">[{cat}]</text>
  <rect x="552" y="16" width="8" height="8" fill="{accent}"/>
  <text x="544" y="24" text-anchor="end" font-family="{MONO_FONT}" font-size="11" font-weight="700" letter-spacing="0.5" fill="{muted}">{status}</text>

  <!-- Crisp 1:1 544x244 Preview Viewport -->
  <rect x="16" y="46" width="548" height="248" fill="{border}"/>
  <image href="data:image/jpeg;base64,{img_b64}" x="18" y="48" width="544" height="244" preserveAspectRatio="xMidYMid slice"/>

  <!-- Card Title, Subtitle & Pixel Stack Tags -->
  <text x="16" y="320" font-family="{SANS_FONT}" font-size="19.5" font-weight="700" fill="{ink}">{title}</text>
  <text x="16" y="343" font-family="{SANS_FONT}" font-size="13" font-weight="500" fill="{muted}">{desc}</text>
{chr(10).join(tag_elems)}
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
        slot_elems.extend(merge_row_rects(slot["sprite"], sx + 18, sy + 9, 2, cmap, "  "))
        slot_elems.append(
            f'  <text x="{sx + 46}" y="{sy + 24}" font-family="{MONO_FONT}" font-size="12" font-weight="700" letter-spacing="0.7">'
            f'<tspan fill="{scol}">{slot["num"]}</tspan>'
            f'<tspan dx="8" fill="{ink}">// {html.escape(slot["title"])}</tspan>'
            f'</text>'
        )
        slot_elems.append(f'  <rect x="{sx + sw - 54}" y="{sy + 14}" width="38" height="10" fill="{scol}" opacity="0.22"/>')
        slot_elems.append(f'  <rect x="{sx + sw - 54}" y="{sy + 14}" width="28" height="10" fill="{scol}"/>')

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
{pixel_frame(2, 2, 1196, 378, 4, 2, bg, border, bevel)}
  <rect x="4" y="4" width="1192" height="38" fill="{header_bg}"/>
  <rect x="4" y="42" width="1192" height="2" fill="{border}"/>
  <rect x="16" y="16" width="10" height="10" fill="{c_terra}"/>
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


def main() -> None:
    CARDS_DIR.mkdir(parents=True, exist_ok=True)
    for proj in PROJECTS:
        assert proj["image"].exists(), f"Missing image source: {proj['image']}"
        img_b64 = encode_preview_jpeg(proj["image"], 544, 244, mode=proj["fit"])
        for theme in ("dark", "light"):
            svg_str = render_project_card(proj, theme, img_b64)
            ET.fromstring(svg_str)
            out = CARDS_DIR / f"card-{proj['slug']}-{theme}.svg"
            out.write_text(svg_str, encoding="utf-8", newline="\n")
            print(f"[card] {out.name}: {out.stat().st_size:,} bytes")

    for theme in ("dark", "light"):
        stack_svg = render_stack_rpg_svg(theme)
        ET.fromstring(stack_svg)
        out = ASSETS_DIR / f"stack-{theme}.svg"
        out.write_text(stack_svg, encoding="utf-8", newline="\n")
        print(f"[stack] {out.name}: {out.stat().st_size:,} bytes")

    headers = [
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
