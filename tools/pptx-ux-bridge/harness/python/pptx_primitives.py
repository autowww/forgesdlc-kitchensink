"""KS enterprise wireframe primitives — high-fidelity studio mockups (python-pptx)."""
from __future__ import annotations

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_AUTO_SHAPE_TYPE
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.util import Inches, Pt

# Tokens aligned with ecosystem-pack / GPT Pro studio wireframes
BG = RGBColor(0x0A, 0x0E, 0x17)
TOPBAR = RGBColor(0x0E, 0x14, 0x20)
PANEL = RGBColor(0x11, 0x17, 0x25)
PANEL2 = RGBColor(0x15, 0x1D, 0x2D)
PANEL3 = RGBColor(0x0D, 0x13, 0x20)
BORDER = RGBColor(0x28, 0x33, 0x47)
BORDER2 = RGBColor(0x39, 0x47, 0x61)
TEXT = RGBColor(0xF4, 0xF7, 0xFB)
TEXT2 = RGBColor(0xCA, 0xD3, 0xE0)
MUTED = RGBColor(0x93, 0xA0, 0xB4)
MUTED2 = RGBColor(0x64, 0x70, 0x84)
AMBER = RGBColor(0xF5, 0x9E, 0x0B)
AMBER_DARK = RGBColor(0x70, 0x4F, 0x08)
CYAN = RGBColor(0x06, 0xB6, 0xD4)
GREEN_SOFT = RGBColor(0x12, 0x35, 0x1F)
GREEN = RGBColor(0x22, 0xC5, 0x5E)
RED_SOFT = RGBColor(0x4A, 0x17, 0x1B)
RED = RGBColor(0xEF, 0x44, 0x44)

SLIDE_W = Inches(13.333)
SLIDE_H = Inches(7.5)
FONT = "Calibri"

from pptx_themes import active_theme, use_theme  # noqa: F401 — re-export for composers



def ksux_shape_name(role: str, element_id: str) -> str:
    return f"KSUX::{role}::{element_id}"


def theme_slide(prs: Presentation | None = None, *, theme_name: str | None = None) -> tuple[Presentation, object]:
    if theme_name:
        use_theme(theme_name)
    t = active_theme()
    deck = prs or Presentation()
    deck.slide_width = SLIDE_W
    deck.slide_height = SLIDE_H
    layout = deck.slide_layouts[6]
    slide = deck.slides.add_slide(layout)
    slide.background.fill.solid()
    slide.background.fill.fore_color.rgb = t.bg
    return deck, slide


def _shape(slide, kind, left, top, width, height, *, fill=PANEL, line=BORDER, line_w=0.75):
    shape = slide.shapes.add_shape(kind, left, top, width, height)
    shape.fill.solid()
    shape.fill.fore_color.rgb = fill
    shape.line.color.rgb = line
    shape.line.width = Pt(line_w)
    return shape


def _rect(slide, left, top, width, height, **kwargs):
    return _shape(slide, MSO_AUTO_SHAPE_TYPE.RECTANGLE, left, top, width, height, **kwargs)


def _round(slide, left, top, width, height, **kwargs):
    return _shape(slide, MSO_AUTO_SHAPE_TYPE.ROUNDED_RECTANGLE, left, top, width, height, **kwargs)


def _text(slide, text, left, top, width, height, *, size=11, color=TEXT, bold=False, align=PP_ALIGN.LEFT):
    box = slide.shapes.add_textbox(left, top, width, height)
    tf = box.text_frame
    tf.clear()
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    p = tf.paragraphs[0]
    p.text = text
    p.font.name = FONT
    p.font.size = Pt(size)
    p.font.bold = bold
    p.font.color.rgb = color
    p.alignment = align
    return box


