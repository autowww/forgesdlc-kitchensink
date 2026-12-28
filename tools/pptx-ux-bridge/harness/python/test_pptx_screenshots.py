"""Screenshot capture lane tests (PNG embed mode only)."""
from __future__ import annotations

import json
from pathlib import Path

import pytest

pptx = pytest.importorskip("pptx")

from pptx import Presentation  # noqa: E402
from pptx_screenshot_compose import load_screenshot_pack  # noqa: E402
from generate_pptx import generate_from_ksux  # noqa: E402


FIXTURE_PACK = Path(__file__).resolve().parents[4] / "forge-market/docs/design/pptx-ux-bridge/market-studio/fixtures/screenshot-pack-mini"
if not FIXTURE_PACK.is_dir():
    FIXTURE_PACK = Path("/home/lzvyahin/Code/forge-market/docs/design/pptx-ux-bridge/market-studio/fixtures/screenshot-pack-mini")

MAP = Path(__file__).resolve().parents[4] / "forge-market/docs/design/pptx-ux-bridge/market-studio/screenshot-map.json"
if not MAP.is_file():
    MAP = Path("/home/lzvyahin/Code/forge-market/docs/design/pptx-ux-bridge/market-studio/screenshot-map.json")


@pytest.fixture
def mini_pack(tmp_path):
    pack = tmp_path / "pack"
    pack.mkdir()
    workbench = Path("/home/lzvyahin/Code/workbench/studio-ux-pdca/forge-market/screenshot-pack/20260820T192136Z")
    src = workbench / "tickers-viewport.png"
    if not src.is_file():
        pytest.skip("workbench tickers-viewport.png not available")
    (pack / "tickers-viewport.png").write_bytes(src.read_bytes())
    (pack / "index.json").write_text(
        json.dumps({"pages": [{"slug": "tickers", "path": "/", "viewport_png": "tickers-viewport.png"}]}),
        encoding="utf-8",
    )
    return pack


def test_resolve_viewport_png(mini_pack):
    pack = load_screenshot_pack(mini_pack, MAP)
    resolved = pack.resolve("watchlists-home")
    assert resolved.png_path is not None
    assert resolved.png_path.name == "tickers-viewport.png"


def test_capture_mode_embeds_picture(mini_pack, tmp_path):
    ir = {
        "deck": {"title": "Test", "visualPack": "forge-market-studio"},
        "screens": [{"id": "watchlists-home", "title": "Watchlists", "archetype": "listing", "primaryJob": "Browse"}],
    }
    pack = load_screenshot_pack(mini_pack, MAP)
    out = tmp_path / "capture.pptx"
    stats = generate_from_ksux(ir, out, screenshot_pack=pack, render_mode="capture")
    assert stats["capture"] == 1
    pres = Presentation(str(out))
    names = {s.name for s in pres.slides[0].shapes}
    assert "KSUX::capture::watchlists-home" in names
