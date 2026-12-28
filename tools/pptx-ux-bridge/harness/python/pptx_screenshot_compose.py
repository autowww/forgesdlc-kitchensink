"""Compose PPTX slides from Studio UX screenshot packs (capture lane)."""
from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from pptx.util import Inches
from pptx.dml.color import RGBColor

from pptx_primitives import _rect, _text, ksux_shape_name

CAPTION_FILL = RGBColor(0xF4, 0xF6, 0xF8)
CAPTION_LINE = RGBColor(0xD0, 0xD7, 0xDE)
CAPTION_TEXT = RGBColor(0x33, 0x33, 0x33)


SLIDE_W = Inches(13.333)
SLIDE_H = Inches(7.5)
CAPTION_H = Inches(0.45)


@dataclass
class CaptureResolve:
    screen_id: str
    slug: str
    pack: str
    image_kind: str
    png_path: Path | None
    route: str | None = None


@dataclass
class ScreenshotPack:
    root: Path
    map_doc: dict[str, Any]
    _indexes: dict[str, dict[str, Any]] = field(default_factory=dict)

    def _load_index(self, pack_key: str) -> dict[str, Any]:
        if pack_key in self._indexes:
            return self._indexes[pack_key]
        packs = self.map_doc.get("packs") or {}
        spec = packs.get(pack_key) or {"index": "index.json", "subdir": ""}
        index_path = self.root / str(spec.get("index") or "index.json")
        if not index_path.is_file():
            self._indexes[pack_key] = {"pages": []}
            return self._indexes[pack_key]
        self._indexes[pack_key] = json.loads(index_path.read_text(encoding="utf-8"))
        return self._indexes[pack_key]

    def resolve(self, screen_id: str) -> CaptureResolve:
        screens = self.map_doc.get("screens") or {}
        entry = screens.get(screen_id) or {}
        pack_key = entry.get("pack") or "main"
        slug = entry.get("slug") or screen_id
        image_kind = entry.get("image") or self.map_doc.get("defaultImage") or "viewport"
        packs = self.map_doc.get("packs") or {}
        spec = packs.get(pack_key) or {"subdir": ""}
        subdir = Path(str(spec.get("subdir") or ""))
        index = self._load_index(pack_key)
        page_meta = next((p for p in index.get("pages") or [] if p.get("slug") == slug), None)
        png_name = None
        if page_meta:
            if image_kind == "full":
                png_name = page_meta.get("full_png")
            else:
                png_name = page_meta.get("viewport_png")
        if not png_name:
            suffix = "full" if image_kind == "full" else "viewport"
            png_name = f"{slug}-{suffix}.png"
        png_path = self.root / subdir / png_name
        if not png_path.is_file():
            png_path = None
        return CaptureResolve(
            screen_id=screen_id,
            slug=slug,
            pack=pack_key,
            image_kind=image_kind,
            png_path=png_path,
            route=(page_meta or {}).get("path"),
        )


def load_screenshot_pack(pack_dir: Path, map_path: Path) -> ScreenshotPack:
    map_doc = json.loads(map_path.read_text(encoding="utf-8"))
    return ScreenshotPack(root=pack_dir.resolve(), map_doc=map_doc)


def coverage_report(pack: ScreenshotPack, screen_ids: list[str]) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for screen_id in screen_ids:
        resolved = pack.resolve(screen_id)
        rows.append(
            {
                "screenId": screen_id,
                "slug": resolved.slug,
                "pack": resolved.pack,
                "image": resolved.image_kind,
                "route": resolved.route,
                "png": str(resolved.png_path) if resolved.png_path else None,
                "ready": resolved.png_path is not None,
            }
        )
    return rows


def compose_capture_slide(
    slide,
    png_path: Path,
    screen: dict[str, Any],
    *,
    route: str | None = None,
) -> None:
    """Place a viewport capture with a thin KSUX caption strip."""
    content_h = SLIDE_H - CAPTION_H
    pic = slide.shapes.add_picture(str(png_path), Inches(0), Inches(0), height=int(content_h))
    pic.name = f"KSUX::capture::{screen.get('id', 'screen')}"
    if pic.width < int(SLIDE_W):
        pic.left = int((int(SLIDE_W) - pic.width) / 2)

    bar = _rect(
        slide,
        Inches(0),
        SLIDE_H - CAPTION_H,
        SLIDE_W,
        CAPTION_H,
        fill=CAPTION_FILL,
        line=CAPTION_LINE,
    )
    bar.name = ksux_shape_name("capture-meta", str(screen.get("id", "screen")))
    title = screen.get("title") or screen.get("id") or "Screen"
    route_text = route or ""
    caption = f"{title}  ·  CAPTURE viewport"
    if route_text:
        caption += f"  ·  {route_text}"
    cap = _text(
        slide,
        caption,
        Inches(0.25),
        SLIDE_H - CAPTION_H + Inches(0.08),
        SLIDE_W - Inches(0.5),
        CAPTION_H - Inches(0.12),
        size=11,
        color=CAPTION_TEXT,
    )
    cap.name = ksux_shape_name("capture-caption", str(screen.get("id", "screen")))
