"""Detect and reuse unimplemented Studio UX PDCA findings from prior campaigns."""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import shutil
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from matrix_messages import load_json

_CAMPAIGN_TS_RE = re.compile(r"(\d{8}T\d{6}Z)$")


COPY_NAMES = (
    "assessment.json",
    "prioritized-suggestions.json",
    "pdca-prompt.md",
    "chatgpt-response.txt",
)


def _iter_cycle_dirs(page_dir: Path) -> list[Path]:
    if not page_dir.is_dir():
        return []
    cycles = sorted(page_dir.glob("iter-*"), reverse=True)
    return [path for path in cycles if path.is_dir()]


ACTIONABLE_SEVERITIES = frozenset({"blocker", "critical", "major"})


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


def suggestion_is_actionable(item: dict[str, Any]) -> bool:
    """True when a pickup suggestion is worth re-running Cursor on."""
    if not isinstance(item, dict):
        return False
    severity = str(item.get("severity") or "minor").lower()
    if severity in ACTIONABLE_SEVERITIES:
        return True
    return bool(_coerce_str_list(item.get("do")))


def cycle_has_actionable_suggestions(cycle_dir: Path) -> bool:
    sugg = load_json(cycle_dir / "prioritized-suggestions.json")
    items = sugg.get("suggestions") or []
    return any(isinstance(item, dict) and suggestion_is_actionable(item) for item in items)


def _suggestion_titles(cycle_dir: Path) -> list[str]:
    data = load_json(cycle_dir / "prioritized-suggestions.json")
    titles: list[str] = []
    for item in data.get("suggestions") or []:
        if not isinstance(item, dict):
            continue
        title = str(item.get("title") or "").strip()
        if title:
            titles.append(title)
    return titles


def cycle_cursor_outcome(cycle_dir: Path) -> dict[str, Any]:
    """Return normalized cursor outcome for a cycle directory."""
    meta = load_json(cycle_dir / "cycle-outcome.json")
    prompts_dir = cycle_dir / "pdca-prompts"
    prompt_count = len(list(prompts_dir.glob("*.md"))) if prompts_dir.is_dir() else 0
    if meta:
        total = int(meta.get("cursor_total") or prompt_count or 0)
        applied = int(meta.get("cursor_applied") or 0)
        skip_cursor = bool(meta.get("skip_cursor"))
        return {
            "cursor_total": total,
            "cursor_applied": applied,
            "skip_cursor": skip_cursor,
            "implemented": bool(total and applied >= total and not skip_cursor),
        }

    sugg = load_json(cycle_dir / "prioritized-suggestions.json")
    total = int(sugg.get("count") or prompt_count or 0)
    has_log = (cycle_dir / "cursor-agent.log").is_file()
    if total <= 0:
        return {"cursor_total": 0, "cursor_applied": 0, "skip_cursor": False, "implemented": True}
    if has_log:
        return {"cursor_total": total, "cursor_applied": total, "skip_cursor": False, "implemented": True}
    return {"cursor_total": total, "cursor_applied": 0, "skip_cursor": True, "implemented": False}


def _campaign_sort_key(path: Path) -> tuple[str, float, str]:
    match = _CAMPAIGN_TS_RE.search(path.name)
    ts = match.group(1) if match else ""
    try:
        mtime = path.stat().st_mtime
    except OSError:
        mtime = 0.0
    return (ts, str(mtime), path.name)


def find_pending_pickup(
    *,
    workbench_root: Path,
    consumer_id: str,
    page_slug: str,
    exclude_campaign_id: str = "",
) -> dict[str, Any] | None:
    consumer_dir = workbench_root / consumer_id
    if not consumer_dir.is_dir():
        return None

    campaign_dirs = sorted(
        (path for path in consumer_dir.iterdir() if path.is_dir()),
        key=_campaign_sort_key,
        reverse=True,
    )
    for campaign_dir in campaign_dirs:
        if exclude_campaign_id and campaign_dir.name == exclude_campaign_id:
            continue
        page_dir = campaign_dir / "pages" / page_slug
        for cycle_dir in _iter_cycle_dirs(page_dir):
            prompts_dir = cycle_dir / "pdca-prompts"
            sugg_path = cycle_dir / "prioritized-suggestions.json"
            if not sugg_path.is_file() or not prompts_dir.is_dir():
                continue
            sugg = load_json(sugg_path)
            if int(sugg.get("count") or 0) <= 0:
                continue
            outcome = cycle_cursor_outcome(cycle_dir)
            if outcome["implemented"]:
                continue
            if not cycle_has_actionable_suggestions(cycle_dir):
                continue
            titles = _suggestion_titles(cycle_dir)
            return {
                "pending": True,
                "page_slug": page_slug,
                "prior_campaign_id": campaign_dir.name,
                "prior_cycle_dir": str(cycle_dir.resolve()),
                "suggestion_count": int(sugg.get("count") or len(titles) or 0),
                "suggestion_titles": titles,
                "cursor_applied": outcome["cursor_applied"],
                "cursor_total": outcome["cursor_total"],
                "skip_cursor": outcome["skip_cursor"],
            }
    return None


