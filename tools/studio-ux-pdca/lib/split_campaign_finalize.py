#!/usr/bin/env python3
"""Finalize split Studio UX campaign — post CAMPAIGN DONE with implement stats."""

from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

LIB = Path(__file__).resolve().parent
TOOL_DIR = LIB.parent
sys.path.insert(0, str(LIB))

from matrix_live import matrix_live_configured  # noqa: E402
from matrix_messages import build_campaign_message  # noqa: E402
from split_campaign import (  # noqa: E402
    collect_implement_jobs,
    count_unimplemented_jobs,
    load_campaign_summary,
    scan_implement_results,
    update_campaign_summary,
)

ROOT = TOOL_DIR
sys.path.insert(0, str(ROOT))
from matrix_send_body import notify_implement_event  # noqa: E402


def build_full_cycle_status(
    *,
    analyzed: int,
    page_total: int,
    implemented: int,
    passed: int,
    failed: int,
    ranks_total: int,
    ranks_unimplemented: int,
) -> str:
    return (
        f"full cycle — analyzed {analyzed}/{page_total}, "
        f"implemented {implemented}/{ranks_total} ranks, gates passed {passed}, failed {failed}, "
        f"unimplemented {ranks_unimplemented}"
    )


def finalize_campaign(
    campaign_dir: Path,
    *,
    consumer_id: str,
    campaign_id: str,
    page_total: int,
    paper: bool,
) -> dict:
    summary = load_campaign_summary(campaign_dir)
    queued = summary.get("pages_queued") or []
    effective_total = len(queued) if queued else (summary.get("page_total") or page_total)
    analyzed = len(summary.get("pages_analyzed") or [])
    if not analyzed:
        analyzed = len(list((campaign_dir / "pages").glob("*/iter-*"))) if (campaign_dir / "pages").is_dir() else 0
    stats = scan_implement_results(campaign_dir)
    job_counts = count_unimplemented_jobs(campaign_dir)
    status = build_full_cycle_status(
        analyzed=analyzed,
        page_total=effective_total or analyzed,
        implemented=stats["implemented"],
        passed=stats["passed"],
        failed=stats["failed"],
        ranks_total=job_counts["jobs_total"],
        ranks_unimplemented=job_counts["jobs_unimplemented"],
    )
    update_campaign_summary(
        campaign_dir,
        {
            "status": "full_cycle_complete",
            "pages_implemented": stats["implemented"],
            "pages_gates_passed": stats["passed"],
            "ranks_total": job_counts["jobs_total"],
            "ranks_unimplemented": job_counts["jobs_unimplemented"],
            "finished_at": datetime.now(timezone.utc).isoformat(),
        },
    )
    body = build_campaign_message(
        consumer_id=consumer_id,
        campaign_id=campaign_id,
        event="campaign-complete",
        page_total=effective_total or analyzed,
        pages_done=stats["passed"],
        status=status,
        campaign_dir=campaign_dir,
        pages_analyzed=analyzed,
        pages_implemented=stats["implemented"],
    )
    live = not paper and matrix_live_configured()
    notify_implement_event(
        campaign_dir,
        event="campaign-complete",
        body=body,
        paper=not live,
        meta={"phase": "full_cycle"},
    )
    return {
        "ok": True,
        "analyzed": analyzed,
        "implemented": stats["implemented"],
        "passed": stats["passed"],
        "failed": stats["failed"],
        "ranks_total": job_counts["jobs_total"],
        "jobs_unimplemented": job_counts["jobs_unimplemented"],
        "status": status,
    }


def main() -> int:
    ap = argparse.ArgumentParser(description="Finalize split Studio UX campaign")
    ap.add_argument("--campaign-dir", required=True)
    ap.add_argument("--consumer-id", required=True)
    ap.add_argument("--campaign-id", required=True)
    ap.add_argument("--page-total", type=int, default=0)
    ap.add_argument("--paper", action="store_true")
    args = ap.parse_args()
    result = finalize_campaign(
        Path(args.campaign_dir).resolve(),
        consumer_id=args.consumer_id,
        campaign_id=args.campaign_id,
        page_total=args.page_total,
        paper=args.paper,
    )
    print(json.dumps(result))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
