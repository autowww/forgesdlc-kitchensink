"""Before/after screenshot composite for Matrix (diff highlights + per-rank support)."""

from __future__ import annotations

import os
import re
import tempfile
from pathlib import Path
from typing import Any

try:
    from PIL import Image, ImageChops, ImageDraw, ImageFilter
except ImportError:  # pragma: no cover - exercised via fallback tests
    Image = None  # type: ignore
    ImageChops = None  # type: ignore
    ImageDraw = None  # type: ignore
    ImageFilter = None  # type: ignore


PANEL_MAX_WIDTH = int(os.environ.get("STUDIO_UX_MATRIX_PANEL_WIDTH", "1440"))
PANEL_MAX_HEIGHT = int(os.environ.get("STUDIO_UX_MATRIX_PANEL_HEIGHT", "4000"))
DIFF_THRESHOLD = int(os.environ.get("STUDIO_UX_COMPARE_DIFF_THRESHOLD", "32"))
HIGHLIGHT_DILATE = int(os.environ.get("STUDIO_UX_COMPARE_DILATE", "3"))
ANNOTATION_WIDTH = int(os.environ.get("STUDIO_UX_COMPARE_ANNOTATION_WIDTH", "2"))
LABEL_MAX_HEIGHT = int(os.environ.get("STUDIO_UX_COMPARE_LABEL_MAX_HEIGHT", "44"))
REGION_PADDING = int(os.environ.get("STUDIO_UX_COMPARE_REGION_PADDING", "4"))
CROP_TO_CHANGES = os.environ.get("STUDIO_UX_COMPARE_CROP_TO_CHANGES", "0") == "1"
CROP_PADDING = int(os.environ.get("STUDIO_UX_COMPARE_CROP_PADDING", "48"))
MIN_CROP_HEIGHT = int(os.environ.get("STUDIO_UX_COMPARE_MIN_CROP_HEIGHT", "400"))
MIN_CROP_WIDTH = int(os.environ.get("STUDIO_UX_COMPARE_MIN_CROP_WIDTH", "320"))
FOCUS_MAX_HEIGHT = int(os.environ.get("STUDIO_UX_COMPARE_FOCUS_MAX_HEIGHT", "520"))
MAX_HIGHLIGHT_DIFF_RATIO = float(os.environ.get("STUDIO_UX_COMPARE_MAX_HIGHLIGHT_RATIO", "0.30"))
SHALLOW_CROP_ASPECT = float(os.environ.get("STUDIO_UX_COMPARE_SHALLOW_ASPECT", "8.0"))
# viewport = first-screen PNG; full = scroll/full-page capture (default for Element compare)
_COMPARE_SOURCE_DEFAULT = "full"


def compare_source_mode() -> str:
    mode = os.environ.get("STUDIO_UX_MATRIX_COMPARE_SOURCE", _COMPARE_SOURCE_DEFAULT).strip().lower()
    if mode not in {"viewport", "full", "auto"}:
        return _COMPARE_SOURCE_DEFAULT
    return mode


def _pick_compare_file(*, viewport: Path, full: Path) -> Path:
    mode = compare_source_mode()
    if mode == "full":
        return full
    if viewport.is_file() and mode in {"viewport", "auto"}:
        return viewport
    return full


def before_shot_path(cycle_dir: Path) -> Path:
    return _pick_compare_file(
        viewport=cycle_dir / "before-viewport.png",
        full=cycle_dir / "before.png",
    )


def after_shot_path(cycle_dir: Path, *, implement_rank: int | None = None) -> Path:
    if implement_rank is not None:
        ranked_vp = cycle_dir / f"after-r{implement_rank:02d}-viewport.png"
        ranked_full = cycle_dir / f"after-r{implement_rank:02d}.png"
        if ranked_full.is_file():
            return _pick_compare_file(viewport=ranked_vp, full=ranked_full)
    ranked_legacy = cycle_dir / "after.png"
    return _pick_compare_file(
        viewport=cycle_dir / "after-viewport.png",
        full=ranked_legacy,
    )


def compare_highlights_enabled() -> bool:
    return os.environ.get("STUDIO_UX_COMPARE_HIGHLIGHT", "1") == "1"


