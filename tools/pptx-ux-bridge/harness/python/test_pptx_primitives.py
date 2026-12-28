"""Tests for pptx_primitives shape naming."""
from __future__ import annotations

from pathlib import Path

import pytest

pptx = pytest.importorskip("pptx")

from pptx_primitives import (  # noqa: E402
    data_table_region,
    freshness_chip,
    hash_chip,
    inspector_panel,
    ksux_shape_name,
    region_card,
    status_banner,
    sticky_action_bar,
    theme_slide,
)


def test_ksux_shape_name():
    assert ksux_shape_name("filter", "queue-filters") == "KSUX::filter::queue-filters"


def test_region_card_names_shape():
    _, slide = theme_slide()
    region_card(slide, "summary", "queue-summary", "Review blocked invoices")
    names = {shape.name for shape in slide.shapes}
    assert "KSUX::summary::queue-summary" in names


def test_workbench_primitives_stamp_hashes():
    _, slide = theme_slide()
    data_table_region(slide)
    sticky_action_bar(slide)
    inspector_panel(slide)
    status_banner(slide)
    freshness_chip(slide)
    names = {shape.name for shape in slide.shapes}
    assert "KSUX::data-table::data-table" in names
    assert "KSUX::primary-action::primary-action" in names
    assert "KSUX::inspector::invoice-detail" in names
    assert any(n.startswith("KSUX::hash-chip::") for n in names)


def test_hash_chip_name():
    _, slide = theme_slide()
    hash_chip(slide, "Dtb")
    assert slide.shapes[-1].name == "KSUX::hash-chip::Dtb"
