"""Read KS registry + contract + ENT.APP for reverse KSUX generation."""
from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

try:
    import yaml
except ImportError:  # pragma: no cover
    yaml = None


def find_repo_root(start: Path | None = None) -> Path:
    cur = (start or Path.cwd()).resolve()
    for _ in range(12):
        candidate = cur / "docs" / "design" / "catalog" / "visual-registry.generated.json"
        if candidate.is_file():
            return cur
        if cur.parent == cur:
            break
        cur = cur.parent
    raise FileNotFoundError("Could not locate forgesdlc-kitchensink root")


def load_registry(repo_root: Path) -> dict[str, Any]:
    path = repo_root / "docs" / "design" / "catalog" / "visual-registry.generated.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    by_hash = {str(e["hash"]).lower(): e for e in data.get("entries", []) if e.get("hash")}
    return {"path": str(path), "entries": data.get("entries", []), "by_hash": by_hash}


def _contract_path(entry: dict[str, Any], repo_root: Path) -> Path:
    rel = entry.get("contract_path") or entry.get("contract")
    if not rel:
        raise ValueError(f"No contract for hash {entry.get('hash')}")
    return repo_root / rel


def _section_text(md: str, heading: str) -> str:
    pattern = rf"^##\s+{re.escape(heading)}\s*$"
    m = re.search(pattern, md, re.MULTILINE | re.IGNORECASE)
    if not m:
        return ""
    rest = md[m.end() :]
    nxt = re.search(r"^##\s+", rest, re.MULTILINE)
    block = rest[: nxt.start()] if nxt else rest
    return block.strip()


def _bullets(block: str) -> list[str]:
    out = []
    for line in block.splitlines():
        line = line.strip()
        if line.startswith("- "):
            out.append(line[2:].strip())
        elif line.startswith("* "):
            out.append(line[2:].strip())
    return out


def load_ent_app_for_hash(repo_root: Path, hash_code: str) -> dict[str, Any] | None:
    rules_dir = repo_root / "docs" / "design" / "enterprise-app" / "rules"
    if not rules_dir.is_dir():
        return None
    target = hash_code.lower()
    for path in sorted(rules_dir.glob("ENT.APP*.yaml")):
        if not yaml:
            continue
        doc = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
        for comp in doc.get("recommended_composition") or []:
            if str(comp.get("hash", "")).lower() == target:
                doc["_rule_path"] = str(path.relative_to(repo_root))
                return doc
    return None


def read_interface(hash_code: str, repo_root: Path | None = None) -> dict[str, Any]:
    root = repo_root or find_repo_root()
    reg = load_registry(root)
    entry = reg["by_hash"].get(hash_code.lower())
    if not entry:
        raise KeyError(f"Hash {hash_code} not found in visual registry")
    contract_file = _contract_path(entry, root)
    md = contract_file.read_text(encoding="utf-8")
    purpose = _section_text(md, "Purpose")
    anatomy = _bullets(_section_text(md, "Anatomy"))
    states_block = _section_text(md, "States")
    states = _bullets(states_block) or [s.strip() for s in re.findall(r"`([^`]+)`", states_block)]
    accessibility = _section_text(md, "Accessibility")
    forbidden = _section_text(md, "Forbidden patterns")
    ent = load_ent_app_for_hash(root, hash_code)
    ent_states = list(ent.get("required_states") or []) if ent else []
    ent_rules = list(ent.get("audit_rules") or []) if ent else []
    ent_id = ent.get("id") if ent else None
    primary_job = purpose.split("\n")[0].strip() if purpose else ""
    if not primary_job:
        primary_job = f"Review and operate {entry.get('name') or hash_code} per KS contract"
    merged_states = sorted({s for s in (states + ent_states) if s})
    if not merged_states:
        merged_states = ["default"]
    slug = entry.get("slug") or hash_code.lower()
    comp_type = entry.get("type") or "component"
    archetype = "queue-workbench" if hash_code.upper() == "FQW" else (
        "record-workspace" if hash_code.upper() == "FRW" else (
            "governed-form" if hash_code.upper() == "FGF" else (
                "docs-handbook" if comp_type == "layout" and "handbook" in slug else (
                    "marketing-landing" if comp_type == "layout" and "landing" in slug else (
                        "listing" if comp_type == "layout" and "listing" in slug else (
                            "gallery" if comp_type == "layout" and "gallery" in slug else (
                                "reference" if comp_type == "layout" and "split" in slug else (
                                    "product-architecture" if comp_type == "layout" else "generic-screen"
                                )
                            )
                        )
                    )
                )
            )
        )
    )
    elements = []
    role_hints = [
        ("screen-title", f"{slug}-title", entry.get("name") or hash_code, None),
        ("summary", f"{slug}-summary", primary_job[:160], None),
    ]
    if hash_code.upper() == "FQW" or "queue" in slug or "workbench" in slug:
        role_hints.extend([
            ("filter", f"{slug}-filters", "Status, owner, amount", "Ftb"),
            ("data-table", f"{slug}-table", "Operational records", "Dtb"),
            ("inspector", f"{slug}-detail", "Record evidence", "Foi"),
            ("primary-action", f"{slug}-approve", "Approve selected", "Sab"),
            ("freshness", f"{slug}-freshness", "Updated recently", "Ffi"),
            ("status", f"{slug}-status", "Operational state", "Fsb"),
        ])
    elif comp_type == "layout":
        role_hints.append(("navigation", f"{slug}-nav", "Persistent navigation", "Hbk"))
    for role, eid, text, hint in role_hints:
        el: dict[str, Any] = {
            "id": eid,
            "role": role,
            "text": text,
            "confidence": 0.85 if purpose else 0.5,
        }
        if hint:
            el["componentHint"] = {"hash": hint}
        elements.append(el)
    review_required = not purpose or not ent
    return {
        "hash": hash_code.upper(),
        "entry": entry,
        "contract_path": str(contract_file.relative_to(root)),
        "purpose": purpose,
        "primary_job": primary_job,
        "anatomy": anatomy,
        "states": merged_states,
        "accessibility": accessibility,
        "forbidden": forbidden,
        "ent_app": ent,
        "ent_id": ent_id,
        "ent_rules": ent_rules,
        "archetype": archetype,
        "elements": elements,
        "review_required": review_required,
        "slug": slug,
    }
