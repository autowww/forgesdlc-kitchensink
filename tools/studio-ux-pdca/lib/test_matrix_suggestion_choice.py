#!/usr/bin/env python3
"""Unit tests for suggestion approval parsing."""

from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

LIB_DIR = Path(__file__).resolve().parent
if str(LIB_DIR) not in sys.path:
    sys.path.insert(0, str(LIB_DIR))

from suggestion_approval import (  # noqa: E402
    filter_plan_paths,
    parse_approval_preset,
    parse_suggestion_approval,
    write_approval_manifest,
)


class SuggestionApprovalTests(unittest.TestCase):
    def test_parse_approve_subset(self) -> None:
        parsed = parse_suggestion_approval("approve 1, 3", suggestion_count=5)
        assert parsed is not None
        self.assertEqual(parsed["decision"], "approve")
        self.assertEqual(parsed["approved_ranks"], [1, 3])

    def test_parse_approve_all(self) -> None:
        parsed = parse_suggestion_approval("approve all", suggestion_count=4)
        assert parsed is not None
        self.assertEqual(parsed["approved_ranks"], [1, 2, 3, 4])

    def test_parse_skip(self) -> None:
        parsed = parse_suggestion_approval("skip", suggestion_count=3)
        assert parsed is not None
        self.assertEqual(parsed["decision"], "none")
        self.assertEqual(parsed["approved_ranks"], [])

    def test_parse_malformed_returns_none(self) -> None:
        self.assertIsNone(parse_suggestion_approval("maybe later", suggestion_count=2))

    def test_preset_approve_all(self) -> None:
        parsed = parse_approval_preset("approve-all", suggestion_count=2)
        assert parsed is not None
        self.assertEqual(parsed["approved_ranks"], [1, 2])

    def test_filter_plan_paths(self) -> None:
        paths = ["/tmp/01-a.md", "/tmp/02-b.md", "/tmp/03-c.md"]
        kept = filter_plan_paths(paths, [2])
        self.assertEqual(kept, ["/tmp/02-b.md"])

    def test_write_manifest(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            cycle = Path(tmp)
            manifest = write_approval_manifest(
                cycle,
                decision="approve",
                approved_ranks=[1],
                source="test",
            )
            self.assertEqual(manifest["approved_ranks"], [1])
            loaded = json.loads((cycle / "approval-manifest.json").read_text(encoding="utf-8"))
            self.assertEqual(loaded["schema"], "forge.studio_ux_approval.v1")


if __name__ == "__main__":
    unittest.main()
