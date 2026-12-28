"""Tests for consumer gate wiring in implement phase."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

LIB = Path(__file__).resolve().parent
sys.path.insert(0, str(LIB))

from run_consumer_gates import (  # noqa: E402
    merge_gate_flags_into_scores,
    resolve_campaign_dir,
)


def test_resolve_campaign_dir() -> None:
    cycle = Path("/wb/forge-market/camp/pages/tickers/iter-001")
    assert resolve_campaign_dir(cycle) == Path("/wb/forge-market/camp")


def test_persist_gates_hook(tmp_path: Path) -> None:
    from run_consumer_gates import persist_gates_hook

    hook = {"pytest_ok": True, "playwright_ok": False, "output": "playwright: FAIL"}
    path = persist_gates_hook(tmp_path, hook)
    assert path.is_file()
    data = json.loads(path.read_text(encoding="utf-8"))
    assert data["pytest_ok"] is True
    assert data["schema"] == "forge.studio_ux_gates_hook.v1"


def test_merge_gate_flags_into_scores(tmp_path: Path) -> None:
    scores_path = tmp_path / "scores.json"
    scores_path.write_text(json.dumps({"before_overall": 70, "after_overall": 80}), encoding="utf-8")
    merged = merge_gate_flags_into_scores(
        scores_path,
        {"pytest_ok": True, "playwright_ok": False, "dual_wiki_ok": True},
    )
    assert merged["pytest_ok"] is True
    assert merged["playwright_ok"] is False
    on_disk = json.loads(scores_path.read_text(encoding="utf-8"))
    assert on_disk["dual_wiki_ok"] is True
