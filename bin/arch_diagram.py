#!/usr/bin/env python3
"""Generate the Mimus architecture diagram (static/images/arch-<lang>-<scheme>.svg).

Site extension, not an OINK feature. Edit the TEXT table below and rerun:

    python3 bin/arch_diagram.py
"""
from pathlib import Path
from xml.sax.saxutils import escape

OUT = Path(__file__).resolve().parent.parent / "static" / "images"

TEXT = {
    "en": {
        "session": "SESSION PROTOCOLS",
        "service": "SERVICE PROTOCOLS",
        "hook": "Protocol hook",
        "hook_sub": "one backend per connection",
        "gw": "Gateways",
        "gw_sub": "multiplex many connections",
        "kernel": "PostgreSQL 18 · one copy of the data",
        "dialects": "Dialects",
        "dialects_v": "PostgreSQL SQL · MySQL SQL · T-SQL · orafce",
        "caps": "Capabilities",
        "caps_v": "PostGIS · pgvector · Citus · TimescaleDB · pg_tde",
        "legend": "Dashed: later stages",
        "title": "Mimus architecture: session protocols enter through a kernel hook, "
                 "service protocols through gateways, all on one PostgreSQL 18",
    },
    "zh": {
        "session": "会话型协议",
        "service": "服务型协议",
        "hook": "协议钩子",
        "hook_sub": "每个连接一个后端进程",
        "gw": "网关",
        "gw_sub": "多路复用大量连接",
        "kernel": "PostgreSQL 18 · 同一份数据",
        "dialects": "方言",
        "dialects_v": "PostgreSQL SQL · MySQL SQL · T-SQL · orafce",
        "caps": "能力",
        "caps_v": "PostGIS · pgvector · Citus · TimescaleDB · pg_tde",
        "legend": "虚线：后续阶段",
        "title": "Mimus 架构：会话型协议经内核钩子接入，服务型协议经网关接入，共用一个 PostgreSQL 18",
    },
}

SESSION = [("PostgreSQL", "5432", False), ("MySQL", "3306", False), ("SQL Server", "1433", True)]
SERVICE = [("Redis", "6379", False), ("etcd", "2379", False), ("S3", "9000", False),
           ("MongoDB", "27017", True)]

PALETTE = {
    "light": dict(text="#1f2937", muted="#5b6472", line="#8a94a3", chip="#f4f6f9",
                  chip_stroke="#c3cad4", entry="#ffffff", entry_stroke="#7a8697",
                  kernel="#eaf1f9", kernel_stroke="#336791", accent="#336791"),
    "dark": dict(text="#e6e9ee", muted="#a3acb9", line="#6f7a89", chip="#1c222b",
                 chip_stroke="#3a4452", entry="#151a21", entry_stroke="#7b8797",
                 kernel="#16253a", kernel_stroke="#6d9fd6", accent="#8cb6e6"),
}

W, H = 560, 404
FONT = "IBM Plex Sans, Inter, -apple-system, Segoe UI, PingFang SC, Microsoft YaHei, sans-serif"
MONO = "IBM Plex Mono, SFMono-Regular, Menlo, Consolas, monospace"


def chip(x, y, w, h, name, port, planned, c):
    dash = ' stroke-dasharray="4 3"' if planned else ""
    return (
        f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="6" fill="{c["chip"]}" '
        f'stroke="{c["chip_stroke"]}"{dash}/>'
        f'<text x="{x + 12}" y="{y + h / 2 + 4.5}" font-size="13" font-weight="600" '
        f'fill="{c["text"]}">{escape(name)}</text>'
        f'<text x="{x + w - 12}" y="{y + h / 2 + 4.5}" font-size="12" text-anchor="end" '
        f'font-family="{MONO}" fill="{c["muted"]}">{port}</text>'
    )


def arrow(x, y1, y2, c):
    return (
        f'<line x1="{x}" y1="{y1}" x2="{x}" y2="{y2 - 6}" stroke="{c["line"]}" stroke-width="1.5"/>'
        f'<path d="M{x - 5},{y2 - 8} L{x},{y2} L{x + 5},{y2 - 8} Z" fill="{c["line"]}"/>'
    )