def hash_chip(slide, hash_code: str, left=Inches(0.5), top=Inches(0.35)) -> object:
    chip = _round(slide, left, top, Inches(0.55), Inches(0.28), fill=PANEL2, line=BORDER2)
    chip.name = f"KSUX::hash-chip::{hash_code}"
    tf = chip.text_frame
    tf.clear()
    p = tf.paragraphs[0]
    p.text = hash_code
    p.font.name = "Courier New"
    p.font.size = Pt(9)
    p.font.color.rgb = CYAN
    p.alignment = PP_ALIGN.CENTER
    return chip


def pill(
    slide,
    text: str,
    left,
    top,
    width,
    height,
    *,
    role: str = "filter",
    element_id: str = "pill",
    active: bool = False,
    accent: RGBColor = AMBER,
    fill: RGBColor | None = None,
    border: RGBColor | None = None,
    text_color: RGBColor | None = None,
):
    bg = fill if fill is not None else (accent if active else PANEL2)
    line = border if border is not None else (accent if active else BORDER2)
    shape = _round(slide, left, top, width, height, fill=bg, line=line)
    shape.name = ksux_shape_name(role, element_id)
    tc = text_color if text_color is not None else (BG if active and accent == AMBER else TEXT2)
    _text(slide, text, left + Inches(0.04), top + Inches(0.02), width - Inches(0.08), height - Inches(0.04),
          size=9, color=tc, bold=active, align=PP_ALIGN.CENTER)
    return shape


def control_caption(slide, text: str, *, left_in: float, top_in: float, width_in: float = 4.0) -> None:
    _text(slide, text, Inches(left_in), Inches(top_in), Inches(width_in), Inches(0.16), size=8, color=MUTED2)


def studio_shell(
    slide,
    *,
    product_title: str = "Forge Market Studio",
    page_title: str,
    page_subtitle: str = "",
    nav_labels: list[str] | None = None,
    active_nav: str | None = None,
    composition_hash: str | None = None,
    nav_compact: bool = False,
) -> dict[str, float]:
    """Draw horizontal San-style shell; return content-area bounds (inches)."""
    t = active_theme()
    nav_labels = nav_labels or ["Watchlists", "Filings", "Facts", "Analysis", "Ingest", "Data pipeline", "Narrative", "Ecosystem", "Wiki", "Graph", "Account"]
    active_nav = active_nav or nav_labels[0]

    _rect(slide, Inches(0), Inches(0), SLIDE_W, Inches(0.40), fill=t.topbar, line=t.border)
    _text(slide, product_title, Inches(0.35), Inches(0.08), Inches(3.2), Inches(0.22), size=14, bold=True, color=t.cyan if t.name == "light" else AMBER)
    _text(slide, "Research watchlists · SEC · narrative · prices", Inches(0.35), Inches(0.26), Inches(4.5), Inches(0.12), size=8, color=t.muted)
    pill(slide, "?", Inches(12.35), Inches(0.09), Inches(0.28), Inches(0.22), role="secondary-action", element_id="help", accent=t.border2, fill=t.panel2, text_color=t.text2)
    pill(slide, "Light", Inches(12.68), Inches(0.09), Inches(0.45), Inches(0.22), role="secondary-action", element_id="theme", accent=t.cyan, fill=t.nav_active_bg, text_color=t.cyan)

    nav_top = Inches(0.40)
    nav_h = Inches(0.38)
    track = _rect(slide, Inches(0), nav_top, SLIDE_W, nav_h, fill=t.panel, line=t.border)
    track.name = ksux_shape_name("navigation", "san-app-nav")

    # Compact nav: fit many routes with smaller type
    max_w = 12.5
    x_in = 0.22
    font = 8.5 if nav_compact or len(nav_labels) > 8 else 10
    gap = 0.06 if nav_compact else 0.10
    for label in nav_labels:
        w_in = max(0.62 if nav_compact else 0.82, (0.078 if nav_compact else 0.095) * len(label))
        if x_in + w_in > max_w:
            _text(slide, "›", Inches(x_in), nav_top + Inches(0.08), Inches(0.2), Inches(0.22), size=10, color=t.muted2)
            break
        active = label == active_nav
        if active:
            pill(slide, label, Inches(x_in), nav_top + Inches(0.05), Inches(w_in), Inches(0.28), role="navigation", element_id=f"nav-{label.lower().replace(' ', '-')}", active=True, accent=t.cyan, fill=t.nav_active_bg, text_color=t.text, border=t.cyan)
        else:
            _text(slide, label, Inches(x_in), nav_top + Inches(0.10), Inches(w_in), Inches(0.2), size=font, color=t.muted, bold=False)
        x_in += w_in + gap

    header_top = Inches(0.82)
    title_box = _text(slide, page_title, Inches(0.35), header_top, Inches(8.5), Inches(0.32), size=20, bold=True, color=t.text)
    title_box.name = ksux_shape_name("screen-title", "page-title")
    if page_subtitle:
        _text(slide, page_subtitle[:110], Inches(0.35), header_top + Inches(0.34), Inches(9.5), Inches(0.18), size=9, color=t.muted)
    if composition_hash:
        hash_chip(slide, composition_hash, left=Inches(12.35), top=header_top + Inches(0.05))

    content_top = 1.22
    return {"left": 0.28, "top": content_top, "width": 12.75, "height": 5.55}


