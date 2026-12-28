#!/usr/bin/env python3
"""Post DET scan and AI residual briefs to Matrix (ux_analyzer / ux_improver personas)."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

LIB = Path(__file__).resolve().parent
if str(LIB) not in sys.path:
    sys.path.insert(0, str(LIB))

from matrix_messages import (  # noqa: E402
    build_ai_residual_brief_message,
    build_det_scan_report_message,
)
from matrix_send_body import send_matrix_body  # noqa: E402


def post_det_scan_report(
    *,
    cycle_dir: Path,
    consumer_id: str,
    page_slug: str,
    campaign_id: str = "",
    page_title: str = "",
    page_path: str = "",
    purpose: str = "",
) -> dict:
    body = build_det_scan_report_message(
        consumer_id=consumer_id,
        page_slug=page_slug,
        campaign_id=campaign_id,
        cycle_dir=cycle_dir,
        page_title=page_title,
        page_path=page_path,
        purpose=purpose,
    )
    return send_matrix_body(cycle_dir, body)


def post_ai_residual_brief(
    *,
    cycle_dir: Path,
    consumer_id: str,
    page_slug: str,
    campaign_id: str = "",
    page_title: str = "",
    page_path: str = "",
    purpose: str = "",
) -> dict:
    body = build_ai_residual_brief_message(
        consumer_id=consumer_id,
        page_slug=page_slug,
        campaign_id=campaign_id,
        cycle_dir=cycle_dir,
        page_title=page_title,
        page_path=page_path,
        purpose=purpose,
    )
    return send_matrix_body(cycle_dir, body)


def main() -> int:
    ap = argparse.ArgumentParser(description="Post DET or AI phase Matrix brief")
    ap.add_argument("--phase", choices=("det", "ai"), required=True)
    ap.add_argument("--cycle-dir", type=Path, required=True)
    ap.add_argument("--consumer-id", required=True)
    ap.add_argument("--page-slug", required=True)
    ap.add_argument("--campaign-id", default="")
    ap.add_argument("--page-title", default="")
    ap.add_argument("--page-path", default="")
    ap.add_argument("--purpose", default="")
    args = ap.parse_args()
    kwargs = {
        "cycle_dir": args.cycle_dir.resolve(),
        "consumer_id": args.consumer_id,
        "page_slug": args.page_slug,
        "campaign_id": args.campaign_id,
        "page_title": args.page_title,
        "page_path": args.page_path,
        "purpose": args.purpose,
    }
    if args.phase == "det":
        result = post_det_scan_report(**kwargs)
    else:
        result = post_ai_residual_brief(**kwargs)
    print(json.dumps(result, indent=2))
    return 0 if result.get("notified") else 1


if __name__ == "__main__":
    raise SystemExit(main())
