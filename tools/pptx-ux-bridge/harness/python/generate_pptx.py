"""Generate annotated PPTX from KSUX JSON."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

try:
    import yaml
except ImportError:  # pragma: no cover
    yaml = None

from pptx import Presentation
from pptx.util import Inches

from pptx_layouts import compose_screen
from pptx_primitives import intent_slide
from pptx_screenshot_compose import ScreenshotPack, compose_capture_slide, load_screenshot_pack
from pptx_trace_compose import compose_trace_slide, load_layout, resolve_layout_path


def _notes_yaml(screen: dict[str, Any]) -> str:
    block = {
        "id": screen.get("id"),
        "archetype": screen.get("archetype"),
        "title": screen.get("title"),
        "primaryJob": screen.get("primaryJob"),
        "states": screen.get("states"),
        "interactions": screen.get("interactions"),
        "invariants": screen.get("invariants"),
    }
    if yaml:
        body = yaml.safe_dump(block, sort_keys=False).strip()
    else:
        body = json.dumps(block, indent=2)
    return f"[KSUX]\n{body}\n[/KSUX]"


def generate_from_ksux(
    ir: dict[str, Any],
    out_path: Path,
    *,
    dual_wiki_extras: dict[str, Any] | None = None,
    screenshot_pack: ScreenshotPack | None = None,
    render_mode: str = "schematic",
) -> dict[str, Any]:
    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    deck = ir.get("deck") or {}
    extras = dual_wiki_extras or {}
    mode = (render_mode or "schematic").lower()
    allowed = {"schematic", "trace", "hybrid", "capture"}
    if mode not in allowed:
        raise ValueError(f"unsupported render_mode: {render_mode}")

    stats = {"renderMode": mode, "trace": 0, "schematic": 0, "capture": 0, "missing": []}

    if extras.get("intent_bullets"):
        intent_slide(prs, extras.get("intent_title") or "What this interface should do", extras["intent_bullets"])
    if extras.get("translation_bullets"):
        intent_slide(prs, extras.get("translation_title") or "Wiki B — KS translation", extras["translation_bullets"])

    for screen in ir.get("screens") or []:
        if screen.get("narrativeOnly"):
            intent_slide(prs, screen.get("title") or "Overview", [screen.get("primaryJob") or ""])
            continue
        from pptx_primitives import theme_slide

        screen_id = screen.get("id") or "screen"
        resolved = screenshot_pack.resolve(screen_id) if screenshot_pack else None
        layout = None
        layout_path = None
        if resolved and screenshot_pack and mode in {"trace", "hybrid"}:
            layout_path = resolve_layout_path(screenshot_pack, resolved)
            layout = load_layout(layout_path) if layout_path else None

        use_trace = bool(layout and mode in {"trace", "hybrid"})
        use_capture = bool(resolved and resolved.png_path and mode == "capture")

        if mode == "trace" and screenshot_pack and not use_trace:
            stats["missing"].append(screen_id)
        if mode == "capture" and screenshot_pack and not use_capture:
            stats["missing"].append(screen_id)

        _, slide = theme_slide(prs)
        if use_trace and layout:
            frames = compose_trace_slide(slide, layout, screen, deck, route=resolved.route if resolved else None)
            stats["trace"] += 1
            notes_extra = f"Trace: {layout_path.name} ({frames} frames)\n"
        elif use_capture and resolved and resolved.png_path:
            compose_capture_slide(slide, resolved.png_path, screen, route=resolved.route)
            stats["capture"] += 1
            notes_extra = f"Capture: {resolved.png_path.name}\n"
        else:
            compose_screen(slide, screen, deck)
            stats["schematic"] += 1
            notes_extra = ""

        notes = slide.notes_slide.notes_text_frame
        notes.text = _notes_yaml(screen)
        if notes_extra:
            route = resolved.route if resolved else ""
            notes.text = f"{notes_extra}Route: {route}\n\n" + notes.text
        if deck.get("title"):
            notes.text = f"Deck: {deck.get('title')}\n\n" + notes.text

    if mode == "trace" and stats["missing"]:
        missing = ", ".join(stats["missing"])
        raise FileNotFoundError(f"trace render_mode requires layout.json for all screens; missing: {missing}")
    if mode == "capture" and stats["missing"]:
        missing = ", ".join(stats["missing"])
        raise FileNotFoundError(f"capture render_mode requires PNGs for all screens; missing: {missing}")

    out_path.parent.mkdir(parents=True, exist_ok=True)
    prs.save(str(out_path))
    stats["slides"] = len(prs.slides)
    return stats


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Generate PPTX from KSUX")
    parser.add_argument("ksux", type=Path)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--extras-json", type=Path, help="Optional dual-wiki slide bullets JSON")
    parser.add_argument("--screenshot-pack", type=Path, help="Studio UX screenshot pack directory")
    parser.add_argument("--screenshot-map", type=Path, help="KSUX screen id → pack slug map JSON")
    parser.add_argument(
        "--render-mode",
        choices=["schematic", "trace", "hybrid", "capture"],
        default="schematic",
        help="schematic=T1 wireframes; trace=DOM layout rects; hybrid=trace when layout exists else schematic; capture=PNG embed",
    )
    args = parser.parse_args(argv)
    ir = json.loads(args.ksux.read_text(encoding="utf-8"))
    extras = json.loads(args.extras_json.read_text(encoding="utf-8")) if args.extras_json else None
    screenshot_pack = None
    if args.screenshot_pack:
        if not args.screenshot_map:
            parser.error("--screenshot-map is required when --screenshot-pack is set")
        screenshot_pack = load_screenshot_pack(args.screenshot_pack, args.screenshot_map)
    elif args.render_mode in {"trace", "hybrid", "capture"}:
        parser.error("--screenshot-pack and --screenshot-map are required for trace/hybrid/capture render modes")

    stats = generate_from_ksux(
        ir,
        args.out,
        dual_wiki_extras=extras,
        screenshot_pack=screenshot_pack,
        render_mode=args.render_mode,
    )
    print(json.dumps({"ok": True, "out": str(args.out), **stats}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
