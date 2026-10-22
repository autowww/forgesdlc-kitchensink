"""Product-style handbook top navigation (Forge Fleet ``docs/site-nav.yaml``)."""

from __future__ import annotations

import html as html_mod
from dataclasses import dataclass
from pathlib import Path

import yaml

from forge_autodoc.nav_manifest import LensNavManifest


def _norm_rel(p: str) -> str:
    return p.strip().replace("\\", "/")


def _esc(s: str) -> str:
    return html_mod.escape(s, quote=True)


def _normalize_sidebar_prefix(sp: str) -> str:
    return _norm_rel(sp).rstrip("/") + "/"


def _sidebar_prefixes_for_item(item: FleetTopNavItem) -> tuple[str, ...]:
    if item.sidebar_prefixes:
        return item.sidebar_prefixes
    if item.sidebar_prefix:
        return (item.sidebar_prefix,)
    return ()


def _rel_matches_prefix(rel: str, prefix: str) -> bool:
    return rel.startswith(prefix) or rel.rstrip("/") == prefix.rstrip("/")


def _item_matches_rel(item: FleetTopNavItem, rel: str) -> bool:
    return any(_rel_matches_prefix(rel, pref) for pref in _sidebar_prefixes_for_item(item))


def _best_matching_nav_item(
    manifest: FleetSiteNav, rel: str
) -> tuple[FleetTopNavItem | None, str | None]:
    """Return nav item and longest matching sidebar prefix for *rel*."""
    best_len = -1
    best_item: FleetTopNavItem | None = None
    best_prefix: str | None = None
    for item in manifest.top_level:
        for pref in _sidebar_prefixes_for_item(item):
            if _rel_matches_prefix(rel, pref) and len(pref) > best_len:
                best_len = len(pref)
                best_item = item
                best_prefix = pref
    return best_item, best_prefix


@dataclass(frozen=True)
class FleetTopNavItem:
    id: str
    label: str
    single_href_md: str | None
    hub_href_md: str | None
    sidebar_prefix: str | None
    dropdown_cap: int
    children: tuple[tuple[str, str], ...]
    lens_manifest_sections: tuple[str, ...] = ()
    """Optional Forge Lenses ``docs/nav.yml`` section ids feeding the contextual left rail."""
    sidebar_prefixes: tuple[str, ...] = ()
    """Optional extra sidebar roots (``sidebar_prefix`` remains the first / legacy single prefix)."""


@dataclass(frozen=True)
class FleetSiteNav:
    version: int
    brand_label: str
    top_level: tuple[FleetTopNavItem, ...]
    home_href_md: str | None = None
    """Navbar brand href target (defaults to ``README.md`` when omitted)."""


