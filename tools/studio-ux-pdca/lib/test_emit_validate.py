#!/usr/bin/env python3
"""Unit tests for emit_pdca_prompts and validate_suggestions."""

from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

LIB_DIR = Path(__file__).resolve().parent
if str(LIB_DIR) not in sys.path:
    sys.path.insert(0, str(LIB_DIR))

from emit_pdca_prompts import (  # noqa: E402
    MAX_SUGGESTIONS,
    emit_pdca_prompts,
    normalize_prioritized_suggestions,
)
from validate_suggestions import validate_suggestions  # noqa: E402


class EmitValidateTests(unittest.TestCase):
    def test_render_from_structured_fields(self) -> None:
        assessment = {
            "scores": {"overall": 55, "wiki_functionality": 100},
            "prioritized_suggestions": [
                {
                    "rank": 1,
                    "id": "tab-jobs",
                    "title": "Move Screen behind tabs",
                    "axis": "job_budget",
                    "rule_id": "DET.STUDIO.JOB_BUDGET",
                    "severity": "major",
                    "expected_uplift": "high",
                    "plan": ["Goal: one primary job"],
                    "do": ["Add Svc tabs", "Hide Screen panel by default"],
                    "check": ["pytest -q"],
                    "adjust": ["Keep deep links working"],
                }
            ],
        }
        with tempfile.TemporaryDirectory() as tmp:
            info = emit_pdca_prompts(assessment, Path(tmp))
            self.assertEqual(info["count"], 1)
            prompt_path = Path(info["prompt_paths"][0])
            body = prompt_path.read_text(encoding="utf-8")
            self.assertIn("## Plan", body)
            self.assertIn("Add Svc tabs", body)
            self.assertIn("implement this change only", body)
            self.assertNotIn("pdca_prompt", body)
            self.assertIn("Re-run DET for this job's rule_id", body)

    def test_validate_accepts_new_good_few_shots(self) -> None:
        examples = Path(__file__).resolve().parent.parent / "prompts" / "examples"
        for name in (
            "good-job-budget-ingest-peer.json",
            "good-honest-progress-fao.json",
            "good-record-set-table-dtb.json",
            "good-empty-outcome-fsb.json",
        ):
            item = json.loads((examples / name).read_text(encoding="utf-8"))
            assessment = {"prioritized_suggestions": [item], "scores": {"wiki_functionality": 100}}
            result = validate_suggestions(assessment)
            self.assertEqual(len(result["suggestions"]), 1, msg=name)
            self.assertFalse(any("laundry-list" in w for w in result["warnings"]), msg=name)

    def test_legacy_findings_fallback(self) -> None:
        assessment = {
            "scores": {"overall": 50, "wiki_functionality": 100},
            "findings": [
                {
                    "severity": "major",
                    "axis": "job_budget",
                    "rule_id": "DET.STUDIO.JOB_BUDGET",
                    "evidence": "three H2s above fold",
                    "suggested_ks_component": "Svc",
                }
            ],
        }
        suggestions = normalize_prioritized_suggestions(assessment)
        self.assertEqual(len(suggestions), 1)
        self.assertEqual(suggestions[0]["axis"], "job_budget")

    def test_wiki_boost_injects_wiki_suggestion(self) -> None:
        assessment = {
            "scores": {"overall": 60, "wiki_functionality": 70},
            "findings": [
                {
                    "severity": "major",
                    "axis": "job_budget",
                    "rule_id": "DET.STUDIO.JOB_BUDGET",
                    "evidence": "competing jobs",
                }
            ],
            "wiki_gaps": ["No evidence path visible"],
            "prioritized_suggestions": [
                {
                    "rank": 1,
                    "id": "jobs",
                    "title": "Fix jobs",
                    "axis": "job_budget",
                    "rule_id": "DET.STUDIO.JOB_BUDGET",
                    "do": ["Add tabs"],
                }
            ],
        }
        page_meta = {"requires_dual_wiki_gate": True, "title": "Wiki article"}
        suggestions = normalize_prioritized_suggestions(assessment, page_meta)
        axes = {s["axis"] for s in suggestions}
        self.assertIn("wiki_functionality", axes)

    def test_validate_caps_at_max(self) -> None:
        raw = [
            {
                "rank": i,
                "id": f"s{i}",
                "title": f"Suggestion {i}",
                "axis": "job_budget",
                "rule_id": "DET.STUDIO.JOB_BUDGET",
                "do": [f"task {i}"],
            }
            for i in range(1, 8)
        ]
        assessment = {"prioritized_suggestions": raw, "scores": {"wiki_functionality": 100}}
        result = validate_suggestions(assessment, max_suggestions=MAX_SUGGESTIONS)
        self.assertTrue(result["truncated"])
        self.assertEqual(len(result["suggestions"]), MAX_SUGGESTIONS)
        self.assertTrue(any("truncated" in w for w in result["warnings"]))

    def test_validate_rejects_bad_rule_id(self) -> None:
        assessment = {
            "prioritized_suggestions": [
                {
                    "rank": 1,
                    "id": "bad",
                    "title": "Bad rule",
                    "axis": "job_budget",
                    "rule_id": "DET.SECTION.SINGLE_JOB",
                    "do": ["fix"],
                }
            ],
            "scores": {"wiki_functionality": 100},
        }
        result = validate_suggestions(assessment)
        self.assertTrue(any("out-of-pack" in w for w in result["warnings"]))

    def test_validate_laundry_list_warning(self) -> None:
        examples = Path(__file__).resolve().parent.parent / "prompts" / "examples"
        bad = json.loads((examples / "bad-laundry-list.json").read_text(encoding="utf-8"))
        assessment = {"prioritized_suggestions": [bad], "scores": {"wiki_functionality": 100}}
        result = validate_suggestions(assessment)
        self.assertTrue(any("laundry-list" in w for w in result["warnings"]))
        self.assertLessEqual(len(result["suggestions"][0]["do"]), 6)

    def test_high_score_caps_suggestions(self) -> None:
        assessment = {
            "scores": {"overall": 90, "wiki_functionality": 100},
            "prioritized_suggestions": [
                {
                    "rank": i,
                    "id": f"s{i}",
                    "title": f"Polish {i}",
                    "axis": "human_outcome",
                    "rule_id": "DET.STUDIO.MECHANISM_LEAD",
                    "severity": "minor",
                    "do": [f"polish {i}"],
                }
                for i in range(1, 5)
            ],
        }
        suggestions = normalize_prioritized_suggestions(assessment)
        self.assertLessEqual(len(suggestions), 2)

    def test_validate_skips_duplicate_prior_titles(self) -> None:
        assessment = {
            "scores": {"overall": 70, "wiki_functionality": 100},
            "prioritized_suggestions": [
                {
                    "rank": 1,
                    "id": "a",
                    "title": "Reduce action row density",
                    "axis": "control_density",
                    "rule_id": "DET.BUTTON.GROUP.MAX",
                    "severity": "major",
                    "suggested_ks_component": "Sab",
                    "plan": ["Goal: fewer buttons"],
                    "do": ["Collapse utilities"],
                },
                {
                    "rank": 2,
                    "id": "b",
                    "title": "Move Screen behind tabs",
                    "axis": "job_budget",
                    "rule_id": "DET.STUDIO.JOB_BUDGET",
                    "severity": "major",
                    "suggested_ks_component": "Svc",
                    "plan": ["dup"],
                    "do": ["dup"],
                },
            ],
        }
        result = validate_suggestions(
            assessment,
            prior_suggestion_titles=["Move Screen behind tabs"],
        )
        self.assertEqual(len(result["suggestions"]), 1)
        self.assertEqual(result["suggestions"][0]["title"], "Reduce action row density")
        self.assertTrue(any("repeats prior title" in w for w in result["warnings"]))

    def test_validate_rejects_major_without_structure(self) -> None:
        assessment = {
            "scores": {"overall": 60, "wiki_functionality": 100},
            "prioritized_suggestions": [
                {
                    "rank": 1,
                    "id": "bad",
                    "title": "Wiki gap",
                    "axis": "wiki_functionality",
                    "rule_id": "null",
                    "severity": "major",
                    "do": [],
                }
            ],
        }
        result = validate_suggestions(assessment)
        self.assertEqual(len(result["suggestions"]), 0)
        self.assertTrue(any("missing non-empty do" in w for w in result["warnings"]))

    def test_issuer_route_skips_title_nav_critical(self) -> None:
        import subprocess
        import tempfile

        with tempfile.TemporaryDirectory() as tmp:
            cycle = Path(tmp)
            page = {
                "path": "/companies/NVDA",
                "h1": "NVIDIA CORP",
                "active_rail_label": "Watchlists",
                "h2_count": 1,
                "has_tablist": True,
                "max_action_row_buttons": 2,
                "primary_cta_count": 1,
                "lead_text": "Review issuer charts",
                "ks_hash_count": 3,
                "testid_count": 2,
            }
            (cycle / "page.json").write_text(json.dumps(page), encoding="utf-8")
            score_script = Path(__file__).resolve().parent.parent / "score-page.mjs"
            proc = subprocess.run(
                ["node", str(score_script), str(cycle)],
                capture_output=True,
                text=True,
                check=True,
            )
            payload = json.loads(proc.stdout)
            self.assertTrue(payload["deterministic_ok"])
            critical_title = [
                f
                for f in payload["deterministic_findings"]
                if f.get("rule") == "DET.STUDIO.TITLE_NAV_MATCH" and f.get("severity") == "critical"
            ]
            self.assertEqual(critical_title, [])


if __name__ == "__main__":
    unittest.main()
