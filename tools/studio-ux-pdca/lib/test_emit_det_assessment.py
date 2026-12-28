"""Tests for DET-first assessment emission."""

from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

LIB = Path(__file__).resolve().parent
if str(LIB) not in sys.path:
    sys.path.insert(0, str(LIB))

from emit_det_assessment import det_findings_from_scores, emit_det_assessment  # noqa: E402


class EmitDetAssessmentTests(unittest.TestCase):
    def test_det_findings_filters_ai_lane(self) -> None:
        scores = {
            "deterministic_findings": [
                {"ruleId": "DET.STUDIO.TITLE_NAV_MATCH", "severity": "critical", "axis": "page_identity", "message": "m"},
                {"ruleId": "AI.PREMIUM.ENTERPRISE_FEEL", "severity": "warn", "axis": "enterprise_ux", "message": "x"},
            ]
        }
        findings = det_findings_from_scores(scores)
        self.assertEqual(len(findings), 1)
        self.assertEqual(findings[0]["rule_id"], "DET.STUDIO.TITLE_NAV_MATCH")

    def test_emit_det_writes_prompts(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            cycle = Path(tmp)
            (cycle / "scores.json").write_text(
                json.dumps(
                    {
                        "before": {"overall": 67},
                        "deterministic_ok": False,
                        "deterministic_findings": [
                            {
                                "ruleId": "DET.STUDIO.TITLE_NAV_MATCH",
                                "severity": "critical",
                                "axis": "page_identity",
                                "message": "H1 mismatch",
                            },
                            {
                                "ruleId": "DET.STUDIO.HASH",
                                "severity": "warn",
                                "axis": "control_density",
                                "message": "No hash",
                            },
                        ],
                    }
                ),
                encoding="utf-8",
            )
            (cycle / "page.json").write_text(json.dumps({"slug": "home-dashboard", "title": "Home"}), encoding="utf-8")
            result = emit_det_assessment(cycle)
            self.assertGreaterEqual(result["suggestion_count"], 2)
            self.assertTrue((cycle / "pdca-prompts").is_dir())
            self.assertTrue(list((cycle / "pdca-prompts").glob("*.md")))


if __name__ == "__main__":
    unittest.main()