def estimate_eta_seconds(status: str, *, cursor_applied: int | None = None, cursor_total: int | None = None) -> int | None:
    """Rough ETA until an after screenshot is likely available."""
    status_clean = (status or "").strip().lower()
    per_cursor = int(os.environ.get("STUDIO_UX_CURSOR_ETA_SEC", "180"))
    build_capture = int(os.environ.get("STUDIO_UX_BUILD_ETA_SEC", "120"))
    gpt_sec = int(os.environ.get("STUDIO_UX_GPT_ETA_SEC", "90"))

    m = re.match(r"cursor\s+(\d+)\s*/\s*(\d+)", status_clean)
    if m:
        current = int(m.group(1))
        total = int(m.group(2))
        remaining = max(total - current + 1, 1)
        return remaining * per_cursor + build_capture

    if cursor_total and cursor_applied is not None and cursor_applied < cursor_total:
        remaining = cursor_total - cursor_applied
        return max(remaining, 1) * per_cursor + build_capture

    if "assessing" in status_clean or "chatgpt" in status_clean:
        return gpt_sec
    if "build" in status_clean or "redeploy" in status_clean:
        return build_capture
    if "gating" in status_clean or "score" in status_clean:
        return 60
    if "approval" in status_clean or "approve" in status_clean:
        return 300
    return None


def format_eta(seconds: int | None) -> str:
    if seconds is None or seconds <= 0:
        return "soon"
    if seconds < 60:
        return f"~{seconds}s"
    minutes = max(1, round(seconds / 60))
    return f"~{minutes} min"


def compare_image_label(
    page_slug: str,
    *,
    has_after: bool,
    eta_seconds: int | None = None,
    status: str = "",
    implement_rank: int | None = None,
    implement_total: int | None = None,
    highlighted: bool = False,
    improvement_essence: str = "",
) -> str:
    base = f"Before / After — {page_slug}"
    if implement_rank is not None and implement_total is not None:
        base = f"{base} · {implement_rank}/{implement_total}"
    if has_after:
        if highlighted:
            base = f"{base} · red/green boxes or underlines mark changed areas"
        parts = [base]
        if improvement_essence:
            parts.append(improvement_essence.strip())
        return "\n\n".join(parts)
    eta = format_eta(eta_seconds)
    detail = (status or "Cursor running").strip()
    return f"{base} · after pending ({detail}, ETA {eta})"


def _load_panel(path: Path) -> Any:
    img = Image.open(path).convert("RGB")
    ratio = min(PANEL_MAX_WIDTH / img.width, PANEL_MAX_HEIGHT / img.height, 1.0)
    if ratio < 1.0:
        new_size = (max(1, int(img.width * ratio)), max(1, int(img.height * ratio)))
        img = img.resize(new_size, Image.Resampling.LANCZOS)
    return img


def _align_for_diff(before: Any, after: Any) -> tuple[Any, Any]:
    if before.size != after.size:
        after = after.resize(before.size, Image.Resampling.LANCZOS)
    return before, after


def _change_mask(before: Any, after: Any, *, threshold: int = DIFF_THRESHOLD) -> Any:
    before, after = _align_for_diff(before, after)
    diff = ImageChops.difference(before, after).convert("L")
    mask = diff.point(lambda p: 255 if p > threshold else 0)
    if HIGHLIGHT_DILATE > 1:
        size = max(3, HIGHLIGHT_DILATE | 1)
        mask = mask.filter(ImageFilter.MaxFilter(size))
    return mask


def _mask_changed_ratio(mask: Any) -> float:
    data = mask.getdata()
    total = len(data)
    if total <= 0:
        return 0.0
    changed = sum(1 for px in data if px > 0)
    return changed / total


