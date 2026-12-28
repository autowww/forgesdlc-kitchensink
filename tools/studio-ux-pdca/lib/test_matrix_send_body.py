#!/usr/bin/env python3
"""Tests for Matrix send helpers (implement-done bundle)."""

from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

LIB_DIR = Path(__file__).resolve().parent
if str(LIB_DIR) not in sys.path:
    sys.path.insert(0, str(LIB_DIR))

from matrix_send_body import notify_implement_done_with_compare  # noqa: E402


class MatrixSendBodyTests(unittest.TestCase):
    def test_implement_done_prefers_image_caption_over_text(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            cycle = Path(tmp)
            with mock.patch(
                "matrix_send_body.notify_implement_compare_image",
                return_value={"notified": True, "compare_event_id": "$evt"},
            ) as compare_mock, mock.patch(
                "matrix_send_body.notify_implement_event",
            ) as text_mock:
                result = notify_implement_done_with_compare(
                    cycle,
                    consumer_id="forge-market",
                    page_slug="tickers",
                    campaign_id="camp-1",
                    iteration=1,
                    paper=False,
                    rank=1,
                    total=1,
                    done_body="text body",
                    image_caption="caption body",
                    improvement_essence="essence",
                )
            compare_mock.assert_called_once()
            self.assertTrue(compare_mock.call_args.kwargs["force_new"])
            self.assertEqual(compare_mock.call_args.kwargs["caption"], "caption body")
            text_mock.assert_not_called()
            self.assertEqual(result["delivery"], "image+caption")
            self.assertFalse(result["fallback_text"])

    def test_implement_done_falls_back_to_text_when_image_fails(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            cycle = Path(tmp)
            with mock.patch(
                "matrix_send_body.notify_implement_compare_image",
                return_value={"notified": False, "reason": "upload failed"},
            ), mock.patch(
                "matrix_send_body.notify_implement_event",
                return_value={"notified": True},
            ) as text_mock:
                result = notify_implement_done_with_compare(
                    cycle,
                    consumer_id="forge-market",
                    page_slug="tickers",
                    campaign_id="camp-1",
                    iteration=1,
                    paper=False,
                    rank=1,
                    total=1,
                    done_body="text body",
                    image_caption="caption body",
                )
            text_mock.assert_called_once()
            self.assertEqual(text_mock.call_args.kwargs["body"], "text body")
            self.assertEqual(result["delivery"], "text-fallback")
            self.assertTrue(result["fallback_text"])


if __name__ == "__main__":
    raise SystemExit(unittest.main())
