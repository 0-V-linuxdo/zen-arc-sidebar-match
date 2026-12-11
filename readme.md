# Arc Sidebar Match

Local Zen Mod (not published to the store). Aligns the single-toolbar sidebar with Arc:

1. **Idle Search** — Arc-measured **36px** tall (`--zen-arc-idle-search-height`) and **12px** radius. Not 999px. Command bar keeps 15px and its own height. Leftover sidebar slot is the same 36px so cmd-bar toggle does not jitter.
2. **Essentials align with Search** — cancel native bleed.
3. **Cmd+T keeps a sidebar Search slot** — `zen.urlbar.replace-newtab` stays **true**. Fake magnifier + placeholder on leftover `#urlbar-container` while floating/newtab/extend. Do not hide `#identity-box`. Sidebar `#urlbar-container` is a constant 36px-tall slot (native leftover `margin-inline` / `--urlbar-container-height: 62px` / `border-radius-medium` caused Search jitter).
4. **Placeholder + hover** — overlay on `.urlbar-input-box::after` only.
5. **Footer** — in-flow at the bottom of the tab column (no min-height that clips `+`).
6. **Folder glyph** — 3D pale tab `#868CFF` / body `#1F2AFF` / stroke `#ECEDFF`. Do **not** solid-fill both faces or set `userIcon`.
7. **Content frame** — `#zen-appcontent-wrapper` uses the same `--zen-arc-sidebar-gradient` as the sidebar (not `--zen-arc-canvas-*`).

Profile chrome still owns 272px sidebar, 4-col essentials, Fun color tokens, and the History essential icon.

## Toggle

Settings → Zen Mods → **Arc Sidebar Match**.
