#!/usr/bin/env python3
"""Tests for prior-run pickup detection."""

from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

LIB_DIR = Path(__file__).resolve().parent
if str(LIB_DIR) not in sys.path:
    sys.path.insert(0, str(LIB_DIR))

from prior_run_pickup import (  # noqa: E402
    copy_pickup_artifacts,
    cycle_cursor_outcome,
    find_pending_pickup,
)


class PriorRunPickupTests(unittest.TestCase):
    def test_detects_unimplemented_prior_cycle(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            prior = root / "forge-market" / "fm-old"
            cycle = prior / "pages" / "tickers" / "iter-001"
            prompts = cycle / "pdca-prompts"
            prompts.mkdir(parents=True)
            (prompts / "01-lead-with-review-outcome.md").write_text("# plan\n", encoding="utf-8")
            (cycle / "prioritized-suggestions.json").write_text(
                json.dumps(
                    {
                        "count": 1,
                        "suggestions": [
                            {
                                "title": "Lead with the operator outcome",
                                "severity": "major",
                                "do": ["Add outcome-first lead copy above the fold"],
                            }
                        ],
                    }
                ),
                encoding="utf-8",
            )
            pending = find_pending_pickup(
                workbench_root=root,
                consumer_id="forge-market",
                page_slug="tickers",
                exclude_campaign_id="fm-new",
            )
            self.assertIsNotNone(pending)
            assert pending is not None
            self.assertTrue(pending["pending"])
            self.assertEqual(pending["prior_campaign_id"], "fm-old")
            self.assertEqual(pending["suggestion_count"], 1)

    def test_skips_non_actionable_warn_only_cycle(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            prior = root / "forge-market" / "fm-warn-only"
            cycle = prior / "pages" / "facts" / "iter-001"
            prompts = cycle / "pdca-prompts"
            prompts.mkdir(parents=True)
            (prompts / "01-human-outcome.md").write_text("# plan\n", encoding="utf-8")
            (cycle / "prioritized-suggestions.json").write_text(
                json.dumps(
                    {
                        "count": 1,
                        "suggestions": [
                            {
                                "title": "Warn — human outcome",
                                "severity": "warn",
                                "plan": [],
                                "do": [],
                            }
                        ],
                    }
                ),
                encoding="utf-8",
            )
            pending = find_pending_pickup(
                workbench_root=root,
                consumer_id="forge-market",
                page_slug="facts",
            )
            self.assertIsNone(pending)

    def test_actionable_major_is_pickup_eligible(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            prior = root / "forge-market" / "fm-major"
            cycle = prior / "pages" / "facts" / "iter-001"
            prompts = cycle / "pdca-prompts"
            prompts.mkdir(parents=True)
            (prompts / "01-job-budget.md").write_text("# plan\n", encoding="utf-8")
            (cycle / "prioritized-suggestions.json").write_text(
                json.dumps(
                    {
                        "count": 1,
                        "suggestions": [
                            {
                                "title": "Major — job budget",
                                "severity": "major",
                                "plan": [],
                                "do": [],
                            }
                        ],
                    }
                ),
                encoding="utf-8",
            )
            pending = find_pending_pickup(
                workbench_root=root,
                consumer_id="forge-market",
                page_slug="facts",
            )
            self.assertIsNotNone(pending)

    def test_skips_fully_implemented_cycle(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            cycle = root / "forge-market" / "fm-done" / "pages" / "tickers" / "iter-001"
            cycle.mkdir(parents=True)
            (cycle / "prioritized-suggestions.json").write_text(
                json.dumps({"count": 1, "suggestions": [{"title": "x"}]}),
                encoding="utf-8",
            )
            (cycle / "cycle-outcome.json").write_text(
                json.dumps({"cursor_applied": 1, "cursor_total": 1, "skip_cursor": False}),
                encoding="utf-8",
            )
            pending = find_pending_pickup(
                workbench_root=root,
                consumer_id="forge-market",
                page_slug="tickers",
            )
            self.assertIsNone(pending)

    def test_copy_pickup_artifacts(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source = root / "source"
            target = root / "target"
            prompts = source / "pdca-prompts"
            prompts.mkdir(parents=True)
            (prompts / "01-x.md").write_text("plan", encoding="utf-8")
            (source / "assessment.json").write_text("{}", encoding="utf-8")
            copy_pickup_artifacts(source_cycle=source, target_cycle=target)
            self.assertTrue((target / "assessment.json").exists())
            self.assertTrue((target / "pdca-prompts" / "01-x.md").exists())
            self.assertTrue((target / "pickup-provenance.json").exists())

    def test_cycle_outcome_without_meta(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            cycle = Path(tmp)
            prompts = cycle / "pdca-prompts"
            prompts.mkdir()
            (prompts / "01-x.md").write_text("x", encoding="utf-8")
            (cycle / "prioritized-suggestions.json").write_text(
                json.dumps({"count": 1}),
                encoding="utf-8",
            )
            outcome = cycle_cursor_outcome(cycle)
            self.assertFalse(outcome["implemented"])
            self.assertEqual(outcome["cursor_applied"], 0)


if __name__ == "__main__":
    unittest.main()
