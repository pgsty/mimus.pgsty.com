#!/usr/bin/env python3
"""Generate the Mimus homepage hub-and-spoke Hero SVG (static/images/hero-<lang>-<scheme>.svg).

Site extension, not an OINK feature. Keep scripts/arch_diagram.py for the 9-layer
kernel diagram embedded in /docs/concepts/architecture/. Run:

    python3 scripts/hero_diagram.py
"""
from pathlib import Path
from xml.sax.saxutils import escape

OUT = Path(__file__).resolve().parent.parent / "static" / "images"

W, H = 688, 520
CX, CY = 344, 260

FONT = "system-ui, -apple-system, 'Segoe UI', 'IBM Plex Sans', 'PingFang SC', 'Hiragino Sans GB', 'Noto Sans CJK SC', sans-serif"
MONO = "ui-monospace, SFMono-Regular, Menlo, Consolas, 'IBM Plex Mono', monospace"

TEXT = {
    "en": {
        "title": "PGSTY MIMUS architecture: one PostgreSQL 19.x core surrounded by MySQL, MSSQL, MongoDB, Redis, etcd and S3 wire protocols plus PG TDE, pgEdge multi-master replication and PostgreSQL extensions",
        "top_band": "WIRE PROTOCOLS & SERVICE GATEWAYS",
        "bottom_band": "STORAGE · MULTI-MASTER · EXTENSIONS",
        "core_title": "PostgreSQL 19.x",
        "core_sub": "MIMUS CORE · :5432",
        "core_pill": "MVCC · WAL · Unified Catalog",
        "nodes": {
            "mysql": ("MySQL", "3306 · OpenHalo"),
            "mssql": ("MSSQL", "1433 · Babelfish"),
            "mongo": ("MongoDB", "27017 · DocumentDB"),
            "kv": ("Redis · etcd", "6379 · 2379"),
            "s3": ("S3 Object", "9000 · pgsilo"),
            "tde": ("PG TDE", "tde_heap · WAL"),
            "pgedge": ("pgEdge", "Multi-Master"),
            "ext": ("Extensions", "PostGIS · pgvector"),
        },
    },
    "zh": {
        "title": "PGSTY MIMUS 架构：以一个 PostgreSQL 19.x 内核为中心，连接 MySQL、MSSQL、MongoDB、Redis、etcd、S3 协议，并集成 PG TDE 透明加密、pgEdge 多主复制与扩展生态",
        "top_band": "多协议线缆接入与服务网关",
        "bottom_band": "透明加密 · 多主复制 · 扩展生态",
        "core_title": "PostgreSQL 19.x",
        "core_sub": "MIMUS 核心 · :5432",
        "core_pill": "统一 MVCC · WAL · 系统目录",
        "nodes": {
            "mysql": ("MySQL", "3306 · OpenHalo"),
            "mssql": ("MSSQL", "1433 · Babelfish"),
            "mongo": ("MongoDB", "27017 · DocumentDB"),
            "kv": ("Redis · etcd", "6379 · 2379"),
            "s3": ("S3 对象存储", "9000 · pgsilo"),
            "tde": ("PG TDE", "透明加密 · WAL"),
            "pgedge": ("pgEdge", "多主逻辑复制"),
            "ext": ("扩展生态", "PostGIS · pgvector"),
        },
    },
}

