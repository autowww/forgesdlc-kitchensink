"""UX-lane ordering for Studio UX PDCA suggestions (layout → flow → component → polish)."""

from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path
from typing import Any

UX_LANE_ORDER = {"layout": 0, "flow": 1, "component": 2, "polish": 3}
VALID_UX_LANES = frozenset(UX_LANE_ORDER.keys())

# Backward compatibility for in-flight artifacts and prompts.
PHASE_ORDER = UX_LANE_ORDER
LEGACY_PHASE_ALIASES = {"controls": "component"}

RULESET_PATH = Path(__file__).resolve().parent / "enterprise-app-ruleset.json"


@lru_cache(maxsize=1)
def _rule_ux_lane_map() -> dict[str, str]:
    data = json.loads(RULESET_PATH.read_text(encoding="utf-8"))
    return {row["id"]: row["uxLane"] for row in data.get("rules", []) if row.get("id") and row.get("uxLane")}


def normalize_ux_lane(value: str | None) -> str | None:
    if not value:
        return None
    lane = str(value).strip().lower()
    lane = LEGACY_PHASE_ALIASES.get(lane, lane)
    return lane if lane in VALID_UX_LANES else None


def ux_lane_for_rule(rule_id: str | None) -> str | None:
    if not rule_id or rule_id in ("null", ""):
        return None
    return _rule_ux_lane_map().get(str(rule_id))


def classify_ux_lane(
    suggestion: dict[str, Any],
    *,
    warn_on_axis_fallback: bool = False,
) -> str:
    """Resolve layout | flow | component | polish for a suggestion."""
    explicit = normalize_ux_lane(suggestion.get("ux_lane") or suggestion.get("lane"))
    if explicit:
        return explicit

    legacy = normalize_ux_lane(suggestion.get("implementation_phase"))
    if legacy:
        return legacy

    rule_lane = ux_lane_for_rule(suggestion.get("rule_id"))
    if rule_lane:
        return rule_lane

    if warn_on_axis_fallback:
        suggestion.setdefault("_ux_lane_warnings", []).append(
            "ux_lane resolved from deprecated axis fallback — add rule_id or ux_lane"
        )

    axis = str(suggestion.get("axis") or "").lower()
    if axis in {"job_budget", "page_identity", "wiki_functionality", "enterprise_ux"}:
        return "layout"
    if axis == "control_density":
        return "component"
    return "polish"


def classify_implementation_phase(suggestion: dict[str, Any]) -> str:
    """Backward-compatible alias; returns ux lane (component, not controls)."""
    lane = classify_ux_lane(suggestion)
    if lane == "component":
        return "component"
    return lane


def suggestion_sort_key(suggestion: dict[str, Any]) -> tuple[int, int, int, int]:
    lane = classify_ux_lane(suggestion)
    sev_rank = {"blocker": 0, "critical": 1, "major": 2, "warn": 3, "minor": 4}.get(
        str(suggestion.get("severity", "minor")).lower(),
        9,
    )
    uplift_rank = {"high": 0, "medium": 1, "low": 2}.get(
        str(suggestion.get("expected_uplift", "medium")).lower(),
        2,
    )
    rank = int(suggestion.get("rank") or 99)
    return (UX_LANE_ORDER[lane], sev_rank, uplift_rank, rank)


def reorder_suggestions_layout_first(suggestions: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Sort layout → flow → component → polish; re-number rank 1..N."""
    ordered = sorted(suggestions, key=suggestion_sort_key)
    for idx, item in enumerate(ordered, 1):
        item["rank"] = idx
        lane = classify_ux_lane(item)
        item["ux_lane"] = lane
        item["implementation_phase"] = lane
    return ordered


def layout_before_controls_violations(suggestions: list[dict[str, Any]]) -> list[str]:
    """Return warnings when later-lane items precede layout items."""
    warnings: list[str] = []
    seen_layout = False
    for idx, item in enumerate(suggestions, 1):
        lane = classify_ux_lane(item)
        if lane == "layout":
            seen_layout = True
        elif not seen_layout and lane in ("flow", "component", "polish"):
            title = item.get("title") or item.get("id") or f"suggestion {idx}"
            warnings.append(
                f"suggestion rank {idx} ({lane}) precedes layout work — harness will reorder: {title}"
            )
    return warnings


def filter_suggestions_for_ux_lane(
    suggestions: list[dict[str, Any]],
    ux_lane: str,
) -> list[dict[str, Any]]:
    lane = normalize_ux_lane(ux_lane)
    if not lane:
        raise ValueError(f"invalid ux_lane: {ux_lane!r}")
    return [s for s in suggestions if classify_ux_lane(s) == lane]
