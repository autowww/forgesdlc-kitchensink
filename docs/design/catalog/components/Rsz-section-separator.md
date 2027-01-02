# Rsz — Section separator

**Hash:** `Rsz` · **Type:** component · **Family:** layout-controls

## Purpose
Change the extent of a single adjacent layout section without initiating data reads. The owner supplies live bounds, axis extent, initial percentage and the target ID.

## Expected look
The gutter sits between the named section and its neighbor, aligned to their common edge. Use an 8px hit strip with a distinct focus outline on the host surface. The cursor points left/right for a vertical separator and up/down for a horizontal one. No handle appears on a fixed edge.

## Interaction and accessibility
Focus the named separator. Arrows move along the physical axis, including on reversed edges. Home and End choose the live minimum and maximum. Enter and double click reset. A cancelled drag restores the pre-drag extent. Owners call `sync` after changing external bounds.

## Deterministic checks
The `[data-ks-hash="Rsz"]` root must have `hash="Rsz"`, `data-ks-type="component"`, `data-ks-name="section-separator"`, an accessible name, `aria-controls`, orientation and a current percentage within its reported bounds. An orthogonal arrow must not change the value.
