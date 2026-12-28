"""Forge Market Studio — T2 product wireframes aligned with studio-ui layouts."""
from __future__ import annotations

from typing import Any, Callable

import pptx_primitives as P
import pptx_visual_packs as VP

FM_NAV = [
    "Watchlists",
    "Filings",
    "Facts",
    "Analysis",
    "Ingest",
    "Data pipeline",
    "Narrative",
    "Ecosystem",
    "Wiki",
    "Graph",
    "Account",
]

SCREEN_ACTIVE_NAV: dict[str, str] = {
    "market-studio-shell": "Watchlists",
    "watchlists-home": "Watchlists",
    "company-hub": "Watchlists",
    "filings-index": "Filings",
    "facts-corpus": "Facts",
    "analysis-runs": "Analysis",
    "ingest-history": "Ingest",
    "data-pipeline": "Data pipeline",
    "narrative-search": "Narrative",
    "ecosystem-maps": "Ecosystem",
    "dual-wiki-browser": "Wiki",
    "graph-explorer": "Graph",
    "account-performance": "Account",
}

WL_ROWS = [
    ["☑", "NVDA", "NASDAQ", "NVIDIA Corporation", "SEC", "42", "Complete"],
    ["☑", "AMD", "NASDAQ", "Advanced Micro Devices", "SEC", "38", "Complete"],
    ["☐", "AVGO", "NASDAQ", "Broadcom Inc.", "SEC", "31", "Narrative pending"],
    ["☐", "TSM", "NYSE", "Taiwan Semiconductor", "Market-only", "—", "Market-only"],
    ["☐", "ASML", "NASDAQ", "ASML Holding", "SEC", "29", "Complete"],
]


def is_market_studio_deck(deck: dict[str, Any]) -> bool:
    return deck.get("id") == "forge-market-studio" or deck.get("visualPack") == "forge-market-studio"


def _active_nav(screen: dict[str, Any]) -> str:
    sid = screen.get("id") or ""
    return SCREEN_ACTIVE_NAV.get(sid, "Watchlists")


def _shell(slide, screen: dict[str, Any], deck: dict[str, Any]) -> dict[str, float]:
    return P.studio_shell(
        slide,
        product_title=deck.get("title") or "Forge Market Studio",
        page_title=screen.get("title") or "Screen",
        page_subtitle=(screen.get("primaryJob") or "")[:120],
        nav_labels=FM_NAV,
        active_nav=_active_nav(screen),
        composition_hash="Fms",
        nav_compact=True,
    )


def compose_fm_shell_overview(slide, screen: dict[str, Any], deck: dict[str, Any], bounds: dict[str, float]) -> None:
    P.status_banner(slide, "fsb-pipeline-status", "Pipeline: 3 ingest jobs · 1 analysis run · prices fresh 12m", top_in=bounds["top"], hash_code="Fsb")
    P.freshness_chip(slide, "fwm-account-metrics", "Account: 12 positions · IBKR read-only", left_in=bounds["left"] + 5.2, top_in=bounds["top"], hash_code="Fwm")
    chrome = bounds["top"] + 0.48
    t = P.active_theme()
    P._text(slide, "13 operator routes · 1 slide each in this deck", P.Inches(bounds["left"]), P.Inches(chrome), P.Inches(6), P.Inches(0.2), size=11, bold=True, color=t.text)
    cols = 4
    routes = [
        "Watchlists", "Company hub", "Filings", "Facts",
        "Analysis", "Ingest", "Data pipeline", "Narrative",
        "Ecosystem", "Dual Wiki", "Graph", "Account",
    ]
    for i, name in enumerate(routes):
        col = i % cols
        row = i // cols
        x = bounds["left"] + col * 3.15
        y = chrome + 0.35 + row * 0.72
        card = P._round(slide, P.Inches(x), P.Inches(y), P.Inches(2.95), P.Inches(0.62), fill=t.panel, line=t.border2)
        card.name = P.ksux_shape_name("content", f"route-{name.lower().replace(' ', '-')}")
        P._text(slide, name, P.Inches(x + 0.1), P.Inches(y + 0.14), P.Inches(2.75), P.Inches(0.22), size=10, bold=True, color=t.cyan)


