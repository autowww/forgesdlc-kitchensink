#!/usr/bin/env python3
"""Build DET remediation assessment from local scanner output (no GPT)."""

from __future__ import annotations

import argparse
import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

LIB = Path(__file__).resolve().parent
if str(LIB) not in sys.path:
    sys.path.insert(0, str(LIB))

from emit_pdca_prompts import emit_pdca_prompts, normalize_prioritized_suggestions  # noqa: E402
from load_ruleset import load_ruleset  # noqa: E402

MAX_DET = int(os.environ.get("STUDIO_UX_MAX_DET_SUGGESTIONS_PER_CYCLE", "8"))
SKIP_MINOR = os.environ.get("STUDIO_UX_DET_SKIP_MINOR", "0") == "1"


def _rule_index(ruleset: dict[str, Any]) -> dict[str, dict[str, Any]]:
    return {str(r.get("id")): r for r in ruleset.get("rules") or [] if r.get("id")}


def _finding_to_audit(row: dict[str, Any]) -> dict[str, Any]:
    rule_id = str(row.get("ruleId") or row.get("rule_id") or "")
    return {
        "severity": row.get("severity") or "warn",
        "axis": row.get("axis") or "enterprise_ux",
        "rule_id": rule_id,
        "evidence": row.get("evidence") or row.get("message") or "",
        "deterministicCoverage": "covered",
        "suggested_ks_component": row.get("suggested_ks_component"),
    }


def det_findings_from_scores(
    scores: dict[str, Any],
    *,
    skip_minor: bool = SKIP_MINOR,
) -> list[dict[str, Any]]:
    raw = list(scores.get("deterministic_findings") or [])
    out: list[dict[str, Any]] = []
    seen_rules: set[str] = set()
    for row in raw:
        if not isinstance(row, dict):
            continue
        rule_id = str(row.get("ruleId") or row.get("rule_id") or "")
        if not rule_id.startswith("DET."):
            continue
        sev = str(row.get("severity") or "warn").lower()
        if skip_minor and sev == "minor":
            continue
        if rule_id in seen_rules:
            continue
        seen_rules.add(rule_id)
        out.append(_finding_to_audit(row))
    return out


def enrich_det_suggestions(
    suggestions: list[dict[str, Any]], ruleset: dict[str, Any] | None = None
) -> list[dict[str, Any]]:
    idx = _rule_index(ruleset or load_ruleset())
    enriched: list[dict[str, Any]] = []
    for item in suggestions:
        row = dict(item)
        meta = idx.get(str(row.get("rule_id") or "")) or {}
        if meta.get("summary"):
            row["title"] = str(meta["summary"])
        ks = meta.get("suggestedKsComponent")
        if ks and not row.get("suggested_ks_component"):
            row["suggested_ks_component"] = ks
        row["lane"] = "deterministic"
        row["uplift_rationale"] = row.get("uplift_rationale") or row.get("evidence") or meta.get("summary") or ""
        if not row.get("plan"):
            row["plan"] = [
                f"Remediate `{row.get('rule_id')}` on this route.",
                f"Axis: {row.get('axis', '—')}.",
            ]
        if not row.get("do"):
            summary = str(meta.get("summary") or row.get("title") or "Fix deterministic defect")
            row["do"] = [
                f"Apply the handbook remediation for `{row.get('rule_id')}`: {summary}.",
                "Keep the change scoped to this route; do not bundle unrelated polish.",
            ]
        enriched.append(row)
    return enriched


def build_det_assessment(
    *,
    cycle_dir: Path,
    page_meta: dict[str, Any] | None = None,
    max_suggestions: int = MAX_DET,
) -> dict[str, Any]:
    scores_path = cycle_dir / "scores.json"
    scores = json.loads(scores_path.read_text(encoding="utf-8")) if scores_path.is_file() else {}
    findings = det_findings_from_scores(scores)
    assessment: dict[str, Any] = {
        "scores": scores.get("before") or {},
        "findings": findings,
        "wiki_gaps": [],
        "prioritized_suggestions": [],
        "changes_summary": (
            f"DET scanner reported {len(findings)} failing rule(s). "
            "Remediate each deterministic item before AI residual assessment."
        ),
        "_source": "det-scanner",
        "_assessed_at": datetime.now(timezone.utc).isoformat(),
    }
    suggestions = normalize_prioritized_suggestions(
        assessment, page_meta, max_suggestions=max_suggestions
    )
    suggestions = enrich_det_suggestions(suggestions)
    for i, item in enumerate(suggestions, start=1):
        item["rank"] = i
    assessment["prioritized_suggestions"] = suggestions
    return assessment


def emit_det_assessment(
    cycle_dir: Path,
    page_meta: dict[str, Any] | None = None,
    *,
    max_suggestions: int = MAX_DET,
) -> dict[str, Any]:
    cycle_dir = Path(cycle_dir)
    assessment = build_det_assessment(
        cycle_dir=cycle_dir, page_meta=page_meta, max_suggestions=max_suggestions
    )
    emit_info = emit_pdca_prompts(
        assessment,
        cycle_dir,
        page_meta,
        max_suggestions=max_suggestions,
        clear_existing=True,
        prompts_subdir="pdca-prompts",
    )
    scores_data = json.loads((cycle_dir / "scores.json").read_text(encoding="utf-8")) if (cycle_dir / "scores.json").is_file() else {}
    (cycle_dir / "det-assessment.json").write_text(
        json.dumps(assessment, indent=2) + "\n", encoding="utf-8"
    )
    (cycle_dir / "assessment.json").write_text(json.dumps(assessment, indent=2) + "\n", encoding="utf-8")
    summary = assessment.get("changes_summary") or ""
    if summary:
        (cycle_dir / "changes-summary.md").write_text(summary + "\n", encoding="utf-8")
    return {
        "ok": True,
        "source": "det-scanner",
        "finding_count": len(assessment.get("findings") or []),
        "suggestion_count": emit_info.get("count", 0),
        "deterministic_ok": bool(scores_data.get("deterministic_ok")),
        **emit_info,
    }


def main() -> int:
    ap = argparse.ArgumentParser(description="Emit DET remediation from scores.json (no GPT)")
    ap.add_argument("cycle_dir", type=Path)
    ap.add_argument("--page-json", type=Path, default=None)
    ap.add_argument("--max-suggestions", type=int, default=MAX_DET)
    args = ap.parse_args()
    cycle_dir = args.cycle_dir.resolve()
    page_meta: dict[str, Any] = {}
    page_json = args.page_json or cycle_dir / "page.json"
    if page_json.is_file():
        page_meta = json.loads(page_json.read_text(encoding="utf-8"))
    if not (cycle_dir / "scores.json").is_file():
        print(json.dumps({"ok": False, "error": "scores.json missing — run score-page.mjs first"}))
        return 1
    result = emit_det_assessment(
        cycle_dir, page_meta, max_suggestions=max(1, int(args.max_suggestions))
    )
    print(json.dumps(result, indent=2))
    return 0 if result.get("suggestion_count", 0) >= 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
