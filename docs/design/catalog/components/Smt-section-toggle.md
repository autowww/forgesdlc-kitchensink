# Smt — Section toggle

**Hash:** `Smt` · **Type:** component · **Family:** layout-controls

## Purpose
Offer the permitted transitions for one named section, independently of its sibling sections. Owners guard unsaved work before accepting a requested mode.

## Expected look
A compact group of text buttons sits on the section header or on the external restore strip. Display the destination verbs, never the current mode. An empty collapsed body still leaves Restore visible. In a narrow host, wrap the group before clipping the verbs.

## Accessibility
Each button names both the action and the section. The group precedes the controlled body and stays reachable when the body has no children. After remounting the owner returns focus to a visible transition button.

## Deterministic checks
The `[data-ks-hash="Smt"]` group has `hash="Smt"`, `data-ks-type="component"` and `data-ks-name="section-toggle"`. Every button uses `type="button"` with `aria-controls`. A two-mode section exposes exactly one transition; a three-mode section exposes two. Clicking a transition requests that mode once without submitting a surrounding form.
