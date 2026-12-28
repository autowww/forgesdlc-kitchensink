"""Round-trip generate → inspect semantics."""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import pytest

pytest.importorskip("pptx")

ROOT = Path(__file__).resolve().parents[2]
EXAMPLE = ROOT / "examples" / "queue-workbench.ksux.json"
GENERATE = Path(__file__).resolve().parent / "generate_pptx.py"
INSPECT = Path(__file__).resolve().parent / "inspect_pptx.py"


def test_generate_inspect_roundtrip(tmp_path: Path):
    out_pptx = tmp_path / "queue.pptx"
    out_ksux = tmp_path / "roundtrip.ksux.json"
    subprocess.run(
        [sys.executable, str(GENERATE), str(EXAMPLE), "--out", str(out_pptx)],
        check=True,
        cwd=str(Path(__file__).resolve().parent),
    )
    assert out_pptx.is_file()
    proc = subprocess.run(
        [sys.executable, str(INSPECT), str(out_pptx)],
        check=True,
        capture_output=True,
        text=True,
        cwd=str(Path(__file__).resolve().parent),
    )
    ir = json.loads(proc.stdout)
    source = json.loads(EXAMPLE.read_text(encoding="utf-8"))
    assert ir["screens"][0]["id"] == source["screens"][0]["id"]
    assert ir["screens"][0]["primaryJob"] == source["screens"][0]["primaryJob"]
    roles = {el["role"] for el in ir["screens"][0]["elements"]}
    assert "data-table" in roles or "primary-action" in roles
    out_ksux.write_text(json.dumps(ir, indent=2), encoding="utf-8")
