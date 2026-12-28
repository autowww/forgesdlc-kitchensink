"""Layout composition tests."""
from __future__ import annotations

import pytest

pptx = pytest.importorskip("pptx")

import pptx_primitives as P  # noqa: E402
from pptx_layouts import compose_screen  # noqa: E402
from pptx_primitives import studio_shell, theme_slide  # noqa: E402


def test_studio_shell_stamps_san_nav():
    from pptx_themes import use_theme

    use_theme("dark")
    _, slide = theme_slide()
    studio_shell(slide, page_title="Watchlists", page_subtitle="Compare issuers", active_nav="Watchlists")
    names = {s.name for s in slide.shapes}
    assert "KSUX::navigation::san-app-nav" in names
    assert "KSUX::screen-title::page-title" in names


def test_ecosystem_overview_template():
    _, slide = theme_slide()
    screen = {
        "id": "ecosystem-overview",
        "title": "Ecosystem",
        "archetype": "record-workspace",
        "visualTemplate": "ecosystem-overview",
        "elements": [{"id": "nav", "role": "navigation", "text": "Ecosystem"}],
    }
    deck = {"title": "Forge Market Studio", "visualPack": "ecosystem-pack-v2"}
    compose_screen(slide, screen, deck)
    names = {s.name for s in slide.shapes}
    assert "KSUX::navigation::sidebar-nav" in names
    assert any("ecosystem-stage-map" in n for n in names)


def test_market_studio_deck_screen_count():
    import json
    from pathlib import Path
    from pptx_themes import theme_for_deck

    ksux_path = Path(__file__).resolve().parents[4] / "forge-market/docs/design/pptx-ux-bridge/market-studio/market-studio.ksux.json"
    if not ksux_path.is_file():
        ksux_path = Path("/home/lzvyahin/Code/forge-market/docs/design/pptx-ux-bridge/market-studio/market-studio.ksux.json")
    ir = json.loads(ksux_path.read_text(encoding="utf-8"))
    deck = ir["deck"]
    assert len(ir["screens"]) == 13
    from pptx import Presentation
    from pptx_primitives import theme_slide
    from generate_pptx import generate_from_ksux
    import tempfile

    with tempfile.TemporaryDirectory() as tmp:
        out = Path(tmp) / "deck.pptx"
        generate_from_ksux(ir, out, dual_wiki_extras={"intent_bullets": ["a"], "translation_bullets": ["b"]})
        p = Presentation(str(out))
        assert len(p.slides) == 2 + len(ir["screens"])

    from pptx_themes import theme_for_deck

    _, slide = theme_slide()
    deck = {"id": "forge-market-studio", "title": "Forge Market Studio", "visualPack": "forge-market-studio"}
    screen = {"id": "watchlists-home", "title": "Watchlists", "archetype": "listing", "primaryJob": "Browse watchlists"}
    theme_for_deck(deck)
    compose_screen(slide, screen, deck)
    names = {s.name for s in slide.shapes}
    assert "KSUX::navigation::wl-tree" in names
    assert "KSUX::chart::wl-compare-chart" in names
    assert "KSUX::data-table::wl-table" in names
    assert len(slide.shapes) > 80


def test_queue_workbench_layout_has_table_and_inspector():
    from pptx_themes import use_theme

    use_theme("dark")
    _, slide = theme_slide()
    screen = {
        "id": "approvals-queue",
        "title": "Invoice approvals",
        "archetype": "queue-workbench",
        "primaryJob": "Review blocked invoices",
        "elements": [
            {"id": "q-status", "role": "status", "text": "3 blocked", "componentHint": {"hash": "Fsb"}},
            {"id": "q-table", "role": "data-table", "text": "Invoices"},
            {"id": "q-insp", "role": "inspector", "text": "Detail", "componentHint": {"hash": "Foi"}},
            {"id": "q-act", "role": "primary-action", "text": "Approve"},
        ],
    }
    compose_screen(slide, screen, {"title": "Forge Queue Workbench"})
    names = {s.name for s in slide.shapes}
    assert any("KSUX::data-table::q-table" in n for n in names)
    assert any("KSUX::inspector::q-insp" in n for n in names)
