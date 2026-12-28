#!/usr/bin/env python3
"""Unit tests for UX-lane suggestion ordering."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

LIB_DIR = Path(__file__).resolve().parent
if str(LIB_DIR) not in sys.path:
    sys.path.insert(0, str(LIB_DIR))

from suggestion_phases import (  # noqa: E402
    classify_implementation_phase,
    classify_ux_lane,
    reorder_suggestions_layout_first,
    ux_lane_for_rule,
)


class SuggestionPhaseTests(unittest.TestCase):
    def test_component_after_layout_reorder(self) -> None:
        items = [
            {
                "rank": 1,
                "title": "Reduce buttons",
                "axis": "control_density",
                "severity": "major",
                "rule_id": "DET.BUTTON.GROUP.MAX",
            },
            {
                "rank": 2,
                "title": "Svc tab remount",
                "axis": "job_budget",
                "severity": "major",
                "rule_id": "DET.STUDIO.JOB_BUDGET",
                "suggested_ks_component": "Svc",
            },
        ]
        ordered = reorder_suggestions_layout_first(items)
        self.assertEqual(ordered[0]["axis"], "job_budget")
        self.assertEqual(ordered[0]["rank"], 1)
        self.assertEqual(ordered[1]["axis"], "control_density")
        self.assertEqual(classify_ux_lane(ordered[0]), "layout")
        self.assertEqual(classify_ux_lane(ordered[1]), "component")

    def test_rule_id_resolves_lane(self) -> None:
        self.assertEqual(ux_lane_for_rule("DET.APP.PROGRESS_BOUND_TO_JOB"), "flow")
        self.assertEqual(
            classify_ux_lane({"rule_id": "DET.APP.PROGRESS_BOUND_TO_JOB", "axis": "job_budget"}),
            "flow",
        )

    def test_wiki_major_is_layout(self) -> None:
        item = {
            "axis": "wiki_functionality",
            "severity": "major",
            "suggested_ks_component": "Cap",
        }
        self.assertEqual(classify_implementation_phase(item), "layout")

    def test_legacy_controls_alias(self) -> None:
        self.assertEqual(classify_ux_lane({"implementation_phase": "controls"}), "component")


if __name__ == "__main__":
    unittest.main()