PALETTE = {
    "light": {
        "shadow": "#10233a",
        "shadow_op": "0.08",
        "core_shadow_op": "0.13",
        "band": "#64748b",
        "orbit_outer": "#cbd5e1",
        "orbit_inner": "#93b4d4",
        "spoke": "#94a3b8",
        "spoke_dot": "#3b6ea5",
        "card_bg": "#ffffff",
        "card_stroke": "#d3dde8",
        "text": "#0f172a",
        "muted": "#526377",
        "core_bg1": "#f4f8fd",
        "core_bg2": "#e6f0fa",
        "core_stroke": "#2c669e",
        "core_inner": "rgba(44,102,158,0.18)",
        "core_mark": "#1e568c",
        "core_sub": "#245a8d",
        "pill_bg": "rgba(36,90,141,0.10)",
        "pill_stroke": "rgba(36,90,141,0.24)",
        "pill_text": "#1e4e7c",
        "accents": {
            "mysql": ("#006884", "rgba(0,104,132,0.10)", "rgba(0,104,132,0.28)"),
            "mssql": ("#1d4ed8", "rgba(29,78,216,0.09)", "rgba(29,78,216,0.26)"),
            "mongo": ("#15803d", "rgba(21,128,61,0.10)", "rgba(21,128,61,0.28)"),
            "kv": ("#b91c1c", "rgba(185,28,28,0.09)", "rgba(185,28,28,0.26)"),
            "s3": ("#b45309", "rgba(180,83,9,0.10)", "rgba(180,83,9,0.28)"),
            "tde": ("#0f766e", "rgba(15,118,110,0.10)", "rgba(15,118,110,0.28)"),
            "pgedge": ("#4f46e5", "rgba(79,70,229,0.10)", "rgba(79,70,229,0.28)"),
            "ext": ("#2563eb", "rgba(37,99,235,0.10)", "rgba(37,99,235,0.28)"),
        },
    },
    "dark": {
        "shadow": "#02060d",
        "shadow_op": "0.38",
        "core_shadow_op": "0.52",
        "band": "#8fa1b8",
        "orbit_outer": "#293548",
        "orbit_inner": "#365375",
        "spoke": "#4a5d75",
        "spoke_dot": "#7ab3ef",
        "card_bg": "#151d28",
        "card_stroke": "#2c394b",
        "text": "#f1f5f9",
        "muted": "#9fb0c4",
        "core_bg1": "#17263b",
        "core_bg2": "#101c2d",
        "core_stroke": "#68a5e6",
        "core_inner": "rgba(104,165,230,0.24)",
        "core_mark": "#84baf2",
        "core_sub": "#8ec0f5",
        "pill_bg": "rgba(104,165,230,0.14)",
        "pill_stroke": "rgba(104,165,230,0.30)",
        "pill_text": "#b8d8fa",
        "accents": {
            "mysql": ("#58c7e3", "rgba(88,199,227,0.13)", "rgba(88,199,227,0.34)"),
            "mssql": ("#85b4ff", "rgba(133,180,255,0.13)", "rgba(133,180,255,0.34)"),
            "mongo": ("#6ee798", "rgba(110,231,152,0.13)", "rgba(110,231,152,0.34)"),
            "kv": ("#f88b8b", "rgba(248,139,139,0.13)", "rgba(248,139,139,0.34)"),
            "s3": ("#f7b267", "rgba(247,178,103,0.13)", "rgba(247,178,103,0.34)"),
            "tde": ("#5eead4", "rgba(94,234,212,0.13)", "rgba(94,234,212,0.34)"),
            "pgedge": ("#b4a9ff", "rgba(180,169,255,0.13)", "rgba(180,169,255,0.34)"),
            "ext": ("#7cc0ff", "rgba(124,192,255,0.13)", "rgba(124,192,255,0.34)"),
        },
    },
}

# (key, center_x, center_y, spoke_start_on_card, spoke_end_on_core)
NODES = [
    ("mysql", 112, 66, (158, 96), (262, 196)),
    ("mssql", 344, 58, (344, 88), (344, 196)),
    ("mongo", 576, 66, (530, 96), (426, 196)),
    ("kv", 104, 260, (196, 260), (240, 260)),
    ("s3", 584, 260, (492, 260), (448, 260)),
    ("tde", 112, 454, (158, 424), (262, 324)),
    ("pgedge", 344, 462, (344, 432), (344, 324)),
    ("ext", 576, 454, (530, 424), (426, 324)),
]


