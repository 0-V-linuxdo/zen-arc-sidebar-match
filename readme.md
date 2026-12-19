# Arc Sidebar Match

Local Zen Mod (`1.0.139`, not published to the store). Aligns Zen Browser (`1.27b+`) single-toolbar sidebar with Arc:

1. **Idle Search (`36px` tall, `12px` radius)** — Arc-measured `--zen-arc-idle-search-height: 36px`, `12px` corner radius, `14×14` Arc magnifier glyph at `0.4` alpha, and `"Search or Enter URL…"` overlay on `#urlbar-container::after`. Command bar keeps `15px` radius and its own native height/width (`764px` centered).
2. **Right-side hover controls & unified More Tools entry (`#zen-site-data-icon-button`)** — Restores Zen `1.27b`'s two-sliders unified Site Data & Extensions button (`#zen-site-data-icon-button` inside `#identity-box`) at the rightmost slot on loaded tabs (`left: 230px`), with pinned toolbar extensions aligned to its left (`24×24px` non-overlapping hitboxes, `26px` pitch / `2px` gap, `6px` radius). Automatically shifts pinned extensions right on empty tabs, dynamically adjusts `#urlbar-container::after` right-edge fade stops (`mask-image`) for 1–5 visible icons, preserves pill hover fill (`--zen-arc-pill-hover`, light/dark mode aware) while extension or More Tools popups are open, and hides all right-side icons cleanly during in-place URL editing or `Cmd+T` floating command bar.
3. **Essentials align with Search** — Cancels native bleed so the 4-column Essentials grid aligns flush with the left and right edges of the Search pill.
4. **Cmd+T keeps a sidebar Search slot** — `zen.urlbar.replace-newtab` stays **true**. Leftover `#urlbar-container` remains a constant `36px`-tall slot with idle Search chrome and hover isolation so toggling `Cmd+T` never jitters or turns transparent.
5. **Footer** — In-flow `32px` footer row (`+4px` bottom inset) at the bottom of the tab column, inward `±8px` end buttons, and `2px` workspace icon spacing.
6. **Folder glyph** — Single electric-blue 3D folder chip (pale tab `#868CFF` / front body `#1F2AFF` / highlight stroke `#ECEDFF`) without mutating folder `userIcon`.
7. **Content frame** — `#zen-appcontent-wrapper` shares `--zen-arc-sidebar-gradient` with the sidebar.

Profile chrome (`userChrome.css`) owns the `272px` sidebar width, 4-column Essentials (`47px` height, `12px` radius, `8px` gap), Fun space indigo tile tokens, workspace icons, and the History essential `time.svg` icon.

## Toggle

Settings → Zen Mods → **Arc Sidebar Match**.
- `1.0.138`: 12px linear folder/child-tab tree indentation, Arc unified split-view pill rows, and Light-Mode 5-Space palette & active icon contrast.
- `1.0.139`: Restore native branding/primary-button tokens & popup scoping so `#zen-unified-site-data-panel` circular Settings icons (`Autoplay`, `Tracking Protection`, `Developer Mode`), header active buttons, and Light/Dark panels render crisply; unclip urlbar extension counter badges and center tab audio overlays.