def load_fleet_site_nav(path: Path) -> FleetSiteNav:
    raw = yaml.safe_load(path.read_text(encoding="utf-8"))
    if not isinstance(raw, dict):
        raise ValueError(f"site nav root must be a mapping: {path}")
    ver = int(raw.get("version", 1))
    brand = str(raw.get("brand_label", "Forge Fleet"))
    items_raw = raw.get("top_level")
    if not isinstance(items_raw, list):
        raise ValueError(f"site nav missing top_level list: {path}")
    items: list[FleetTopNavItem] = []
    for i, block in enumerate(items_raw):
        if not isinstance(block, dict):
            raise ValueError(f"top_level[{i}] must be a mapping in {path}")
        tid = str(block.get("id", f"nav-{i}"))
        label = str(block.get("label", tid))
        single = block.get("single_href_md")
        hub = block.get("hub_href_md")
        sp = block.get("sidebar_prefix")
        sp_list_raw = block.get("sidebar_prefixes")
        cap = int(block.get("dropdown_max_items", 14))
        ch_raw = block.get("children")
        children: list[tuple[str, str]] = []
        if isinstance(ch_raw, list):
            for j, cr in enumerate(ch_raw):
                if isinstance(cr, dict):
                    cl = str(cr.get("label", f"item-{j}"))
                    hm = cr.get("href_md")
                    if not hm:
                        raise ValueError(f"{tid} child {j} needs href_md")
                    children.append((cl, _norm_rel(str(hm))))
                else:
                    raise ValueError(f"{tid} child {j} must be a mapping with label/href_md")
        lms_raw = block.get("lens_manifest_sections")
        lens_secs: tuple[str, ...] = ()
        if isinstance(lms_raw, list):
            lens_secs = tuple(str(x).strip() for x in lms_raw if str(x).strip())
        elif lms_raw is not None:
            raise ValueError(f"{tid}: lens_manifest_sections must be a list of strings or omitted")
        prefix_list: list[str] = []
        if isinstance(sp_list_raw, list):
            prefix_list = [
                _normalize_sidebar_prefix(str(x)) for x in sp_list_raw if str(x).strip()
            ]
        elif sp_list_raw is not None:
            raise ValueError(f"{tid}: sidebar_prefixes must be a list of strings or omitted")
        if sp and not prefix_list:
            prefix_list = [_normalize_sidebar_prefix(str(sp))]
        elif sp and prefix_list:
            first = _normalize_sidebar_prefix(str(sp))
            if first not in prefix_list:
                prefix_list = [first] + prefix_list
        sidebar_first = prefix_list[0] if prefix_list else None
        items.append(
            FleetTopNavItem(
                id=tid,
                label=label,
                single_href_md=_norm_rel(str(single)) if single else None,
                hub_href_md=_norm_rel(str(hub)) if hub else None,
                sidebar_prefix=sidebar_first,
                dropdown_cap=max(4, cap),
                children=tuple(children),
                lens_manifest_sections=lens_secs,
                sidebar_prefixes=tuple(prefix_list),
            )
        )
    home_raw = raw.get("home_href_md")
    home_href = _norm_rel(str(home_raw)) if home_raw else None
    return FleetSiteNav(version=ver, brand_label=brand, top_level=tuple(items), home_href_md=home_href)


def slug_for(md_rel: str, slug_by_md: dict[str, str]) -> str | None:
    return slug_by_md.get(_norm_rel(md_rel))


def home_slug_for_site_nav(manifest: FleetSiteNav, slug_by_md: dict[str, str]) -> str:
    """Resolve navbar brand href using ``home_href_md``, then common handbook roots."""
    candidates: list[str] = []
    if manifest.home_href_md:
        candidates.append(_norm_rel(manifest.home_href_md))
    candidates.extend(["README.md", "docs/index.md"])
    for cand in candidates:
        sl = slug_for(cand, slug_by_md)
        if sl:
            return sl
    return "index.html"


def lenses_section_hub_from_manifest(
    manifest: FleetSiteNav,
    md_rel: str,
    slug_by_md: dict[str, str],
    lens_manifest: LensNavManifest,
) -> tuple[str | None, str | None]:
    """Active horizontal menu label + hub slug for Forge Lenses docs."""
    aid = _active_top_id(manifest, md_rel, lens_manifest=lens_manifest)
    sec_item = next((x for x in manifest.top_level if x.id == aid), None)
    if sec_item is None:
        return None, None
    hub_slug = (
        slug_for(sec_item.hub_href_md or "", slug_by_md) if sec_item.hub_href_md else None
    )
    return sec_item.label, hub_slug


def _dropdown_items_for_section(
    item: FleetTopNavItem,
    nav_pages: list[tuple[str, str, str]],
) -> list[tuple[str, str]]:
    prefixes = _sidebar_prefixes_for_item(item)
    if not prefixes:
        return []
    hub = _norm_rel(item.hub_href_md) if item.hub_href_md else ""

    def sort_key(row: tuple[str, str, str]) -> tuple[int, str]:
        mr = _norm_rel(row[2])
        is_hub = 0 if mr == hub else 1
        return (is_hub, mr.lower())

    def in_section(md_rel: str) -> bool:
        return any(_rel_matches_prefix(md_rel, pref) for pref in prefixes)

    rows = sorted(
        [p for p in nav_pages if in_section(_norm_rel(p[2]))],
        key=sort_key,
    )
    out: list[tuple[str, str]] = []
    for slug, title, _md in rows[: item.dropdown_cap]:
        out.append((slug, title))
    return out