def icon_svg(key, cx, cy, color):
    """Crisp 18x18 geometric vector glyph centered at (cx, cy)."""
    s = f'stroke="{color}" stroke-width="1.65" stroke-linecap="round" stroke-linejoin="round" fill="none"'
    if key == "mysql":
        # Wire socket / two-prong plug
        return (
            f'<g {s}>'
            f'<path d="M{cx-4} {cy-6}v4M{cx+4} {cy-6}v4"/>'
            f'<path d="M{cx-6} {cy-2}h12v3a6 6 0 0 1-12 0z"/>'
            f'<path d="M{cx} {cy+7}v3"/>'
            f"</g>"
        )
    if key == "mssql":
        # Stacked enterprise server blades
        return (
            f'<g {s}>'
            f'<rect x="{cx-7}" y="{cy-7}" width="14" height="5.5" rx="1.5"/>'
            f'<rect x="{cx-7}" y="{cy+1.5}" width="14" height="5.5" rx="1.5"/>'
            f'<circle cx="{cx-4}" cy="{cy-4.25}" r="0.8" fill="{color}" stroke="none"/>'
            f'<circle cx="{cx-4}" cy="{cy+4.25}" r="0.8" fill="{color}" stroke="none"/>'
            f"</g>"
        )
    if key == "mongo":
        # Document leaf
        return (
            f'<g {s}>'
            f'<path d="M{cx} {cy-7.5}C{cx+5.5} {cy-4} {cx+6.5} {cy+2.5} {cx} {cy+7.5}'
            f'C{cx-6.5} {cy+2.5} {cx-5.5} {cy-4} {cx} {cy-7.5}Z"/>'
            f'<path d="M{cx} {cy-3.5}v11"/>'
            f"</g>"
        )
    if key == "kv":
        # High-speed lightning bolt
        return (
            f'<g {s}>'
            f'<path d="M{cx+1} {cy-7.5}L{cx-5.5} {cy+1}h5l-1 6.5L{cx+5.5} {cy-1}h-5z"/>'
            f"</g>"
        )
    if key == "s3":
        # Isometric storage cube
        return (
            f'<g {s}>'
            f'<path d="M{cx} {cy-7.5}l6.8 3.8v7.4L{cx} {cy+7.5}l-6.8-3.8v-7.4z"/>'
            f'<path d="M{cx-6.8} {cy-3.7}L{cx} {cy}l6.8-3.7M{cx} {cy}v7.5"/>'
            f"</g>"
        )
    if key == "tde":
        # Lock / encryption
        return (
            f'<g {s}>'
            f'<rect x="{cx-6}" y="{cy-1}" width="12" height="8.5" rx="2"/>'
            f'<path d="M{cx-3.8} {cy-1}v-2.8a3.8 3.8 0 0 1 7.6 0V{cy-1}"/>'
            f'<circle cx="{cx}" cy="{cy+3.2}" r="1.1" fill="{color}" stroke="none"/>'
            f"</g>"
        )
    if key == "pgedge":
        # Bidirectional active-active sync arrows
        return (
            f'<g {s}>'
            f'<path d="M{cx-6.5} {cy-3}h11l-2.8-2.8M{cx+6.5} {cy+3}h-11l2.8 2.8"/>'
            f"</g>"
        )
    # Extensions: 2x2 modular blocks
    return (
        f'<g {s}>'
        f'<rect x="{cx-6.5}" y="{cy-6.5}" width="5.2" height="5.2" rx="1.2"/>'
        f'<rect x="{cx+1.3}" y="{cy-6.5}" width="5.2" height="5.2" rx="1.2"/>'
        f'<rect x="{cx-6.5}" y="{cy+1.3}" width="5.2" height="5.2" rx="1.2"/>'
        f'<rect x="{cx+1.3}" y="{cy+1.3}" width="5.2" height="5.2" rx="1.2"/>'
        f"</g>"
    )