def segmented_control(
    slide,
    options: list[str],
    *,
    left_in: float,
    top_in: float,
    active: str | None = None,
    element_id: str = "mode-svc",
) -> None:
    x = Inches(left_in)
    top = Inches(top_in)
    for opt in options:
        w = Inches(max(0.65, 0.12 * len(opt)))
        pill(
            slide,
            opt,
            x,
            top,
            w,
            Inches(0.28),
            role="filter",
            element_id=f"{element_id}-{opt.lower().replace(' ', '-')}",
            active=opt == (active or options[0]),
            accent=CYAN,
        )
        x += w + Inches(0.06)
    slide.shapes[-len(options)].name = ksux_shape_name("filter", element_id)


def filter_toolbar(
    slide,
    *,
    bounds: dict[str, float],
    element_id: str = "filter-toolbar",
    facets: list[str] | None = None,
    hash_code: str | None = None,
) -> None:
    left = Inches(bounds["left"])
    top = Inches(bounds["top"])
    width = Inches(bounds["width"])
    bar = _round(slide, left, top, width, Inches(0.42), fill=PANEL2, line=BORDER2)
    bar.name = ksux_shape_name("filter", element_id)
    search = _round(slide, left + Inches(0.12), top + Inches(0.08), Inches(2.4), Inches(0.26), fill=PANEL3, line=BORDER)
    search.name = ksux_shape_name("filter", f"{element_id}-search")
    _text(slide, "Search or filter…", left + Inches(0.18), top + Inches(0.10), Inches(2.2), Inches(0.22), size=10, color=MUTED2)
    facets = facets or ["Status", "Owner", "Saved view"]
    fx = left + Inches(2.65)
    for i, facet in enumerate(facets):
        pill(slide, facet, fx, top + Inches(0.08), Inches(0.85), Inches(0.26), role="filter", element_id=f"{element_id}-facet-{i}")
        fx += Inches(0.92)
    if hash_code:
        hash_chip(slide, hash_code, left=width + left - Inches(0.65), top=top + Inches(0.07))


