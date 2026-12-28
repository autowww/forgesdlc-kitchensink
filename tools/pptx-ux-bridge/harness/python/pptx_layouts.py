"""Archetype-aware PPTX layouts — spatial composition from KSUX screens."""
from __future__ import annotations

from typing import Any

from pptx.util import Inches

import pptx_primitives as P
import pptx_visual_packs as VP
from pptx_product_market_studio import compose_market_studio_screen, is_market_studio_deck
from pptx_themes import theme_for_deck


def _visual_pack(deck: dict[str, Any]) -> str:
    raw = deck.get("visualPack") or deck.get("themePack") or "enterprise-san"
    if raw in ("enterprise", "enterprise-san"):
        return "enterprise-san"
    return raw


def _shell_for_deck(slide, screen, deck, nav_labels, active_nav, comp_hash):
    pack = _visual_pack(deck)
    title = screen.get("title") or screen.get("id") or "Screen"
    subtitle = (screen.get("primaryJob") or "")[:120]
    product = deck.get("title") or "Forge Studio"
    if pack == "ecosystem-pack-v2":
        items = [(label, "") for label in nav_labels]
        return VP.vertical_sidebar_shell(
            slide,
            product_title=product,
            page_title=title,
            page_subtitle=subtitle,
            nav_items=items,
            active_nav=active_nav,
        )
    return P.studio_shell(
        slide,
        product_title=product,
        page_title=title,
        page_subtitle=subtitle,
        nav_labels=nav_labels,
        active_nav=active_nav,
        composition_hash=comp_hash,
    )


def _element_by_role(elements: list[dict[str, Any]], role: str) -> dict[str, Any] | None:
    for el in elements:
        if el.get("role") == role:
            return el
    return None


def _hint(el: dict[str, Any] | None) -> str | None:
    if not el:
        return None
    return (el.get("componentHint") or {}).get("hash")


def _nav_labels(elements: list[dict[str, Any]], screen: dict[str, Any]) -> tuple[list[str], str]:
    nav_el = _element_by_role(elements, "navigation")
    if nav_el and nav_el.get("text"):
        parts = [p.strip() for p in nav_el["text"].replace("·", ",").split(",") if p.strip()]
        if parts:
            return parts, parts[0]
    title = screen.get("title") or "Screen"
    defaults = ["Watchlists", "Account", "Pipeline", "Wiki", "Filings", "Facts"]
    active = "Wiki" if "wiki" in screen.get("id", "").lower() else defaults[0]
    if "company" in screen.get("id", "").lower() or "hub" in title.lower():
        active = "Watchlists"
    return defaults, active


def compose_screen(slide, screen: dict[str, Any], deck: dict[str, Any]) -> None:
    theme_for_deck(deck)
    if is_market_studio_deck(deck):
        compose_market_studio_screen(slide, screen, deck)
        return

    archetype = screen.get("archetype") or "generic-screen"
    elements = screen.get("elements") or []
    title = screen.get("title") or screen.get("id") or "Screen"
    subtitle = (screen.get("primaryJob") or "")[:120]
    nav_labels, active_nav = _nav_labels(elements, screen)
    comp_hash = _hint(_element_by_role(elements, "screen-title")) or _hint(elements[0] if elements else None)

    dispatch = {
        "queue-workbench": compose_queue_workbench,
        "desktop-studio": compose_desktop_studio,
        "listing": compose_listing,
        "record-workspace": compose_record_workspace,
    }
    composer = dispatch.get(archetype, compose_generic)
    if screen.get("visualTemplate") == "ecosystem-overview" and not is_market_studio_deck(deck):
        bounds = _shell_for_deck(slide, screen, deck, nav_labels, active_nav or "Ecosystem", comp_hash)
        VP.compose_ecosystem_overview(slide, bounds)
        return
    bounds = _shell_for_deck(slide, screen, deck, nav_labels, active_nav, comp_hash)
    composer(slide, screen, elements, bounds)


