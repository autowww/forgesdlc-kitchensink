"""DOM trace wireframe composition tests."""
from __future__ import annotations

import json
from pathlib import Path

import pytest

pptx = pytest.importorskip("pptx")

from pptx import Presentation  # noqa: E402
from generate_pptx import generate_from_ksux  # noqa: E402
from pptx_trace_compose import compose_trace_slide, load_layout  # noqa: E402
from pptx_primitives import theme_slide  # noqa: E402
from pptx_screenshot_compose import load_screenshot_pack  # noqa: E402


MAP = Path(__file__).resolve().parents[4] / "forge-market/docs/design/pptx-ux-bridge/market-studio/screenshot-map.json"
if not MAP.is_file():
    MAP = Path("/home/lzvyahin/Code/forge-market/docs/design/pptx-ux-bridge/market-studio/screenshot-map.json")

FIXTURE_LAYOUT = {
    "viewport": {"width": 1440, "height": 900},
    "frames": [
        {"x": 0, "y": 0, "w": 1440, "h": 48, "hash": "San", "ksType": "San", "text": "Watchlists"},
        {"x": 240, "y": 60, "w": 1180, "h": 780, "hash": "Dtb", "ksType": "Dtb", "text": "Ticker table"},
    ],
}


@pytest.fixture
def traced_pack(tmp_path):
    pack = tmp_path / "pack"
    (pack / "pages" / "tickers").mkdir(parents=True)
    (pack / "index.json").write_text(
        json.dumps({"pages": [{"slug": "tickers", "path": "/", "viewport_png": "tickers-viewport.png"}]}),
        encoding="utf-8",
    )
    (pack / "pages" / "tickers" / "layout.json").write_text(json.dumps(FIXTURE_LAYOUT), encoding="utf-8")
    return pack


def test_compose_trace_draws_named_frames():
    _, slide = theme_slide()
    deck = {"title": "Forge Market Studio", "visualPack": "forge-market-studio"}
    count = compose_trace_slide(slide, FIXTURE_LAYOUT, {"id": "watchlists-home", "title": "Watchlists"}, deck)
    assert count == 2
    names = {s.name for s in slide.shapes}
    assert "KSUX::navigation::studio-app-nav" not in names
    assert any("KSUX::navigation::" in n for n in names)
    assert any("KSUX::data-table::" in n for n in names)
    assert not any(s.shape_type == 13 for s in slide.shapes)


def test_hybrid_uses_trace_not_picture(traced_pack, tmp_path):
    ir = {
        "deck": {"title": "Test", "visualPack": "forge-market-studio"},
        "screens": [{"id": "watchlists-home", "title": "Watchlists", "archetype": "listing", "primaryJob": "Browse"}],
    }
    pack = load_screenshot_pack(traced_pack, MAP)
    out = tmp_path / "trace.pptx"
    stats = generate_from_ksux(ir, out, screenshot_pack=pack, render_mode="hybrid")
    assert stats["trace"] == 1
    assert stats["capture"] == 0
    pres = Presentation(str(out))
    slide = pres.slides[-1]
    assert not any(getattr(s, "image", None) for s in slide.shapes)
    assert any("KSUX::" in s.name for s in slide.shapes)
