"""Validate prioritized_suggestions from ChatGPT Studio UX assessments."""

from __future__ import annotations

from typing import Any

from load_ruleset import allowed_rule_ids
from suggestion_phases import (
    VALID_UX_LANES,
    classify_implementation_phase,
    classify_ux_lane,
    layout_before_controls_violations,
    reorder_suggestions_layout_first,
)

VALID_AXES = {
    "page_identity",
    "job_budget",
    "control_density",
    "human_outcome",
    "wiki_functionality",
    "enterprise_ux",
    "human_friendliness",
}
VALID_SEVERITIES = {"blocker", "critical", "major", "warn", "minor"}
VALID_UPLIFT = {"high", "medium", "low"}
MAJOR_PLUS = {"blocker", "critical", "major"}
STRUCTURE_AXES = {"job_budget", "control_density"}
MAX_DO_ITEMS = 6
HIGH_SCORE_CAP = 2


def _is_wiki_page(page_meta: dict[str, Any] | None) -> bool:
    if not page_meta:
        return False
    if page_meta.get("requires_dual_wiki_gate"):
        return True
    title = (page_meta.get("title") or "").lower()
    return any(k in title for k in ("wiki", "graph", "dual-wiki"))


def _coerce_str_list(value: Any) -> list[str]:
    if value is None:
        return []
    if isinstance(value, str):
        text = value.strip()
        return [text] if text else []
    if isinstance(value, list):
        out: list[str] = []
        for item in value:
            if item is None:
                continue
            text = str(item).strip()
            if text:
                out.append(text)
        return out
    return [str(value).strip()] if str(value).strip() else []


def _normalize_title(title: Any) -> str:
    return str(title or "").strip().lower()


def _prior_overall(assessment: dict[str, Any], prior_suggestions: list[dict[str, Any]] | None) -> float | None:
    scores = assessment.get("scores") or {}
    prior = assessment.get("prior_scores") or {}
    for src in (scores, prior):
        try:
            val = float(src.get("overall"))
            if val > 0:
                return val
        except (TypeError, ValueError):
            continue
    return None


def _effective_max_suggestions(
    assessment: dict[str, Any],
    *,
    max_suggestions: int,
    prior_titles: set[str],
) -> int:
    overall = _prior_overall(assessment, None)
    cap = max_suggestions
    if overall is not None and overall >= 85:
        has_blocker = any(
            str(s.get("severity", "")).lower() in ("blocker", "critical")
            for s in assessment.get("prioritized_suggestions") or []
        )
        if not has_blocker:
            cap = min(cap, HIGH_SCORE_CAP)
    return cap


