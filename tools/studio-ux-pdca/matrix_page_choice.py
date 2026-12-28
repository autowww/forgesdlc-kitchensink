#!/usr/bin/env python3
"""Ask the operator (via Matrix/Element) to pickup prior findings or start fresh."""

from __future__ import annotations

import argparse
import asyncio
import json
import os
import re
import sys
import time
from pathlib import Path
from typing import Any

_TOOL_DIR = Path(__file__).resolve().parent
_LIB = _TOOL_DIR / "lib"
if str(_LIB) not in sys.path:
    sys.path.insert(0, str(_LIB))

from matrix_messages import build_pickup_choice_message  # noqa: E402

# Reuse Matrix client helpers from notify-matrix.py (same directory, hyphenated import).
import importlib.util

_spec = importlib.util.spec_from_file_location("studio_ux_notify_matrix", _TOOL_DIR / "notify-matrix.py")
_notify_mod = importlib.util.module_from_spec(_spec)
assert _spec.loader is not None
_spec.loader.exec_module(_notify_mod)


def parse_pickup_choice(text: str) -> str | None:
    body = (text or "").strip().lower()
    if not body:
        return None
    if re.search(r"\b(pickup|pick-up|resume|continue|reuse|carry)\b", body):
        return "pickup"
    if re.search(r"\b(fresh|overt|over|restart|new|scratch|reassess)\b", body):
        return "fresh"
    return None


def _allowed_senders() -> set[str] | None:
    raw = os.environ.get("MATRIX_OPERATOR_SENDERS", "").strip()
    if not raw:
        return None
    return {item.strip().lower() for item in raw.split(",") if item.strip()}


def _bot_sender() -> str:
    return (os.environ.get("MATRIX_USER") or "").strip().lower()


async def _wait_for_choice(
    *,
    cycle_dir: Path,
    consumer_id: str,
    page_slug: str,
    campaign_id: str,
    prior_campaign_id: str,
    suggestion_count: int,
    suggestion_titles: list[str],
    timeout_sec: int,
    default_choice: str,
) -> dict[str, Any]:
    client, room_id = await _notify_mod._ensure_client()
    try:
        thread_root = _notify_mod._load_thread_event(cycle_dir)
        body = build_pickup_choice_message(
            consumer_id=consumer_id,
            page_slug=page_slug,
            campaign_id=campaign_id,
            prior_campaign_id=prior_campaign_id,
            suggestion_count=suggestion_count,
            suggestion_titles=suggestion_titles,
        )
        prompt_event_id = await _notify_mod._send_text(
            client,
            room_id,
            body,
            msgtype="m.notice",
            thread_root=thread_root,
        )
        prompt_ts = int(time.time() * 1000)
        allowed = _allowed_senders()
        bot_sender = _bot_sender()
        deadline = time.time() + max(30, timeout_sec)
        seen_events: set[str] = set()

        while time.time() < deadline:
            response = await client.room_messages(room_id, limit=40)
            events = getattr(response, "chunk", None) or []
            for event in reversed(events):
                event_id = getattr(event, "event_id", "") or ""
                if event_id in seen_events or event_id == prompt_event_id:
                    continue
                seen_events.add(event_id)
                sender = str(getattr(event, "sender", "") or "").lower()
                if bot_sender and sender == bot_sender:
                    continue
                if allowed is not None and sender not in allowed:
                    continue
                ts = int(getattr(event, "server_timestamp", 0) or 0)
                if ts and ts + 2000 < prompt_ts:
                    continue
                source = getattr(event, "source", {}) or {}
                if source.get("type") != "m.room.message":
                    continue
                content = source.get("content") or {}
                body_text = str(content.get("body") or "")
                choice = parse_pickup_choice(body_text)
                if not choice:
                    continue
                ack = (
                    f"**[{consumer_id}] pickup choice** · `{page_slug}`\n"
                    f"Selected: **{choice}**"
                )
                await _notify_mod._send_text(
                    client,
                    room_id,
                    ack,
                    msgtype="m.notice",
                    thread_root=thread_root or prompt_event_id,
                )
                return {
                    "choice": choice,
                    "source": "matrix",
                    "sender": sender,
                    "prompt_event_id": prompt_event_id,
                    "reply_event_id": event_id,
                }
            await asyncio.sleep(5)

        return {
            "choice": default_choice,
            "source": "timeout",
            "prompt_event_id": prompt_event_id,
            "timeout_sec": timeout_sec,
        }
    finally:
        await client.close()


def main() -> int:
    ap = argparse.ArgumentParser(description="Matrix pickup vs fresh choice for Studio UX PDCA")
    ap.add_argument("--cycle-dir", type=Path, required=True)
    ap.add_argument("--consumer-id", required=True)
    ap.add_argument("--page-slug", required=True)
    ap.add_argument("--campaign-id", required=True)
    ap.add_argument("--prior-campaign-id", required=True)
    ap.add_argument("--suggestion-count", type=int, default=0)
    ap.add_argument("--suggestions-json", default="[]")
    ap.add_argument("--timeout-sec", type=int, default=int(os.environ.get("FM_STUDIO_UX_PICKUP_TIMEOUT_SEC", "900")))
    ap.add_argument(
        "--default",
        default=os.environ.get("FM_STUDIO_UX_PICKUP_DEFAULT", "pickup"),
        choices=("pickup", "fresh"),
    )
    args = ap.parse_args()

    try:
        suggestion_titles = json.loads(args.suggestions_json)
        if not isinstance(suggestion_titles, list):
            suggestion_titles = []
    except json.JSONDecodeError:
        suggestion_titles = []

    preset = (os.environ.get("FM_STUDIO_UX_PICKUP_MODE") or "").strip().lower()
    if preset in {"pickup", "fresh"}:
        result = {"choice": preset, "source": "env"}
        print(json.dumps(result))
        return 0

    result = asyncio.run(
        _wait_for_choice(
            cycle_dir=args.cycle_dir.resolve(),
            consumer_id=args.consumer_id,
            page_slug=args.page_slug,
            campaign_id=args.campaign_id,
            prior_campaign_id=args.prior_campaign_id,
            suggestion_count=args.suggestion_count,
            suggestion_titles=[str(item) for item in suggestion_titles],
            timeout_sec=args.timeout_sec,
            default_choice=args.default,
        )
    )
    print(json.dumps(result))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
