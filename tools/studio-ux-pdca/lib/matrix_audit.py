#!/usr/bin/env python3
"""Audit Matrix connectivity for Studio UX workcell handoff (#studio-ux)."""

from __future__ import annotations

import argparse
import asyncio
import importlib.util
import os
import sys
from pathlib import Path

_TOOL_DIR = Path(__file__).resolve().parents[1]
_spec = importlib.util.spec_from_file_location("studio_ux_notify_matrix", _TOOL_DIR / "notify-matrix.py")
_notify_mod = importlib.util.module_from_spec(_spec)
assert _spec.loader is not None
_spec.loader.exec_module(_notify_mod)


async def audit(*, expect_room: str, ping: str) -> dict:
    client, room_id = await _notify_mod._ensure_client()
    try:
        event_id = await _notify_mod._send_text(
            client,
            room_id,
            f"[studio-ux-audit] {ping}",
            msgtype="m.notice",
            thread_root="",
        )
        return {"ok": True, "room_id": room_id, "event_id": event_id, "expect_room": expect_room}
    finally:
        await client.close()


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--expect-room", default="#studio-ux:matrix.forgedc.net")
    ap.add_argument("--ping", default="connectivity check")
    args = ap.parse_args()
    os.environ.setdefault("FM_STUDIO_UX_MATRIX_ROOM_ID", "!XpWhlVkoxnjDQHvYlX:matrix.forgedc.net")
    result = asyncio.run(audit(expect_room=args.expect_room, ping=args.ping))
    print(result)
    return 0 if result.get("ok") else 1


if __name__ == "__main__":
    raise SystemExit(main())