def render(lang, scheme):
    t, c = TEXT[lang], PALETTE[scheme]
    colw, gap, x0 = 250, 20, 20
    xa, xb = x0, x0 + colw + gap
    chip_h, chip_gap, top = 30, 8, 40
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" '
        f'role="img" aria-labelledby="t" font-family="{FONT}">',
        f'<title id="t">{escape(t["title"])}</title>',
        f'<text x="{xa}" y="26" font-size="11.5" font-weight="700" letter-spacing=".08em" '
        f'fill="{c["muted"]}">{escape(t["session"])}</text>',
        f'<text x="{xb}" y="26" font-size="11.5" font-weight="700" letter-spacing=".08em" '
        f'fill="{c["muted"]}">{escape(t["service"])}</text>',
    ]
    for i, (n, p, planned) in enumerate(SESSION):
        parts.append(chip(xa, top + i * (chip_h + chip_gap), colw, chip_h, n, p, planned, c))
    for i, (n, p, planned) in enumerate(SERVICE):
        parts.append(chip(xb, top + i * (chip_h + chip_gap), colw, chip_h, n, p, planned, c))

    entry_y, entry_h = 216, 54
    bottom_a = top + len(SESSION) * (chip_h + chip_gap) - chip_gap
    bottom_b = top + len(SERVICE) * (chip_h + chip_gap) - chip_gap
    parts.append(arrow(xa + colw / 2, bottom_a + 4, entry_y, c))
    parts.append(arrow(xb + colw / 2, bottom_b + 4, entry_y, c))
    for x, title, sub in ((xa, t["hook"], t["hook_sub"]), (xb, t["gw"], t["gw_sub"])):
        parts.append(
            f'<rect x="{x}" y="{entry_y}" width="{colw}" height="{entry_h}" rx="8" fill="{c["entry"]}" '
            f'stroke="{c["entry_stroke"]}" stroke-width="1.3"/>'
            f'<text x="{x + colw / 2}" y="{entry_y + 23}" font-size="14.5" font-weight="700" '
            f'text-anchor="middle" fill="{c["text"]}">{escape(title)}</text>'
            f'<text x="{x + colw / 2}" y="{entry_y + 41}" font-size="12" text-anchor="middle" '
            f'fill="{c["muted"]}">{escape(sub)}</text>'
        )

    k_y, k_h, k_w = 300, 84, colw * 2 + gap
    parts.append(arrow(xa + colw / 2, entry_y + entry_h + 3, k_y, c))
    parts.append(arrow(xb + colw / 2, entry_y + entry_h + 3, k_y, c))
    parts.append(
        f'<rect x="{xa}" y="{k_y}" width="{k_w}" height="{k_h}" rx="10" fill="{c["kernel"]}" '
        f'stroke="{c["kernel_stroke"]}" stroke-width="1.6"/>'
        f'<text x="{xa + 16}" y="{k_y + 26}" font-size="15" font-weight="700" '
        f'fill="{c["accent"]}">{escape(t["kernel"])}</text>'
    )
    for row, (label, value) in enumerate(((t["dialects"], t["dialects_v"]), (t["caps"], t["caps_v"]))):
        y = k_y + 50 + row * 21
        parts.append(
            f'<text x="{xa + 16}" y="{y}" font-size="12" font-weight="600" fill="{c["muted"]}">'
            f'{escape(label)}</text>'
            f'<text x="{xa + 116}" y="{y}" font-size="12.5" fill="{c["text"]}">{escape(value)}</text>'
        )
    parts.append(
        f'<text x="{W - 20}" y="{H - 4}" font-size="11" text-anchor="end" fill="{c["muted"]}">'
        f'{escape(t["legend"])}</text>'
    )
    parts.append("</svg>\n")
    return "".join(parts)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    for lang in TEXT:
        for scheme in PALETTE:
            path = OUT / f"arch-{lang}-{scheme}.svg"
            path.write_text(render(lang, scheme), encoding="utf-8")
            print(path.relative_to(OUT.parent.parent))


if __name__ == "__main__":
    main()
