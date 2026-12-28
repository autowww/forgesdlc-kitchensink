"""Post a pre-built Studio UX message body to the Matrix campaign thread."""

from __future__ import annotations

import asyncio
import importlib.util
import json
import sys
from pathlib import Path
from typing import Any

_TOOL_DIR = Path(__file__).resolve().parents[1]
_spec = importlib.util.spec_from_file_location("studio_ux_notify_matrix", _TOOL_DIR / "notify-matrix.py")
_notify_mod = importlib.util.module_from_spec(_spec)
assert _spec.loader is not None
_spec.loader.exec_module(_notify_mod)


def send_matrix_body(
    cycle_dir: Path,
    body: str,
    *,
    msgtype: str = "m.notice",
) -> dict[str, Any]:
    """Send notice to #studio-ux thread when MATRIX_ACCESS_TOKEN is configured."""

    async def _run() -> dict[str, Any]:
        client, room_id = await _notify_mod._ensure_client()
        try:
            thread_root = _notify_mod._load_thread_event(cycle_dir)
            event_id = await _notify_mod._send_text(
                client,
                room_id,
                body,
                msgtype=msgtype,
                thread_root=thread_root,
            )
            return {"notified": True, "event_id": event_id, "thread_root": thread_root}
        except Exception as exc:
            return {"notified": False, "reason": str(exc)}
        finally:
            await client.close()

    return asyncio.run(_run())


def notify_implement_event(
    cycle_dir: Path,
    *,
    event: str,
    body: str,
    paper: bool,
    meta: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Always append paper audit log; post live Matrix when not paper."""
    root = _TOOL_DIR
    if str(root) not in sys.path:
        sys.path.insert(0, str(root))
    from paper_notify import append_paper_notify

    append_paper_notify(cycle_dir, event=event, body=body, meta=meta)
    if paper:
        return {"notified": False, "paper": True}
    try:
        result = send_matrix_body(cycle_dir, body)
    except Exception as exc:
        print(
            f"[studio-ux-pdca] Matrix notify failed for {event}: {exc}",
            file=sys.stderr,
        )
        return {"notified": False, "reason": str(exc)}
    if not result.get("notified"):
        print(
            f"[studio-ux-pdca] Matrix notify skipped for {event}: {result.get('reason', 'unknown')}",
            file=sys.stderr,
        )
    return result


def notify_implement_compare_image(
    cycle_dir: Path,
    *,
    consumer_id: str,
    page_slug: str,
    campaign_id: str = "",
    iteration: int = 1,
    paper: bool,
    rank: int | None = None,
    total: int | None = None,
    improvement_essence: str = "",
    caption: str = "",
    force_new: bool = False,
) -> dict[str, Any]:
    """Post before/after compare image; caption carries improvement essence + scores."""
    if paper:
        return {"notified": False, "paper": True}
    status = f"rank {rank}/{total}" if rank and total else "after capture"
    try:
        return asyncio.run(
            _notify_mod._notify_async(
                event="implement-complete",
                cycle_dir=cycle_dir,
                consumer_id=consumer_id,
                page_slug=page_slug,
                iteration=iteration,
                campaign_id=campaign_id,
                status=status,
                implement_rank=rank,
                implement_total=total,
                improvement_essence=improvement_essence,
                caption=caption,
                force_new=force_new,
            )
        )
    except Exception as exc:
        print(
            f"[studio-ux-pdca] Matrix compare image failed for {page_slug}: {exc}",
            file=sys.stderr,
        )
        return {"notified": False, "reason": str(exc)}


def notify_implement_done_with_compare(
    cycle_dir: Path,
    *,
    consumer_id: str,
    page_slug: str,
    campaign_id: str,
    iteration: int,
    paper: bool,
    rank: int,
    total: int,
    done_body: str,
    image_caption: str,
    improvement_essence: str = "",
) -> dict[str, Any]:
    """Primary IMPLEMENT DONE delivery: one Matrix image message with full caption.

    Falls back to text-only when the compare image cannot be built or uploaded.
    """
    root = _TOOL_DIR
    if str(root) not in sys.path:
        sys.path.insert(0, str(root))
    from paper_notify import append_paper_notify

    append_paper_notify(
        cycle_dir,
        event="implement-done",
        body=image_caption or done_body,
        meta={"delivery": "image+caption"},
    )
    if paper:
        return {"notified": False, "paper": True, "delivery": "paper"}

    compare_result = notify_implement_compare_image(
        cycle_dir,
        consumer_id=consumer_id,
        page_slug=page_slug,
        campaign_id=campaign_id,
        iteration=iteration,
        paper=False,
        rank=rank,
        total=total,
        improvement_essence=improvement_essence,
        caption=image_caption,
        force_new=True,
    )
    if compare_result.get("notified"):
        return {**compare_result, "delivery": "image+caption", "fallback_text": False}

    text_result = notify_implement_event(
        cycle_dir,
        event="implement-done",
        body=done_body,
        paper=False,
        meta={"delivery": "text-fallback"},
    )
    return {**text_result, "delivery": "text-fallback", "fallback_text": True, "compare_error": compare_result}