def data_table_with_rows(
    slide,
    *,
    left_in: float,
    top_in: float,
    width_in: float,
    height_in: float,
    element_id: str = "data-table",
    columns: list[str] | None = None,
    rows: list[list[str]] | None = None,
    hash_code: str | None = None,
) -> None:
    columns = columns or ["", "Ticker", "Issuer", "Metric", "Status"]
    rows = rows or [
        ["☑", "NVDA", "NVIDIA Corp", "$3.2T", "Active"],
        ["☐", "AMD", "Advanced Micro", "$245B", "Watch"],
        ["☐", "AVGO", "Broadcom Inc", "$780B", "Active"],
        ["☐", "TSM", "Taiwan Semi", "—", "Market-only"],
        ["☐", "ASML", "ASML Holding", "€412B", "Active"],
    ]
    t = active_theme()
    left = Inches(left_in)
    top = Inches(top_in)
    width = Inches(width_in)
    height = Inches(height_in)
    frame = _rect(slide, left, top, width, height, fill=t.panel, line=t.border2)
    frame.name = ksux_shape_name("data-table", element_id)
    header_h = Inches(0.32)
    header = _rect(slide, left, top, width, header_h, fill=t.panel2, line=t.border)
    header.name = ksux_shape_name("data-table", f"{element_id}-header")
    col_w = width / len(columns)
    for i, col in enumerate(columns):
        _text(
            slide,
            col,
            left + col_w * i + Inches(0.08),
            top + Inches(0.05),
            col_w - Inches(0.1),
            header_h - Inches(0.08),
            size=9,
            color=t.muted,
            bold=True,
        )
    row_h = Inches(0.34)
    for r, row in enumerate(rows):
        ry = top + header_h + row_h * r
        fill = t.panel3 if r % 2 else t.panel
        row_bg = _rect(slide, left, ry, width, row_h, fill=fill, line=t.border)
        row_bg.name = ksux_shape_name("data-table", f"{element_id}-row-{r + 1}")
        for c, cell in enumerate(row):
            _text(slide, cell, left + col_w * c + Inches(0.08), ry + Inches(0.06), col_w - Inches(0.1), row_h - Inches(0.1), size=10, color=t.text2)
    if hash_code:
        hash_chip(slide, hash_code, left=left + width - Inches(0.6), top=top + Inches(0.06))


def inspector_panel(
    slide,
    element_id: str = "invoice-detail",
    hash_code: str = "Foi",
    *,
    left_in: float | None = None,
    top_in: float | None = None,
    width_in: float | None = None,
    height_in: float | None = None,
    title: str = "Inspector",
    lines: list[str] | None = None,
) -> None:
    left_in = 8.5 if left_in is None else left_in
    top_in = 2.0 if top_in is None else top_in
    width_in = 4.3 if width_in is None else width_in
    height_in = 3.8 if height_in is None else height_in
    left = Inches(left_in)
    top = Inches(top_in)
    width = Inches(width_in)
    height = Inches(height_in)
    panel = _round(slide, left, top, width, height, fill=PANEL2, line=CYAN, line_w=1.0)
    panel.name = ksux_shape_name("inspector", element_id)
    _text(slide, title, left + Inches(0.12), top + Inches(0.10), width - Inches(0.24), Inches(0.22), size=12, bold=True)
    lines = lines or ["Evidence summary", "Filing accession", "Enrichment flags", "Approve scope: 1 row"]
    y = top + Inches(0.38)
    for i, line in enumerate(lines):
        _text(slide, f"• {line}", left + Inches(0.14), y + Inches(0.22 * i), width - Inches(0.28), Inches(0.2), size=10, color=TEXT2)
    hash_chip(slide, hash_code, left=left + width - Inches(0.62), top=top + Inches(0.08))


def status_banner(
    slide,
    element_id: str = "status",
    text: str = "3 items need review",
    *,
    left_in: float = 0.35,
    top_in: float = 1.22,
    hash_code: str = "Fsb",
) -> None:
    left = Inches(left_in)
    top = Inches(top_in)
    banner = _round(slide, left, top, Inches(4.2), Inches(0.36), fill=RED_SOFT, line=RED)
    banner.name = ksux_shape_name("status", element_id)
    _text(slide, text, left + Inches(0.12), top + Inches(0.06), Inches(3.8), Inches(0.24), size=11, color=TEXT)
    hash_chip(slide, hash_code, left=left + Inches(3.55), top=top + Inches(0.04))


