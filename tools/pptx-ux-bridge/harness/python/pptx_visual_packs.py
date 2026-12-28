"""Visual pack templates — T2 mockup grammars ported from reference PptxGenJS packs."""
from __future__ import annotations

from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN
from pptx.util import Inches

import pptx_primitives as P

# Stage colors (ecosystem-pack-v2)
STAGE = {
    "upstream": (RGBColor(0x3B, 0x82, 0xF6), RGBColor(0x14, 0x26, 0x4A)),
    "chip": (RGBColor(0x8B, 0x5C, 0xF6), RGBColor(0x25, 0x1C, 0x48)),
    "backend": (RGBColor(0x14, 0xB8, 0xA6), RGBColor(0x12, 0x3D, 0x3A)),
    "channel": (RGBColor(0x22, 0xC5, 0x5E), RGBColor(0x12, 0x35, 0x1F)),
    "demand": (RGBColor(0xF5, 0x9E, 0x0B), RGBColor(0x4A, 0x2D, 0x0A)),
}
SIDEBAR = RGBColor(0x07, 0x0A, 0x11)
SIDEBAR_ACTIVE = RGBColor(0x14, 0x1C, 0x2B)
BLUE = RGBColor(0x3B, 0x82, 0xF6)


def vertical_sidebar_shell(
    slide,
    *,
    product_title: str = "Forge Market Studio",
    page_title: str,
    page_subtitle: str = "",
    nav_items: list[tuple[str, str]] | None = None,
    active_nav: str | None = None,
    active_view: str = "Overview",
    active_depth: str = "Industry",
) -> dict[str, float]:
    """Ecosystem-pack-v2 shell: sidebar + view/depth pills (12×7.5 content coords)."""
    nav_items = nav_items or [
        ("Watchlists", "Research watchlists + issuers"),
        ("Filings", "SEC filing index + viewer"),
        ("Facts", "Corpus dashboard"),
        ("Ecosystem", "Supply-demand maps"),
        ("Wiki", "Domain / System pages"),
    ]
    active_nav = active_nav or "Ecosystem"

    P._rect(slide, Inches(0), Inches(0), Inches(12), Inches(0.42), fill=P.TOPBAR, line=P.TOPBAR)
    P._text(slide, product_title, Inches(1.48), Inches(0.08), Inches(1.42), Inches(0.16), size=10, bold=True, color=P.AMBER)
    P._text(slide, "Ecosystem v2 proposal", Inches(1.48), Inches(0.25), Inches(1.30), Inches(0.10), size=6, color=P.MUTED)
    P.pill(slide, "?", Inches(11.18), Inches(0.09), Inches(0.28), Inches(0.22), role="secondary-action", element_id="help")
    P.pill(slide, "Light theme", Inches(11.48), Inches(0.09), Inches(0.45), Inches(0.22), role="secondary-action", element_id="theme", accent=P.AMBER_DARK)

    sidebar = SIDEBAR
    P._rect(slide, Inches(0), Inches(0.42), Inches(1.35), Inches(7.08), fill=sidebar, line=sidebar)
    ny = 0.55
    for label, sub in nav_items:
        active = label == active_nav
        if active:
            P._round(slide, Inches(0.08), Inches(ny - 0.02), Inches(1.18), Inches(0.48), fill=SIDEBAR_ACTIVE, line=P.BORDER2)
        P._text(slide, label, Inches(0.16), Inches(ny), Inches(1.0), Inches(0.16), size=7, bold=active, color=P.TEXT if active else P.TEXT2)
        P._text(slide, sub, Inches(0.16), Inches(ny + 0.17), Inches(1.0), Inches(0.18), size=5, color=P.MUTED if active else P.MUTED2)
        ny += 0.58
    P._rect(slide, Inches(0), Inches(0.42), Inches(0.01), Inches(0.01), fill=sidebar, line=sidebar).name = P.ksux_shape_name("navigation", "sidebar-nav")

    P._text(slide, page_title, Inches(1.52), Inches(0.58), Inches(5.7), Inches(0.30), size=17, bold=True)
    title_shape = slide.shapes[-1]
    title_shape.name = P.ksux_shape_name("screen-title", "page-title")
    if page_subtitle:
        P._text(slide, page_subtitle, Inches(1.52), Inches(0.92), Inches(7.4), Inches(0.22), size=8, color=P.MUTED)

    views = ["Overview", "Demand pull-through", "Signal transmission", "Universe"]
    vwidths = [0.80, 1.22, 1.24, 0.68]
    vx = 1.52
    for v, w in zip(views, vwidths):
        P.pill(slide, v, Inches(vx), Inches(1.20), Inches(w), Inches(0.28), role="filter", element_id=f"view-{v.lower().replace(' ', '-')}", active=v == active_view, accent=P.AMBER)
        vx += w + 0.08

    depths = ["Industry", "Segment", "Company", "Asset"]
    dx = 7.76
    for d in depths:
        w = 0.62 if d != "Asset" else 0.50
        P.pill(slide, d, Inches(dx), Inches(1.20), Inches(w), Inches(0.28), role="filter", element_id=f"depth-{d.lower()}", active=d == active_depth, accent=BLUE)
        dx += w + 0.05

    return {"left": 1.52, "top": 1.58, "width": 10.33, "height": 5.50}


