#!/usr/bin/env python3
"""Unit tests for Matrix/Element operator message builders."""

from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

LIB_DIR = Path(__file__).resolve().parent
if str(LIB_DIR) not in sys.path:
    sys.path.insert(0, str(LIB_DIR))

from matrix_messages import (  # noqa: E402
    build_assessment_brief_message,
    build_campaign_message,
    build_complete_message,
    build_det_scan_report_message,
    build_handoff_message,
    build_implement_done_message,
    build_implement_done_image_caption,
    build_implement_question_message,
    build_improvement_essence,
    build_live_status_message,
    build_pickup_choice_message,
    build_start_message,
    clean_purpose,
    element_operator_mode_enabled,
    format_gate_line,
    improvement_look_for_hint,
    matrix_message_content,
    pdca_section_bullets,
    short_cycle_ref,
    suggestion_bullets,
    verdict_label,
    write_implement_essence,
)


class MatrixMessagesTests(unittest.TestCase):
    def test_clean_purpose_strips_wiki_dump(self) -> None:
        raw = "# Dual-wiki context\n\n**Page:** Analysis (`/analysis`)\n\n## Feature IDs\n"
        cleaned = clean_purpose(raw, page_title="Analysis")
        self.assertEqual(cleaned, "Review and uplift Analysis")
        self.assertNotIn("#", cleaned)
        self.assertNotIn("Feature IDs", cleaned)

    def test_verdict_and_gates_show_failures(self) -> None:
        gates = {
            "gates": {
                "pytest_ok": False,
                "playwright_ok": True,
                "dual_wiki_ok": True,
                "score_ok": True,
                "passed": False,
            }
        }
        self.assertEqual(verdict_label(gates), "FAIL")
        line = format_gate_line(gates)
        self.assertIn("pytest FAIL", line)
        self.assertIn("playwright OK", line)

    def test_complete_message_is_verdict_first(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            cycle = Path(tmp) / "pages" / "wiki-detail" / "iter-001"
            cycle.mkdir(parents=True)
            (cycle / "scores.json").write_text(
                json.dumps(
                    {
                        "before": {"overall": 72},
                        "after": {"overall": 72},
                        "pytest_ok": False,
                        "playwright_ok": True,
                    }
                ),
                encoding="utf-8",
            )
            (cycle / "gates.json").write_text(
                json.dumps(
                    {
                        "score_gate": {
                            "thresholds": {"absolute_pass": 85, "improvement_delta": 10},
                            "reason": "delta 0 < 10",
                        },
                        "gates": {
                            "pytest_ok": False,
                            "playwright_ok": True,
                            "dual_wiki_ok": True,
                            "score_ok": False,
                            "passed": False,
                        },
                    }
                ),
                encoding="utf-8",
            )
            (cycle / "assessment.json").write_text(
                json.dumps(
                    {
                        "prioritized_suggestions": [
                            {
                                "rank": 1,
                                "title": "Remount actions into Svc",
                                "axis": "control_density",
                                "expected_uplift": "high",
                            }
                        ]
                    }
                ),
                encoding="utf-8",
            )
            body = build_complete_message(
                consumer_id="forge-market",
                page_slug="wiki-detail",
                iteration=1,
                cycle_dir=cycle,
                campaign_id="fm-ux-demo",
                page_index=3,
                page_total=16,
                cursor_applied=2,
                cursor_total=3,
            )
            self.assertTrue(body.startswith("**[ux_improver · forge-market] FAIL**"))
            self.assertIn("pytest FAIL", body)
            self.assertIn("Remount actions into Svc", body)
            self.assertIn("pages/wiki-detail/iter-001", body)
            self.assertNotIn(str(cycle.resolve()), body)
            self.assertIn("Cursor: applied/planned 2/3", body)

    def test_start_message_uses_clean_purpose(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            cycle = Path(tmp) / "pages" / "filings" / "iter-001"
            cycle.mkdir(parents=True)
            body = build_start_message(
                consumer_id="forge-market",
                page_slug="filings",
                page_title="Filings",
                page_path="/filings",
                purpose="# Dual-wiki context\n## Feature IDs\n",
                campaign_id="camp-1",
                cycle_dir=cycle,
                page_index=1,
                page_total=4,
            )
            self.assertIn("**[ux_improver · forge-market] START**", body)
            self.assertIn("Review and uplift Filings", body)
            self.assertNotIn("Feature IDs", body)

    def test_rich_html_content(self) -> None:
        content = matrix_message_content("**[x] PASS**\n- one\n- two")
        self.assertEqual(content["msgtype"], "m.text")
        self.assertEqual(content["format"], "org.matrix.custom.html")
        self.assertIn("<strong>", content["formatted_body"])
        self.assertIn("<li>", content["formatted_body"])

    def test_short_cycle_ref(self) -> None:
        path = Path("/home/u/Code/workbench/studio-ux-pdca/forge-market/c1/pages/a/iter-001")
        self.assertEqual(short_cycle_ref(path), "pages/a/iter-001")

    def test_suggestion_fallback_to_summary(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            cycle = Path(tmp)
            (cycle / "changes-summary.md").write_text(
                "Keep the shell. Remount the dense toolbar into tabs.",
                encoding="utf-8",
            )
            bullets = suggestion_bullets(cycle)
            self.assertEqual(len(bullets), 1)
            self.assertIn("Keep the shell", bullets[0])

    def test_live_progress_includes_eta(self) -> None:
        body = build_live_status_message(
            consumer_id="forge-market",
            page_slug="graph-default",
            iteration=1,
            phase="progress",
            cycle_dir=Path("/tmp/x"),
            campaign_id="camp",
            status="cursor 2/3",
            detail="rank-02-density",
            eta_seconds=240,
            cursor_applied=2,
            cursor_total=3,
        )
        self.assertIn("LIVE", body)
        self.assertIn("ETA", body)
        self.assertIn("2/3", body)

    def test_pickup_choice_message(self) -> None:
        body = build_pickup_choice_message(
            consumer_id="forge-market",
            page_slug="tickers",
            campaign_id="fm-new",
            prior_campaign_id="fm-old",
            suggestion_count=1,
            suggestion_titles=["Lead with the operator outcome"],
        )
        self.assertIn("PICKUP?", body)
        self.assertIn("pickup", body)
        self.assertIn("fresh", body)
        self.assertIn("Lead with the operator outcome", body)

    def test_assessment_brief_message(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            cycle = Path(tmp) / "pages" / "tickers" / "iter-001"
            cycle.mkdir(parents=True)
            (cycle / "page.json").write_text(
                json.dumps(
                    {
                        "slug": "tickers",
                        "title": "Watchlists",
                        "path": "/tickers",
                        "purpose": "Review watchlist coverage",
                    }
                ),
                encoding="utf-8",
            )
            (cycle / "assessment.json").write_text(
                json.dumps(
                    {
                        "functionality_summary": {
                            "intended_job": "Confirm filing coverage for one watchlist.",
                        },
                        "scores": {"overall": 96},
                        "findings": [
                            {
                                "severity": "warn",
                                "axis": "enterprise_ux",
                                "evidence": "Inactive tabs look disabled above fold.",
                            }
                        ],
                        "prioritized_suggestions": [
                            {
                                "rank": 1,
                                "title": "Make watchlist modes selectable",
                                "axis": "enterprise_ux",
                            },
                            {
                                "rank": 2,
                                "title": "Clarify freshness banner",
                                "axis": "human_outcome",
                            },
                        ],
                    }
                ),
                encoding="utf-8",
            )
            (cycle / "platinum-overall.json").write_text(
                json.dumps(
                    {
                        "overall": 82,
                        "scoreBand": {"id": "good", "label": "Good"},
                        "topDamageContributors": [
                            {"ruleId": "AI.VISUAL.HIERARCHY", "message": "Inactive tabs look disabled above fold."}
                        ],
                    }
                ),
                encoding="utf-8",
            )
            body = build_assessment_brief_message(
                consumer_id="forge-market",
                page_slug="tickers",
                campaign_id="camp-1",
                cycle_dir=cycle,
            )
            self.assertIn("ASSESSMENT BRIEF", body)
            self.assertIn("User job: Confirm filing coverage", body)
            self.assertIn("Platinum band: **Good**", body)
            self.assertNotIn("Score (before):", body)
            self.assertIn("Make watchlist modes selectable", body)
            self.assertIn("Work queued (**2**", body)
            self.assertNotIn("job_id", body)
            self.assertNotIn("forge.studio_ux_implement_job", body)

    def test_workcell_persona_prefix(self) -> None:
        import os

        old = os.environ.get("STUDIO_UX_ELEMENT_WORKCELL_PERSONA")
        try:
            os.environ["STUDIO_UX_ELEMENT_WORKCELL_PERSONA"] = "1"
            body = build_start_message(
                consumer_id="forge-market",
                page_slug="tickers",
                page_title="Watchlists",
                page_path="/tickers",
                purpose="Review watchlists",
                campaign_id="camp-1",
                cycle_dir=Path("/tmp/cycle"),
            )
            self.assertIn("[ux_improver · forge-market]", body)
            os.environ["STUDIO_UX_ELEMENT_WORKCELL_PERSONA"] = "0"
            body_plain = build_start_message(
                consumer_id="forge-market",
                page_slug="tickers",
                page_title="Watchlists",
                page_path="/tickers",
                purpose="Review watchlists",
                campaign_id="camp-1",
                cycle_dir=Path("/tmp/cycle"),
            )
            self.assertIn("[forge-market]", body_plain)
            self.assertNotIn("ux_improver", body_plain)
        finally:
            if old is None:
                os.environ.pop("STUDIO_UX_ELEMENT_WORKCELL_PERSONA", None)
            else:
                os.environ["STUDIO_UX_ELEMENT_WORKCELL_PERSONA"] = old

    def test_handoff_message(self) -> None:
        body = build_handoff_message(
            consumer_id="forge-market",
            from_workcell="ux_improver",
            to_workcell="implementation_worker",
            campaign_id="camp-1",
            ref="/tmp/cycle",
            detail="Page: `tickers`",
            files=[("job-r01", Path("/tmp/cycle/implement-job-r01.json"))],
        )
        self.assertIn("[ux_improver · forge-market] HANDOFF", body)
        self.assertIn("To: `implementation_worker`", body)
        self.assertIn("/tmp/cycle/implement-job-r01.json", body)
        self.assertIn("Files:", body)

    def test_implement_question_operator_mode_omits_json(self) -> None:
        job = {
            "rank": 1,
            "total": 2,
            "job_id": "sux-job-test",
            "model": "composer-2.5",
            "plan_path": "/tmp/plan.md",
            "plan_source": "pdca-prompts/01.md",
            "repo_root": "/tmp/repo",
        }
        body = build_implement_question_message(
            consumer_id="forge-market",
            page_slug="tickers",
            campaign_id="camp-1",
            job=job,
            plan_excerpt="# plan",
            scope_title="Fix tab contrast",
            operator_mode=True,
            split_mode=True,
        )
        self.assertIn("Scope: Fix tab contrast", body)
        self.assertNotIn("job_id", body)
        self.assertNotIn("forge.studio_ux_implement_job", body)

    def test_campaign_start_lists_pages(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            camp = Path(tmp) / "fm-ux-demo"
            camp.mkdir()
            (camp / "campaign-summary.json").write_text(
                json.dumps(
                    {
                        "pages_queued": ["tickers", "graph-evidence"],
                        "page_total": 2,
                    }
                ),
                encoding="utf-8",
            )
            (camp / "pages/tickers/iter-001/page.json").parent.mkdir(parents=True)
            (camp / "pages/tickers/iter-001/page.json").write_text(
                json.dumps({"title": "Watchlists hub"}),
                encoding="utf-8",
            )
            body = build_campaign_message(
                consumer_id="forge-market",
                campaign_id="fm-ux-demo",
                event="campaign-start",
                page_total=2,
                campaign_dir=camp,
            )
            self.assertIn("Pages in this run", body)
            self.assertIn("`tickers`", body)
            self.assertIn("`graph-evidence`", body)
            self.assertNotIn("company-nvda", body)
            self.assertIn("Expect up to **~4**", body)

    def test_element_operator_mode_default_split(self) -> None:
        import os

        old_split = os.environ.get("FM_STUDIO_UX_SPLIT_MODE")
        old_op = os.environ.get("STUDIO_UX_ELEMENT_OPERATOR_MODE")
        try:
            os.environ.pop("STUDIO_UX_ELEMENT_OPERATOR_MODE", None)
            os.environ["FM_STUDIO_UX_SPLIT_MODE"] = "1"
            self.assertTrue(element_operator_mode_enabled())
            os.environ["STUDIO_UX_ELEMENT_OPERATOR_MODE"] = "0"
            self.assertFalse(element_operator_mode_enabled())
        finally:
            if old_split is None:
                os.environ.pop("FM_STUDIO_UX_SPLIT_MODE", None)
            else:
                os.environ["FM_STUDIO_UX_SPLIT_MODE"] = old_split
            if old_op is None:
                os.environ.pop("STUDIO_UX_ELEMENT_OPERATOR_MODE", None)
            else:
                os.environ["STUDIO_UX_ELEMENT_OPERATOR_MODE"] = old_op

    def test_build_improvement_essence_from_pdca(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            pdca = Path(tmp) / "01-test.md"
            pdca.write_text(
                "## Scope\n\nImplement **only** this ranked change: **Separate filing source**.\n\n"
                "## Do\n\n"
                "- Rename 'SEC' to a source-neutral label such as 'Filing source'.\n"
                "- Reserve 'Enrichment' for workflow states.\n",
                encoding="utf-8",
            )
            essence = build_improvement_essence(scope_title="Separate filing source", pdca_path=pdca)
            self.assertIn("**Improvement:** Separate filing source", essence)
            self.assertIn("**What changed:**", essence)
            self.assertIn("Rename 'SEC'", essence)
            self.assertIn("**SEC** → **Filing source**", essence)
            written = write_implement_essence(Path(tmp), essence, implement_rank=1)
            self.assertTrue(written.is_file())

    def test_improvement_look_for_hint_rename(self) -> None:
        hint = improvement_look_for_hint(["Rename 'SEC' to 'Filing source'."])
        self.assertIn("SEC", hint)
        self.assertIn("Filing source", hint)

    def test_implement_done_includes_improvement_essence(self) -> None:
        essence = "**Improvement:** Fix tabs\n**What changed:**\n- One primary job"
        body = build_implement_done_message(
            consumer_id="forge-market",
            page_slug="tickers",
            job_id="job-1",
            passed=True,
            operator_mode=True,
            improvement_essence=essence,
        )
        self.assertIn("**Improvement:** Fix tabs", body)
        self.assertNotIn("Scope: Fix tabs", body)

    def test_det_scan_report_no_pass_when_findings_present(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            cycle = Path(tmp) / "pages" / "ux-insights" / "iter-001"
            cycle.mkdir(parents=True)
            (cycle / "page.json").write_text(
                json.dumps({"title": "Insights", "path": "/ux-insights"}),
                encoding="utf-8",
            )
            (cycle / "det-assessment.json").write_text(
                json.dumps(
                    {
                        "findings": [
                            {"severity": "major", "rule_id": "H1"},
                            {"severity": "warn", "rule_id": "HASH"},
                        ],
                        "prioritized_suggestions": [{"rank": 1, "title": "Fix heading", "rule_id": "H1"}],
                    }
                ),
                encoding="utf-8",
            )
            (cycle / "scores.json").write_text(
                json.dumps({"deterministic_ok": True, "before": {"overall": 0.82}}),
                encoding="utf-8",
            )
            body = build_det_scan_report_message(
                consumer_id="forge-lenses",
                page_slug="ux-insights",
                campaign_id="camp-1",
                cycle_dir=cycle,
            )
            self.assertIn("open DET findings:", body)
            self.assertNotIn("no open DET violations", body)

    def test_implement_done_image_caption_appends_legend(self) -> None:
        done_body = build_implement_done_message(
            consumer_id="forge-market",
            page_slug="tickers",
            job_id="job-1",
            passed=True,
            operator_mode=True,
            rank=1,
            total=2,
            improvement_essence="**Improvement:** Fix tabs",
        )
        caption = build_implement_done_image_caption(
            done_body,
            page_slug="tickers",
            implement_rank=1,
            implement_total=2,
        )
        self.assertIn("IMPLEMENT DONE", caption)
        self.assertIn("**Improvement:** Fix tabs", caption)
        self.assertIn("Before / After — tickers · 1/2", caption)
        self.assertIn("boxes or underlines", caption)


if __name__ == "__main__":
    raise SystemExit(unittest.main())
