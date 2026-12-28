#!/usr/bin/env python3
"""Tests for studio health helper."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path
from unittest.mock import patch

LIB_DIR = Path(__file__).resolve().parent
if str(LIB_DIR) not in sys.path:
    sys.path.insert(0, str(LIB_DIR))

from studio_health import ensure_studio_healthy, studio_health_ok  # noqa: E402


class StudioHealthTests(unittest.TestCase):
    def test_studio_health_ok_false_on_connection_error(self) -> None:
        self.assertFalse(studio_health_ok("http://127.0.0.1:1"))

    @patch("studio_health.studio_health_ok", side_effect=[False, True])
    @patch("studio_health._run_consumer_hook", return_value={"ok": True, "studio_healthy": True})
    def test_ensure_uses_consumer_hook(self, _hook, _health) -> None:
        repo = Path("/tmp/fake-repo")
        self.assertTrue(ensure_studio_healthy(repo_root=repo, base_url="http://127.0.0.1:9792", wait_attempts=1))


if __name__ == "__main__":
    raise SystemExit(unittest.main())
