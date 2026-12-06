#!/usr/bin/env python3
"""Generate the Mimus 19.0.1 architecture diagrams (static/images/arch-<lang>-<scheme>.svg).

Site extension, not an OINK feature. Edit TEXT below and rerun:

    python3 scripts/arch_diagram.py
"""
from pathlib import Path
from xml.sax.saxutils import escape

OUT = Path(__file__).resolve().parent.parent / "static" / "images"

TEXT = {
    "en": {
        "title": (
            "Mimus 19.0.1 architecture: native PostgreSQL 5432 plus at most one "
            "compatibility listener (MySQL 3306 or SQL Server 1433) over nine "
            "cumulative PostgreSQL 19.0 kernel layers, paired with PG TDE 2.3 "
            "and pgEdge Spock 5.0.15"
        ),
        "clients_hdr": "CLIENT LISTENERS · ONE COMPATIBILITY PROTOCOL PER INSTANCE",
        "pg_sub": "Native · always on",
        "my_sub": "pg_mysql · OpenHalo",
        "ms_sub": "Babelfish · T-SQL",
        "or_badge": "choose one",
        "kernel_title": "PostgreSQL 19.0 · Mimus 19.0.1",
        "kernel_meta": "tree 07fbb73680de",
        "l0_code": "000",
        "l0_name": "mimus_required_features",
        "l0_desc": "Startup & recovery guard",
        "l1_code": "100/101",
        "l1_desc": "Percona SMGR & WAL hooks",
        "l2_code": "200/201",
        "l2_desc": "Spock conflict & commit WAL",
        "l3_code": "300/301",
        "l3_desc": "OpenHalo wire & coercion",
        "l4_code": "400/401",
        "l4_desc": "Babelfish parser & executor",
        "tde_tag": "STORAGE ENCRYPTION",
        "tde_title": "PG TDE 2.3",
        "tde_sub": "USING tde_heap · KMS / Vault / KMIP · WAL",
        "spock_tag": "LOGICAL REPLICATION",
        "spock_title": "pgEdge Spock 5.0.15",
        "spock_sub": "Two-node active-active · conflict rules",
        "legend": "Composable per database · Citus & TimescaleDB excluded",
    },
    "zh": {
        "title": (
            "Mimus 19.0.1 架构：原生 PostgreSQL 5432 常驻开启，按实例至多选用一种兼容监听"
            "（MySQL 3306 或 SQL Server 1433），底层运行于九层 PostgreSQL 19.0 内核补丁栈，"
            "并可组合 PG TDE 2.3 与 pgEdge Spock 5.0.15"
        ),
        "clients_hdr": "客户端监听 · 每个实例至多启用一种兼容协议",
        "pg_sub": "原生协议 · 常驻开启",
        "my_sub": "pg_mysql · OpenHalo",
        "ms_sub": "Babelfish · T-SQL",
        "or_badge": "至多选一",
        "kernel_title": "PostgreSQL 19.0 · Mimus 19.0.1",
        "kernel_meta": "tree 07fbb73680de",
        "l0_code": "000",
        "l0_name": "mimus_required_features",
        "l0_desc": "启动与恢复依赖校验",
        "l1_code": "100/101",
        "l1_desc": "Percona 存储与 WAL 钩子",
        "l2_code": "200/201",
        "l2_desc": "Spock 冲突与提交 WAL",
        "l3_code": "300/301",
        "l3_desc": "OpenHalo 协议与类型适配",
        "l4_code": "400/401",
        "l4_desc": "Babelfish 解析与执行器",
        "tde_tag": "透明数据加密",
        "tde_title": "PG TDE 2.3",
        "tde_sub": "USING tde_heap · 密钥托管 · WAL 加密",
        "spock_tag": "双向逻辑复制",
        "spock_title": "pgEdge Spock 5.0.15",
        "spock_sub": "双节点可写同步 · 冲突裁决与重放",
        "legend": "加密与复制可自由组合 · 明确排除 Citus 与 TimescaleDB",
    },
}