def compose_queue_workbench(slide, screen: dict[str, Any], elements: list[dict[str, Any]], bounds: dict[str, float]) -> None:
    status = _element_by_role(elements, "status")
    fresh = _element_by_role(elements, "freshness")
    if status:
        P.status_banner(slide, status.get("id", "status"), status.get("text", "Status"), top_in=bounds["top"], hash_code=_hint(status) or "Fsb")
    if fresh:
        P.freshness_chip(slide, fresh.get("id", "freshness"), fresh.get("text", "Updated recently"), top_in=bounds["top"], hash_code=_hint(fresh) or "Ffi")

    tb = bounds.copy()
    tb["top"] = bounds["top"] + 0.42
    filter_el = _element_by_role(elements, "filter")
    P.filter_toolbar(slide, bounds=tb, element_id=filter_el.get("id", "filter") if filter_el else "filter-toolbar", hash_code=_hint(filter_el))

    table_top = tb["top"] + 0.48
    has_inspector = _element_by_role(elements, "inspector") is not None
    table_w = 8.2 if has_inspector else bounds["width"]
    table_el = _element_by_role(elements, "data-table")
    P.data_table_with_rows(
        slide,
        left_in=bounds["left"],
        top_in=table_top,
        width_in=table_w,
        height_in=3.35,
        element_id=table_el.get("id", "queue-table") if table_el else "queue-table",
        hash_code=_hint(table_el),
    )
    if has_inspector:
        insp = _element_by_role(elements, "inspector")
        P.inspector_panel(
            slide,
            insp.get("id", "inspector") if insp else "inspector",
            _hint(insp) or "Foi",
            left_in=bounds["left"] + table_w + 0.15,
            top_in=table_top,
            width_in=bounds["width"] - table_w - 0.15,
            height_in=3.35,
            title=insp.get("text", "Inspector") if insp else "Inspector",
        )
    if _element_by_role(elements, "primary-action"):
        P.sticky_action_bar(slide)


def compose_listing(slide, screen: dict[str, Any], elements: list[dict[str, Any]], bounds: dict[str, float]) -> None:
    tb = bounds.copy()
    filter_el = _element_by_role(elements, "filter")
    P.filter_toolbar(slide, bounds=tb, element_id=filter_el.get("id", "filters") if filter_el else "filters", facets=["Universe", "Saved view", "Sector"])

    table_el = _element_by_role(elements, "data-table")
    P.data_table_with_rows(
        slide,
        left_in=bounds["left"],
        top_in=bounds["top"] + 0.48,
        width_in=bounds["width"],
        height_in=3.8,
        element_id=table_el.get("id", "listing-table") if table_el else "listing-table",
        columns=["", "Ticker", "Issuer", "Last", "Change"],
        hash_code=_hint(table_el),
    )
    if table_el:
        P.control_caption(slide, "Dtb · watchlist table · ENT.APP.05", left_in=bounds["left"], top_in=bounds["top"] + 4.35, width_in=4.5)
    chart_el = _element_by_role(elements, "chart")
    if chart_el:
        P.chart_region(
            slide,
            left_in=bounds["left"],
            top_in=bounds["top"] + 4.4,
            width_in=bounds["width"],
            height_in=1.05,
            element_id=chart_el.get("id", "compare-chart"),
            title=chart_el.get("text", "Compare chart"),
        )


def compose_record_workspace(slide, screen: dict[str, Any], elements: list[dict[str, Any]], bounds: dict[str, float]) -> None:
    entity = screen.get("entity") or ""
    if entity == "wiki" or "wiki" in screen.get("id", ""):
        P.segmented_control(slide, ["All", "Domain", "System"], left_in=bounds["left"], top_in=bounds["top"], active="All", element_id="wiki-scope-svc")
        list_top = bounds["top"] + 0.38
        list_el = _element_by_role(elements, "data-table")
        P.wiki_list_panel(
            slide,
            left_in=bounds["left"],
            top_in=list_top,
            width_in=3.6,
            height_in=4.85,
            element_id=list_el.get("id", "wiki-page-list") if list_el else "wiki-page-list",
        )
        article_el = _element_by_role(elements, "content")
        P.content_article_panel(
            slide,
            left_in=bounds["left"] + 3.75,
            top_in=list_top,
            width_in=bounds["width"] - 3.75,
            height_in=4.85,
            element_id=article_el.get("id", "wiki-article") if article_el else "wiki-article",
        )
        return

    nav_el = _element_by_role(elements, "navigation")
    tabs = ["Charts", "Observations", "Narrative", "News", "Facts"]
    if nav_el and nav_el.get("text"):
        tabs = [t.strip() for t in nav_el["text"].replace("·", ",").split(",") if t.strip()]
    P.segmented_control(slide, tabs[:5], left_in=bounds["left"], top_in=bounds["top"], active=tabs[0], element_id="hub-tabs")

    content_top = bounds["top"] + 0.38
    filter_el = _element_by_role(elements, "filter")
    if filter_el:
        fb = {"left": bounds["left"], "top": content_top, "width": bounds["width"], "height": 0.42}
        P.filter_toolbar(slide, bounds=fb, element_id=filter_el.get("id", "hub-filter"), facets=["Param", "Type", "Period"])
        content_top += 0.48

    chart_el = _element_by_role(elements, "chart")
    table_el = _element_by_role(elements, "data-table")
    insp_el = _element_by_role(elements, "inspector")
    if chart_el and table_el:
        P.chart_region(slide, left_in=bounds["left"], top_in=content_top, width_in=5.5, height_in=2.2, element_id=chart_el.get("id", "hub-chart"), title=chart_el.get("text", "Charts"))
        P.data_table_with_rows(
            slide,
            left_in=bounds["left"] + 5.65,
            top_in=content_top,
            width_in=bounds["width"] - 5.65,
            height_in=2.2,
            element_id=table_el.get("id", "hub-table"),
            columns=["Period", "Metric", "Value", "Source"],
            hash_code=_hint(table_el),
        )
    if insp_el:
        P.inspector_panel(
            slide,
            insp_el.get("id", "hub-inspector") if insp_el else "hub-inspector",
            _hint(insp_el) or "Foi",
            left_in=bounds["left"],
            top_in=content_top + 2.35,
            width_in=bounds["width"],
            height_in=1.45,
            title=insp_el.get("text", "Document viewer") if insp_el else "Document viewer",
        )
    elif table_el:
        P.data_table_with_rows(
            slide,
            left_in=bounds["left"],
            top_in=content_top,
            width_in=bounds["width"],
            height_in=4.2,
            element_id=table_el.get("id", "hub-table"),
            hash_code=_hint(table_el),
        )

    fresh = _element_by_role(elements, "freshness")
    if fresh:
        P.freshness_chip(slide, fresh.get("id", "freshness"), fresh.get("text", "Freshness"), left_in=bounds["left"] + bounds["width"] - 3.8, top_in=bounds["top"] - 0.02, hash_code=_hint(fresh) or "Ffi")


