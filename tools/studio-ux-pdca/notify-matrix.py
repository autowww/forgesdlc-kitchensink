#!/usr/bin/env python3
"""Matrix notifications for Studio UX PDCA — login, room resolve, image upload."""

from __future__ import annotations

import argparse
import asyncio
import json
import mimetypes
import os
import re
import sys
from pathlib import Path
from typing import Any

_LIB = Path(__file__).resolve().parent / "lib"
if str(_LIB) not in sys.path:
    sys.path.insert(0, str(_LIB))

from matrix_compare_image import (  # noqa: E402
    after_shot_path,
    before_shot_path,
    build_compare_image,
    compare_highlights_enabled,
    compare_image_label,
    compare_output_path,
    estimate_eta_seconds,
)
from matrix_messages import (  # noqa: E402
    build_campaign_message,
    build_live_status_message,
    image_label,
    load_implement_essence,
    matrix_message_content,
    matrix_replace_content,
    short_cycle_ref,
)

try:
    from nio import (
        AsyncClient,
        AsyncClientConfig,
        JoinError,
        LoginError,
        UploadError,
    )
except ImportError:
    AsyncClient = None  # type: ignore


THREAD_FILE = "matrix-thread.json"


def _matrix_config() -> tuple[str, str, str, str, str]:
    homeserver = os.environ.get("MATRIX_HOMESERVER", "https://matrix.forgedc.net").rstrip("/")
    token = os.environ.get("MATRIX_ACCESS_TOKEN", "")
    user = os.environ.get("MATRIX_USER", "")
    password = os.environ.get("MATRIX_PASSWORD", "")
    room = (
        os.environ.get("FM_STUDIO_UX_MATRIX_ROOM_ID")
        or os.environ.get("MATRIX_STUDIO_UX_ROOM")
        or os.environ.get("MATRIX_STUDIO_UX_ROOM_ID")
        or "!XpWhlVkoxnjDQHvYlX:matrix.forgedc.net"
        or os.environ.get("MATRIX_CURSOR_ROOM")
        or os.environ.get("MATRIX_OPS_ROOM")
        or "#studio-ux:matrix.forgedc.net"
    )
    return homeserver, token, user, password, room


def _thread_path(cycle_dir: Path) -> Path:
    return cycle_dir / THREAD_FILE


def _campaign_thread_path(cycle_dir: Path) -> Path:
    # cycle_dir = .../pages/<slug>/iter-NNN → campaign root is parents[2]
    try:
        if cycle_dir.parent.name and cycle_dir.parents[1].name == "pages":
            return cycle_dir.parents[2] / THREAD_FILE
    except IndexError:
        pass
    return cycle_dir / THREAD_FILE


def _load_thread_data(cycle_dir: Path) -> dict[str, Any]:
    for path in (_thread_path(cycle_dir), _campaign_thread_path(cycle_dir)):
        if not path.exists():
            continue
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            continue
        if isinstance(data, dict):
            return data
    return {}


def _load_thread_event(cycle_dir: Path) -> str:
    data = _load_thread_data(cycle_dir)
    event_id = data.get("event_id") or data.get("root_event_id")
    return str(event_id) if event_id else ""


def _save_thread_data(cycle_dir: Path, data: dict[str, Any], *, also_campaign: bool = False) -> None:
    payload = {**data, "ref": short_cycle_ref(cycle_dir)}
    _thread_path(cycle_dir).write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    if also_campaign:
        camp = _campaign_thread_path(cycle_dir)
        if camp != _thread_path(cycle_dir):
            camp.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")


def _save_thread_event(cycle_dir: Path, event_id: str, *, also_campaign: bool = False) -> None:
    data = _load_thread_data(cycle_dir)
    data["event_id"] = event_id
    _save_thread_data(cycle_dir, data, also_campaign=also_campaign)


async def _ensure_client() -> tuple[Any, str]:
    if AsyncClient is None:
        raise RuntimeError("matrix-nio not installed")
    homeserver, token, user, password, room = _matrix_config()
    client = AsyncClient(
        homeserver,
        user or "",
        config=AsyncClientConfig(encryption_enabled=False),
    )
    if token:
        client.access_token = token
    elif user and password:
        login = await client.login(password)
        if isinstance(login, LoginError):
            raise RuntimeError(f"Matrix login failed: {login}")
    else:
        raise RuntimeError("Set MATRIX_ACCESS_TOKEN or MATRIX_USER + MATRIX_PASSWORD")

    room_id = room
    if room.startswith("#"):
        join = await client.join(room)
        if isinstance(join, JoinError):
            for rid, r in client.rooms.items():
                alias = (r.canonical_alias or "").lower()
                if alias == room.lower():
                    room_id = rid
                    break
            else:
                raise RuntimeError(f"Could not join room {room}: {join}")
        else:
            room_id = join.room_id
    return client, room_id


