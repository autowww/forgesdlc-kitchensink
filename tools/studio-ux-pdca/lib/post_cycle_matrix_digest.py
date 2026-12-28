#!/usr/bin/env python3
"""Post a rich cycle digest + before/after compare image to Matrix (separate from status edits)."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

LIB = Path(__file__).resolve().parent
if str(LIB) not in sys.path:
    sys.path.insert(0, str(LIB))

from matrix_messages import (  # noqa: E402
    build_cycle_digest_message,
    build_improvement_essence,
    build_implement_done_image_caption,
    write_implement_essence,
    _suggestion_items,
)
from matrix_send_body import notify_implement_compare_image, send_matrix_body  # noqa: E402


def _write_cycle_essence(cycle_dir: Path) -> str:
    prompts = sorted((cycle_dir / "pdca-prompts").glob("*.md")) if (cycle_dir / "pdca-prompts").is_dir() else []
    chunks: list[str] = []
    for idx, path in enumerate(prompts, start=1):
        essence = build_improvement_essence(pdca_path=path)
        if essence.strip():
            write_implement_essence(cycle_dir, essence, implement_rank=idx)
            chunks.append(essence.strip())
    combined = "\n\n".join(chunks)
    if combined.strip():
        write_implement_essence(cycle_dir, combined)
    return combined


def post_cycle_digest(
    *,
    cycle_dir: Path,
    consumer_id: str,
    page_slug: str,
    iteration: int = 1,
    campaign_id: str = "",
    cursor_applied: int | None = None,
    cursor_total: int | None = None,
    paper: bool = False,
) -> dict:
    cycle_dir = cycle_dir.resolve()
    essence = _write_cycle_essence(cycle_dir)
    digest = build_cycle_digest_message(
        consumer_id=consumer_id,
        page_slug=page_slug,
        iteration=iteration,
        cycle_dir=cycle_dir,
        campaign_id=campaign_id,
        cursor_applied=cursor_applied,
        cursor_total=cursor_total,
    )
    text_result = send_matrix_body(cycle_dir, digest)
    caption = build_implement_done_image_caption(
        digest.replace("_Before/after screenshot follows in the next message._", "").strip(),
        page_slug=page_slug,
    )
    if essence.strip():
        caption = f"{caption}\n\n{essence.strip()}"
    image_result = notify_implement_compare_image(
        cycle_dir,
        consumer_id=consumer_id,
        page_slug=page_slug,
        campaign_id=campaign_id,
        iteration=iteration,
        paper=paper,
        improvement_essence=essence,
        caption=caption[:3500],
        force_new=True,
    )
    return {"digest": text_result, "compare": image_result, "essence_written": bool(essence.strip())}


def main() -> int:
    ap = argparse.ArgumentParser(description="Post Studio UX cycle digest + compare image to Matrix")
    ap.add_argument("--cycle-dir", type=Path, required=True)
    ap.add_argument("--consumer-id", required=True)
    ap.add_argument("--page-slug", required=True)
    ap.add_argument("--iteration", type=int, default=1)
    ap.add_argument("--campaign-id", default="")
    ap.add_argument("--cursor-applied", type=int, default=-1)
    ap.add_argument("--cursor-total", type=int, default=-1)
    ap.add_argument("--paper", action="store_true")
    args = ap.parse_args()
    cursor_applied = None if args.cursor_applied < 0 else args.cursor_applied
    cursor_total = None if args.cursor_total < 0 else args.cursor_total
    result = post_cycle_digest(
        cycle_dir=args.cycle_dir,
        consumer_id=args.consumer_id,
        page_slug=args.page_slug,
        iteration=args.iteration,
        campaign_id=args.campaign_id,
        cursor_applied=cursor_applied,
        cursor_total=cursor_total,
        paper=args.paper,
    )
    print(json.dumps(result, indent=2))
    notified = bool(result.get("digest", {}).get("notified")) or bool(result.get("compare", {}).get("notified"))
    return 0 if notified else 1


if __name__ == "__main__":
    raise SystemExit(main())
