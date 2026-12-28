# Wiki A — Authoring a KS interface

## 1. Purpose

A `ks.interface/1` file describes one application so a later refactor can move screens by slot. It is JSON because Kitchen Sink already validates JSON Schema, emits `visual-registry.generated.json`, and stores slide intent in `.ksux.json`. XML is not a second contract.

The file does not render UI. It does not replace product feature flags or route tables. Those remain the source of what the app does today. The as-is file records them. The to-be file records the intended shell.

## 2. One document, three spokes

Every interface lists the same spokes:

| Spoke | What the operator gets |
|-------|------------------------|
| web | The responsive browser reading |
| desktop | The Electron renderer reading. This is the existing KSUX target `electron` |
| mobile | The stacked mobile-web reading. Native iOS and Android stay semantic-only |

Platform differences go in `shell.targetOverrides` or `screen.targetOverrides`. Do not copy the screen list once per spoke.

## 3. Revisions

Write two files.

| Revision | Holds | Does not hold |
|----------|--------|----------------|
| `as-is` | The routes and jobs that exist now | `moves` |
| `to-be` | The shell you want, its screens, and one move per as-is screen id | A second copy of every old route |

A move disposition is `keep`, `replace`, `fold`, `stay-optional`, or `leave`. `targetSlot` names the to-be panel or object. It is `null` when the screen stays optional or is left as a probe.

The checker requires every as-is id to appear in exactly one move, and refuses `leave` on an essential screen.

## 4. Screen record

Required fields match the KSUX screen idea, plus the application layer:

- `id`, `title`, `archetype`, `primaryJob`, `states`, `elements`
- `route`, `tier` (`essential`, `optional`, `probe`, `redirect`), `rail`, `page`
- `components[]` with `name`, `file`, and `purpose`

`elements` stay short: a title and a summary, plus the primary regions when they matter. Do not invent a control tree for a lab page. Set `hash` on a component only when that region is an active Kitchen Sink composition, such as `Frw`.

## 5. Shell

`shell.rail` is the primary navigation. `shell.gear` is configuration. On a to-be file, `shell.objects` names the objects the rail opens, and each object may list panels.

`boundaries` is optional prose: what this product shows, and what another system still executes.

## 6. Theme

Every document carries `theme`. `modes` is exactly `light` and `dark`. There is no third palette. An operator preference of `auto` resolves to one of those two modes before paint. It is not a color set, and it is not a field in the file.

`theme.colors.light` and `theme.colors.dark` each name `bg`, `surface`, `text`, `muted`, `accent`, and `border` as `#RRGGBB`.

| Mode | Canvas | Type |
|------|--------|------|
| light | Near-white `bg` and `surface` | Near-black `text`. `muted` still clears the canvas |
| dark | Near-black `bg` and `surface` | Near-white `text`. `muted` still clears the canvas |

The same two palettes apply on web, desktop, and mobile. Do not put a separate palette in `targetOverrides`. The checker rejects a mid-gray canvas, light type on a light canvas, and dark type on a dark canvas. Body text must clear 7:1 against `bg`. Muted text must clear 4.5:1.

## 7. Check

From the Kitchen Sink repo root:

```bash
node tools/ux-interface/bin/check-interface.mjs \
  --as-is path/to/app.as-is.json \
  --to-be path/to/app.to-be.json
```

`--self-test` checks the one-screen fixture pair, requires the dangling fixture to fail, and requires the gray-canvas fixture to fail.