def _active_top_id(
    manifest: FleetSiteNav,
    md_rel: str,
    *,
    lens_manifest: LensNavManifest | None = None,
) -> str | None:
    rel = _norm_rel(md_rel)
    if lens_manifest is not None:
        for item in manifest.top_level:
            if item.single_href_md and rel == _norm_rel(item.single_href_md):
                return item.id
            for _label, hm in item.children:
                if rel == _norm_rel(hm):
                    return item.id
            if item.hub_href_md and rel == _norm_rel(item.hub_href_md):
                return item.id
            if item.lens_manifest_sections:
                paths = lens_manifest.paths_in_sections(item.lens_manifest_sections)
                if rel in paths:
                    return item.id
        return None

    if rel == "CHANGELOG.md":
        return "more"
    best: tuple[int, str] | None = None
    for item in manifest.top_level:
        if item.single_href_md and rel == item.single_href_md:
            return item.id
        if item.id == "more":
            for _label, hm in item.children:
                ch = _norm_rel(hm)
                if rel == ch:
                    return "more"
                if ch.endswith("/README.md"):
                    dir_pref = ch[: -len("README.md")]
                    if rel.startswith(dir_pref):
                        return "more"
                elif "/" in ch:
                    dir_pref = ch.rsplit("/", 1)[0] + "/"
                    if rel.startswith(dir_pref):
                        return "more"
            continue
        for pref in _sidebar_prefixes_for_item(item):
            if _rel_matches_prefix(rel, pref):
                score = len(pref)
                if best is None or score > best[0]:
                    best = (score, item.id)
    return best[1] if best else None


