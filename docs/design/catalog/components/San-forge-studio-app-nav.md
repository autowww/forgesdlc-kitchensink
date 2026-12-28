# San — ForgeStudioAppNav

**Hash:** `San` · **Type:** react-primitive · **Family:** enterprise-app · **Status:** active

Horizontal primary navigation for Forge Studio SPAs. Implements shell lane **DET.STUDIO.TITLE_NAV_MATCH** with **DET.APP.PERSISTENT_CHROME**.

## Purpose

Persistent top navigation row under the studio header. Calm matte chrome — not spatial.

## Root element

```html
<nav hash="San" data-ks-hash="San"
     data-ks-type="react-primitive" data-ks-name="forge-studio-app-nav"
     class="forge-studio-app-nav" aria-label="Studio navigation">
```

## Assets

| Asset | Path |
|-------|------|
| React | `react/ForgeStudioAppNav.tsx` |
| CSS | `css/forge-studio-app-nav.css` |
| Factory | `js/ks-studio-app-nav.js` (`createStudioAppNav`) |

## Accessibility

- `aria-label` on `<nav>`; active link uses `aria-current="page"`.
- Horizontal scroll via keyboard when overflow (`overflow-x: auto`).

## Enterprise use

| Enterprise use | Related ENT.APP | Related DET |
|----------------|-----------------|-------------|
| Studio shell navigation | ENT.APP.01 | `DET.STUDIO.TITLE_NAV_MATCH`, `DET.APP.PERSISTENT_CHROME` |