def _with_thread(content: dict[str, Any], thread_root: str) -> dict[str, Any]:
    if not thread_root:
        return content
    relates = dict(content.get("m.relates_to") or {})
    relates["rel_type"] = "m.thread"
    relates["event_id"] = thread_root
    # Element shows the reply in-thread when is_falling_back is set with in_reply_to.
    relates["is_falling_back"] = True
    relates["m.in_reply_to"] = {"event_id": thread_root}
    content = {**content, "m.relates_to": relates}
    return content


async def _send_content(client: Any, room_id: str, content: dict[str, Any]) -> str:
    resp = await client.room_send(room_id, "m.room.message", content)
    event_id = getattr(resp, "event_id", None) or ""
    return str(event_id)


async def _edit_content(client: Any, room_id: str, event_id: str, content: dict[str, Any]) -> str:
    if not event_id:
        return await _send_content(client, room_id, content)
    payload = {
        **content,
        "m.new_content": {k: v for k, v in content.items() if k != "m.relates_to"},
        "m.relates_to": {
            "rel_type": "m.replace",
            "event_id": event_id,
        },
    }
    resp = await client.room_send(room_id, "m.room.message", payload)
    return str(getattr(resp, "event_id", None) or event_id)


async def _send_text(
    client: Any,
    room_id: str,
    body: str,
    *,
    msgtype: str = "m.text",
    thread_root: str = "",
) -> str:
    content = matrix_message_content(body, msgtype=msgtype)
    content = _with_thread(content, thread_root)
    return await _send_content(client, room_id, content)


def _png_dimensions(image_path: Path) -> tuple[int | None, int | None]:
    try:
        data = image_path.read_bytes()
    except OSError:
        return None, None
    if len(data) < 24 or data[1:4] != b"PNG":
        return None, None
    return int.from_bytes(data[16:20], "big"), int.from_bytes(data[20:24], "big")


def _image_message_content(
    image_path: Path,
    label: str,
    *,
    upload_resp: Any = None,
) -> dict[str, Any] | None:
    if not image_path.exists():
        return None
    mime, _ = mimetypes.guess_type(str(image_path))
    mime = mime or "image/png"
    data = image_path.read_bytes()
    if upload_resp is None:
        return None
    if isinstance(upload_resp, UploadError):
        return None
    w, h = _png_dimensions(image_path)
    info: dict[str, Any] = {"mimetype": mime, "size": len(data)}
    if w and h:
        info["w"] = w
        info["h"] = h
    return {
        "msgtype": "m.image",
        "body": label,
        "url": upload_resp.content_uri,
        "info": info,
    }


async def _upload_image(client: Any, image_path: Path) -> Any:
    mime, _ = mimetypes.guess_type(str(image_path))
    mime = mime or "image/png"
    data = image_path.read_bytes()
    resp, _ = await client.upload(
        lambda *_a, **_k: data,
        content_type=mime,
        filename=image_path.name,
        encrypt=False,
    )
    return resp


async def _send_image(
    client: Any,
    room_id: str,
    image_path: Path,
    *,
    label: str,
    thread_root: str = "",
) -> str:
    if not image_path.exists():
        return ""
    upload_resp = await _upload_image(client, image_path)
    content = _image_message_content(image_path, label, upload_resp=upload_resp)
    if content is None:
        await _send_text(
            client,
            room_id,
            f"(screenshot upload failed: {label})",
            thread_root=thread_root,
        )
        return ""
    content = _with_thread(content, thread_root)
    return await _send_content(client, room_id, content)


async def _replace_image(
    client: Any,
    room_id: str,
    image_path: Path,
    *,
    label: str,
    event_id: str,
    thread_root: str = "",
) -> str:
    if not image_path.exists():
        return event_id
    upload_resp = await _upload_image(client, image_path)
    content = _image_message_content(image_path, label, upload_resp=upload_resp)
    if content is None:
        return event_id
    content = _with_thread(content, thread_root)
    return await _edit_content(client, room_id, event_id, content)


