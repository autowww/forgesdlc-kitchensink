#!/usr/bin/env python3
"""Ask the operator (via Matrix/Element) to approve GPT suggestions before Cursor."""

from __future__ import annotations

import argparse
import asyncio
import json
import os
import sys
import time
from pathlib import Path
from typing import Any

_TOOL_DIR = Path(__file__).resolve().parent
_LIB = _TOOL_DIR / "lib"
if str(_LIB) not in sys.path:
    sys.path.insert(0, str(_LIB))

from matrix_messages import build_suggestion_approval_message, load_json  # noqa: E402
from suggestion_approval import (  # noqa: E402
    load_suggestions,
    parse_approval_preset,
    parse_suggestion_approval,
    write_approval_manifest,
)

import importlib.util

_spec = importlib.util.spec_from_file_location("studio_ux_notify_matrix", _TOOL_DIR / "notify-matrix.py")
_notify_mod = importlib.util.module_from_spec(_spec)
assert _spec.loader is not None
_spec.loader.exec_module(_notify_mod)


def _allowed_senders() -> set[str] | None:
    raw = os.environ.get("MATRIX_OPERATOR_SENDERS", "").strip()
    if not raw:
        return None
    return {item.strip().lower() for item in raw.split(",") if item.strip()}


def _bot_sender() -> str:
    return (os.environ.get("MATRIX_USER") or "").strip().lower()


async def _wait_for_approval(
    *,
    cycle_dir: Path,
    consumer_id: str,
    page_slug: str,
    campaign_id: str,
    suggestions: list[dict[str, Any]],
    timeout_sec: int,
    default_decision: str,
) -> dict[str, Any]:
    client, room_id = await _notify_mod._ensure_client()
    try:
        scores = load_json(cycle_dir / "assessment.json").get("scores") or {}
        thread_root = _notify_mod._load_thread_event(cycle_dir)
        body = build_suggestion_approval_message(
            consumer_id=consumer_id,
            page_slug=page_slug,
            campaign_id=campaign_id,
            suggestions=suggestions,
            scores=scores,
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
        count = len(suggestions)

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
                parsed = parse_suggestion_approval(body_text, suggestion_count=count)
                if not parsed:
                    continue
                ack = (
                    f"**[{consumer_id}] approval** · `{page_slug}`\n"
                    f"Decision: **{parsed['decision']}**"
                )
                if parsed.get("approved_ranks"):
                    ack += f" · ranks {parsed['approved_ranks']}"
                await _notify_mod._send_text(
                    client,
                    room_id,
                    ack,
                    msgtype="m.notice",
                    thread_root=thread_root or prompt_event_id,
                )
                manifest = write_approval_manifest(
                    cycle_dir,
                    decision=str(parsed["decision"]),
                    approved_ranks=list(parsed.get("approved_ranks") or []),
                    reordered=list(parsed.get("reordered") or []),
                    source="matrix",
                    operator_reply=body_text,
                    prompt_event_id=prompt_event_id,
                )
                return {
                    **manifest,
                    "reply_event_id": event_id,
                    "sender": sender,
                }

        manifest = write_approval_manifest(
            cycle_dir,
            decision=default_decision,
            approved_ranks=[],
            reordered=[],
            source="timeout",
            prompt_event_id=prompt_event_id,
        )
        return {**manifest, "timeout_sec": timeout_sec}
    finally:
        await client.close()


def main() -> int:
    ap = argparse.ArgumentParser(description="Matrix suggestion approval for Studio UX PDCA")
    ap.add_argument("--cycle-dir", type=Path, required=True)
    ap.add_argument("--consumer-id", required=True)
    ap.add_argument("--page-slug", required=True)
    ap.add_argument("--campaign-id", required=True)
    ap.add_argument(
        "--timeout-sec",
        type=int,
        default=int(os.environ.get("FM_STUDIO_UX_APPROVAL_TIMEOUT_SEC", "900")),
    )
    ap.add_argument(
        "--default",
        default=os.environ.get("FM_STUDIO_UX_APPROVAL_DEFAULT", "none"),
        choices=("none", "approve-all"),
    )
    args = ap.parse_args()

    cycle_dir = args.cycle_dir.resolve()
    suggestions = load_suggestions(cycle_dir)
    if not suggestions:
        write_approval_manifest(
            cycle_dir,
            decision="none",
            approved_ranks=[],
            source="empty",
        )
        print(json.dumps({"decision": "none", "approved_ranks": [], "source": "empty"}))
        return 0

    preset = (os.environ.get("FM_STUDIO_UX_APPROVAL_PRESET") or "").strip()
    parsed_preset = parse_approval_preset(preset, suggestion_count=len(suggestions))
    if parsed_preset:
        manifest = write_approval_manifest(
            cycle_dir,
            decision=str(parsed_preset["decision"]),
            approved_ranks=list(parsed_preset.get("approved_ranks") or []),
            reordered=list(parsed_preset.get("reordered") or []),
            source="env",
            operator_reply=preset,
        )
        print(json.dumps(manifest))
        return 0

    default_decision = args.default
    default_ranks = list(range(1, len(suggestions) + 1)) if default_decision == "approve-all" else []

    result = asyncio.run(
        _wait_for_approval(
            cycle_dir=cycle_dir,
            consumer_id=args.consumer_id,
            page_slug=args.page_slug,
            campaign_id=args.campaign_id,
            suggestions=suggestions,
            timeout_sec=args.timeout_sec,
            default_decision=default_decision,
        )
    )
    if result.get("source") == "timeout" and default_decision == "approve-all":
        result = write_approval_manifest(
            cycle_dir,
            decision="approve",
            approved_ranks=default_ranks,
            source="timeout-default-approve-all",
        )
    print(json.dumps(result))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