def compose_fm_watchlists(slide, screen: dict[str, Any], deck: dict[str, Any], bounds: dict[str, float]) -> None:
    P.freshness_chip(slide, "wl-freshness", "Prices · updated 12m ago · lab source", left_in=bounds["left"], top_in=bounds["top"], hash_code="Ffi")
    P.segmented_control(slide, ["Lists", "More jobs"], left_in=bounds["left"] + 3.5, top_in=bounds["top"], active="Lists", element_id="wl-hub-svc")
    tree_w = 2.35
    content_top = bounds["top"] + 0.42
    P.watchlist_tree_panel(slide, left_in=bounds["left"], top_in=content_top, width_in=tree_w, height_in=4.35, element_id="wl-tree")
    table_left = bounds["left"] + tree_w + 0.15
    table_w = bounds["width"] - tree_w - 0.15
    P._text(slide, "Semiconductor core", P.Inches(table_left), P.Inches(content_top), P.Inches(3), P.Inches(0.18), size=11, bold=True, color=P.active_theme().text)
    P.data_table_with_rows(slide, left_in=table_left, top_in=content_top + 0.22, width_in=table_w, height_in=2.55, element_id="wl-table", columns=["", "Ticker", "Exchange", "Name", "Source", "Filings", "Enrichment"], rows=WL_ROWS, hash_code="Dtb")
    P.sticky_action_bar(slide, "wl-bulk-bar", "Export research memo (3 selected)", "Sab")
    P.compare_line_chart(slide, left_in=table_left, top_in=content_top + 2.85, width_in=table_w, height_in=1.45, element_id="wl-compare-chart", title="Rebased compare · NVDA · AMD · AVGO · 1D")


def compose_fm_company_hub(slide, screen: dict[str, Any], deck: dict[str, Any], bounds: dict[str, float]) -> None:
    cap_bottom = P.issuer_cap_header(slide, left_in=bounds["left"], top_in=bounds["top"], width_in=bounds["width"])
    P.segmented_control(slide, ["charts", "filings", "observations", "narrative", "news", "notes"], left_in=bounds["left"], top_in=cap_bottom, active="charts", element_id="hub-svc-tabs")
    content_top = cap_bottom + 0.38
    P.freshness_chip(slide, "hub-freshness", "Prices fresh · SEC corpus current", left_in=bounds["left"] + bounds["width"] - 3.6, top_in=cap_bottom - 0.02, hash_code="Ffi")
    chart_w = 5.8
    P.compare_line_chart(slide, left_in=bounds["left"], top_in=content_top, width_in=chart_w, height_in=2.35, element_id="hub-chart", title="Investment chart · NVDA · 1D", series=[("NVDA", [0.25, 0.32, 0.28, 0.45, 0.62, 0.58, 0.88])])
    P.data_table_with_rows(slide, left_in=bounds["left"] + chart_w + 0.15, top_in=content_top, width_in=bounds["width"] - chart_w - 0.15, height_in=2.35, element_id="hub-table", columns=["Form", "Filed", "Accession", "Status"], rows=[["10-K", "2024-02-21", "…000013", "Complete"], ["10-Q", "2024-05-29", "…000045", "Complete"]], hash_code="Dtb")
    P.filing_viewer_panel(slide, left_in=bounds["left"], top_in=content_top + 2.48, width_in=bounds["width"], height_in=1.55, element_id="hub-inspector")


def compose_fm_wiki(slide, screen: dict[str, Any], deck: dict[str, Any], bounds: dict[str, float]) -> None:
    P.segmented_control(slide, ["All", "Domain", "System"], left_in=bounds["left"], top_in=bounds["top"], active="All", element_id="wiki-scope-svc")
    list_top = bounds["top"] + 0.38
    list_w = 3.55
    P.wiki_list_panel(slide, left_in=bounds["left"], top_in=list_top, width_in=list_w, height_in=4.85, element_id="wiki-page-list")
    article_left = bounds["left"] + list_w + 0.15
    article_w = bounds["width"] - list_w - 0.15
    P.content_article_panel(slide, left_in=article_left, top_in=list_top, width_in=article_w, height_in=3.15, element_id="wiki-article")
    P.ascii_schematic_block(slide, left_in=article_left, top_in=list_top + 3.25, width_in=article_w, height_in=1.55, element_id="wiki-schematic")


