"""Parse operator approval replies for Studio UX PDCA suggestions."""

from __future__ import annotations

import json
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from matrix_messages import load_json


def parse_suggestion_approval(text: str, *, suggestion_count: int = 0) -> dict[str, Any] | None:
    """Parse Matrix reply into approval decision."""
    body = (text or "").strip()
    if not body:
        return None
    lower = body.lower()

    if re.search(r"\b(reject|skip|none|abort|stop)\b", lower):
        return {"decision": "none", "approved_ranks": [], "reordered": []}

    if re.search(r"\b(fresh|reassess|re-assess|new assessment)\b", lower):
        return {"decision": "fresh", "approved_ranks": [], "reordered": []}

    reorder_match = re.search(
        r"\breorder\s+([\d,\s]+)(?:\s+then\s+)?(?:approve\s+all|approve\s+([\d,\s]+)|all)?",
        lower,
    )
    reordered: list[int] = []
    if reorder_match:
        nums = _parse_rank_list(reorder_match.group(1))
        reordered = [n for n in nums if 1 <= n <= max(suggestion_count, 1)]
        tail = reorder_match.group(2)
        if "approve all" in lower or lower.strip().endswith("all"):
            approved = reordered or list(range(1, suggestion_count + 1))
            return {"decision": "approve", "approved_ranks": approved, "reordered": reordered}
        if tail:
            approved = _parse_rank_list(tail)
            approved = [n for n in approved if 1 <= n <= max(suggestion_count, 1)]
            return {"decision": "approve", "approved_ranks": approved, "reordered": reordered}

    if re.search(r"\bapprove\s+all\b", lower) or re.fullmatch(r"all", lower):
        count = max(suggestion_count, 1)
        return {"decision": "approve", "approved_ranks": list(range(1, count + 1)), "reordered": []}

    approve_match = re.search(r"\bapprove\s+([\d,\s]+)", lower)
    if approve_match:
        approved = _parse_rank_list(approve_match.group(1))
        approved = [n for n in approved if 1 <= n <= max(suggestion_count, 1)]
        if approved:
            return {"decision": "approve", "approved_ranks": approved, "reordered": []}

    bare = _parse_rank_list(lower)
    bare = [n for n in bare if 1 <= n <= max(suggestion_count, 1)]
    if bare and re.fullmatch(r"[\d,\s]+", lower.replace(" ", "")):
        return {"decision": "approve", "approved_ranks": bare, "reordered": []}

    return None


def _parse_rank_list(raw: str) -> list[int]:
    nums: list[int] = []
    for part in re.split(r"[\s,]+", (raw or "").strip()):
        if not part:
            continue
        try:
            nums.append(int(part))
        except ValueError:
            continue
    return nums


def parse_approval_preset(raw: str, *, suggestion_count: int) -> dict[str, Any] | None:
    preset = (raw or "").strip().lower()
    if not preset:
        return None
    if preset in {"approve-all", "all"}:
        return {
            "decision": "approve",
            "approved_ranks": list(range(1, max(suggestion_count, 1) + 1)),
            "reordered": [],
        }
    if preset in {"none", "skip", "reject"}:
        return {"decision": "none", "approved_ranks": [], "reordered": []}
    if preset.replace(" ", "") == "approveall":
        return parse_approval_preset("approve-all", suggestion_count=suggestion_count)
    if preset.startswith("approve"):
        tail = preset.replace("approve", "", 1).strip(" :-")
        ranks = _parse_rank_list(tail)
        ranks = [n for n in ranks if 1 <= n <= max(suggestion_count, 1)]
        if ranks:
            return {"decision": "approve", "approved_ranks": ranks, "reordered": []}
    ranks = _parse_rank_list(preset)
    ranks = [n for n in ranks if 1 <= n <= max(suggestion_count, 1)]
    if ranks:
        return {"decision": "approve", "approved_ranks": ranks, "reordered": []}
    return None


def load_suggestions(cycle_dir: Path) -> list[dict[str, Any]]:
    data = load_json(cycle_dir / "prioritized-suggestions.json")
    items = data.get("suggestions") or []
    if items:
        return [item for item in items if isinstance(item, dict)]
    assess = load_json(cycle_dir / "assessment.json")
    return [item for item in assess.get("prioritized_suggestions") or [] if isinstance(item, dict)]


def write_approval_manifest(
    cycle_dir: Path,
    *,
    decision: str,
    approved_ranks: list[int],
    reordered: list[int] | None = None,
    source: str,
    operator_reply: str = "",
    prompt_event_id: str = "",
) -> dict[str, Any]:
    manifest = {
        "schema": "forge.studio_ux_approval.v1",
        "mode": "interactive",
        "decision": decision,
        "approved_ranks": approved_ranks,
        "reordered": reordered or [],
        "source": source,
        "operator_reply": operator_reply,
        "prompt_event_id": prompt_event_id,
        "decided_at": datetime.now(timezone.utc).isoformat(),
    }
    path = cycle_dir / "approval-manifest.json"
    path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    return manifest


def filter_plan_paths(plan_paths: list[str], approved_ranks: list[int]) -> list[str]:
    if not approved_ranks:
        return []
    approved = set(approved_ranks)
    kept: list[str] = []
    for idx, path in enumerate(sorted(plan_paths), 1):
        if idx in approved:
            kept.append(path)
    return kept
