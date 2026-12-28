#!/usr/bin/env python3
"""Portable PPTX -> KSUX inspector fallback.

Uses Python standard-library OOXML parsing. PyYAML is optional; JSON inside the
[KSUX] block remains supported when PyYAML is unavailable.
"""
from __future__ import annotations

import argparse
import json
import posixpath
import re
import sys
import zipfile
from pathlib import Path
from typing import Any, Iterable
import xml.etree.ElementTree as ET

try:
    import yaml  # type: ignore
except Exception:  # pragma: no cover - optional dependency
    yaml = None

NS = {
    "a": "http://schemas.openxmlformats.org/drawingml/2006/main",
    "p": "http://schemas.openxmlformats.org/presentationml/2006/main",
    "r": "http://schemas.openxmlformats.org/officeDocument/2006/relationships",
    "rel": "http://schemas.openxmlformats.org/package/2006/relationships",
}
R_ID = f"{{{NS['r']}}}id"


def resolve_part(base_part: str, target: str | None) -> str | None:
    if not target:
        return None
    if target.startswith("/"):
        return target[1:]
    return posixpath.normpath(posixpath.join(posixpath.dirname(base_part), target))


def parse_xml(zf: zipfile.ZipFile, name: str) -> ET.Element | None:
    try:
        return ET.fromstring(zf.read(name))
    except KeyError:
        return None


def relationship_map(root: ET.Element | None) -> dict[str, dict[str, str]]:
    if root is None:
        return {}
    result: dict[str, dict[str, str]] = {}
    for rel in root.findall("rel:Relationship", NS):
        rel_id = rel.get("Id")
        if rel_id:
            result[rel_id] = {
                "target": rel.get("Target", ""),
                "type": rel.get("Type", ""),
            }
    return result


def text_for(element: ET.Element) -> str:
    values = [node.text or "" for node in element.findall(".//a:t", NS)]
    return re.sub(r"\s+", " ", " ".join(values)).strip()


def paragraph_text(root: ET.Element | None) -> str:
    if root is None:
        return ""
    paragraphs: list[str] = []
    for paragraph in root.findall(".//a:p", NS):
        value = "".join(node.text or "" for node in paragraph.findall(".//a:t", NS)).strip()
        if value:
            paragraphs.append(value)
    return "\n".join(paragraphs)


def parse_metadata_string(value: str | None) -> dict[str, Any]:
    if not value:
        return {}
    named = re.match(r"^KSUX::([^:]+)::(.+)$", value, flags=re.I)
    if named:
        return {"role": named.group(1), "id": named.group(2)}
    encoded = re.match(r"^KSUX:\s*(\{[\s\S]*\})$", value, flags=re.I)
    if encoded:
        try:
            parsed = json.loads(encoded.group(1))
            return parsed if isinstance(parsed, dict) else {}
        except json.JSONDecodeError:
            return {}
    return {}


def parse_notes_metadata(notes_text: str) -> dict[str, Any] | None:
    match = re.search(r"\[KSUX\]([\s\S]*?)\[\\?/KSUX\]", notes_text, flags=re.I)
    if not match:
        return None
    body = match.group(1).strip()
    try:
        if yaml is not None:
            parsed = yaml.safe_load(body)
        else:
            parsed = json.loads(body)
        return parsed if isinstance(parsed, dict) else None
    except Exception as exc:  # preserve diagnostics in the IR
        return {"_parseError": str(exc)}


def c_nv_pr(kind: str, element: ET.Element) -> ET.Element | None:
    paths = {
        "sp": "p:nvSpPr/p:cNvPr",
        "pic": "p:nvPicPr/p:cNvPr",
        "graphicFrame": "p:nvGraphicFramePr/p:cNvPr",
        "grpSp": "p:nvGrpSpPr/p:cNvPr",
        "cxnSp": "p:nvCxnSpPr/p:cNvPr",
    }
    path = paths.get(kind)
    return element.find(path, NS) if path else None


def placeholder_type(kind: str, element: ET.Element) -> str | None:
    if kind != "sp":
        return None
    placeholder = element.find("p:nvSpPr/p:nvPr/p:ph", NS)
    return placeholder.get("type") if placeholder is not None else None


def transform(kind: str, element: ET.Element) -> ET.Element | None:
    paths = {
        "sp": "p:spPr/a:xfrm",
        "pic": "p:spPr/a:xfrm",
        "graphicFrame": "p:xfrm",
        "grpSp": "p:grpSpPr/a:xfrm",
        "cxnSp": "p:spPr/a:xfrm",
    }
    path = paths.get(kind)
    return element.find(path, NS) if path else None