def build_top_nav_html(
    manifest: FleetSiteNav,
    nav_pages: list[tuple[str, str, str]],
    slug_by_md: dict[str, str],
    current_md_rel: str,
    *,
    nav_id: str = "ks-handbook-topnav",
    lens_manifest: LensNavManifest | None = None,
) -> str:
    """Bootstrap 5 navbar: primary links, section dropdowns, More menu."""
    active = _active_top_id(manifest, current_md_rel, lens_manifest=lens_manifest)
    lis: list[str] = []
    home_slug = home_slug_for_site_nav(manifest, slug_by_md)
    brand = (
        f'<a class="navbar-brand text-amber fw-semibold me-lg-3" href="{_esc(home_slug)}">'
        f'{_esc(manifest.brand_label)}</a>'
    )
    for item in manifest.top_level:
        iid = item.id
        is_active = iid == active
        act = " active" if is_active else ""
        if item.single_href_md:
            sl = slug_for(item.single_href_md, slug_by_md)
            if sl:
                lis.append(
                    f'<li class="nav-item"><a class="nav-link{act}" href="{_esc(sl)}">'
                    f"{_esc(item.label)}</a></li>"
                )
            continue
        if item.children and not _sidebar_prefixes_for_item(item):
            dd_items: list[str] = []
            for label, hm in item.children[: item.dropdown_cap]:
                sl = slug_for(hm, slug_by_md)
                if sl:
                    dd_items.append(
                        f'<li><a class="dropdown-item" href="{_esc(sl)}">{_esc(label)}</a></li>'
                    )
            if dd_items:
                lis.append(
                    f'<li class="nav-item dropdown">'
                    f'<a class="nav-link dropdown-toggle{act}" href="#" id="{_esc(nav_id)}-{_esc(iid)}" '
                    'role="button" data-bs-toggle="dropdown" data-bs-auto-close="outside" '
                    'aria-expanded="false">'
                    f"{_esc(item.label)}</a>"
                    f'<ul class="dropdown-menu dropdown-menu-dark" '
                    f'aria-labelledby="{_esc(nav_id)}-{_esc(iid)}">'
                    f"{''.join(dd_items)}</ul></li>"
                )
            elif item.hub_href_md:
                hub_only = slug_for(item.hub_href_md, slug_by_md)
                if hub_only:
                    lis.append(
                        f'<li class="nav-item"><a class="nav-link{act}" href="{_esc(hub_only)}">'
                        f"{_esc(item.label)}</a></li>"
                    )
            continue
        if item.id == "more" and item.children:
            dd_items: list[str] = []
            for label, hm in item.children:
                sl = slug_for(hm, slug_by_md)
                if sl:
                    dd_items.append(
                        f'<li><a class="dropdown-item" href="{_esc(sl)}">{_esc(label)}</a></li>'
                    )
            if dd_items:
                lis.append(
                    f'<li class="nav-item dropdown">'
                    f'<a class="nav-link dropdown-toggle{act}" href="#" id="{_esc(nav_id)}-more" '
                    'role="button" data-bs-toggle="dropdown" data-bs-auto-close="outside" '
                    'aria-expanded="false">'
                    f"{_esc(item.label)}</a>"
                    f'<ul class="dropdown-menu dropdown-menu-dark" aria-labelledby="{_esc(nav_id)}-more">'
                    f"{''.join(dd_items)}</ul></li>"
                )
            continue
        hub_slug = slug_for(item.hub_href_md or "", slug_by_md) if item.hub_href_md else None
        drop = _dropdown_items_for_section(item, nav_pages)
        if hub_slug and drop:
            dd_lines: list[str] = [
                f'<li><a class="dropdown-item fw-semibold" href="{_esc(hub_slug)}">'
                f"Section overview</a></li>"
                f'<li><hr class="dropdown-divider" /></li>'
            ]
            hub_path = _norm_rel(item.hub_href_md or "")
            for slug, title in drop:
                md_for_slug = next((p[2] for p in nav_pages if p[0] == slug), "")
                if hub_path and _norm_rel(md_for_slug) == hub_path:
                    continue
                dd_lines.append(
                    f'<li><a class="dropdown-item" href="{_esc(slug)}">{_esc(title)}</a></li>'
                )
            lis.append(
                f'<li class="nav-item dropdown">'
                f'<a class="nav-link dropdown-toggle{act}" href="#" id="{_esc(nav_id)}-{_esc(iid)}" '
                'role="button" data-bs-toggle="dropdown" data-bs-auto-close="outside" '
                'aria-expanded="false">'
                f"{_esc(item.label)}</a>"
                f'<ul class="dropdown-menu dropdown-menu-dark" '
                f'aria-labelledby="{_esc(nav_id)}-{_esc(iid)}">'
                f"{''.join(dd_lines)}</ul></li>"
            )
        elif hub_slug:
            lis.append(
                f'<li class="nav-item"><a class="nav-link{act}" href="{_esc(hub_slug)}">'
                f"{_esc(item.label)}</a></li>"
            )
    toggler = (
        '<button class="navbar-toggler" type="button" data-bs-toggle="collapse" '
        f'data-bs-target="#{nav_id}-collapse" aria-controls="{nav_id}-collapse" '
        'aria-expanded="false" aria-label="Toggle site navigation">'
        '<span class="navbar-toggler-icon"></span></button>'
    )
    return (
        f'<header class="ks-handbook-topnav fleet-handbook-topnav border-bottom border-secondary">'
        f'<nav class="navbar navbar-expand-lg navbar-dark py-2 ks-handbook-topnav__bar fleet-handbook-topnav__bar" '
        f'id="{_esc(nav_id)}" aria-label="Site">'
        f'<div class="container-fluid px-2 px-md-3 gx-2">'
        f'{brand}{toggler}'
        f'<div class="collapse navbar-collapse" id="{nav_id}-collapse">'
        f'<ul class="navbar-nav ms-auto flex-wrap column-gap-1 row-gap-1">'
        f"{''.join(lis)}</ul></div></div></nav></header>"
    )