async def _upsert_compare_image(
    client: Any,
    room_id: str,
    cycle_dir: Path,
    thread_data: dict[str, Any],
    *,
    page_slug: str,
    thread_root: str,
    eta_seconds: int | None = None,
    status: str = "",
    implement_rank: int | None = None,
    implement_total: int | None = None,
    improvement_essence: str = "",
    caption: str = "",
    force_new: bool = False,
) -> dict[str, Any]:
    before = before_shot_path(cycle_dir)
    after = after_shot_path(cycle_dir, implement_rank=implement_rank)
    has_after = after.exists()
    essence = (improvement_essence or load_implement_essence(cycle_dir, implement_rank=implement_rank)).strip()
    compare_path = build_compare_image(
        before,
        after if has_after else None,
        eta_seconds=eta_seconds if not has_after else None,
        status=status,
        out_path=compare_output_path(cycle_dir, implement_rank=implement_rank),
    )
    if compare_path is None:
        if before.exists() and not thread_data.get("compare_event_id"):
            event_id = await _send_image(
                client,
                room_id,
                before,
                label=image_label("before", page_slug),
                thread_root=thread_root,
            )
            if event_id:
                thread_data["compare_event_id"] = event_id
        return thread_data

    label = (caption or "").strip()
    if not label:
        label = compare_image_label(
            page_slug,
            has_after=has_after,
            eta_seconds=eta_seconds,
            status=status,
            implement_rank=implement_rank,
            implement_total=implement_total,
            highlighted=has_after and compare_highlights_enabled(),
            improvement_essence=essence,
        )
    compare_events: dict[str, str] = dict(thread_data.get("compare_event_ids") or {})
    rank_key = f"r{implement_rank:02d}" if implement_rank is not None else ""
    compare_event_id = ""
    if rank_key and not force_new:
        compare_event_id = compare_events.get(rank_key, "")
    elif not rank_key and not force_new:
        compare_event_id = str(thread_data.get("compare_event_id") or "")

    if compare_event_id and not force_new:
        new_id = await _replace_image(
            client,
            room_id,
            compare_path,
            label=label,
            event_id=compare_event_id,
            thread_root=thread_root,
        )
        event_id = new_id or compare_event_id
    else:
        event_id = await _send_image(
            client,
            room_id,
            compare_path,
            label=label,
            thread_root=thread_root,
        )
    if event_id:
        if rank_key:
            compare_events[rank_key] = event_id
            thread_data["compare_event_ids"] = compare_events
        thread_data["compare_event_id"] = event_id
    return thread_data


def _parse_optional_int(value: str | int | None) -> int | None:
    if value is None or value == "":
        return None
    try:
        return int(value)
    except (TypeError, ValueError):
        return None


