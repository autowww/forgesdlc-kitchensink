"""Per-lane assessment helpers for Studio UX PDCA."""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any

from load_ruleset import load_ruleset, rules_for_ux_lane
from suggestion_phases import VALID_UX_LANES, classify_ux_lane, normalize_ux_lane

DEFAULT_PER_LANE_BUDGET = {
    "layout": 3,
    "flow": 3,
    "component": 3,
    "polish": 2,
}


def lane_budget(ux_lane: str) -> int:
    lane = normalize_ux_lane(ux_lane)
    if not lane:
        return 3
    env_key = f"STUDIO_UX_MAX_SUGGESTIONS_{lane.upper()}"
    import os

    raw = os.environ.get(env_key) or os.environ.get("STUDIO_UX_MAX_SUGGESTIONS_PER_LANE", "")
    if raw:
        try:
            return max(1, int(raw))
        except ValueError:
            pass
    return DEFAULT_PER_LANE_BUDGET.get(lane, 3)


def filter_assessment_for_lane(assessment: dict[str, Any], ux_lane: str) -> dict[str, Any]:
    lane = normalize_ux_lane(ux_lane)
    if not lane:
        return assessment
    out = dict(assessment)
    rule_ids = {r["id"] for r in rules_for_ux_lane(lane)}

    findings = []
    for item in out.get("findings") or []:
        if not isinstance(item, dict):
            continue
        rid = str(item.get("rule_id") or item.get("ruleId") or "")
        if rid in rule_ids or classify_ux_lane(item) == lane:
            findings.append(item)
    out["findings"] = findings

    suggestions = []
    for item in out.get("prioritized_suggestions") or []:
        if not isinstance(item, dict):
            continue
        if classify_ux_lane(item) == lane:
            suggestions.append(item)
    out["prioritized_suggestions"] = suggestions
    out["_ux_lane"] = lane
    return out


def open_findings_for_lane(cycle_dir: Path, ux_lane: str) -> int:
    """Count open deterministic findings for rules in this lane (for lane gating)."""
    lane = normalize_ux_lane(ux_lane)
    if not lane:
        return 1
    rule_ids = {r["id"] for r in rules_for_ux_lane(lane)}
    count = 0
    for name in ("audit-data.json", "det-assessment.json"):
        path = cycle_dir / name
        if not path.is_file():
            continue
        data = json.loads(path.read_text(encoding="utf-8"))
        for finding in data.get("findings") or []:
            rid = str(finding.get("ruleId") or finding.get("rule_id") or "")
            if rid in rule_ids:
                count += 1
        if count:
            return count
    scores_path = cycle_dir / "scores.json"
    if scores_path.is_file():
        data = json.loads(scores_path.read_text(encoding="utf-8"))
        for finding in data.get("deterministic_findings") or []:
            rid = str(finding.get("ruleId") or finding.get("rule_id") or "")
            if rid in rule_ids:
                count += 1
    return count


def should_skip_lane(cycle_dir: Path, ux_lane: str) -> bool:
    """Skip a lane when prior deterministic scan shows no open findings for its rules."""
    if os.environ.get("STUDIO_UX_FORCE_ALL_LANES") == "1":
        return False
    if os.environ.get("STUDIO_UX_SKIP_LANE_GATING") == "1":
        return False
    # Always run layout on first pass; skip others only when explicitly gated off empty.
    lane = normalize_ux_lane(ux_lane)
    if lane == "layout":
        return False
    return open_findings_for_lane(cycle_dir, lane) == 0 and not (cycle_dir / "assessment.json").exists()


def lane_open_suggestion_cap(assessment: dict[str, Any], ux_lane: str) -> bool:
    """Per-lane stop: allow suggestions while open findings exist for this lane."""
    lane = normalize_ux_lane(ux_lane)
    if not lane:
        return True
    open_findings = [
        f
        for f in assessment.get("findings") or []
        if isinstance(f, dict) and classify_ux_lane(f) == lane
    ]
    major_open = [
        f
        for f in open_findings
        if str(f.get("severity", "")).lower() in {"blocker", "critical", "major"}
    ]
    if major_open:
        return True
    if lane == "polish":
        return len(open_findings) > 0
    return len(open_findings) > 0 or len(assessment.get("prioritized_suggestions") or []) == 0