def freshness_chip(
    slide,
    element_id: str = "freshness",
    text: str = "Updated 2m ago · Refresh",
    *,
    left_in: float = 4.75,
    top_in: float = 1.22,
    hash_code: str = "Ffi",
) -> None:
    left = Inches(left_in)
    top = Inches(top_in)
    chip = _round(slide, left, top, Inches(3.4), Inches(0.36), fill=GREEN_SOFT, line=GREEN)
    chip.name = ksux_shape_name("freshness", element_id)
    _text(slide, text, left + Inches(0.1), top + Inches(0.06), Inches(2.5), Inches(0.24), size=10, color=TEXT2)
    hash_chip(slide, hash_code, left=left + Inches(2.85), top=top + Inches(0.04))


def sticky_action_bar(
    slide,
    element_id: str = "primary-action",
    label: str = "Approve selected (3)",
    hash_code: str = "Sab",
) -> None:
    bar = _rect(slide, Inches(0.28), Inches(6.88), Inches(12.75), Inches(0.48), fill=PANEL3, line=BORDER2)
    bar.name = ksux_shape_name("primary-action", element_id)
    _text(slide, "3 selected", Inches(0.45), Inches(6.98), Inches(1.2), Inches(0.28), size=11, color=MUTED)
    btn = _round(slide, Inches(10.35), Inches(6.94), Inches(2.5), Inches(0.36), fill=AMBER, line=AMBER_DARK)
    btn.name = ksux_shape_name("primary-action", f"{element_id}-btn")
    _text(slide, label, Inches(10.45), Inches(6.98), Inches(2.3), Inches(0.28), size=11, bold=True, color=BG, align=PP_ALIGN.CENTER)
    hash_chip(slide, hash_code, left=Inches(12.05), top=Inches(6.96))


def chart_region(
    slide,
    *,
    left_in: float,
    top_in: float,
    width_in: float,
    height_in: float,
    element_id: str = "chart",
    title: str = "Price · 1D",
) -> None:
    compare_line_chart(slide, left_in=left_in, top_in=top_in, width_in=width_in, height_in=height_in, element_id=element_id, title=title, series=[("Price", [0.3, 0.5, 0.45, 0.7, 0.65, 0.9, 0.85])])


def compare_line_chart(
    slide,
    *,
    left_in: float,
    top_in: float,
    width_in: float,
    height_in: float,
    element_id: str = "compare-chart",
    title: str = "Rebased compare · 1D",
    series: list[tuple[str, list[float]]] | None = None,
) -> None:
    """Multi-series rebased line chart mock (CompareLineChart)."""
    from pptx.enum.shapes import MSO_CONNECTOR

    t = active_theme()
    series = series or [
        ("NVDA", [0.2, 0.35, 0.32, 0.55, 0.72, 0.68, 0.95]),
        ("AMD", [0.15, 0.22, 0.28, 0.35, 0.42, 0.38, 0.52]),
        ("AVGO", [0.25, 0.30, 0.40, 0.38, 0.45, 0.50, 0.58]),
    ]
    colors = [t.cyan, t.green, RGBColor(0x8B, 0x5C, 0xF6)]
    left = Inches(left_in)
    top = Inches(top_in)
    width = Inches(width_in)
    height = Inches(height_in)
    frame = _round(slide, left, top, width, height, fill=t.panel, line=t.border2)
    frame.name = ksux_shape_name("chart", element_id)
    _text(slide, title, left + Inches(0.12), top + Inches(0.08), Inches(4.5), Inches(0.2), size=11, bold=True, color=t.text)
    plot_left_in = left_in + 0.35
    plot_top_in = top_in + 0.42
    plot_w_in = width_in - 0.55
    plot_h_in = height_in - 0.75
    plot_left = Inches(plot_left_in)
    plot_top = Inches(plot_top_in)
    plot_w = Inches(plot_w_in)
    plot_h = Inches(plot_h_in)
    _rect(slide, plot_left, plot_top, plot_w, plot_h, fill=t.panel2, line=t.border)
    for g in range(4):
        gy = plot_top + plot_h * (g / 3)
        _rect(slide, plot_left, gy, plot_w, Inches(0.01), fill=t.border, line=t.border)
    n_pts = len(series[0][1])
    for si, (name, pts) in enumerate(series):
        color = colors[si % len(colors)]
        lx = plot_left + Inches(0.08) + Inches(si * 1.05)
        _rect(slide, lx, top + Inches(0.12), Inches(0.12), Inches(0.12), fill=color, line=color)
        _text(slide, name, lx + Inches(0.16), top + Inches(0.10), Inches(0.55), Inches(0.16), size=8, color=t.text2)
        prev = None
        for i, val in enumerate(pts):
            px = Inches(plot_left_in + plot_w_in * (i / max(n_pts - 1, 1)))
            py = Inches(plot_top_in + plot_h_in * (1 - val))
            if prev is not None:
                conn = slide.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, int(prev[0]), int(prev[1]), int(px), int(py))
                conn.line.color.rgb = color
                conn.line.width = Pt(1.5)
            prev = (px, py)
    hash_chip(slide, "Fch", left=left + width - Inches(0.62), top=top + Inches(0.06))


