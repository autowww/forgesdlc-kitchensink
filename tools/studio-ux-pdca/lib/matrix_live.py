"""Whether Studio UX can post live Matrix / Element messages."""

from __future__ import annotations

import os


def matrix_live_configured() -> bool:
    """True when notify-matrix can authenticate (token or password login)."""
    if os.environ.get("MATRIX_ACCESS_TOKEN", "").strip():
        return True
    user = os.environ.get("MATRIX_USER", "").strip()
    password = os.environ.get("MATRIX_PASSWORD", "").strip()
    return bool(user and password)