def ks_card(
    slide,
    *,
    left_in: float,
    top_in: float,
    width_in: float,
    height_in: float,
    title: str,
    body: str = "",
    accent=None,
    soft=None,
    badge: str | None = None,
    element_id: str = "card",
    selected: bool = False,
) -> None:
    accent = accent or P.BORDER2
    soft = soft or P.PANEL2
    left = Inches(left_in)
    top = Inches(top_in)
    width = Inches(width_in)
    height = Inches(height_in)
    line = P.AMBER if selected else accent
    lw = 1.8 if selected else 0.8
    card = P._round(slide, left, top, width, height, fill=soft, line=line, line_w=lw)
    card.name = P.ksux_shape_name("content", element_id)
    P._text(slide, title, left + Inches(0.08), top + Inches(0.08), width - Inches(0.16), Inches(0.18), size=9, bold=True, color=accent)
    if body:
        for i, line_text in enumerate(body.split("\n")[:4]):
            P._text(
                slide,
                line_text,
                left + Inches(0.08),
                top + Inches(0.28 + i * 0.16),
                width - Inches(0.16),
                Inches(0.15),
                size=7,
                color=P.TEXT2,
            )
    if badge:
        P.pill(slide, badge, left + width - Inches(0.55), top + Inches(0.07), Inches(0.48), Inches(0.20), role="status", element_id=f"{element_id}-badge", accent=P.RED, fill=P.RED_SOFT)


def stage_header(slide, label: str, left_in: float, top_in: float, width_in: float, stage_key: str) -> None:
    color, soft = STAGE.get(stage_key, (P.CYAN, P.PANEL2))
    band = P._rect(slide, Inches(left_in), Inches(top_in), Inches(width_in), Inches(0.28), fill=soft, line=color)
    band.name = P.ksux_shape_name("content", f"stage-{stage_key}")
    P._text(slide, label.upper(), Inches(left_in), Inches(top_in), Inches(width_in), Inches(0.28), size=6, bold=True, color=color, align=PP_ALIGN.CENTER)


def compose_ecosystem_overview(slide, bounds: dict[str, float]) -> None:
    """Miniature industry stack map — recognizable T2 grammar."""
    frame = P._round(slide, Inches(bounds["left"]), Inches(bounds["top"]), Inches(bounds["width"]), Inches(bounds["height"]), fill=P.PANEL3, line=P.BORDER)
    frame.name = P.ksux_shape_name("chart", "ecosystem-stage-map")
    P._text(slide, "VALUE / PRODUCT FLOW →", Inches(bounds["left"] + bounds["width"] - 2.0), Inches(bounds["top"] + 0.06), Inches(1.9), Inches(0.18), size=6, bold=True, color=STAGE["upstream"][0], align=PP_ALIGN.RIGHT)

    cols = [
        (bounds["left"] + 0.14, 1.80, "Upstream enablers", "upstream"),
        (bounds["left"] + 2.08, 2.84, "Chip creation", "chip"),
        (bounds["left"] + 5.06, 1.54, "Back end", "backend"),
        (bounds["left"] + 6.74, 1.38, "Channel", "channel"),
        (bounds["left"] + 8.26, 1.90, "Demand owners", "demand"),
    ]
    for x, w, label, key in cols:
        stage_header(slide, label, x, bounds["top"] + 0.32, w, key)

    ks_card(slide, left_in=cols[0][0], top_in=bounds["top"] + 0.68, width_in=cols[0][1], height_in=0.75, title="EDA & semiconductor IP", body="SNPS • CDNS • ARM", accent=STAGE["upstream"][0], soft=STAGE["upstream"][1], element_id="card-upstream-eda")
    ks_card(slide, left_in=cols[0][0], top_in=bounds["top"] + 1.52, width_in=cols[0][1], height_in=1.02, title="Wafer-fab equipment", body="ASML • AMAT • LRCX", accent=STAGE["upstream"][0], soft=STAGE["upstream"][1], badge="PINCH", element_id="card-upstream-wfe")
    ks_card(slide, left_in=cols[1][0], top_in=bounds["top"] + 0.68, width_in=1.30, height_in=1.32, title="Fabless design", body="NVDA • AMD • AVGO\nQCOM • SWKS", accent=STAGE["chip"][0], soft=STAGE["chip"][1], element_id="card-chip-fabless")
    ks_card(slide, left_in=cols[4][0], top_in=bounds["top"] + 0.68, width_in=cols[4][1], height_in=0.70, title="AI / cloud", body="MSFT • AMZN • GOOGL", accent=STAGE["demand"][0], soft=STAGE["demand"][1], element_id="card-demand-ai")