def compose_desktop_studio(slide, screen: dict[str, Any], elements: list[dict[str, Any]], bounds: dict[str, float]) -> None:
    """Shell overview — three recognizable route thumbnails."""
    status = _element_by_role(elements, "status")
    metric = _element_by_role(elements, "metric")
    top = bounds["top"]
    if status:
        P.status_banner(slide, status.get("id", "status"), status.get("text", "Pipeline status"), top_in=top, hash_code=_hint(status) or "Fsb")
        top += 0.42
    if metric:
        P.freshness_chip(slide, metric.get("id", "metrics"), metric.get("text", "Workflow metrics"), left_in=bounds["left"] + 4.5, top_in=bounds["top"], hash_code=_hint(metric) or "Fwm")

    thumb_w = 4.05
    gap = 0.2
    routes = [
        ("Watchlists", "listing-table", ["", "Ticker", "Issuer", "Last"], bounds["left"], top + 0.15),
        ("Company hub", "hub-table", ["Period", "Metric", "Value"], bounds["left"] + thumb_w + gap, top + 0.15),
        ("Dual Wiki", "wiki-page-list", ["Kind", "Page", "Status"], bounds["left"] + 2 * (thumb_w + gap), top + 0.15),
    ]
    for label, eid, cols, x, y in routes:
        frame = P._round(slide, Inches(x), Inches(y), Inches(thumb_w), Inches(2.35), fill=P.PANEL3, line=P.BORDER2)
        frame.name = P.ksux_shape_name("content", f"route-{label.lower().replace(' ', '-')}")
        P._text(slide, label, Inches(x + 0.12), Inches(y + 0.08), Inches(thumb_w - 0.24), Inches(0.2), size=11, bold=True, color=P.CYAN)
        P.data_table_with_rows(slide, left_in=x + 0.08, top_in=y + 0.38, width_in=thumb_w - 0.16, height_in=1.55, element_id=eid, columns=cols)
        P.control_caption(slide, f"San · {label} route", left_in=x + 0.08, top_in=y + 2.05, width_in=thumb_w - 0.16)

    P.control_caption(slide, "San · horizontal app nav · Frh · page header · Cap · status regions", left_in=bounds["left"], top_in=top + 2.55, width_in=bounds["width"])


def compose_generic(slide, screen: dict[str, Any], elements: list[dict[str, Any]], bounds: dict[str, float]) -> None:
    y = bounds["top"]
    for idx, el in enumerate(elements):
        role = el.get("role") or "content"
        eid = el.get("id") or f"el-{idx}"
        text = el.get("text") or role
        hint = _hint(el)
        if role == "data-table":
            P.data_table_with_rows(slide, left_in=bounds["left"], top_in=y, width_in=bounds["width"], height_in=2.5, element_id=eid, hash_code=hint)
            y += 2.6
        elif role == "primary-action":
            P.sticky_action_bar(slide, eid, text, hint or "Sab")
        elif role == "inspector":
            P.inspector_panel(slide, eid, hint or "Foi", left_in=bounds["left"], top_in=y, width_in=4.0, height_in=2.5, title=text)
            y += 2.6
        elif role == "filter":
            fb = {"left": bounds["left"], "top": y, "width": bounds["width"], "height": 0.42}
            P.filter_toolbar(slide, bounds=fb, element_id=eid, hash_code=hint)
            y += 0.5
        else:
            P.region_card(slide, role, eid, text, left=Inches(bounds["left"]), top=Inches(y), width=Inches(bounds["width"]), height=Inches(0.55), hash_code=hint)
            y += 0.62