def validate_suggestions(
    assessment: dict[str, Any],
    page_meta: dict[str, Any] | None = None,
    *,
    max_suggestions: int = 5,
    ruleset_allowed: set[str] | None = None,
    prior_suggestion_titles: list[str] | None = None,
) -> dict[str, Any]:
    """Validate and normalize prioritized_suggestions; return warnings + capped list."""
    allowed = ruleset_allowed or allowed_rule_ids()
    warnings: list[str] = []
    raw = list(assessment.get("prioritized_suggestions") or [])
    wiki_page = _is_wiki_page(page_meta)
    scores = assessment.get("scores") or {}
    wiki_score = scores.get("wiki_functionality", 100)
    prior_titles = {_normalize_title(t) for t in (prior_suggestion_titles or []) if t}

    if assessment.get("pdca_prompt"):
        warnings.append("legacy top-level pdca_prompt is ignored; use structured plan/do/check/adjust")

    effective_max = _effective_max_suggestions(assessment, max_suggestions=max_suggestions, prior_titles=prior_titles)

    normalized: list[dict[str, Any]] = []
    for idx, item in enumerate(raw):
        if len(normalized) >= effective_max:
            warnings.append(f"truncated suggestions beyond max {effective_max}")
            break
        if not isinstance(item, dict):
            warnings.append(f"suggestion[{idx}] is not an object — skipped")
            continue

        title_norm = _normalize_title(item.get("title"))
        if title_norm and title_norm in prior_titles:
            warnings.append(f"suggestion[{idx}] repeats prior title — skipped")
            continue

        rid = item.get("rule_id")
        if rid not in (None, "", "null") and rid not in allowed:
            warnings.append(f"suggestion[{idx}] cites out-of-pack rule_id: {rid}")

        axis = item.get("axis")
        if axis and axis not in VALID_AXES:
            warnings.append(f"suggestion[{idx}] has unknown axis: {axis}")

        sev = str(item.get("severity", "")).lower()
        if sev and sev not in VALID_SEVERITIES:
            warnings.append(f"suggestion[{idx}] has unknown severity: {sev}")

        uplift = str(item.get("expected_uplift", "medium")).lower()
        if uplift not in VALID_UPLIFT:
            warnings.append(f"suggestion[{idx}] has unknown expected_uplift: {uplift}")

        plan_items = _coerce_str_list(item.get("plan"))
        do_items = _coerce_str_list(item.get("do"))
        if not do_items:
            legacy = (item.get("pdca_prompt") or "").strip()
            if legacy:
                warnings.append(
                    f"suggestion[{idx}] uses legacy pdca_prompt markdown — prefer structured do[]"
                )
            elif sev in MAJOR_PLUS:
                warnings.append(f"suggestion[{idx}] major+ missing non-empty do[] — skipped")
                continue
            else:
                warnings.append(f"suggestion[{idx}] missing non-empty do[] — will use emit fallback")
        elif len(do_items) > MAX_DO_ITEMS:
            warnings.append(
                f"suggestion[{idx}] do[] has {len(do_items)} items (laundry-list) — cap at {MAX_DO_ITEMS}"
            )
            do_items = do_items[:MAX_DO_ITEMS]

        if sev in MAJOR_PLUS and not plan_items:
            warnings.append(f"suggestion[{idx}] major+ missing non-empty plan[] — skipped")
            continue

        if sev in MAJOR_PLUS and rid in (None, "", "null"):
            warnings.append(f"suggestion[{idx}] major+ requires pack rule_id — skipped")
            continue

        ks = item.get("suggested_ks_component")
        if sev in MAJOR_PLUS and axis in STRUCTURE_AXES and ks in (None, "", "null"):
            warnings.append(
                f"suggestion[{idx}] major {axis} missing suggested_ks_component — skipped"
            )
            continue

        alts = item.get("alternatives")
        if alts is not None and not isinstance(alts, list):
            warnings.append(f"suggestion[{idx}] alternatives must be an array — ignored")
            alts = None

        if item.get("pdca_prompt"):
            warnings.append(f"suggestion[{idx}] pdca_prompt field ignored — harness renders markdown locally")

        ux_lane = classify_ux_lane(item)
        explicit_lane = item.get("ux_lane") or item.get("lane")
        if explicit_lane and classify_ux_lane({"ux_lane": explicit_lane}) not in VALID_UX_LANES:
            warnings.append(f"suggestion[{idx}] has invalid ux_lane: {explicit_lane}")

        normalized.append(
            {
                **item,
                "plan": plan_items,
                "do": do_items,
                "check": _coerce_str_list(item.get("check")),
                "adjust": _coerce_str_list(item.get("adjust")),
                "alternatives": alts if isinstance(alts, list) else item.get("alternatives"),
                "ux_lane": ux_lane,
                "implementation_phase": ux_lane,
            }
        )

    if wiki_page and wiki_score < 85:
        has_wiki = any(s.get("axis") == "wiki_functionality" for s in normalized)
        if not has_wiki:
            warnings.append(
                "wiki/graph page with wiki_functionality < 85 lacks wiki-axis suggestion — emit may inject fallback"
            )

    warnings.extend(layout_before_controls_violations(normalized))
    normalized = reorder_suggestions_layout_first(normalized)

    return {
        "warnings": warnings,
        "suggestions": normalized[:effective_max],
        "truncated": len(raw) > effective_max,
        "effective_max": effective_max,
    }
