"""Paper Element notify writer for Studio UX split workcells."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


def append_paper_notify(
    cycle_dir: Path,
    *,
    event: str,
    body: str,
    msgtype: str = "m.notice",
    meta: dict[str, Any] | None = None,
) -> Path:
    cycle_dir.mkdir(parents=True, exist_ok=True)
    path = cycle_dir / "element-notify.json"
    payload: dict[str, Any]
    if path.exists():
        try:
            payload = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            payload = {"schema": "forge.studio_ux_element_notify.v1", "events": []}
    else:
        payload = {"schema": "forge.studio_ux_element_notify.v1", "events": []}
    events = payload.setdefault("events", [])
    events.append(
        {
            "event": event,
            "body": body,
            "msgtype": msgtype,
            "posted_at": datetime.now(timezone.utc).isoformat(),
            "meta": meta or {},
        }
    )
    path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    return path