def compose_fm_table_route(
    slide,
    bounds: dict[str, float],
    *,
    filter_id: str,
    table_id: str,
    facets: list[str],
    columns: list[str],
    rows: list[list[str]],
    inspector: bool = False,
) -> None:
    tb = bounds.copy()
    P.filter_toolbar(slide, bounds=tb, element_id=filter_id, facets=facets)
    table_top = bounds["top"] + 0.48
    table_w = 8.0 if inspector else bounds["width"]
    P.data_table_with_rows(slide, left_in=bounds["left"], top_in=table_top, width_in=table_w, height_in=4.0, element_id=table_id, columns=columns, rows=rows, hash_code="Dtb")
    if inspector:
        P.filing_viewer_panel(slide, left_in=bounds["left"] + table_w + 0.15, top_in=table_top, width_in=bounds["width"] - table_w - 0.15, height_in=4.0, element_id=f"{table_id}-inspector")


def compose_fm_queue_route(slide, bounds: dict[str, float], *, status_text: str, table_id: str, rows: list[list[str]], inspector: bool = True) -> None:
    P.status_banner(slide, f"{table_id}-status", status_text, top_in=bounds["top"], hash_code="Fsb")
    tb = {"left": bounds["left"], "top": bounds["top"] + 0.42, "width": bounds["width"], "height": 0.42}
    P.filter_toolbar(slide, bounds=tb, element_id=f"{table_id}-filter", facets=["Status", "Scope", "Saved view"])
    table_top = tb["top"] + 0.48
    table_w = 8.0 if inspector else bounds["width"]
    P.data_table_with_rows(slide, left_in=bounds["left"], top_in=table_top, width_in=table_w, height_in=3.5, element_id=table_id, columns=["Job", "Target", "State", "Updated"], rows=rows, hash_code="Dtb")
    if inspector:
        P.inspector_panel(slide, f"{table_id}-inspector", "Foi", left_in=bounds["left"] + table_w + 0.15, top_in=table_top, width_in=bounds["width"] - table_w - 0.15, height_in=3.5, title="Job detail")


def compose_fm_filings(slide, screen: dict[str, Any], deck: dict[str, Any], bounds: dict[str, float]) -> None:
    compose_fm_table_route(
        slide, bounds,
        filter_id="filings-filter", table_id="filings-table",
        facets=["Ticker", "Form", "Date"],
        columns=["Ticker", "Form", "Filed", "Accession", "Status"],
        rows=[["NVDA", "10-K", "2024-02-21", "…000013", "Complete"], ["AMD", "10-Q", "2024-05-01", "…000088", "Complete"]],
        inspector=True,
    )


def compose_fm_facts(slide, screen: dict[str, Any], deck: dict[str, Any], bounds: dict[str, float]) -> None:
    compose_fm_table_route(
        slide, bounds,
        filter_id="facts-filter", table_id="facts-table",
        facets=["Param", "Issuer", "Period"],
        columns=["Param", "Ticker", "Period", "Value", "Source"],
        rows=[["Revenue", "NVDA", "2024-Q1", "$22.1B", "XBRL"], ["NetIncome", "AMD", "2024-Q1", "$0.7B", "XBRL"]],
    )


def compose_fm_narrative(slide, screen: dict[str, Any], deck: dict[str, Any], bounds: dict[str, float]) -> None:
    compose_fm_table_route(
        slide, bounds,
        filter_id="narrative-filter", table_id="narrative-table",
        facets=["Query", "Type", "Ticker"],
        columns=["Ticker", "Type", "Snippet", "Filing"],
        rows=[["NVDA", "Risk", "Supply chain concentration…", "10-K"], ["AMD", "MD&A", "Data center growth…", "10-Q"]],
    )


def compose_fm_analysis(slide, screen: dict[str, Any], deck: dict[str, Any], bounds: dict[str, float]) -> None:
    compose_fm_queue_route(slide, bounds, status_text="2 runs queued · 1 failed · retry available", table_id="analysis-table", rows=[["enrich-NVDA", "NVDA", "Complete", "12m ago"], ["audit-AMD", "AMD", "Running", "now"]])


def compose_fm_ingest(slide, screen: dict[str, Any], deck: dict[str, Any], bounds: dict[str, float]) -> None:
    compose_fm_queue_route(slide, bounds, status_text="SEC pull idle · last success 2h ago", table_id="ingest-table", rows=[["sec-pull", "semis-core", "Complete", "2h ago"], ["sec-pull", "ai-leaders", "Complete", "1d ago"]], inspector=False)


