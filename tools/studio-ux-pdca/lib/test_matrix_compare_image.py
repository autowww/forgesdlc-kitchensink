#!/usr/bin/env python3
"""Tests for before/after Matrix compare images."""

from __future__ import annotations

import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

LIB_DIR = Path(__file__).resolve().parent
if str(LIB_DIR) not in sys.path:
    sys.path.insert(0, str(LIB_DIR))

from matrix_compare_image import (  # noqa: E402
    MIN_CROP_HEIGHT,
    _change_mask,
    _draw_change_annotations,
    _focused_highlight_mask,
    _is_label_bbox,
    _mask_changed_ratio,
    _should_use_focused_highlight,
    _smart_crop_bbox,
    after_shot_path,
    before_shot_path,
    build_compare_image,
    compare_image_label,
    compare_output_path,
    compare_source_mode,
    estimate_eta_seconds,
    format_eta,
)


class MatrixCompareImageTests(unittest.TestCase):
    def test_estimate_eta_for_cursor_progress(self) -> None:
        eta = estimate_eta_seconds("cursor 2/5")
        self.assertGreater(eta or 0, 0)

    def test_format_eta(self) -> None:
        self.assertEqual(format_eta(45), "~45s")
        self.assertEqual(format_eta(120), "~2 min")

    def test_compare_label_pending(self) -> None:
        label = compare_image_label("graph-default", has_after=False, eta_seconds=180, status="cursor 1/3")
        self.assertIn("pending", label.lower())
        self.assertIn("graph-default", label)

    def test_compare_label_highlighted_rank(self) -> None:
        label = compare_image_label(
            "tickers",
            has_after=True,
            implement_rank=1,
            implement_total=2,
            highlighted=True,
            improvement_essence="**Improvement:** Rename column",
        )
        self.assertIn("1/2", label)
        self.assertIn("boxes or underlines", label)
        self.assertIn("**Improvement:** Rename column", label)

    def test_after_shot_path_prefers_rank_file(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            cycle = Path(tmp)
            ranked = cycle / "after-r01.png"
            ranked.write_bytes(b"png")
            (cycle / "after.png").write_bytes(b"other")
            self.assertEqual(after_shot_path(cycle, implement_rank=1), ranked)

    def test_compare_output_path_ranked(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = compare_output_path(Path(tmp), implement_rank=2)
            self.assertEqual(path.name, "matrix-compare-r02.png")

    def test_before_shot_prefers_full_by_default(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "before.png").write_bytes(b"x")
            (root / "before-viewport.png").write_bytes(b"y")
            self.assertEqual(before_shot_path(root).name, "before.png")

    def test_after_shot_ranked_full_by_default(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "after-r01.png").write_bytes(b"x")
            (root / "after-r01-viewport.png").write_bytes(b"y")
            self.assertEqual(after_shot_path(root, implement_rank=1).name, "after-r01.png")

    def test_before_shot_prefers_viewport_when_configured(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "before.png").write_bytes(b"x")
            (root / "before-viewport.png").write_bytes(b"y")
            with mock.patch.dict(os.environ, {"STUDIO_UX_MATRIX_COMPARE_SOURCE": "viewport"}):
                self.assertEqual(before_shot_path(root).name, "before-viewport.png")

    def test_after_shot_ranked_viewport_when_configured(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "after-r01.png").write_bytes(b"x")
            (root / "after-r01-viewport.png").write_bytes(b"y")
            with mock.patch.dict(os.environ, {"STUDIO_UX_MATRIX_COMPARE_SOURCE": "viewport"}):
                self.assertEqual(after_shot_path(root, implement_rank=1).name, "after-r01-viewport.png")

    def test_compare_source_mode_invalid_falls_back(self) -> None:
        with mock.patch.dict(os.environ, {"STUDIO_UX_MATRIX_COMPARE_SOURCE": "bogus"}):
            self.assertEqual(compare_source_mode(), "full")

    def test_build_compare_with_placeholder(self) -> None:
        try:
            from PIL import Image
        except ImportError:
            self.skipTest("Pillow not installed")

        with tempfile.TemporaryDirectory() as tmp:
            before = Path(tmp) / "before.png"
            Image.new("RGB", (200, 100), color=(30, 40, 50)).save(before)
            out = build_compare_image(
                before,
                None,
                eta_seconds=120,
                status="cursor 1/2",
                out_path=Path(tmp) / "compare.png",
            )
            self.assertIsNotNone(out)
            self.assertTrue(out.exists())
            with Image.open(out) as composite:
                with Image.open(before) as before_img:
                    self.assertGreater(composite.width, before_img.width)

    def test_build_compare_highlights_changed_pixels(self) -> None:
        try:
            from PIL import Image
        except ImportError:
            self.skipTest("Pillow not installed")

        with tempfile.TemporaryDirectory() as tmp:
            before = Image.new("RGB", (120, 80), color=(240, 240, 240))
            after = Image.new("RGB", (120, 80), color=(240, 240, 240))
            for x in range(20, 60):
                for y in range(20, 50):
                    after.putpixel((x, y), (20, 180, 60))
            before_path = Path(tmp) / "before.png"
            after_path = Path(tmp) / "after.png"
            before.save(before_path)
            after.save(after_path)

            plain = build_compare_image(
                before_path,
                after_path,
                out_path=Path(tmp) / "plain.png",
                highlight_changes=False,
            )
            highlighted = build_compare_image(
                before_path,
                after_path,
                out_path=Path(tmp) / "highlight.png",
                highlight_changes=True,
            )
            self.assertIsNotNone(plain)
            self.assertIsNotNone(highlighted)
            with Image.open(plain) as plain_img, Image.open(highlighted) as hi_img:
                self.assertNotEqual(list(plain_img.getdata()), list(hi_img.getdata()))

            mask = _change_mask(before, after)
            changed = sum(1 for px in mask.getdata() if px > 0)
            self.assertGreater(changed, 0)

    def test_smart_crop_enforces_min_height(self) -> None:
        try:
            from PIL import Image, ImageDraw
        except ImportError:
            self.skipTest("Pillow not installed")

        mask = Image.new("L", (900, 900), 0)
        draw = ImageDraw.Draw(mask)
        draw.rectangle((40, 420, 860, 460), fill=255)
        crop = _smart_crop_bbox(mask)
        self.assertIsNotNone(crop)
        assert crop is not None
        self.assertGreaterEqual(crop[3] - crop[1], MIN_CROP_HEIGHT)

    def test_focused_highlight_when_diff_is_noisy(self) -> None:
        try:
            from PIL import Image, ImageDraw
        except ImportError:
            self.skipTest("Pillow not installed")

        mask = Image.new("L", (200, 200), 0)
        draw = ImageDraw.Draw(mask)
        draw.rectangle((70, 85, 130, 115), fill=255)
        for y in range(200):
            for x in range(0, 200, 3):
                draw.point((x, y), fill=255)
        self.assertFalse(_should_use_focused_highlight(mask))
        focused = _focused_highlight_mask(mask)
        self.assertLess(_mask_changed_ratio(focused), _mask_changed_ratio(mask))

    def test_label_bbox_heuristic(self) -> None:
        self.assertTrue(_is_label_bbox((10, 20, 180, 42)))
        self.assertFalse(_is_label_bbox((10, 20, 180, 120)))

    def test_draw_change_annotations_keeps_background_readable(self) -> None:
        try:
            from PIL import Image, ImageDraw
        except ImportError:
            self.skipTest("Pillow not installed")

        base = Image.new("RGB", (200, 80), color=(245, 245, 245))
        mask = Image.new("L", base.size, 0)
        draw = ImageDraw.Draw(mask)
        draw.rectangle((20, 24, 140, 44), fill=255)
        annotated = _draw_change_annotations(base, mask, (220, 55, 55))
        center_before = base.getpixel((80, 34))
        center_after = annotated.getpixel((80, 34))
        self.assertEqual(center_before, center_after)

    def test_build_compare_noisy_page_uses_readable_height(self) -> None:
        try:
            from PIL import Image
        except ImportError:
            self.skipTest("Pillow not installed")

        with tempfile.TemporaryDirectory() as tmp:
            before = Image.new("RGB", (640, 640), color=(245, 245, 245))
            after = before.copy()
            for y in range(280, 320):
                for x in range(220, 420):
                    after.putpixel((x, y), (30, 120, 200))
            for y in range(0, 640):
                after.putpixel((10, y), (200, 200, 200))
            before_path = Path(tmp) / "before.png"
            after_path = Path(tmp) / "after.png"
            before.save(before_path)
            after.save(after_path)

            out = build_compare_image(
                before_path,
                after_path,
                out_path=Path(tmp) / "compare.png",
                highlight_changes=True,
            )
            self.assertIsNotNone(out)
            with Image.open(out) as composite:
                # Full-page compare (default): height matches panel, not cropped band.
                self.assertGreaterEqual(composite.height, before.height // 2)


if __name__ == "__main__":
    raise SystemExit(unittest.main())