def copy_pickup_artifacts(*, source_cycle: Path, target_cycle: Path) -> dict[str, Any]:
    target_cycle.mkdir(parents=True, exist_ok=True)
    copied: list[str] = []
    for name in COPY_NAMES:
        src = source_cycle / name
        if src.is_file():
            shutil.copy2(src, target_cycle / name)
            copied.append(name)

    src_prompts = source_cycle / "pdca-prompts"
    dst_prompts = target_cycle / "pdca-prompts"
    if src_prompts.is_dir():
        if dst_prompts.exists():
            shutil.rmtree(dst_prompts)
        shutil.copytree(src_prompts, dst_prompts)
        copied.append("pdca-prompts/")

    provenance = {
        "schema": "forge.studio_ux_pickup.v1",
        "source_cycle_dir": str(source_cycle.resolve()),
        "target_cycle_dir": str(target_cycle.resolve()),
        "copied": copied,
        "copied_at": datetime.now(timezone.utc).isoformat(),
    }
    (target_cycle / "pickup-provenance.json").write_text(
        json.dumps(provenance, indent=2) + "\n",
        encoding="utf-8",
    )
    return provenance


def write_cycle_outcome(
    cycle_dir: Path,
    *,
    cursor_applied: int,
    cursor_total: int,
    skip_cursor: bool,
) -> None:
    payload = {
        "cursor_applied": int(cursor_applied),
        "cursor_total": int(cursor_total),
        "skip_cursor": bool(skip_cursor),
        "updated_at": datetime.now(timezone.utc).isoformat(),
    }
    (cycle_dir / "cycle-outcome.json").write_text(
        json.dumps(payload, indent=2) + "\n",
        encoding="utf-8",
    )


def suggestion_fingerprint(cycle_dir: Path) -> str:
    """Stable hash of prioritized suggestion titles + do[] for dedup across iterations."""
    sugg_path = cycle_dir / "prioritized-suggestions.json"
    if sugg_path.is_file():
        data = load_json(sugg_path)
        items = data.get("suggestions") or []
    else:
        assess = load_json(cycle_dir / "assessment.json")
        items = assess.get("prioritized_suggestions") or []

    parts: list[str] = []
    for item in items:
        if not isinstance(item, dict):
            continue
        title = str(item.get("title") or "").strip()
        do_items = _coerce_str_list(item.get("do"))
        parts.append(f"{title}|{'::'.join(do_items)}")
    blob = "\n".join(sorted(parts))
    return hashlib.sha256(blob.encode("utf-8")).hexdigest()[:16]


def main() -> int:
    ap = argparse.ArgumentParser(description="Prior-run pickup helpers for Studio UX PDCA")
    sub = ap.add_subparsers(dest="cmd", required=True)

    resolve = sub.add_parser("resolve", help="Find pending pickup for a page slug")
    resolve.add_argument("--workbench-root", type=Path, required=True)
    resolve.add_argument("--consumer-id", required=True)
    resolve.add_argument("--page-slug", required=True)
    resolve.add_argument("--exclude-campaign", default="")

    apply = sub.add_parser("apply", help="Copy prior cycle artifacts into the target cycle")
    apply.add_argument("--source-cycle", type=Path, required=True)
    apply.add_argument("--target-cycle", type=Path, required=True)

    outcome = sub.add_parser("write-outcome", help="Persist cursor outcome metadata")
    outcome.add_argument("--cycle-dir", type=Path, required=True)
    outcome.add_argument("--cursor-applied", type=int, required=True)
    outcome.add_argument("--cursor-total", type=int, required=True)
    outcome.add_argument("--skip-cursor", choices=("0", "1"), default="0")

    fingerprint = sub.add_parser("fingerprint", help="Hash prioritized suggestions for dedup")
    fingerprint.add_argument("--cycle-dir", type=Path, required=True)

    args = ap.parse_args()
    if args.cmd == "resolve":
        pending = find_pending_pickup(
            workbench_root=args.workbench_root,
            consumer_id=args.consumer_id,
            page_slug=args.page_slug,
            exclude_campaign_id=args.exclude_campaign,
        )
        print(json.dumps(pending or {"pending": False}, indent=2))
        return 0

    if args.cmd == "apply":
        result = copy_pickup_artifacts(
            source_cycle=args.source_cycle.resolve(),
            target_cycle=args.target_cycle.resolve(),
        )
        print(json.dumps({"ok": True, **result}, indent=2))
        return 0

    if args.cmd == "write-outcome":
        write_cycle_outcome(
            args.cycle_dir.resolve(),
            cursor_applied=args.cursor_applied,
            cursor_total=args.cursor_total,
            skip_cursor=args.skip_cursor == "1",
        )
        print(json.dumps({"ok": True, "cycle_dir": str(args.cycle_dir.resolve())}, indent=2))
        return 0

    if args.cmd == "fingerprint":
        fp = suggestion_fingerprint(args.cycle_dir.resolve())
        print(json.dumps({"ok": True, "fingerprint": fp}, indent=2))
        return 0

    return 2


if __name__ == "__main__":
    raise SystemExit(main())
