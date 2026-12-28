"""Generate showcase/pptx/*.pptx from committed interface KSUX seeds."""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
INTERFACES = REPO_ROOT / "docs" / "design" / "pptx-ux-bridge" / "interfaces"
OUT_DIR = REPO_ROOT / "showcase" / "pptx"
GENERATE = REPO_ROOT / "tools" / "pptx-ux-bridge" / "harness" / "python" / "generate_pptx.py"
FROM_IF = REPO_ROOT / "tools" / "pptx-ux-bridge" / "harness" / "python" / "from_interface.py"
PYTHON_DIR = GENERATE.parent


def _python() -> str:
    sys.path.insert(0, str(PYTHON_DIR))
    from resolve_python import resolve_pptx_python  # noqa: WPS433

    return resolve_pptx_python(REPO_ROOT)


def ensure_interface_ksux(hash_code: str, dest: Path) -> Path:
    if dest.is_file():
        return dest
    dest.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(
        [_python(), str(FROM_IF), "--hash", hash_code, "--out", str(dest)],
        check=True,
        cwd=str(PYTHON_DIR),
    )
    return dest


def write_decks() -> int:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    py = _python()
    count = 0
    if INTERFACES.is_dir():
        for ksux in sorted(INTERFACES.glob("*.ksux.json")):
            stem = ksux.stem.removesuffix(".ksux") if ksux.stem.endswith(".ksux") else ksux.stem
            out = OUT_DIR / f"{stem}.pptx"
            extras = ksux.parent / f"{stem}.extras.json"
            cmd = [py, str(GENERATE), str(ksux), "--out", str(out)]
            if extras.is_file():
                cmd.extend(["--extras-json", str(extras)])
            subprocess.run(
                cmd,
                check=True,
                cwd=str(GENERATE.parent),
            )
            count += 1
            print(f"  ✓ pptx/{out.name}")
    return count


def main() -> None:
    print("[showcase] Generating PPTX UX bridge decks…")
    n = write_decks()
    print(f"[showcase] {n} PPTX deck(s) in {OUT_DIR}/")


if __name__ == "__main__":
    main()
