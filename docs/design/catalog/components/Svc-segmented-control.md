# Svc — Segmented Control

**Hash:** `Svc` · **Type:** component · **Family:** nav-layout · **Status:** active

Source: `components/nav_layout.py::render_segmented_control` · Showcase: `controls.html` `#sec-segmented-control`

## Purpose

Select one of a small set of mutually exclusive views without owning the panel content.

## Expected look

Adjacent options share a single enclosing track. The selected option has a distinct filled surface; its label stays legible when neighboring options receive focus. The keyboard outline must remain visible at the ends of the track. Compare `controls.html#sec-segmented-control`.

## Deterministic checks

Oracle scenarios (see `docs/design/nav-layout/oracles/Svc.json`):

- **svc-dom-present** — root `[data-ks-hash="Svc"]` visible; threshold 1.0 after scenario actions.

## Root element

```html
<div class="ks-nav--segmented-control" hash="Svc" data-ks-hash="Svc"
     data-ks-type="component" data-ks-name="segmented-control">
```