PALETTE = {
    "light": dict(
        ink="#1e201d",
        soft="#56554e",
        muted="#727068",
        line="#b5afa3",
        card="#ffffff",
        card_stroke="#cbc5ba",
        pg_bg="#eef4fa",
        pg_stroke="#2b5f8c",
        pg_accent="#23517a",
        kernel_bg="#f2f6fb",
        kernel_stroke="#2b5f8c",
        pill_bg="#ffffff",
        pill_stroke="#c7d3e0",
        badge_bg="#f7efe6",
        badge_stroke="#c9966b",
        badge_fg="#8c4c19",
        tde_bg="#eef7f4",
        tde_stroke="#186a56",
        tde_fg="#115544",
        spock_bg="#f1f1fb",
        spock_stroke="#4c4ca6",
        spock_fg="#3b3b8c",
    ),
    "dark": dict(
        ink="#ece9e1",
        soft="#b3b8c2",
        muted="#8c94a2",
        line="#556070",
        card="#181c23",
        card_stroke="#323b49",
        pg_bg="#162435",
        pg_stroke="#6ba4d9",
        pg_accent="#8bc0f0",
        kernel_bg="#141e2b",
        kernel_stroke="#5c95cb",
        pill_bg="#192433",
        pill_stroke="#31455c",
        badge_bg="#291f16",
        badge_stroke="#9c6b3b",
        badge_fg="#e5aa70",
        tde_bg="#122622",
        tde_stroke="#3ea68b",
        tde_fg="#6cdbc0",
        spock_bg="#1b1b33",
        spock_stroke="#7c7ce0",
        spock_fg="#b0b0f7",
    ),
}

W, H = 560, 428
FONT = "IBM Plex Sans, Inter, -apple-system, BlinkMacSystemFont, PingFang SC, Hiragino Sans GB, Microsoft YaHei, sans-serif"
MONO = "IBM Plex Mono, SFMono-Regular, ui-monospace, Menlo, Consolas, monospace"


def down_arrow(x: float, y1: float, y2: float, color: str, dashed: bool = False) -> str:
    dash = ' stroke-dasharray="4 3"' if dashed else ""
    return (
        f'<line x1="{x:.1f}" y1="{y1:.1f}" x2="{x:.1f}" y2="{y2 - 5:.1f}" '
        f'stroke="{color}" stroke-width="1.5"{dash}/>'
        f'<path d="M{x - 4.5:.1f},{y2 - 7:.1f} L{x:.1f},{y2:.1f} L{x + 4.5:.1f},{y2 - 7:.1f} Z" '
        f'fill="{color}"/>'
    )


def bi_arrow(x: float, y1: float, y2: float, color: str) -> str:
    return (
        f'<line x1="{x:.1f}" y1="{y1 + 5:.1f}" x2="{x:.1f}" y2="{y2 - 5:.1f}" '
        f'stroke="{color}" stroke-width="1.5"/>'
        f'<path d="M{x - 4.2:.1f},{y1 + 7:.1f} L{x:.1f},{y1:.1f} L{x + 4.2:.1f},{y1 + 7:.1f} Z" '
        f'fill="{color}"/>'
        f'<path d="M{x - 4.2:.1f},{y2 - 7:.1f} L{x:.1f},{y2:.1f} L{x + 4.2:.1f},{y2 - 7:.1f} Z" '
        f'fill="{color}"/>'
    )


def client_box(
    x: float,
    y: float,
    w: float,
    h: float,
    name: str,
    port: str,
    sub: str,
    bg: str,
    stroke: str,
    title_fg: str,
    sub_fg: str,
    port_fg: str,
    dashed: bool = False,
) -> str:
    dash = ' stroke-dasharray="4.5 3"' if dashed else ""
    sw = "1.6" if not dashed else "1.35"
    return (
        f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="8" fill="{bg}" '
        f'stroke="{stroke}" stroke-width="{sw}"{dash}/>'
        f'<text x="{x + 12}" y="{y + 23}" font-size="13.5" font-weight="700" '
        f'fill="{title_fg}">{escape(name)}</text>'
        f'<text x="{x + w - 11}" y="{y + 22.5}" font-size="11.5" font-weight="600" '
        f'font-family="{MONO}" text-anchor="end" fill="{port_fg}">{escape(port)}</text>'
        f'<text x="{x + 12}" y="{y + 42}" font-size="11.2" fill="{sub_fg}">{escape(sub)}</text>'
    )


def layer_pill(
    x: float,
    y: float,
    w: float,
    h: float,
    code: str,
    desc: str,
    c: dict,
) -> str:
    return (
        f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="6" fill="{c["pill_bg"]}" '
        f'stroke="{c["pill_stroke"]}" stroke-width="1.15"/>'
        f'<text x="{x + 10}" y="{y + 20}" font-size="11.2" font-weight="700" '
        f'font-family="{MONO}" fill="{c["pg_accent"]}">{escape(code)}</text>'
        f'<text x="{x + 68}" y="{y + 20}" font-size="11.4" font-weight="500" '
        f'fill="{c["ink"]}">{escape(desc)}</text>'
    )


