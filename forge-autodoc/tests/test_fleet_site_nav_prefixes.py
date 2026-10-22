"""Fleet site nav: multiple sidebar_prefixes per section."""

from __future__ import annotations

from pathlib import Path

from forge_autodoc.fleet_site_nav import (
    _active_top_id,
    filter_nav_pages_for_sidebar,
    load_fleet_site_nav,
    sidebar_label_for_page,
)


def _write_nav(tmp_path: Path, yaml_text: str) -> Path:
    p = tmp_path / "site-nav.yaml"
    p.write_text(yaml_text, encoding="utf-8")
    return p


def test_load_sidebar_prefixes_list(tmp_path: Path) -> None:
    nav_path = _write_nav(
        tmp_path,
        """
version: 1
brand_label: Forge Fleet
top_level:
  - id: operate
    label: Operate
    hub_href_md: docs/operate-301/README.md
    sidebar_prefixes:
      - docs/operate-301/
      - docs/operate/
      - docs/adr/
""",
    )
    manifest = load_fleet_site_nav(nav_path)
    op = manifest.top_level[0]
    assert op.sidebar_prefix == "docs/operate-301/"
    assert op.sidebar_prefixes == (
        "docs/operate-301/",
        "docs/operate/",
        "docs/adr/",
    )


def test_operate_secondary_prefix_active_and_sidebar(tmp_path: Path) -> None:
    nav_path = _write_nav(
        tmp_path,
        """
version: 1
brand_label: Forge Fleet
top_level:
  - id: operate
    label: Operate
    hub_href_md: docs/operate-301/README.md
    sidebar_prefixes:
      - docs/operate-301/
      - docs/operate/
""",
    )
    manifest = load_fleet_site_nav(nav_path)
    rel = "docs/operate/environments.md"
    assert _active_top_id(manifest, rel) == "operate"
    assert sidebar_label_for_page(manifest, rel, "Docs") == "Operate"
    nav_pages = [
        ("docs-operate-301.html", "Operate hub", "docs/operate-301/README.md"),
        ("docs-operate-environments.html", "Environments", rel),
        ("docs-learn-101.html", "Learn", "docs/learn-101/README.md"),
    ]
    rail = filter_nav_pages_for_sidebar(nav_pages, rel, manifest)
    slugs = {p[0] for p in rail}
    assert "docs-operate-environments.html" in slugs
    assert "docs-operate-301.html" in slugs
    assert "docs-learn-101.html" not in slugs
