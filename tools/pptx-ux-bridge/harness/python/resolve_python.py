"""Resolve Python interpreter for python-pptx scripts."""
from __future__ import annotations

import os
import sys
from pathlib import Path

from interface_reader import find_repo_root


def resolve_pptx_python(repo_root: Path | None = None) -> str:
    if os.environ.get("PYTHON"):
        return os.environ["PYTHON"]
    root = repo_root or find_repo_root()
    venv_py = root / ".venv" / "bin" / "python3"
    if venv_py.is_file() and os.access(venv_py, os.X_OK):
        return str(venv_py)
    return sys.executable