def render(lang: str, scheme: str) -> str:
    t, c = TEXT[lang], PALETTE[scheme]
    pad = 16
    inner_w = W - pad * 2  # 528

    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" '
        f'role="img" aria-labelledby="arch-title" font-family="{FONT}">',
        f'<title id="arch-title">{escape(t["title"])}</title>',
        f'<text x="{pad}" y="18" font-size="10.4" font-weight="700" letter-spacing="0.07em" '
        f'fill="{c["muted"]}">{escape(t["clients_hdr"])}</text>',
    ]

    # Three client boxes: 168 * 3 + 12 * 2 = 528
    cw, cg, cy, ch = 168, 12, 28, 54
    x_pg = pad
    x_my = pad + cw + cg
    x_ms = pad + (cw + cg) * 2

    parts.append(
        client_box(
            x_pg, cy, cw, ch, "PostgreSQL", ":5432", t["pg_sub"],
            c["pg_bg"], c["pg_stroke"], c["pg_accent"], c["soft"], c["pg_accent"], dashed=False
        )
    )
    parts.append(
        client_box(
            x_my, cy, cw, ch, "MySQL", ":3306", t["my_sub"],
            c["card"], c["card_stroke"], c["ink"], c["soft"], c["muted"], dashed=True
        )
    )
    parts.append(
        client_box(
            x_ms, cy, cw, ch, "SQL Server", ":1433", t["ms_sub"],
            c["card"], c["card_stroke"], c["ink"], c["soft"], c["muted"], dashed=True
        )
    )

    # Connectors from clients into kernel (ky = 118)
    ky = 118
    pg_cx = x_pg + cw / 2
    my_cx = x_my + cw / 2
    ms_cx = x_ms + cw / 2
    mid_compat = (my_cx + ms_cx) / 2

    parts.append(down_arrow(pg_cx, cy + ch + 2, ky - 2, c["pg_stroke"], dashed=False))

    bus_y = cy + ch + 15
    parts.append(
        f'<path d="M{my_cx:.1f},{cy + ch + 2} L{my_cx:.1f},{bus_y} '
        f'L{ms_cx:.1f},{bus_y} L{ms_cx:.1f},{cy + ch + 2}" '
        f'fill="none" stroke="{c["line"]}" stroke-width="1.35" stroke-dasharray="4 3"/>'
    )
    parts.append(down_arrow(mid_compat, bus_y, ky - 2, c["line"], dashed=True))

    bw, bh = 78, 18
    bx, by = mid_compat - bw / 2, bus_y - bh / 2
    parts.append(
        f'<rect x="{bx:.1f}" y="{by:.1f}" width="{bw}" height="{bh}" rx="9" '
        f'fill="{c["badge_bg"]}" stroke="{c["badge_stroke"]}" stroke-width="1.1"/>'
        f'<text x="{mid_compat:.1f}" y="{by + 12.6:.1f}" font-size="10.2" font-weight="700" '
        f'text-anchor="middle" fill="{c["badge_fg"]}">{escape(t["or_badge"])}</text>'
    )

    # Section 2: Unified Kernel frame
    kh = 180
    parts.append(
        f'<rect x="{pad}" y="{ky}" width="{inner_w}" height="{kh}" rx="10" '
        f'fill="{c["kernel_bg"]}" stroke="{c["kernel_stroke"]}" stroke-width="1.7"/>'
        f'<path d="M{pad + 1},{ky + 36} L{pad + inner_w - 1},{ky + 36}" '
        f'stroke="{c["pill_stroke"]}" stroke-width="1.1"/>'
        f'<text x="{pad + 14}" y="{ky + 24}" font-size="14.2" font-weight="700" '
        f'fill="{c["pg_accent"]}">{escape(t["kernel_title"])}</text>'
        f'<text x="{pad + inner_w - 14}" y="{ky + 23.5}" font-size="11.2" font-weight="600" '
        f'font-family="{MONO}" text-anchor="end" fill="{c["muted"]}">{escape(t["kernel_meta"])}</text>'
    )

    # Layer 000 full-width bar
    p_pad = 12
    l0_x = pad + p_pad
    l0_y = ky + 46
    l0_w = inner_w - p_pad * 2
    l0_h = 32
    parts.append(
        f'<rect x="{l0_x}" y="{l0_y}" width="{l0_w}" height="{l0_h}" rx="6" '
        f'fill="{c["pill_bg"]}" stroke="{c["pill_stroke"]}" stroke-width="1.15"/>'
        f'<text x="{l0_x + 10}" y="{l0_y + 20.5}" font-size="11.2" font-weight="700" '
        f'font-family="{MONO}" fill="{c["pg_accent"]}">{escape(t["l0_code"])}</text>'
        f'<text x="{l0_x + 44}" y="{l0_y + 20.5}" font-size="11.6" font-weight="700" '
        f'font-family="{MONO}" fill="{c["ink"]}">{escape(t["l0_name"])}</text>'
        f'<text x="{l0_x + l0_w - 12}" y="{l0_y + 20.5}" font-size="11.4" '
        f'text-anchor="end" fill="{c["soft"]}">{escape(t["l0_desc"])}</text>'
    )

    # 2x2 grid of cumulative feature layers
    pw, pg, ph = 247, 10, 32
    r1_y = l0_y + l0_h + 10
    r2_y = r1_y + ph + 8
    c1_x = l0_x
    c2_x = l0_x + pw + pg

    parts.append(layer_pill(c1_x, r1_y, pw, ph, t["l1_code"], t["l1_desc"], c))
    parts.append(layer_pill(c2_x, r1_y, pw, ph, t["l2_code"], t["l2_desc"], c))
    parts.append(layer_pill(c1_x, r2_y, pw, ph, t["l3_code"], t["l3_desc"], c))
    parts.append(layer_pill(c2_x, r2_y, pw, ph, t["l4_code"], t["l4_desc"], c))

    # Section 3: Composable Storage & Replication engines
    ey = ky + kh + 26  # 324
    eh = 74
    ew = (inner_w - 14) / 2  # 257
    ex1 = pad
    ex2 = pad + ew + 14

    parts.append(bi_arrow(ex1 + ew / 2, ky + kh + 2, ey - 2, c["tde_stroke"]))
    parts.append(bi_arrow(ex2 + ew / 2, ky + kh + 2, ey - 2, c["spock_stroke"]))

    # TDE box
    parts.append(
        f'<rect x="{ex1:.1f}" y="{ey}" width="{ew:.1f}" height="{eh}" rx="8" '
        f'fill="{c["tde_bg"]}" stroke="{c["tde_stroke"]}" stroke-width="1.5"/>'
        f'<text x="{ex1 + 14:.1f}" y="{ey + 19}" font-size="9.8" font-weight="700" '
        f'letter-spacing="0.07em" fill="{c["muted"]}">{escape(t["tde_tag"])}</text>'
        f'<text x="{ex1 + 14:.1f}" y="{ey + 40}" font-size="14" font-weight="700" '
        f'fill="{c["tde_fg"]}">{escape(t["tde_title"])}</text>'
        f'<text x="{ex1 + 14:.1f}" y="{ey + 59}" font-size="11.2" '
        f'fill="{c["soft"]}">{escape(t["tde_sub"])}</text>'
    )

    # Spock box
    parts.append(
        f'<rect x="{ex2:.1f}" y="{ey}" width="{ew:.1f}" height="{eh}" rx="8" '
        f'fill="{c["spock_bg"]}" stroke="{c["spock_stroke"]}" stroke-width="1.5"/>'
        f'<text x="{ex2 + 14:.1f}" y="{ey + 19}" font-size="9.8" font-weight="700" '
        f'letter-spacing="0.07em" fill="{c["muted"]}">{escape(t["spock_tag"])}</text>'
        f'<text x="{ex2 + 14:.1f}" y="{ey + 40}" font-size="14" font-weight="700" '
        f'fill="{c["spock_fg"]}">{escape(t["spock_title"])}</text>'
        f'<text x="{ex2 + 14:.1f}" y="{ey + 59}" font-size="11.2" '
        f'fill="{c["soft"]}">{escape(t["spock_sub"])}</text>'
    )

    # Bottom legend
    parts.append(
        f'<text x="{W - pad}" y="{H - 8}" font-size="10.6" text-anchor="end" '
        f'fill="{c["muted"]}">{escape(t["legend"])}</text>'
    )

    parts.append("</svg>\n")
    return "".join(parts)


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    for lang in TEXT:
        for scheme in PALETTE:
            path = OUT / f"arch-{lang}-{scheme}.svg"
            path.write_text(render(lang, scheme), encoding="utf-8")
            print(path.relative_to(OUT.parent.parent))


if __name__ == "__main__":
    main()
