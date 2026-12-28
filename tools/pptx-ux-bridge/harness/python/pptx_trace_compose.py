"""Compose PPTX wireframe slides from traced DOM viewport layouts (no embedded images)."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from pptx.enum.text import PP_ALIGN
from pptx.util import Inches, Pt

from pptx_primitives import SLIDE_H, SLIDE_W, _rect, _round, _text, hash_chip, ksux_shape_name
from pptx_screenshot_compose import CaptureResolve, ScreenshotPack
from pptx_themes import active_theme, theme_for_deck

HEADER_H = Inches(0.52)
CONTENT_TOP = HEADER_H
CONTENT_H = SLIDE_H - HEADER_H - Inches(0.08)
CONTENT_LEFT = Inches(0.08)
CONTENT_W = SLIDE_W - Inches(0.16)

HASH_ROLE = {
    "San": "navigation",
    "Svc": "filter",
    "Fsb": "status",
    "Dtb": "data-table",
    "Cap": "screen-title",
    "Frh": "screen-title",
    "Foi": "inspector",
    "Fwm": "metric",
    "Fms": "content",
}


def _role_for_frame(frame: dict[str, Any]) -> str:
    hash_code = frame.get("hash")
    ks_type = (frame.get("ksType") or "").strip()
    if hash_code and hash_code in HASH_ROLE:
        return HASH_ROLE[hash_code]
    if ks_type and ks_type in HASH_ROLE:
        return HASH_ROLE[ks_type]
    if ks_type:
        return ks_type.lower()
    role = (frame.get("role") or "region").lower()
    if role in {"navigation", "tablist", "table", "main", "banner", "toolbar"}:
        mapping = {
            "navigation": "navigation",
            "tablist": "filter",
            "table": "data-table",
            "main": "content",
            "banner": "status",
            "toolbar": "filter",
        }
        return mapping.get(role, "region")
    hash_code = frame.get("hash")
    if hash_code:
        return HASH_ROLE.get(hash_code, "region")
    return "region"


def _element_id(frame: dict[str, Any], index: int, screen_id: str) -> str:
    if frame.get("testid"):
        return str(frame["testid"]).replace("/", "-")[:48]
    if frame.get("ksName"):
        return str(frame["ksName"]).replace(" ", "-")[:48]
    if frame.get("hash"):
        return f"{frame['hash'].lower()}-{index}"
    return f"{screen_id}-frame-{index}"


def _fill_for_role(role: str):
    t = active_theme()
    if role == "navigation":
        return t.topbar
    if role in {"filter", "status"}:
        return t.panel2
    if role == "data-table":
        return t.panel
    if role == "inspector":
        return t.panel3
    return t.panel2


def load_layout(path: Path) -> dict[str, Any] | None:
    if not path.is_file():
        return None
    return json.loads(path.read_text(encoding="utf-8"))


def resolve_layout_path(pack: ScreenshotPack, resolved: CaptureResolve) -> Path | None:
    packs = pack.map_doc.get("packs") or {}
    spec = packs.get(resolved.pack) or {"subdir": ""}
    subdir = Path(str(spec.get("subdir") or ""))
    candidates = [
        pack.root / subdir / "pages" / resolved.slug / "layout.json",
        pack.root / "pages" / resolved.slug / "layout.json",
        pack.root / subdir / f"{resolved.slug}-layout.json",
        pack.root / f"{resolved.slug}-layout.json",
    ]
    for path in candidates:
        if path.is_file():
            return path
    return None


def layout_coverage_row(pack: ScreenshotPack, screen_id: str) -> dict[str, Any]:
    resolved = pack.resolve(screen_id)
    layout_path = resolve_layout_path(pack, resolved)
    layout = load_layout(layout_path) if layout_path else None
    return {
        "screenId": screen_id,
        "slug": resolved.slug,
        "pack": resolved.pack,
        "route": resolved.route,
        "layout": str(layout_path) if layout_path else None,
        "frames": len((layout or {}).get("frames") or []),
        "ready": layout_path is not None,
    }


def compose_trace_slide(
    slide,
    layout: dict[str, Any],
    screen: dict[str, Any],
    deck: dict[str, Any],
    *,
    route: str | None = None,
) -> int:
    """Draw traced rectangles/labels scaled from viewport coordinates."""
    theme_for_deck(deck)
    t = active_theme()
    screen_id = str(screen.get("id") or "screen")
    title = screen.get("title") or screen_id
    route_text = route or layout.get("path") or ""

    header = _rect(slide, Inches(0), Inches(0), SLIDE_W, HEADER_H, fill=t.topbar, line=t.border)
    header.name = ksux_shape_name("screen-title", f"{screen_id}-header")
    _text(slide, title, Inches(0.35), Inches(0.1), Inches(5.5), Inches(0.28), size=16, color=t.text, bold=True)
    if route_text:
        _text(
            slide,
            route_text,
            Inches(0.35),
            Inches(0.32),
            Inches(8.0),
            Inches(0.18),
            size=9,
            color=t.muted,
        )
    _text(
        slide,
        "DOM trace · frames/labels",
        SLIDE_W - Inches(3.2),
        Inches(0.16),
        Inches(2.9),
        Inches(0.22),
        size=9,
        color=t.muted2,
        align=PP_ALIGN.RIGHT,
    )

    viewport = layout.get("viewport") or {"width": 1440, "height": 900}
    vw = max(int(viewport.get("width") or 1440), 1)
    vh = max(int(viewport.get("height") or 900), 1)
    sx = float(CONTENT_W) / vw
    sy = float(CONTENT_H) / vh

    root = _rect(
        slide,
        CONTENT_LEFT,
        CONTENT_TOP,
        CONTENT_W,
        CONTENT_H,
        fill=t.bg,
        line=t.border2,
    )
    root.name = ksux_shape_name("content", f"{screen_id}-viewport")

    drawn = 0
    frames = list(reversed(layout.get("frames") or []))
    for index, frame in enumerate(frames):
        role = _role_for_frame(frame)
        element_id = _element_id(frame, index, screen_id)
        left = CONTENT_LEFT + int(float(frame.get("x", 0)) * sx)
        top = CONTENT_TOP + int(float(frame.get("y", 0)) * sy)
        width = max(int(float(frame.get("w", 0)) * sx), int(Inches(0.08)))
        height = max(int(float(frame.get("h", 0)) * sy), int(Inches(0.06)))
        if left + width > int(CONTENT_LEFT + CONTENT_W):
            width = int(CONTENT_LEFT + CONTENT_W) - left
        if top + height > int(CONTENT_TOP + CONTENT_H):
            height = int(CONTENT_TOP + CONTENT_H) - top
        if width <= 0 or height <= 0:
            continue

        box = _round(slide, left, top, width, height, fill=_fill_for_role(role), line=t.border)
        box.name = ksux_shape_name(role, element_id)

        hash_code = frame.get("hash")
        if hash_code and height > int(Inches(0.18)):
            hash_chip(slide, hash_code, left=left + Inches(0.04), top=top + Inches(0.04))

        label = (frame.get("text") or frame.get("ksName") or frame.get("testid") or role).strip()
        if label and height > int(Inches(0.14)) and width > int(Inches(0.35)):
            label_size = 8 if height < int(Inches(0.22)) else 9
            label_top = top + (Inches(0.16) if hash_code else Inches(0.04))
            _text(
                slide,
                label[:64],
                left + Inches(0.08),
                label_top,
                width - Inches(0.12),
                min(height - Inches(0.08), Inches(0.28)),
                size=label_size,
                color=t.text2,
            )

        drawn += 1

    return drawn