async def _notify_async(
    *,
    event: str,
    cycle_dir: Path,
    consumer_id: str,
    page_slug: str,
    iteration: int,
    page_title: str = "",
    page_path: str = "",
    purpose: str = "",
    campaign_id: str = "",
    status: str = "",
    detail: str = "",
    page_index: int | None = None,
    page_total: int | None = None,
    pages_done: int | None = None,
    cursor_applied: int | None = None,
    cursor_total: int | None = None,
    campaign_dir: Path | None = None,
    implement_rank: int | None = None,
    implement_total: int | None = None,
    improvement_essence: str = "",
    caption: str = "",
    force_new: bool = False,
) -> dict:
    try:
        client, room_id = await _ensure_client()
    except Exception as exc:
        body = f"Matrix notify failed: {exc}"
        print(f"[studio-ux-notify] {body}", file=sys.stderr)
        return {"notified": False, "reason": str(exc)}

    try:
        thread_data = _load_thread_data(cycle_dir)
        thread_root = _load_thread_event(cycle_dir)
        msgtype = "m.notice"
        body = ""
        phase = event
        eta_seconds: int | None = None
        progress_cursor_applied = cursor_applied
        progress_cursor_total = cursor_total

        if event == "progress":
            m = re.match(r"cursor\s+(\d+)\s*/\s*(\d+)", (status or "").strip(), re.I)
            if m:
                progress_cursor_applied = int(m.group(1))
                progress_cursor_total = int(m.group(2))
            eta_seconds = estimate_eta_seconds(
                status,
                cursor_applied=progress_cursor_applied,
                cursor_total=progress_cursor_total,
            )

        if event == "implement-complete":
            if implement_rank is None:
                rank_match = re.match(r"rank\s+(\d+)\s*/\s*(\d+)", (status or "").strip(), re.I)
                if rank_match:
                    implement_rank = int(rank_match.group(1))
                    implement_total = int(rank_match.group(2))
            shot_root = thread_root or str(thread_data.get("event_id") or "")
            thread_data = await _upsert_compare_image(
                client,
                room_id,
                cycle_dir,
                thread_data,
                page_slug=page_slug,
                thread_root=shot_root,
                status=status or "after capture",
                implement_rank=implement_rank,
                implement_total=implement_total,
                improvement_essence=improvement_essence,
                caption=caption,
                force_new=force_new,
            )
            _save_thread_data(cycle_dir, thread_data, also_campaign=False)
            posted_caption = (caption or "").strip()
            if not posted_caption:
                posted_caption = (improvement_essence or load_implement_essence(cycle_dir, implement_rank=implement_rank)).strip()
            if not posted_caption:
                posted_caption = compare_image_label(
                    page_slug,
                    has_after=True,
                    implement_rank=implement_rank,
                    implement_total=implement_total,
                    highlighted=compare_highlights_enabled(),
                )
            rank_event = ""
            if implement_rank is not None:
                rank_event = (thread_data.get("compare_event_ids") or {}).get(f"r{implement_rank:02d}", "")
            return {
                "notified": True,
                "room_id": room_id,
                "event": event,
                "body": posted_caption,
                "event_id": rank_event or thread_data.get("compare_event_id"),
                "thread_root": thread_data.get("event_id"),
                "compare_event_id": rank_event or thread_data.get("compare_event_id"),
            }

        if event in {"cycle-start", "cycle-complete", "progress"}:
            if event == "cycle-start":
                eta_seconds = estimate_eta_seconds("assessing")
            body = build_live_status_message(
                consumer_id=consumer_id,
                page_slug=page_slug,
                iteration=iteration,
                phase=phase,
                cycle_dir=cycle_dir,
                campaign_id=campaign_id,
                page_index=page_index,
                page_total=page_total,
                page_title=page_title,
                page_path=page_path,
                purpose=purpose,
                status=status,
                detail=detail,
                eta_seconds=eta_seconds,
                cursor_applied=progress_cursor_applied if event == "progress" else cursor_applied,
                cursor_total=progress_cursor_total if event == "progress" else cursor_total,
            )
        elif event in {"campaign-start", "campaign-analysis-complete", "campaign-complete"}:
            camp = campaign_dir or cycle_dir
            body = build_campaign_message(
                consumer_id=consumer_id,
                campaign_id=campaign_id or camp.name,
                event=event,
                page_total=page_total or 0,
                pages_done=pages_done or 0,
                status=status,
                campaign_dir=camp,
            )
            if event == "campaign-complete":
                thread_root = ""
                if (camp / THREAD_FILE).exists():
                    try:
                        thread_root = json.loads((camp / THREAD_FILE).read_text(encoding="utf-8")).get(
                            "event_id", ""
                        )
                    except (OSError, json.JSONDecodeError):
                        thread_root = ""
        else:
            body = f"[{consumer_id}] unknown event={event}"

        status_event_id = str(thread_data.get("status_event_id") or "")
        use_thread = thread_root if event != "campaign-start" else ""

        if event in {"cycle-start", "progress", "cycle-complete"} and status_event_id:
            content = matrix_message_content(body, msgtype=msgtype)
            content = _with_thread(content, use_thread)
            event_id = await _edit_content(client, room_id, status_event_id, content)
        else:
            event_id = await _send_text(
                client,
                room_id,
                body,
                msgtype=msgtype,
                thread_root=use_thread,
            )

        if event == "campaign-start" and event_id and campaign_dir is not None:
            (campaign_dir / THREAD_FILE).write_text(
                json.dumps({"event_id": event_id, "campaign_id": campaign_id}, indent=2) + "\n",
                encoding="utf-8",
            )

        if event in {"cycle-start", "progress", "cycle-complete"}:
            if event == "cycle-start":
                thread_data["status_event_id"] = event_id
                root = thread_root or event_id
                thread_data["event_id"] = root
                shot_root = root
            else:
                shot_root = thread_root or str(thread_data.get("event_id") or event_id)
                if status_event_id:
                    thread_data["status_event_id"] = event_id

            compare_status = status or (
                "complete" if event == "cycle-complete" else "before capture"
            )
            if event == "cycle-complete":
                eta_seconds = None
            thread_data = await _upsert_compare_image(
                client,
                room_id,
                cycle_dir,
                thread_data,
                page_slug=page_slug,
                thread_root=shot_root,
                eta_seconds=eta_seconds,
                status=compare_status,
            )
            _save_thread_data(cycle_dir, thread_data, also_campaign=False)

        return {
            "notified": True,
            "room_id": room_id,
            "event": event,
            "body": body,
            "event_id": event_id,
            "thread_root": thread_data.get("event_id") if event in {"cycle-start", "progress", "cycle-complete"} else event_id,
            "status_event_id": thread_data.get("status_event_id"),
            "compare_event_id": thread_data.get("compare_event_id"),
            "eta_seconds": eta_seconds,
        }
    finally:
        await client.close()


