"""Golden tests for Fqw from-interface output."""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

from interface_reader import find_repo_root, read_interface

ROOT = Path(__file__).resolve().parents[2]
FROM_IF = Path(__file__).resolve().parent / "from_interface.py"
KSUX = ROOT / "harness" / "bin" / "ksux.mjs"


def test_fqw_from_interface_ksux(tmp_path):
    root = find_repo_root(ROOT)
    out = tmp_path / "Fqw.ksux.json"
    subprocess.run(
        [sys.executable, str(FROM_IF), "--hash", "Fqw", "--out", str(out)],
        check=True,
        cwd=str(FROM_IF.parent),
    )
    ir = json.loads(out.read_text(encoding="utf-8"))
    info = read_interface("Fqw", root)
    assert info["primary_job"][:40] in ir["screens"][0]["primaryJob"]
    states = {s.lower() for s in ir["screens"][0]["states"]}
    for required in ("loading", "empty", "error", "stale", "permission-denied"):
        assert required in states
    roles = {el["role"] for el in ir["screens"][0]["elements"]}
    assert "filter" in roles
    assert "data-table" in roles
    assert "primary-action" in roles


def test_fqw_web_plan_composition_hash(tmp_path):
    root = find_repo_root(ROOT)
    out = tmp_path / "Fqw.ksux.json"
    subprocess.run(
        [sys.executable, str(FROM_IF), "--hash", "Fqw", "--out", str(out)],
        check=True,
        cwd=str(FROM_IF.parent),
    )
    proc = subprocess.run(
        ["node", str(KSUX), "plan", str(out), "--target", "web"],
        check=True,
        capture_output=True,
        text=True,
        cwd=str(ROOT),
    )
    plan = json.loads(proc.stdout)
    assert plan["screens"][0]["composition"]["hash"] == "Fqw"