def watchlist_tree_panel(
    slide,
    *,
    left_in: float,
    top_in: float,
    width_in: float,
    height_in: float,
    element_id: str = "watchlist-tree",
    watchlists: list[tuple[str, str, bool]] | None = None,
) -> None:
    t = active_theme()
    watchlists = watchlists or [
        ("semis-core", "Semiconductor core", True),
        ("ai-leaders", "AI leaders", False),
        ("foundry-pack", "Foundry & OSAT", False),
        ("all", "All issuers", False),
    ]
    left = Inches(left_in)
    top = Inches(top_in)
    width = Inches(width_in)
    height = Inches(height_in)
    panel = _round(slide, left, top, width, height, fill=t.panel2, line=t.border2)
    panel.name = ksux_shape_name("navigation", element_id)
    _text(slide, "Watchlists", left + Inches(0.12), top + Inches(0.08), width - Inches(0.2), Inches(0.18), size=10, bold=True, color=t.text)
    y = top + Inches(0.34)
    for _wid, label, active in watchlists:
        row_h = Inches(0.38)
        bg = t.nav_active_bg if active else t.panel
        border = t.cyan if active else t.border
        row = _round(slide, left + Inches(0.08), y, width - Inches(0.16), row_h, fill=bg, line=border, line_w=1.2 if active else 0.75)
        row.name = ksux_shape_name("navigation", f"{element_id}-{_wid}")
        _text(slide, label, left + Inches(0.16), y + Inches(0.08), width - Inches(0.28), row_h - Inches(0.1), size=9, bold=active, color=t.text if active else t.text2)
        y += Inches(0.42)


def issuer_cap_header(
    slide,
    *,
    left_in: float,
    top_in: float,
    width_in: float,
    ticker: str = "NVDA",
    legal_name: str = "NVIDIA Corporation",
    meta: str = "CIK 0001045810 · NASDAQ · 42 filings · 1,284 XBRL obs",
    ingest: str = "Ingest 2020-01-01 → present · 10-K, 10-Q, 8-K",
    element_id: str = "hub-cap",
) -> float:
    """Company hub Cap chrome — returns bottom y in inches."""
    t = active_theme()
    left = Inches(left_in)
    top = Inches(top_in)
    width = Inches(width_in)
    cap = _round(slide, left, top, width, Inches(0.95), fill=t.panel, line=t.border2)
    cap.name = ksux_shape_name("screen-title", element_id)
    _text(slide, ticker, left + Inches(0.14), top + Inches(0.10), Inches(1.0), Inches(0.28), size=18, bold=True, color=t.cyan)
    _text(slide, legal_name, left + Inches(1.05), top + Inches(0.12), Inches(4.5), Inches(0.22), size=12, bold=True, color=t.text)
    _text(slide, meta, left + Inches(0.14), top + Inches(0.42), width - Inches(0.28), Inches(0.16), size=8, color=t.muted)
    pill(slide, ingest[:42], left + width - Inches(3.35), top + Inches(0.12), Inches(3.15), Inches(0.28), role="status", element_id=f"{element_id}-ingest", fill=t.panel2, border=t.border, text_color=t.text2)
    hash_chip(slide, "Cap", left=left + width - Inches(0.65), top=top + Inches(0.10))
    return top_in + 1.02