def _row_profile(mask: Any) -> list[int]:
    width, height = mask.size
    data = mask.getdata()
    rows = [0] * height
    for idx, px in enumerate(data):
        if px > 0:
            rows[idx // width] += 1
    return rows


def _col_profile(mask: Any, y0: int, y1: int) -> list[int]:
    width, height = mask.size
    y0 = max(0, y0)
    y1 = min(height, y1)
    data = mask.getdata()
    cols = [0] * width
    for y in range(y0, y1):
        row_start = y * width
        for x in range(width):
            if data[row_start + x] > 0:
                cols[x] += 1
    return cols


def _contiguous_bands(profile: list[int], *, min_pixels: int = 1) -> list[tuple[int, int, int]]:
    bands: list[tuple[int, int, int]] = []
    start: int | None = None
    total = 0
    for idx, value in enumerate(profile):
        if value >= min_pixels:
            if start is None:
                start = idx
                total = value
            else:
                total += value
        elif start is not None:
            bands.append((start, idx, total))
            start = None
            total = 0
    if start is not None:
        bands.append((start, len(profile), total))
    return bands


def _band_score(start: int, end: int, total: int, *, width: int) -> float:
    height = max(end - start, 1)
    area = max(width * height, 1)
    compactness = total / area
    # Prefer compact, dense bands (header/cell edits) over full-width drift strips.
    height_penalty = 1.0 / (1.0 + max(0, height - FOCUS_MAX_HEIGHT) / 120.0)
    width_penalty = 1.0 / (1.0 + max(0, width - int(width * 0.65)) / max(width * 0.2, 1))
    return compactness * height_penalty * (0.65 + 0.35 * width_penalty)


def _focus_bbox_from_mask(mask: Any) -> tuple[int, int, int, int] | None:
    width, height = mask.size
    rows = _row_profile(mask)
    row_bands = _contiguous_bands(rows, min_pixels=max(1, width // 200))
    if not row_bands:
        return _mask_bbox(mask)

    best_band = max(row_bands, key=lambda band: _band_score(band[0], band[1], band[2], width=width))
    y0, y1, _row_total = best_band
    cols = _col_profile(mask, y0, y1)
    col_bands = _contiguous_bands(cols, min_pixels=max(1, (y1 - y0) // 4))
    if col_bands:
        best_col = max(col_bands, key=lambda band: band[2])
        x0, x1, _col_total = best_col
    else:
        x0, x1 = 0, width

    return (
        max(0, x0 - CROP_PADDING),
        max(0, y0 - CROP_PADDING),
        min(width, x1 + CROP_PADDING),
        min(height, y1 + CROP_PADDING),
    )


def _expand_bbox(
    bbox: tuple[int, int, int, int],
    image_size: tuple[int, int],
    *,
    min_width: int = MIN_CROP_WIDTH,
    min_height: int = MIN_CROP_HEIGHT,
) -> tuple[int, int, int, int]:
    width, height = image_size
    x0, y0, x1, y1 = bbox
    bw = max(x1 - x0, 1)
    bh = max(y1 - y0, 1)

    if bw < min_width:
        cx = (x0 + x1) // 2
        half = min_width // 2
        x0 = max(0, cx - half)
        x1 = min(width, x0 + min_width)
        if x1 - x0 < min_width:
            x0 = max(0, x1 - min_width)

    if bh < min_height:
        cy = (y0 + y1) // 2
        half = min_height // 2
        y0 = max(0, cy - half)
        y1 = min(height, y0 + min_height)
        if y1 - y0 < min_height:
            y0 = max(0, y1 - min_height)

    return (x0, y0, x1, y1)


def _smart_crop_bbox(mask: Any) -> tuple[int, int, int, int] | None:
    """Pick a human-readable crop: densest change band, min height, avoid shallow strips."""
    raw = _mask_bbox(mask)
    if raw is None:
        return None

    focus = _focus_bbox_from_mask(mask) or raw
    x0, y0, x1, y1 = focus
    bw = max(x1 - x0, 1)
    bh = max(y1 - y0, 1)

    # Full-width shallow strip → expand vertically around the band center.
    if bw >= mask.width * 0.7 and bh < MIN_CROP_HEIGHT:
        focus = _expand_bbox(focus, mask.size, min_width=bw, min_height=MIN_CROP_HEIGHT)
    elif bw / bh >= SHALLOW_CROP_ASPECT:
        focus = _expand_bbox(focus, mask.size, min_width=MIN_CROP_WIDTH, min_height=MIN_CROP_HEIGHT)
    else:
        focus = _expand_bbox(focus, mask.size)

    fx0, fy0, fx1, fy1 = focus
    fw = fx1 - fx0
    fh = fy1 - fy0
    if fw * fh >= mask.width * mask.height * 0.85:
        return None
    return focus


def _should_use_focused_highlight(mask: Any) -> bool:
    return _mask_changed_ratio(mask) <= MAX_HIGHLIGHT_DIFF_RATIO


def _focused_highlight_mask(full_mask: Any) -> Any:
    bbox = _focus_bbox_from_mask(full_mask)
    if bbox is None:
        return full_mask
    focused = Image.new("L", full_mask.size, 0)
    x0, y0, x1, y1 = bbox
    region = full_mask.crop((x0, y0, x1, y1))
    focused.paste(region, (x0, y0))
    if HIGHLIGHT_DILATE > 1:
        size = max(3, HIGHLIGHT_DILATE | 1)
        focused = focused.filter(ImageFilter.MaxFilter(size))
    return focused


def _mask_bbox(mask: Any, *, padding: int = CROP_PADDING) -> tuple[int, int, int, int] | None:
    bbox = mask.getbbox()
    if not bbox:
        return None
    x0, y0, x1, y1 = bbox
    return (
        max(0, x0 - padding),
        max(0, y0 - padding),
        min(mask.width, x1 + padding),
        min(mask.height, y1 + padding),
    )


def _is_label_bbox(bbox: tuple[int, int, int, int]) -> bool:
    x0, y0, x1, y1 = bbox
    width = max(x1 - x0, 1)
    height = max(y1 - y0, 1)
    if height > LABEL_MAX_HEIGHT:
        return False
    return width >= height * 1.5


def _regions_from_mask(mask: Any, *, padding: int = REGION_PADDING) -> list[tuple[int, int, int, int]]:
    width, height = mask.size
    rows = _row_profile(mask)
    row_bands = _contiguous_bands(rows, min_pixels=max(1, width // 300))
    regions: list[tuple[int, int, int, int]] = []
    for y0, y1, _total in row_bands:
        if y1 - y0 < 2:
            continue
        cols = _col_profile(mask, y0, y1)
        col_bands = _contiguous_bands(cols, min_pixels=max(1, max(y1 - y0, 1) // 2))
        for x0, x1, _col_total in col_bands:
            regions.append(
                (
                    max(0, x0 - padding),
                    max(0, y0 - padding),
                    min(width, x1 + padding),
                    min(height, y1 + padding),
                )
            )
    if regions:
        return regions
    bbox = _mask_bbox(mask, padding=padding)
    return [bbox] if bbox else []


def _draw_change_annotations(
    base: Any,
    mask: Any,
    rgb: tuple[int, int, int],
    *,
    line_width: int = ANNOTATION_WIDTH,
) -> Any:
    img = base.copy()
    draw = ImageDraw.Draw(img)
    for bbox in _regions_from_mask(mask):
        x0, y0, x1, y1 = bbox
        if _is_label_bbox(bbox):
            y_line = min(y1 + 1, img.height - 1)
            draw.line([(x0, y_line), (x1, y_line)], fill=rgb, width=line_width)
        else:
            draw.rectangle((x0, y0, x1, y1), outline=rgb, width=line_width)
    return img


def _highlight_panels(
    before: Any,
    after: Any,
    *,
    mask: Any | None = None,
) -> tuple[Any, Any, Any]:
    before, after = _align_for_diff(before, after)
    full_mask = mask or _change_mask(before, after)
    annotation_mask = full_mask if _should_use_focused_highlight(full_mask) else _focused_highlight_mask(full_mask)
    before_h = _draw_change_annotations(before, annotation_mask, (220, 55, 55))
    after_h = _draw_change_annotations(after, annotation_mask, (55, 200, 95))
    return before_h, after_h, full_mask


def _compare_legend(*, focused_highlight: bool, cropped: bool) -> str:
    if focused_highlight:
        base = "Changes: red box/underline (before) · green box/underline (after)"
    else:
        base = "Wide drift — annotations limited to focus region · box/underline markers"
    if cropped:
        return f"{base} · cropped to focus"
    return base


def _placeholder_panel(from_img: Any, *, eta_seconds: int | None, status: str) -> Any:
    panel = from_img.copy()
    blurred = panel.filter(ImageFilter.GaussianBlur(radius=14))
    overlay = Image.new("RGBA", blurred.size, (10, 14, 23, 0))
    draw = ImageDraw.Draw(overlay)
    draw.rectangle((0, 0, blurred.width, blurred.height), fill=(10, 14, 23, 140))
    blurred = Image.alpha_composite(blurred.convert("RGBA"), overlay).convert("RGB")

    draw = ImageDraw.Draw(blurred)
    eta = format_eta(eta_seconds)
    lines = ["After — pending", f"ETA {eta}", (status or "Cursor agent running")[:48]]
    y = max(12, blurred.height // 2 - 36)
    for line in lines:
        draw.text((16, y), line, fill=(245, 245, 250))
        y += 22
    return blurred


def _stack_panels(
    before: Any,
    after: Any,
    *,
    before_label: str = "Before",
    after_label: str = "After",
    legend: str = "",
) -> Any:
    height = max(before.height, after.height)
    left = Image.new("RGB", (before.width, height), (18, 22, 32))
    left.paste(before, (0, (height - before.height) // 2))
    right = Image.new("RGB", (after.width, height), (18, 22, 32))
    right.paste(after, (0, (height - after.height) // 2))
    composite = Image.new("RGB", (left.width + right.width + 2, height), (40, 48, 64))
    composite.paste(left, (0, 0))
    composite.paste(right, (left.width + 2, 0))
    draw = ImageDraw.Draw(composite)
    draw.text((8, 8), before_label, fill=(235, 120, 120))
    draw.text((left.width + 10, 8), after_label, fill=(120, 220, 150))
    if legend:
        draw.text((8, height - 22), legend[: left.width + right.width - 16], fill=(200, 210, 225))
    return composite


def build_compare_image(
    before_path: Path,
    after_path: Path | None = None,
    *,
    eta_seconds: int | None = None,
    status: str = "",
    out_path: Path | None = None,
    highlight_changes: bool | None = None,
) -> Path | None:
    """Side-by-side before|after PNG with box/underline change annotations (no fill markers)."""
    if Image is None:
        import sys

        print(
            "[studio-ux-pdca] Pillow not installed — cannot build compare image "
            "(pip install Pillow in NOTIFY_PYTHON venv)",
            file=sys.stderr,
        )
        return None
    if not before_path.exists():
        return None

    highlight = compare_highlights_enabled() if highlight_changes is None else highlight_changes
    before = _load_panel(before_path)
    if after_path and after_path.exists():
        after = _load_panel(after_path)
        before_panel, after_panel = _align_for_diff(before, after)
        legend = ""
        if highlight:
            full_mask = _change_mask(before_panel, after_panel)
            focused_highlight = _should_use_focused_highlight(full_mask)
            before_panel, after_panel, full_mask = _highlight_panels(
                before_panel,
                after_panel,
                mask=full_mask,
            )
            cropped = False
            if CROP_TO_CHANGES:
                crop = _smart_crop_bbox(full_mask)
                if crop:
                    before_panel = before_panel.crop(crop)
                    after_panel = after_panel.crop(crop)
                    cropped = True
            legend = _compare_legend(focused_highlight=focused_highlight, cropped=cropped)
        elif CROP_TO_CHANGES:
            crop = _smart_crop_bbox(_change_mask(before_panel, after_panel))
            if crop:
                before_panel = before_panel.crop(crop)
                after_panel = after_panel.crop(crop)
        composite = _stack_panels(
            before_panel,
            after_panel,
            before_label="Before",
            after_label="After",
            legend=legend,
        )
    else:
        placeholder = _placeholder_panel(before, eta_seconds=eta_seconds, status=status)
        composite = _stack_panels(
            before,
            placeholder,
            before_label="Before",
            after_label="After (pending)",
        )

    target = out_path or Path(tempfile.gettempdir()) / f"studio-ux-compare-{os.getpid()}.png"
    target.parent.mkdir(parents=True, exist_ok=True)
    composite.save(target, format="PNG", optimize=True)
    return target


def compare_output_path(cycle_dir: Path, *, implement_rank: int | None = None) -> Path:
    if implement_rank is not None:
        return cycle_dir / f"matrix-compare-r{implement_rank:02d}.png"
    return cycle_dir / "matrix-compare.png"
