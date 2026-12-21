# Arc Sidebar Match (`v1.0.156`)

Pixel-aligned Arc Browser (`1.169.0+`) sidebar experience for **Zen Browser (`1.27b+`)** in expanded single-toolbar layout (`272px`).

- **Homepage**: <https://github.com/0-V-linuxdo/zen-arc-sidebar-match>
- **Mod ID**: `a94f327c-60d0-4a24-b070-2cfcad693f43`
- **Encoding**: 100% 7-bit ASCII across `chrome.css`, `theme.json`, `preferences.json`, and `preferences.zh-CN.json` (safe for `nsIZenModsBackend::rebuildModsStyles(ACString)`).

## Highlights

- **Idle Sidebar Search Pill (`36px` / `12px`)**: Centered `14x14` Arc `icomoon U+E9CC` magnifier, `"Search or Enter URL..."` placeholder, mode-aware hover tint, and dynamic `:has()` right-edge fade for `1..5` hover-revealed tools/extensions.
- **Persistent Sidebar Slot on `Cmd+T`**: Keeps `zen.urlbar.replace-newtab = true` (`764px` centered command bar with independent `12px` card radius) while holding the sidebar Search slot steady.
- **Aligned `4x3` Essentials Grid (`47px` / `12px`, `8px` gap)**: Full-clarity unloaded/closed Essential icon guard and symmetric monochrome SVG contrast in Dark & Light modes.
- **Zero-Drift Tab & Folder State Rail (`0.0px`)**: Eliminates horizontal/vertical icon & title jumps across `[zen-pinned-changed="true"]` URL navigation and reset-button hover, `[soundplaying]`/`[muted]` trailing audio badges, camera/mic/PiP icon overlays, `24x24` Glance mini-tabs, inline tab/folder renaming, and `12px` recursive nested `zen-folder` trees.
- **Unified `36px` Split-View Pill & `32px` Compact Workspace Footer**.
- **Arc `1.178.2` Secondary Chrome & Micro-Surface Parity (`v1.0.153`)**: Restores frosted acrylic card blur on `Cmd+S` compact floating sidebar, aligns `Cmd+T` underlay (`12px`) and `ARC_CommandBar` suggestion tokens, styles `#statuspanel` link-preview pill, `28x28` top nav buttons, `Clear` divider action, `.zen-media-card` mini-player, top-right floating `Cmd+F` find card, bouncy press feedback, `.zen-workspace-scroll-to-tab` floating pill, and unread dots.
- **Dynamic `12`-Col LCM Favorites Grid, Web Split-View Handle & Opt-In Space Tint (`v1.0.156`)**: Auto-expands `1..3` leftover tail-row Favorites tiles evenly across the row while keeping `4/8/12` tiles `0.00pt` identical to `4x3`, replaces Zen's `2px` active web split-pane border with a `1px` Arc contour and pill dragger handle, and adds an opt-in `follow_space_theme` setting (default `false`).

## Native Zen Mod Settings (`Settings -> Zen Mods -> Arc Sidebar Match`)

`preferences.json` ships in idiomatic English (matching Zen `en-US` and Zen Mod Store conventions). To switch the Settings dialog labels to Simplified Chinese locally, copy `preferences.zh-CN.json` over `preferences.json` in your profile's `chrome/zen-themes/a94f327c-60d0-4a24-b070-2cfcad693f43/` folder (all 15 `property` keys and `value` tokens are 100% identical).

## Recommended Companion Pref

Set `browser.urlbar.formatting.enabled` to `false` in `about:config` for uniform Arc-style domain brightness across subdomains and apex domains in the sidebar pill.
- **Little Arc (`zen-little-window`) Parity**: Fixes Dark Mode `color-scheme` specificity inversion (`light-dark()` token desync), restores high-contrast top-left profile/container (`Default`) chip & tinted container pills, aligns URL bar & `Open in Space` controls with `ARC_LittleBrowser` tokens, and isolates `Opt+Cmd+N` mini command-bar windows from `272px` sidebar Search rules.
- **Cross-Surface Isolation (`v1.0.156`)**: Fixes Light Mode `#zen-toast` dark-on-purple contrast, locks Private Browsing dark polarity in Light Mode, isolates OAuth `[popup-window]` shells & `#sidebar-box` auxiliary sidebars / `#mainPopupSet` panel inputs from sidebar tile tokens, restores single-column Favorites in collapsed icon-only sidebars, activates floating `#urlbar` `color-scheme` sync (`:root#main-window`), and resolves `hover_reveal_tools` / `visual.contrast_polish` preference specificity.
