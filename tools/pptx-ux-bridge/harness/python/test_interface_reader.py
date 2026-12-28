"""Tests for interface_reader against live KS contracts."""
from __future__ import annotations

from pathlib import Path

import pytest

from interface_reader import find_repo_root, read_interface


def test_fqw_purpose_and_ent_states():
    root = find_repo_root(Path(__file__).resolve().parents[3])
    info = read_interface("Fqw", root)
    assert info["primary_job"]
    assert "queue" in info["primary_job"].lower() or "workbench" in info["primary_job"].lower()
    states = {s.lower() for s in info["states"]}
    assert "stale" in states
    assert info["ent_id"] == "ENT.APP.05"


def test_registry_entry_resolves():
    root = find_repo_root(Path(__file__).resolve().parents[3])
    info = read_interface("Frw", root)
    assert info["entry"]["hash"].upper() == "FRW"