def build_breadcrumb_html(
    slug_by_md: dict[str, str],
    current_md_rel: str,
    page_title: str,
    manifest: FleetSiteNav,
    origin: str,
    url_prefix: str,
    *,
    lens_manifest: LensNavManifest | None = None,
) -> str:
    """Accessible breadcrumb under the global header."""
    rel = _norm_rel(current_md_rel)
    crumbs: list[tuple[str, str]] = []
    home_slug = home_slug_for_site_nav(manifest, slug_by_md)
    prefix = (url_prefix or "").rstrip("/")
    origin = origin.rstrip("/")
    home_url = f"{origin}/{prefix}/{home_slug}" if prefix else f"{origin}/{home_slug}"

    crumbs.append(("Home", home_url))
    section_label: str | None = None
    section_slug: str | None = None
    if lens_manifest is not None:
        section_label, section_slug = lenses_section_hub_from_manifest(
            manifest, rel, slug_by_md, lens_manifest
        )
    else:
        for item in manifest.top_level:
            if item.single_href_md and rel == item.single_href_md:
                section_label = None
                section_slug = None
                break
            if _item_matches_rel(item, rel):
                section_label = item.label
                if item.hub_href_md:
                    section_slug = slug_for(item.hub_href_md, slug_by_md)
                break
    if section_label is None and rel != "README.md":
        if rel.startswith("docs/maintainers/"):
            section_label = "Maintainers"
            section_slug = slug_for("docs/maintainers/README.md", slug_by_md)
        elif rel.startswith("docs/design/"):
            section_label = "Design"
            section_slug = slug_for("docs/design/README.md", slug_by_md)
        elif rel == "CHANGELOG.md":
            section_label = "Changelog"
            section_slug = slug_for("CHANGELOG.md", slug_by_md)
    if section_label and section_slug:
        sec_url = (
            f"{origin}/{prefix}/{section_slug}" if prefix else f"{origin}/{section_slug}"
        )
        crumbs.append((section_label, sec_url))
    cur_slug = slug_for(rel, slug_by_md)
    if cur_slug:
        cur_url = f"{origin}/{prefix}/{cur_slug}" if prefix else f"{origin}/{cur_slug}"
        if cur_url == home_url:
            pass
        elif not crumbs or crumbs[-1][1] != cur_url:
            crumbs.append((page_title, cur_url))
    items: list[str] = []
    for i, (name, url) in enumerate(crumbs):
        if i == len(crumbs) - 1:
            items.append(
                f'<li class="breadcrumb-item active" aria-current="page">{_esc(name)}</li>'
            )
        else:
            items.append(f'<li class="breadcrumb-item"><a href="{_esc(url)}">{_esc(name)}</a></li>')
    return (
        f'<div class="fleet-handbook-breadcrumb">'
        f'<div class="container-fluid px-2 px-md-3 py-2">'
        f'<nav class="ks-doc-breadcrumb" aria-label="Breadcrumb" hash="Kbc" '
        f'data-ks-hash="Kbc" data-ks-type="chrome-region" data-ks-name="doc-breadcrumb">'
        f'<ol class="breadcrumb mb-0 small">'
        f"{''.join(items)}</ol></nav></div></div>"
    )