def notify_cycle_start(
    *,
    cycle_dir: Path,
    consumer_id: str,
    page_slug: str,
    page_title: str,
    page_path: str,
    purpose: str,
    campaign_id: str,
    page_index: int | None = None,
    page_total: int | None = None,
) -> dict:
    return asyncio.run(
        _notify_async(
            event="cycle-start",
            cycle_dir=cycle_dir,
            consumer_id=consumer_id,
            page_slug=page_slug,
            iteration=1,
            page_title=page_title,
            page_path=page_path,
            purpose=purpose,
            campaign_id=campaign_id,
            page_index=page_index,
            page_total=page_total,
        )
    )


def notify(
    cycle_dir: Path,
    consumer_id: str,
    page_slug: str,
    iteration: int,
    room_id: str = "",
    *,
    campaign_id: str = "",
    page_index: int | None = None,
    page_total: int | None = None,
    cursor_applied: int | None = None,
    cursor_total: int | None = None,
) -> dict:
    if room_id:
        os.environ["FM_STUDIO_UX_MATRIX_ROOM_ID"] = room_id
    return asyncio.run(
        _notify_async(
            event="cycle-complete",
            cycle_dir=cycle_dir,
            consumer_id=consumer_id,
            page_slug=page_slug,
            iteration=iteration,
            campaign_id=campaign_id,
            page_index=page_index,
            page_total=page_total,
            cursor_applied=cursor_applied,
            cursor_total=cursor_total,
        )
    )


def main() -> int:
    ap = argparse.ArgumentParser(description="Studio UX PDCA Matrix notifier")
    ap.add_argument(
        "--event",
        choices=[
            "cycle-start",
            "cycle-complete",
            "progress",
            "implement-complete",
            "campaign-start",
            "campaign-analysis-complete",
            "campaign-complete",
        ],
        default="cycle-complete",
    )
    ap.add_argument("--cycle-dir", type=Path, default=None)
    ap.add_argument("--campaign-dir", type=Path, default=None)
    ap.add_argument("--consumer-id", required=True)
    ap.add_argument("--page-slug", default="")
    ap.add_argument("--iteration", type=int, default=1)
    ap.add_argument("--page-title", default="")
    ap.add_argument("--page-path", default="")
    ap.add_argument("--purpose", default="")
    ap.add_argument("--campaign-id", default="")
    ap.add_argument("--status", default="")
    ap.add_argument("--detail", default="")
    ap.add_argument("--page-index", default="")
    ap.add_argument("--page-total", default="")
    ap.add_argument("--pages-done", default="")
    ap.add_argument("--cursor-applied", default="")
    ap.add_argument("--cursor-total", default="")
    ap.add_argument("--matrix-room-id", default="")
    args = ap.parse_args()
    if args.matrix_room_id:
        os.environ["FM_STUDIO_UX_MATRIX_ROOM_ID"] = args.matrix_room_id

    cycle_dir = args.cycle_dir
    if cycle_dir is None:
        if args.campaign_dir is not None:
            cycle_dir = args.campaign_dir
        else:
            ap.error("--cycle-dir is required unless --campaign-dir is set for campaign events")

    result = asyncio.run(
        _notify_async(
            event=args.event,
            cycle_dir=cycle_dir,
            consumer_id=args.consumer_id,
            page_slug=args.page_slug or "campaign",
            iteration=args.iteration,
            page_title=args.page_title,
            page_path=args.page_path,
            purpose=args.purpose,
            campaign_id=args.campaign_id,
            status=args.status,
            detail=args.detail,
            page_index=_parse_optional_int(args.page_index),
            page_total=_parse_optional_int(args.page_total),
            pages_done=_parse_optional_int(args.pages_done),
            cursor_applied=_parse_optional_int(args.cursor_applied),
            cursor_total=_parse_optional_int(args.cursor_total),
            campaign_dir=args.campaign_dir,
        )
    )
    print(json.dumps(result))
    return 0 if result.get("notified") else 1


if __name__ == "__main__":
    raise SystemExit(main())