def filing_viewer_panel(
    slide,
    *,
    left_in: float,
    top_in: float,
    width_in: float,
    height_in: float,
    element_id: str = "hub-inspector",
    accession: str = "0001045810-24-000013",
    form: str = "10-K",
    hash_code: str = "Foi",
) -> None:
    t = active_theme()
    left = Inches(left_in)
    top = Inches(top_in)
    width = Inches(width_in)
    height = Inches(height_in)
    panel = _round(slide, left, top, width, height, fill=t.panel, line=t.cyan, line_w=1.0)
    panel.name = ksux_shape_name("inspector", element_id)
    _text(slide, f"{form} · {accession}", left + Inches(0.12), top + Inches(0.10), width - Inches(0.8), Inches(0.2), size=11, bold=True, color=t.text)
    _text(slide, "Document viewer", left + Inches(0.12), top + Inches(0.32), Inches(1.5), Inches(0.16), size=8, color=t.muted)
    doc = _rect(slide, left + Inches(0.12), top + Inches(0.52), width - Inches(0.24), height - Inches(0.65), fill=t.panel2, line=t.border)
    doc.name = ksux_shape_name("content", f"{element_id}-doc")
    lines = [
        "ITEM 1. BUSINESS",
        "We design GPUs for accelerated computing…",
        "ITEM 1A. RISK FACTORS",
        "Supply chain concentration…",
        "ITEM 7. MD&A — Data center revenue…",
    ]
    for i, line in enumerate(lines):
        _text(slide, line, left + Inches(0.18), top + Inches(0.58 + i * 0.22), width - Inches(0.36), Inches(0.18), size=9, color=t.text2)
    hash_chip(slide, hash_code, left=left + width - Inches(0.62), top=top + Inches(0.08))


def ascii_schematic_block(
    slide,
    *,
    left_in: float,
    top_in: float,
    width_in: float,
    height_in: float,
    element_id: str = "wiki-schematic",
) -> None:
    t = active_theme()
    left = Inches(left_in)
    top = Inches(top_in)
    width = Inches(width_in)
    height = Inches(height_in)
    block = _rect(slide, left, top, width, height, fill=t.panel3, line=t.border)
    block.name = ksux_shape_name("content", element_id)
    art = (
        "+----------+     +----------+\n"
        "|  Domain  |---->|  System  |\n"
        "+----------+     +----------+\n"
        "       |                 |\n"
        "       v                 v\n"
        "  evidence refs    topology map"
    )
    _text(slide, art, left + Inches(0.08), top + Inches(0.06), width - Inches(0.16), height - Inches(0.1), size=7, color=t.muted2)


