# Wiki B — Spoke translation

## 1. Purpose

Translate a `ks.interface/1` description into the spokes operators already have. Do not invent a native desktop toolkit or a native mobile app in this version.

## 2. Spoke map

| Interface spoke | Existing KSUX target | Lenses reading |
|-----------------|----------------------|----------------|
| web | `web` | The same React SPA in a browser |
| desktop | `electron` | The Electron window in [lenses-studio-shell.md](../lenses-studio-shell.md). Window chrome is unchanged. This contract describes what is inside the window |
| mobile | `mobile-web` | The same four objects, stacked. Requirement panels are one step at a time |

`native-mobile` stays a semantic handoff, as in the PPTX bridge. Lenses v1 does not design an iOS or Android client.

## 3. Theme on every spoke

The three spokes share `theme`. Desktop window chrome stays the operating-system chrome. The renderer inside the window uses the light palette or the dark palette. Mobile uses those same two palettes, stacked.

Lenses Studio records this pair in both the as-is and the to-be file:

| Role | Light | Dark |
|------|-------|------|
| bg | `#f8fafc` | `#070b12` |
| surface | `#ffffff` | `#111827` |
| text | `#0b1220` | `#f8fafc` |
| muted | `#334155` | `#cbd5e1` |
| accent | `#b45309` | `#fbbf24` |
| border | `#cbd5e1` | `#334155` |

## 4. Which KS composition

Use a shipped composition when the whole job matches.

| Job | Composition |
|-----|-------------|
| One open requirement: identity, stage, primary work, side inspection | `Frw` Forge record workspace |
| A list of requirements, agents, repos, or rollouts | Existing queue and table patterns. Do not mint a new hash for the list |

App-local React pages keep `components[].file` and leave `hash` empty.

## 5. Lenses first consumer

Files: `forge-lenses/docs/design/ux-interface/lenses-studio.as-is.json` and `lenses-studio.to-be.json`.

As-is rail, when optional surfaces are off: Home, Work, Projects, Deploy. Home is a launcher. Work opens Spec Flow inside Plan. Agent runtime sits under Settings.

To-be rail:

| Object | Job |
|--------|-----|
| Requirements | OpenSpec changes that need a person |
| Agents | Workcell runs, approvals, and verdicts |
| Repos | Repository, branch, and last run |
| Ship | Environments, Pipeline, and Flows |

A requirement uses `Frw` and five panels: Spec, Breakdown, Agent, Evidence, Ship.

Spec names the actions ask, plan, allocate next epic, and accept plan. Evidence names dual-wiki refresh. The requirements inbox holds an OpenSpec change and a non-spec blocker (dirty repo, unfinished gate, or studio not reloaded). Agents names verdict, needs approval, Element room, and the next reply, plus the action that links a run with no requirement yet. Gear keeps LLM, Fleet, Features, and Setup wizards.

Boundaries on the to-be shell:

- Lenses shows and approves.
- The workcell container executes the pack.
- Element remains the room for the replies `approved`, `audit`, `test`, `fix`, and `deploy`.

Chat, Sites, charts, and labs stay off that rail. Their as-is screens use `stay-optional` or `leave`.