def normalized_bounds(xfrm: ET.Element | None, slide_size: tuple[float, float]) -> dict[str, float] | None:
    if xfrm is None:
        return None
    off = xfrm.find("a:off", NS)
    ext = xfrm.find("a:ext", NS)
    if off is None or ext is None:
        return None
    try:
        x = float(off.get("x", "nan"))
        y = float(off.get("y", "nan"))
        w = float(ext.get("cx", "nan"))
        h = float(ext.get("cy", "nan"))
        cx, cy = slide_size
        if cx <= 0 or cy <= 0:
            return None
    except ValueError:
        return None

    def clamp(value: float) -> float:
        return max(0.0, min(1.0, value))

    return {
        "x": clamp(x / cx),
        "y": clamp(y / cy),
        "w": clamp(w / cx),
        "h": clamp(h / cy),
    }


def graphic_type(element: ET.Element) -> str:
    data = element.find("a:graphic/a:graphicData", NS)
    uri = data.get("uri", "") if data is not None else ""
    if "chart" in uri.lower():
        return "chart"
    if "table" in uri.lower():
        return "data-table"
    return "graphic"


def infer_role(kind: str, name: str | None, placeholder: str | None, text: str, graphic: str | None) -> str:
    lower_name = (name or "").lower()
    if placeholder in {"title", "ctrTitle"}:
        return "screen-title"
    patterns: list[tuple[str, re.Pattern[str]]] = [
        ("primary-action", re.compile(r"primary|cta|submit|approve|create|save")),
        ("secondary-action", re.compile(r"secondary|cancel|export")),
        ("filter", re.compile(r"filter|search|facet")),
        ("navigation", re.compile(r"nav|sidebar|breadcrumb|tab")),
        ("data-table", re.compile(r"table|grid|list")),
        ("chart", re.compile(r"chart|graph|plot|kpi")),
        ("workflow-stage", re.compile(r"stage|workflow|pipeline")),
        ("wizard-step", re.compile(r"step|wizard")),
        ("timeline", re.compile(r"timeline|history|event")),
        ("status", re.compile(r"status|alert|banner")),
        ("freshness", re.compile(r"fresh|updated|refresh")),
        ("inspector", re.compile(r"inspect|detail|drawer|panel")),
        ("review", re.compile(r"review|diff|evidence")),
        ("permission", re.compile(r"permission|access|readonly|read-only")),
        ("metric", re.compile(r"metric|stat|count|score")),
        ("hero", re.compile(r"hero|headline")),
        ("gallery", re.compile(r"gallery|rail|carousel")),
    ]
    for role, pattern in patterns:
        if pattern.search(lower_name):
            return role
    if kind == "pic":
        return "media"
    if kind == "graphicFrame":
        return graphic or "graphic"
    if text:
        return "content"
    return "decorative"


def infer_archetype(elements: list[dict[str, Any]]) -> str:
    roles = {element.get("role") for element in elements}
    count = lambda role: sum(1 for element in elements if element.get("role") == role)
    if "data-table" in roles and "filter" in roles:
        return "queue-workbench"
    if count("form-field") >= 2:
        return "governed-form"
    if "wizard-step" in roles:
        return "wizard"
    if "chart" in roles and ("metric" in roles or count("chart") > 1):
        return "analytics"
    if "timeline" in roles and "workflow-stage" in roles:
        return "record-workspace"
    if "review" in roles and ({"inspector", "decision-action"} & roles):
        return "inspection-workspace"
    if "hero" in roles and "primary-action" in roles:
        return "marketing-landing"
    if count("media") >= 3 or "gallery" in roles:
        return "gallery"
    return "presentation-story"


def direct_visual_children(sp_tree: ET.Element) -> Iterable[tuple[str, ET.Element]]:
    kinds = {
        f"{{{NS['p']}}}sp": "sp",
        f"{{{NS['p']}}}pic": "pic",
        f"{{{NS['p']}}}graphicFrame": "graphicFrame",
        f"{{{NS['p']}}}grpSp": "grpSp",
        f"{{{NS['p']}}}cxnSp": "cxnSp",
    }
    for child in list(sp_tree):
        kind = kinds.get(child.tag)
        if kind:
            yield kind, child


