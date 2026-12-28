"""Build KSUX (+ optional PPTX) from a KS visual hash."""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path
from typing import Any

from interface_reader import find_repo_root, read_interface
from resolve_python import resolve_pptx_python


def build_ksux(hash_code: str, repo_root: Path | None = None) -> tuple[dict[str, Any], dict[str, Any]]:
    root = repo_root or find_repo_root()
    info = read_interface(hash_code, root)
    entry = info["entry"]
    slug = info["slug"]
    deck_id = f"{slug}-interface"
    ir: dict[str, Any] = {
        "version": 1,
        "deck": {
            "id": deck_id,
            "title": entry.get("name") or hash_code,
            "sourcePptx": f"{deck_id}.pptx",
            "targets": ["web", "electron", "mobile-web"],
            "mode": "operator-app" if info["archetype"] not in ("marketing-landing", "docs-handbook", "listing", "gallery") else "docs",
            "themePack": "enterprise",
            "ksRevision": None,
            "language": "en",
        },
        "screens": [
            {
                "id": slug.replace("-", "_"),
                "title": entry.get("name") or hash_code,
                "archetype": info["archetype"],
                "primaryJob": info["primary_job"],
                "entity": slug,
                "states": info["states"],
                "interactions": [],
                "invariants": info["anatomy"][:4] if info["anatomy"] else [
                    "Preserve KS contract semantics in implementation.",
                ],
                "confidence": 0.85 if not info["review_required"] else 0.55,
                "reviewRequired": info["review_required"],
                "elements": info["elements"],
            }
        ],
    }
    extras = {
        "intent_title": "What this interface should do",
        "intent_bullets": [
            f"Primary job: {info['primary_job']}",
            f"Required states: {', '.join(info['states'])}",
            f"Contract: {info['contract_path']}",
        ],
        "translation_title": f"Wiki B — KS translation ({hash_code})",
        "translation_bullets": [
            f"Composition/layout hash: {hash_code}",
            f"Archetype: {info['archetype']}",
        ],
    }
    if info["ent_id"]:
        extras["intent_bullets"].append(f"ENT.APP: {info['ent_id']}")
        extras["intent_bullets"].append(f"Audit rules: {', '.join(str(r) for r in info['ent_rules'][:6])}")
        extras["translation_bullets"].append(f"Supporting ENT rule: {info['ent_id']}")
    for el in info["elements"]:
        hint = (el.get("componentHint") or {}).get("hash")
        if hint:
            extras["translation_bullets"].append(f"{el['role']} → {hint}")
    return ir, extras


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="KSUX from KS interface hash")
    parser.add_argument("--hash", required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--pptx", type=Path, default=None)
    parser.add_argument("--repo-root", type=Path, default=None)
    args = parser.parse_args(argv)
    root = args.repo_root or find_repo_root()
    ir, extras = build_ksux(args.hash, root)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(ir, indent=2) + "\n", encoding="utf-8")
    if args.pptx:
        script = Path(__file__).resolve().parent / "generate_pptx.py"
        tmp_extras = args.out.with_suffix(".extras.json")
        tmp_extras.write_text(json.dumps(extras), encoding="utf-8")
        subprocess.run(
            [resolve_pptx_python(root), str(script), str(args.out), "--out", str(args.pptx), "--extras-json", str(tmp_extras)],
            check=True,
        )
        tmp_extras.unlink(missing_ok=True)
    print(json.dumps({"ok": True, "out": str(args.out), "pptx": str(args.pptx) if args.pptx else None}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