def fleet_json_ld_breadcrumb(
    slug_by_md: dict[str, str],
    current_md_rel: str,
    page_title: str,
    manifest: FleetSiteNav,
    origin: str,
    url_prefix: str,
    *,
    lens_manifest: LensNavManifest | None = None,
) -> list[tuple[str, str]]:
    """Pairs for :func:`seo_meta.handbook_json_ld` breadcrumb argument."""
    rel = _norm_rel(current_md_rel)
    out: list[tuple[str, str]] = []
    home_slug = home_slug_for_site_nav(manifest, slug_by_md)
    prefix = (url_prefix or "").rstrip("/")
    origin = origin.rstrip("/")
    home_url = f"{origin}/{prefix}/{home_slug}" if prefix else f"{origin}/{home_slug}"
    out.append((manifest.brand_label, home_url))
    section_label: str | None = None
    section_slug: str | None = None
    if lens_manifest is not None:
        section_label, section_slug = lenses_section_hub_from_manifest(
            manifest, rel, slug_by_md, lens_manifest
        )
    else:
        for item in manifest.top_level:
            if _item_matches_rel(item, rel):
                section_label = item.label
                if item.hub_href_md:
                    section_slug = slug_for(item.hub_href_md, slug_by_md)
                break
    if section_label is None and rel != "README.md":
        if rel.startswith("docs/maintainers/"):
            section_label = "Maintainers"
            section_slug = slug_for("docs/maintainers/README.md", slug_by_md)
        elif rel.startswith("docs/design/"):
            section_label = "Design"
            section_slug = slug_for("docs/design/README.md", slug_by_md)
        elif rel == "CHANGELOG.md":
            section_label = "Changelog"
            section_slug = slug_for("CHANGELOG.md", slug_by_md)
    if section_label and section_slug:
        sec_url = (
            f"{origin}/{prefix}/{section_slug}" if prefix else f"{origin}/{section_slug}"
        )
        out.append((section_label, sec_url))
    cur_slug = slug_for(rel, slug_by_md)
    if cur_slug:
        cur_url = f"{origin}/{prefix}/{cur_slug}" if prefix else f"{origin}/{cur_slug}"
        if cur_url == home_url:
            pass
        elif not out or out[-1][1] != cur_url:
            out.append((page_title, cur_url))
    return out


def sidebar_label_for_page(manifest: FleetSiteNav, md_rel: str, default: str) -> str:
    rel = _norm_rel(md_rel)
    if rel == "README.md":
        return "Journeys"
    for item in manifest.top_level:
        if _item_matches_rel(item, rel):
            return f"{item.label}"
    if rel.startswith("docs/maintainers/"):
        return "Maintainers"
    if rel.startswith("docs/design/"):
        return "Design"
    if rel == "CHANGELOG.md":
        return "Changelog"
    return default


def filter_nav_pages_for_sidebar(
    nav_pages: list[tuple[str, str, str]],
    current_md_rel: str,
    manifest: FleetSiteNav,
) -> list[tuple[str, str, str]]:
    """Section-local sidebar rail (manifest longest-prefix match)."""
    rel = _norm_rel(current_md_rel)
    if rel == "README.md":
        hubs: list[tuple[str, str, str]] = []
        seen: set[str] = set()
        for item in manifest.top_level:
            if item.single_href_md or not item.hub_href_md:
                continue
            nh = _norm_rel(item.hub_href_md)
            for p in nav_pages:
                if _norm_rel(p[2]) == nh and nh not in seen:
                    hubs.append(p)
                    seen.add(nh)
                    break
        for extra_rel in ("docs/start/README.md", "CHANGELOG.md"):
            for p in nav_pages:
                if _norm_rel(p[2]) == extra_rel and _norm_rel(p[2]) not in seen:
                    hubs.append(p)
                    seen.add(_norm_rel(p[2]))
                    break
        return sorted(hubs, key=lambda x: _norm_rel(x[2]).lower())
    best_item, best_prefix = _best_matching_nav_item(manifest, rel)
    if rel.startswith("docs/maintainers/") or rel == "docs/maintainers/README.md":
        best_prefix = "docs/maintainers/"
        best_item = None
    elif rel.startswith("docs/design/"):
        best_prefix = "docs/design/"
        best_item = None
    elif rel == "CHANGELOG.md":
        return [p for p in nav_pages if _norm_rel(p[2]) == "CHANGELOG.md"]
    prefixes: tuple[str, ...]
    if best_item is not None:
        prefixes = _sidebar_prefixes_for_item(best_item)
    elif best_prefix:
        prefixes = (best_prefix,)
    else:
        return nav_pages

    def in_rail(md_rel: str) -> bool:
        return any(_rel_matches_prefix(md_rel, pref) for pref in prefixes)

    out = [p for p in nav_pages if in_rail(_norm_rel(p[2]))]
    return out if out else nav_pages