def inspect_pptx(file_path: Path) -> dict[str, Any]:
    with zipfile.ZipFile(file_path) as zf:
        presentation = parse_xml(zf, "ppt/presentation.xml")
        presentation_rels = parse_xml(zf, "ppt/_rels/presentation.xml.rels")
        if presentation is None or presentation_rels is None:
            raise ValueError("Invalid PPTX: missing presentation.xml or relationships")

        slide_size_node = presentation.find("p:sldSz", NS)
        slide_size = (
            float(slide_size_node.get("cx", "1")) if slide_size_node is not None else 1.0,
            float(slide_size_node.get("cy", "1")) if slide_size_node is not None else 1.0,
        )
        rels = relationship_map(presentation_rels)
        slide_nodes = presentation.findall("p:sldIdLst/p:sldId", NS)
        screens: list[dict[str, Any]] = []

        for index, slide_node in enumerate(slide_nodes, start=1):
            rel_id = slide_node.get(R_ID)
            slide_rel = rels.get(rel_id or "", {})
            slide_part = resolve_part("ppt/presentation.xml", slide_rel.get("target"))
            if not slide_part:
                continue
            slide = parse_xml(zf, slide_part)
            if slide is None:
                continue
            sp_tree = slide.find("p:cSld/p:spTree", NS)
            elements: list[dict[str, Any]] = []
            if sp_tree is not None:
                for kind, element in direct_visual_children(sp_tree):
                    nv = c_nv_pr(kind, element)
                    shape_id = nv.get("id") if nv is not None else None
                    shape_name = nv.get("name") if nv is not None else None
                    alt_description = nv.get("descr") if nv is not None else None
                    alt_title = nv.get("title") if nv is not None else None
                    text = text_for(element)
                    metadata: dict[str, Any] = {}
                    for source in (shape_name, alt_title, alt_description):
                        metadata.update(parse_metadata_string(source))
                    placeholder = placeholder_type(kind, element)
                    graphic = graphic_type(element) if kind == "graphicFrame" else None
                    role = metadata.get("role") or infer_role(kind, shape_name, placeholder, text, graphic)
                    element_id = metadata.get("id") or f"shape-{shape_id or len(elements) + 1}"
                    item: dict[str, Any] = {
                        "id": element_id,
                        "role": role,
                        "intent": metadata.get("intent"),
                        "text": text,
                        "sourceShapeId": shape_id,
                        "sourceShapeName": shape_name,
                        "altText": alt_description,
                        "bounds": normalized_bounds(transform(kind, element), slide_size),
                        "decorative": role == "decorative",
                        "confidence": 0.95 if metadata.get("role") else (0.75 if placeholder or graphic or kind == "pic" else 0.45),
                    }
                    if metadata.get("componentHint"):
                        item["componentHint"] = metadata["componentHint"]
                    if metadata.get("action"):
                        item["action"] = metadata["action"]
                    elements.append(item)

            slide_rels_part = posixpath.join(posixpath.dirname(slide_part), "_rels", f"{posixpath.basename(slide_part)}.rels")
            slide_rels = relationship_map(parse_xml(zf, slide_rels_part))
            notes_part = None
            for rel in slide_rels.values():
                if rel.get("type", "").endswith("/notesSlide"):
                    notes_part = resolve_part(slide_part, rel.get("target"))
                    break
            notes_text = paragraph_text(parse_xml(zf, notes_part)) if notes_part else ""
            notes_meta = parse_notes_metadata(notes_text)
            title_element = next((e for e in elements if e.get("role") == "screen-title" and e.get("text")), None)
            if title_element is None:
                title_element = next((e for e in elements if e.get("text")), None)
            title = (notes_meta or {}).get("title") or (title_element or {}).get("text") or f"Slide {index}"
            explicit = bool(notes_meta and not notes_meta.get("_parseError"))
            screen: dict[str, Any] = {
                "id": (notes_meta or {}).get("id") or f"slide-{index}",
                "slideIndex": index,
                "slideId": slide_node.get("id"),
                "title": title,
                "archetype": (notes_meta or {}).get("archetype") or infer_archetype(elements),
                "primaryJob": (notes_meta or {}).get("primaryJob") or title,
                "entity": (notes_meta or {}).get("entity"),
                "states": (notes_meta or {}).get("states") or ["default"],
                "interactions": (notes_meta or {}).get("interactions") or [],
                "invariants": (notes_meta or {}).get("invariants") or [],
                "elements": elements,
                "confidence": 0.95 if explicit else 0.5,
                "reviewRequired": not explicit,
                "notesParseError": (notes_meta or {}).get("_parseError"),
            }
            targets = (notes_meta or {}).get("targets")
            if targets:
                screen["targets"] = targets
            screens.append(screen)

    target_set: list[str] = []
    for screen in screens:
        for target in screen.get("targets", []):
            if target not in target_set:
                target_set.append(target)
    stem = re.sub(r"[^a-zA-Z0-9_-]+", "-", file_path.stem).lower()
    return {
        "version": 1,
        "deck": {
            "id": stem,
            "title": file_path.stem,
            "sourcePptx": file_path.name,
            "targets": target_set or ["web"],
            "mode": "mixed",
            "themePack": "enterprise",
            "ksRevision": None,
            "language": "en",
        },
        "screens": screens,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Inspect a PPTX and emit KSUX JSON")
    parser.add_argument("pptx", type=Path)
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    try:
        result = inspect_pptx(args.pptx)
    except Exception as exc:
        print(f"PPTX inspect failed: {exc}", file=sys.stderr)
        return 2
    text = json.dumps(result, indent=2, ensure_ascii=False) + "\n"
    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(text, encoding="utf-8")
    else:
        sys.stdout.write(text)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