def mimus_mark(cx, cy, color):
    """Render the Mimus radial 6-satellite mark centered at (cx, cy)."""
    # Original logo.svg is centered at (16, 16) spanning ~24 units. Scale to ~30px.
    scale = 1.08
    tx = cx - 16 * scale
    ty = cy - 16 * scale
    return (
        f'<g transform="translate({tx:.2f},{ty:.2f}) scale({scale})">'
        f'<g fill="{color}">'
        f'<circle cx="16" cy="16" r="5.1"/>'
        f'<circle cx="16.00" cy="4.80" r="2.45"/>'
        f'<circle cx="25.70" cy="10.40" r="2.45"/>'
        f'<circle cx="25.70" cy="21.60" r="2.45"/>'
        f'<circle cx="16.00" cy="27.20" r="2.45"/>'
        f'<circle cx="6.30" cy="21.60" r="2.45"/>'
        f'<circle cx="6.30" cy="10.40" r="2.45"/>'
        f"</g>"
        f'<g stroke="{color}" stroke-width="1.65" stroke-linecap="round">'
        f'<line x1="16.00" y1="9.40" x2="16.00" y2="7.40"/>'
        f'<line x1="21.72" y1="12.70" x2="23.45" y2="11.70"/>'
        f'<line x1="21.72" y1="19.30" x2="23.45" y2="20.30"/>'
        f'<line x1="16.00" y1="22.60" x2="16.00" y2="24.60"/>'
        f'<line x1="10.28" y1="19.30" x2="8.55" y2="20.30"/>'
        f'<line x1="10.28" y1="12.70" x2="8.55" y2="11.70"/>'
        f"</g></g>"
    )