def compose_fm_pipeline(slide, screen: dict[str, Any], deck: dict[str, Any], bounds: dict[str, float]) -> None:
    compose_fm_queue_route(slide, bounds, status_text="Ingest + analysis + harvest · 3 active jobs", table_id="pipeline-table", rows=[["ingest", "semis-core", "Running", "now"], ["analysis", "NVDA", "Queued", "—"], ["harvest", "bars-1d", "Complete", "15m ago"]])


def compose_fm_ecosystem(slide, screen: dict[str, Any], deck: dict[str, Any], bounds: dict[str, float]) -> None:
    P.segmented_control(slide, ["Overview", "Pull-through", "Transmission", "Universe"], left_in=bounds["left"], top_in=bounds["top"], active="Overview", element_id="eco-view-svc")
    eco_bounds = {"left": bounds["left"], "top": bounds["top"] + 0.42, "width": bounds["width"], "height": 4.8}
    VP.compose_ecosystem_overview(slide, eco_bounds)


def compose_fm_graph(slide, screen: dict[str, Any], deck: dict[str, Any], bounds: dict[str, float]) -> None:
    P.filter_toolbar(slide, bounds=bounds, element_id="graph-filter", facets=["Entity", "Link type", "Scope"])
    t = P.active_theme()
    canvas_top = bounds["top"] + 0.48
    canvas = P._round(slide, P.Inches(bounds["left"]), P.Inches(canvas_top), P.Inches(bounds["width"]), P.Inches(4.5), fill=t.panel2, line=t.border2)
    canvas.name = P.ksux_shape_name("chart", "graph-canvas")
    P.ascii_schematic_block(slide, left_in=bounds["left"] + 0.15, top_in=canvas_top + 0.15, width_in=bounds["width"] - 0.3, height_in=4.2, element_id="graph-topology")


def compose_fm_account(slide, screen: dict[str, Any], deck: dict[str, Any], bounds: dict[str, float]) -> None:
    P.freshness_chip(slide, "acct-metrics", "IBKR read-only · 12 positions · USD base", left_in=bounds["left"], top_in=bounds["top"], hash_code="Fwm")
    P.compare_line_chart(slide, left_in=bounds["left"], top_in=bounds["top"] + 0.42, width_in=5.5, height_in=2.2, element_id="acct-chart", title="Performance waterfall · YTD", series=[("Portfolio", [0.1, 0.2, 0.18, 0.35, 0.42, 0.55, 0.62])])
    P.data_table_with_rows(slide, left_in=bounds["left"] + 5.65, top_in=bounds["top"] + 0.42, width_in=bounds["width"] - 5.65, height_in=2.2, element_id="acct-table", columns=["Symbol", "Qty", "Mkt value", "P/L"], rows=[["NVDA", "120", "$178k", "+12%"], ["AMD", "400", "$62k", "+4%"]], hash_code="Dtb")
    P.data_table_with_rows(slide, left_in=bounds["left"], top_in=bounds["top"] + 2.75, width_in=bounds["width"], height_in=2.0, element_id="acct-positions", columns=["Symbol", "Sector", "Weight", "Beta"], rows=[["NVDA", "Semis", "32%", "1.8"], ["AVGO", "Semis", "18%", "1.2"]])


SCREEN_COMPOSERS: dict[str, Callable[..., None]] = {
    "market-studio-shell": compose_fm_shell_overview,
    "watchlists-home": compose_fm_watchlists,
    "company-hub": compose_fm_company_hub,
    "filings-index": compose_fm_filings,
    "facts-corpus": compose_fm_facts,
    "analysis-runs": compose_fm_analysis,
    "ingest-history": compose_fm_ingest,
    "data-pipeline": compose_fm_pipeline,
    "narrative-search": compose_fm_narrative,
    "ecosystem-maps": compose_fm_ecosystem,
    "dual-wiki-browser": compose_fm_wiki,
    "graph-explorer": compose_fm_graph,
    "account-performance": compose_fm_account,
}


def compose_market_studio_screen(slide, screen: dict[str, Any], deck: dict[str, Any]) -> None:
    if screen.get("visualTemplate") == "ecosystem-overview" and screen.get("id") != "ecosystem-maps":
        bounds = _shell(slide, screen, deck)
        VP.compose_ecosystem_overview(slide, bounds)
        return
    bounds = _shell(slide, screen, deck)
    sid = screen.get("id") or ""
    composer = SCREEN_COMPOSERS.get(sid)
    if composer:
        composer(slide, screen, deck, bounds)
    else:
        from pptx_layouts import compose_generic
        compose_generic(slide, screen, screen.get("elements") or [], bounds)
