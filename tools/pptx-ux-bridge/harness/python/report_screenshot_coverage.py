"""Report screenshot-pack coverage for KSUX capture-backed PPTX generation."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from pptx_screenshot_compose import coverage_report, load_screenshot_pack
from pptx_trace_compose import layout_coverage_row


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Report KSUX screenshot capture coverage")
    parser.add_argument("ksux", type=Path)
    parser.add_argument("--screenshot-pack", type=Path, required=True)
    parser.add_argument("--screenshot-map", type=Path, required=True)
    parser.add_argument("--out", type=Path, help="Optional JSON report path")
    parser.add_argument("--strict", action="store_true", help="Exit 1 when any screen lacks a PNG")
    args = parser.parse_args(argv)

    ir = json.loads(args.ksux.read_text(encoding="utf-8"))
    screen_ids = [s.get("id") for s in ir.get("screens") or [] if s.get("id")]
    pack = load_screenshot_pack(args.screenshot_pack, args.screenshot_map)
    rows = coverage_report(pack, screen_ids)
    layout_rows = [layout_coverage_row(pack, sid) for sid in screen_ids]
    layout_ready = sum(1 for row in layout_rows if row["ready"])
    ready = sum(1 for row in rows if row["ready"])
    report = {
        "ok": layout_ready == len(rows),
        "pack": str(args.screenshot_pack.resolve()),
        "map": str(args.screenshot_map.resolve()),
        "screens": len(rows),
        "pngReady": ready,
        "layoutReady": layout_ready,
        "pngMissing": [row["screenId"] for row in rows if not row["ready"]],
        "layoutMissing": [row["screenId"] for row in layout_rows if not row["ready"]],
        "coverage": rows,
        "layoutCoverage": layout_rows,
    }
    text = json.dumps(report, indent=2)
    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(text + "\n", encoding="utf-8")
        print(f"Wrote {args.out}")
    else:
        print(text)
    if args.strict and report["layoutMissing"]:
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