def render(lang, scheme):
    t = TEXT[lang]
    c = PALETTE[scheme]
    card_w, card_h = 184, 60
    core_w, core_h = 208, 128
    core_x, core_y = CX - core_w / 2, CY - core_h / 2

    out = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" '
        f'role="img" aria-labelledby="mimus-hero-title" '
        f'shape-rendering="geometricPrecision" text-rendering="geometricPrecision">',
        f'<title id="mimus-hero-title">{escape(t["title"])}</title>',
        "<defs>",
        f'<filter id="mh-shadow" x="-15%" y="-18%" width="130%" height="145%">'
        f'<feDropShadow dx="0" dy="5" stdDeviation="6" flood-color="{c["shadow"]}" flood-opacity="{c["shadow_op"]}"/>'
        f"</filter>",
        f'<filter id="mh-core-shadow" x="-18%" y="-20%" width="136%" height="150%">'
        f'<feDropShadow dx="0" dy="8" stdDeviation="10" flood-color="{c["shadow"]}" flood-opacity="{c["core_shadow_op"]}"/>'
        f"</filter>",
        f'<linearGradient id="mh-core-grad" x1="{core_x}" y1="{core_y}" x2="{core_x}" y2="{core_y + core_h}" gradientUnits="userSpaceOnUse">'
        f'<stop offset="0%" stop-color="{c["core_bg1"]}"/>'
        f'<stop offset="100%" stop-color="{c["core_bg2"]}"/>'
        f"</linearGradient>",
        "</defs>",
        # Top and bottom architectural band captions
        f'<text x="{CX}" y="17" text-anchor="middle" font-family="{FONT}" font-size="10" '
        f'font-weight="700" letter-spacing="1.8" fill="{c["band"]}">{escape(t["top_band"])}</text>',
        f'<text x="{CX}" y="511" text-anchor="middle" font-family="{FONT}" font-size="10" '
        f'font-weight="700" letter-spacing="1.8" fill="{c["band"]}">{escape(t["bottom_band"])}</text>',
        # Concentric orbital rings
        f'<ellipse cx="{CX}" cy="{CY}" rx="240" ry="200" fill="none" stroke="{c["orbit_outer"]}" '
        f'stroke-width="1.2" stroke-dasharray="5 5"/>',
        f'<ellipse cx="{CX}" cy="{CY}" rx="142" ry="98" fill="none" stroke="{c["orbit_inner"]}" '
        f'stroke-width="1" stroke-opacity="0.55"/>',
    ]

    # Radial connector spokes & terminal dots
    for key, _, _, (x1, y1), (x2, y2) in NODES:
        accent_fg = c["accents"][key][0]
        mx = (x1 + x2) / 2
        out.append(
            f'<path d="M{x1} {y1} C{mx} {y1} {mx} {y2} {x2} {y2}" '
            f'fill="none" stroke="{c["spoke"]}" stroke-width="1.5" stroke-linecap="round"/>'
        )
        out.append(f'<circle cx="{x1}" cy="{y1}" r="2.7" fill="{accent_fg}"/>')
        out.append(f'<circle cx="{x2}" cy="{y2}" r="2.7" fill="{c["spoke_dot"]}"/>')

    # Central PostgreSQL 19.x / Mimus Core Hub
    out.append('<g filter="url(#mh-core-shadow)">')
    out.append(
        f'<rect x="{core_x}" y="{core_y}" width="{core_w}" height="{core_h}" rx="20" '
        f'fill="url(#mh-core-grad)" stroke="{c["core_stroke"]}" stroke-width="1.8"/>'
    )
    out.append(
        f'<rect x="{core_x + 5}" y="{core_y + 5}" width="{core_w - 10}" height="{core_h - 10}" rx="16" '
        f'fill="none" stroke="{c["core_inner"]}" stroke-width="1"/>'
    )
    out.append(mimus_mark(CX, core_y + 29, c["core_mark"]))
    out.append(
        f'<text x="{CX}" y="{core_y + 68}" text-anchor="middle" font-family="{FONT}" '
        f'font-size="17" font-weight="800" letter-spacing="-0.2" fill="{c["text"]}">'
        f'{escape(t["core_title"])}</text>'
    )
    out.append(
        f'<text x="{CX}" y="{core_y + 86}" text-anchor="middle" font-family="{MONO}" '
        f'font-size="9.8" font-weight="700" letter-spacing="1.1" fill="{c["core_sub"]}">'
        f'{escape(t["core_sub"])}</text>'
    )
    pill_w = 168
    pill_x = CX - pill_w / 2
    pill_y = core_y + 96
    out.append(
        f'<rect x="{pill_x}" y="{pill_y}" width="{pill_w}" height="20" rx="10" '
        f'fill="{c["pill_bg"]}" stroke="{c["pill_stroke"]}" stroke-width="1"/>'
    )
    out.append(
        f'<text x="{CX}" y="{pill_y + 13.5}" text-anchor="middle" font-family="{FONT}" '
        f'font-size="9.6" font-weight="650" fill="{c["pill_text"]}">'
        f'{escape(t["core_pill"])}</text>'
    )
    out.append("</g>")

    # 8 Surrounding Satellite Cards
    for key, nx, ny, _, _ in NODES:
        x = nx - card_w / 2
        y = ny - card_h / 2
        label, sub = t["nodes"][key]
        fg, tile_bg, tile_stroke = c["accents"][key]
        tile_x, tile_y, tile_s = x + 11, y + 13, 34
        tx = tile_x + tile_s + 9
        out.append('<g filter="url(#mh-shadow)">')
        out.append(
            f'<rect x="{x}" y="{y}" width="{card_w}" height="{card_h}" rx="13" '
            f'fill="{c["card_bg"]}" stroke="{c["card_stroke"]}" stroke-width="1.2"/>'
        )
        out.append(
            f'<rect x="{tile_x}" y="{tile_y}" width="{tile_s}" height="{tile_s}" rx="9" '
            f'fill="{tile_bg}" stroke="{tile_stroke}" stroke-width="1"/>'
        )
        out.append(icon_svg(key, tile_x + tile_s / 2, tile_y + tile_s / 2, fg))
        out.append(
            f'<text x="{tx}" y="{y + 26}" font-family="{FONT}" font-size="13.5" '
            f'font-weight="750" fill="{c["text"]}">{escape(label)}</text>'
        )
        out.append(
            f'<text x="{tx}" y="{y + 44}" font-family="{MONO}" font-size="9.5" '
            f'font-weight="500" letter-spacing="-0.15" fill="{c["muted"]}">{escape(sub)}</text>'
        )
        out.append("</g>")

    out.append("</svg>\n")
    return "\n".join(out)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    for lang in TEXT:
        for scheme in PALETTE:
            path = OUT / f"hero-{lang}-{scheme}.svg"
            path.write_text(render(lang, scheme), encoding="utf-8")
            print(path.relative_to(OUT.parent.parent))


if __name__ == "__main__":
    main()