def wiki_list_panel(
    slide,
    *,
    left_in: float,
    top_in: float,
    width_in: float,
    height_in: float,
    element_id: str = "wiki-list",
) -> None:
    t = active_theme()
    left = Inches(left_in)
    top = Inches(top_in)
    width = Inches(width_in)
    height = Inches(height_in)
    panel = _round(slide, left, top, width, height, fill=t.panel2, line=t.border2)
    panel.name = ksux_shape_name("data-table", element_id)
    _text(slide, "Domain / System pages", left + Inches(0.12), top + Inches(0.08), width - Inches(0.2), Inches(0.2), size=11, bold=True, color=t.text)
    entries = [
        ("Domain", "TSMC supply role in HBM chain", "published"),
        ("System", "Forge Market topology", "draft"),
        ("Domain", "HBM pinch watchlist", "review"),
        ("Domain", "Supply-demand briefing", "published"),
    ]
    y = top + Inches(0.38)
    for kind, title, status in entries:
        card = _round(slide, left + Inches(0.1), y, width - Inches(0.2), Inches(0.52), fill=t.panel, line=t.border)
        card.name = ksux_shape_name("content", f"{element_id}-card")
        _text(slide, f"{kind} · {status}", left + Inches(0.18), y + Inches(0.06), width - Inches(0.3), Inches(0.14), size=8, color=t.muted)
        _text(slide, title, left + Inches(0.18), y + Inches(0.22), width - Inches(0.3), Inches(0.22), size=11, color=t.text2)
        y += Inches(0.58)


def content_article_panel(
    slide,
    *,
    left_in: float,
    top_in: float,
    width_in: float,
    height_in: float,
    element_id: str = "wiki-article",
) -> None:
    t = active_theme()
    left = Inches(left_in)
    top = Inches(top_in)
    width = Inches(width_in)
    height = Inches(height_in)
    panel = _round(slide, left, top, width, height, fill=t.panel, line=t.border2)
    panel.name = ksux_shape_name("content", element_id)
    segmented_control(slide, ["Article", "Links", "Evidence", "Revisions"], left_in=left_in + 0.08, top_in=top_in + 0.08, active="Article", element_id="wiki-detail-svc")
    _text(slide, "Market Studio operator handbook", left + Inches(0.12), top + Inches(0.48), width - Inches(0.24), Inches(0.2), size=11, bold=True, color=t.text)
    for i, line in enumerate([
        "Primary job: join SEC filings, XBRL, narrative, and prices on one route.",
        "States: loading, empty, stale, permission-denied, lab-source disclosure.",
        "Evidence links cross-reference Domain and System wiki pages.",
    ]):
        _text(slide, line, left + Inches(0.14), top + Inches(0.72 + i * 0.22), width - Inches(0.28), Inches(0.2), size=10, color=t.text2)


def intent_slide(prs: Presentation, title: str, bullets: list[str]) -> object:
    _, slide = theme_slide(prs)
    _rect(slide, Inches(0), Inches(0), SLIDE_W, Inches(0.08), fill=AMBER, line=AMBER)
    _text(slide, title, Inches(0.55), Inches(0.35), Inches(12.2), Inches(0.55), size=22, bold=True)
    _text(slide, "KS PPTX–UX bridge · dual-wiki", Inches(0.55), Inches(0.88), Inches(4.0), Inches(0.18), size=10, color=MUTED)
    y = 1.25
    for line in bullets[:8]:
        _text(slide, f"• {line}", Inches(0.65), Inches(y), Inches(12.0), Inches(0.28), size=14, color=TEXT2)
        y += 0.38
    return slide


# Legacy aliases used in tests / thin wrappers
def region_card(slide, role, element_id, title, **kwargs):
    left = kwargs.get("left", Inches(0.5))
    top = kwargs.get("top", Inches(1.0))
    width = kwargs.get("width", Inches(12.3))
    height = kwargs.get("height", Inches(1.2))
    hash_code = kwargs.get("hash_code")
    card = _round(slide, left, top, width, height, fill=PANEL2, line=BORDER2)
    card.name = ksux_shape_name(role, element_id)
    _text(slide, title, left + Inches(0.12), top + Inches(0.12), width - Inches(0.24), height - Inches(0.2), size=13)
    if hash_code:
        hash_chip(slide, hash_code, left=left + width - Inches(0.65), top=top + Inches(0.08))
    return card


def data_table_region(slide, element_id: str = "data-table", hash_code: str | None = None) -> object:
    data_table_with_rows(slide, left_in=0.5, top_in=2.0, width_in=8.0, height_in=3.2, element_id=element_id, hash_code=hash_code)
    return slide.shapes[-1]
