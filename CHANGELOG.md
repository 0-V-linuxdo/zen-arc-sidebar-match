# Changelog

All notable changes to **Arc Match** (`zen-arc-sidebar-match`) are documented in this file.
Every visual and geometric milestone is verified at `@2x` Retina resolution against native macOS **Arc 1.178.2 (`Build 93916`)** on **Zen Browser 1.27.1b** (Gecko 162.0.1).

## [1.0.224] - 2026-12-24

### Fixed
- **Deep Multi-Zone Ghidra-Decompiled Arc `1.178.2` Closures (`SB29-01..08`)**:
  - **Zone 3 `4x3` Essentials Bottom-Right `17x17pt` Audio Badge & Zones 5-6 `24x24pt` `8px`-Radius Tab Audio Box (`SB29-01`)**: Relocated Essentials audio/mute `.tab-icon-overlay` from `top: 2px; right: 2px; 14x14px` to decompiled `bottom: 3px; right: 3px; 17x17pt` circular badge (`88%` `--arc-pop-solid` `#fcfcfe / #242626` backdrop + `0 1px 2px rgba(0, 0, 0, 0.22)` shadow + accent hover), aligned standard tab `.tab-audio-button` to `24x24pt` `8px` radius, suppressed `.tab-secondary-label`, and restored `+22.0pt` of readable title width on silent drifted `[zen-pinned-changed="true"]` tabs.
  - **Zones 3, 5 & 6 Decompiled `EmptyFavicon.svg` `14x14pt` Squircle Fallback & Zero Favicon Plate (`SB29-02`)**: Replaced Firefox's `defaultFavicon.svg` wireframe globe on missing/broken `.tab-icon-image` slots with Arc `1.178.2`'s `14x14pt` two-layer translucent squircle (`#FAFBFF @ 0.10` + `#86888D @ 0.20`) centered inside the `16x16pt` (`x = 18..34pt`) icon box, and guaranteed zero unintended background plate behind favicons.
  - **Zones 3, 5 & 6 `20x20pt` Concentric Arc Ring Loading Spinner (`SB29-03`)**: Replaced Firefox's `480px` `steps(30)` bouncing horizontal dots on `.tab-throbber[busy]::before` with Arc's `20x20pt` concentric `0.75s linear` `1.5px` accent ring (`x = 16..36pt`, `cx = 26.0pt`, with `prefers-reduced-motion: reduce` static ring guard).
  - **Split View Sidebar Row `1x11pt` `0.15` Inner Divider & Per-Pane Hover (`SB29-04`)**: Calibrated `tab-group[split-view-group]` inner pane separator `::after` from `16px` to `1x11pt` in `--arc-divider` (`0.15` alpha), restored individual `9px`-radius hover highlight (`0.08` Light / `0.12` Dark) on unselected split sub-panes, and locked active Split View hover strictly to `--arc-active` (`0.85 / 0.20`).
  - **Zero-Jump Inline Rename Capsule (`#tab-label-input`) Across Tabs, Folders & Space Header (`SB29-05`)**: Styled `#tab-label-input` as Arc's `28pt` `10px`-radius (`24pt / 8px` on Space header) `--arc-pop-solid` focus capsule with a `2px` `55%`-accent focus ring and `-6px / 31px / -7.5px` inline padding compensation, locking edited text to `x = 44.00pt` (`+ depth * 16.0pt` on folders, `46.00pt` on drifted pinned tabs, `42.00pt` on Space header) with `0.00pt` horizontal jump.
  - **Drag-and-Drop `2px` Insertion Bar (`x = 16..256pt`) & `zen-folder[dragover="true"]` Surface (`SB29-06`)**: Inset `.tab-drop-indicator` to `x = 16.0..256.0pt` (`2px` height, `2px` radius, accent fill), added `zen-folder[dragover="true"]` `12px`-radius `--arc-hover` (`0.10 / 0.15`) drop-into highlight, and matched `[zen-drag-placeholder="true"]` corner radius.
  - **Unfocused Window `0.72 + saturate(0.6)` Sidebar Desaturation & Command Bar `0.05` Hover + `22pt` Action Pill (`SB29-07`)**: Added smooth `opacity: 0.72; filter: saturate(0.6)` unfocused dimming on sidebar body zones (respecting `mod.arc-sidebar-match.shell.inactive_dim_foreground`), calibrated floating Command Bar `.urlbarView-row:hover` to `0.05`, and upgraded `"Switch to Tab"` `.urlbarView-action` into Arc's `22pt` `6px`-radius `11.5px/500` accessory pill (`0.05` resting -> `0.18` white on `[selected]`).
  - **Non-Native XUL Context Menu (`menupopup`) `8px` Frosted `Neutral15` Surface & Color-Only `MenuDisabledText` (`SB29-08`)**: Aligned XUL `menupopup` to `8px` radius, `5px` padding, `0.86` frosted `#fcfcfe / #242626` surface, `22pt` `4px`-radius items with system `AccentColor` hover, `5px 10px` `0.10` separators, and color-only `#ababab / #797881` (`opacity: 1`) disabled items.

## [1.0.223] - 2026-12-24

### Fixed
- **Docked Sidebar URL Capsule `#remote-control-box` Suppression & `16px` Folder Step `!important` Lock (`SB28b`)**: Suppressed Gecko's `#remote-control-box` (`26pt` robot badge) inside the docked sidebar browsing `#urlbar` so `#urlbar-input` stays locked to exact `x = 21.00pt` (HTTPS) and `x = 42.00pt` (insecure HTTP) even under Marionette/WebDriver sessions, and promoted default `:root#main-window` `--zen-arc-folder-step: 16px !important` (`--zen-arc-folder-step-num: 16 !important`) so unset profiles resolve `16.0pt` per folder depth deterministically.

## [1.0.222] - 2026-12-24

### Fixed
- **Deep Multi-Zone Ghidra-Decompiled Arc `1.178.2` Closures (`SB28-01..08`)**:
  - **Zone 1 macOS `[zen-window-buttons-reversed="true"]` Selector Fix & `ArcButtonStyle` (`SB28-01`)**: Fixed dead `:not([zen-window-buttons-reversed="true"])` guards on macOS left-traffic-light windows (restoring `1px` centered `.titlebar-buttonbox-container` alignment, `4px` sidebar-toggle spacing, and `0px` left customization-target padding while keeping `Back / Forward / Reload` locked to `x = 168..196 / 202..230 / 236..264pt`), and aligned all Zone 1 toolbar buttons to `ArcButtonStyle` (`6px` radius, `GrayA11` `0.565 / 0.592` resting, `GrayA8` `0.220 / 0.249` disabled, `GrayA4` `0.071 / 0.077` hover, `GrayA5 / GrayA12` + `scale(0.95)` press, and `0.55x` unfocused dimming).
  - **Zone 2 `CommandBarPlaceholderView` `13.0pt / 34.0pt` Text Columns, `0.60 / 0.30` Ink & Insecure HTTP Lock (`SB28-02`)**: Locked loaded docked URL text start to `13.0pt` (`x = 21.00pt`) and placeholder/icon-present text start to `34.0pt` (`x = 42.00pt`, collinear with Space Header title), calibrated resting URL ink to `0.60` (`hover` `0.90`) and placeholder ink to `0.30 / 0.35`, revealed a `22x22pt` (`left: 7px`, `x = 15..37pt`) coral-red lock-warning slot (`#F53714 / #F25E6B` at `0.75 / 0.95`) exclusively on insecure HTTP pages, and refined trailing URL action buttons to `7px` radius with `GrayA4` hover.
  - **Zones 4-6 Decompiled Row Surface Hierarchy (`SB28-03`)**: Calibrated active tab, Split-View, Glance host, and collapsed active-folder pills to `TabCellBackgroundCurrent` (`rgba(255, 255, 255, 0.85)` + `0 1px 3px rgba(0, 0, 0, 0.20)` in Light; flat `rgba(255, 255, 255, 0.20)` with `box-shadow: none` in Dark), raised unselected tab & folder hover to `TabCellBackgroundHovered` (`rgba(14, 15, 16, 0.10)` Light / `rgba(250, 251, 255, 0.15)` Dark), and isolated `+ New Tab` hover on `NewTabPageButtonBackground Hovered` (`0.06` Light / `0.075` Dark).
  - **Zones 4-6 `16.0pt` Default Folder Tree Indentation (`SB28-04`)**: Updated default `--zen-arc-folder-step` (`12px -> 16px`), `--zen-arc-folder-step-num` (`12 -> 16`), and `mod.arc-sidebar-match.folder.tree_indent` `defaultValue` (`"16px"`) to match `SidebarCellConstants.indentationPerLevel = 16.0pt` while keeping full `8px / 12px / 16px / 20px` reactive preference bindings.
  - **Zones 4-6 `SidebarCellButtonCloseContentView` `8px` Action Box & Folder `'-'` Parity (`SB28-05`)**: Updated `.tab-close-button` and `.tab-reset-button` from `6px` to `8px` corner radius with `0.065` `--arc-press` hover tint and `0.50 -> 0.90` glyph elevation, and unified `zen-folder` header `.tab-reset-button` (`18x18` `close.svg` at `r = 255pt`) into the same `24x24pt` `8px`-radius `14x2px` (`rx=1`) `'-'` minus button on the `r = 258.0pt` right rail.
  - **Zone 5 Drifted Pinned Tab `'/'` `TabCellSlash`, `36pt` Region-0 Hover & `"Back to Pinned URL"` Subtitle (`SB28-06`)**: Added decompiled `4x15pt` round-cap `'/'` `TabCellSlash` (`0.30` alpha at `x = 38..42pt`, shifting drifted title `+2.0pt` to `x = 46.00pt` while keeping favicon locked at `x = 18..34pt`), `36x36pt` (`x = 8..44pt`) Region-0 left-icon hover capsule (`0.05` Light / `0.10` Dark), and 2-line `"Back to Pinned URL"` (`11px`) hover subtitle.
  - **Zones 5-6 Unloaded / Sleeping Tab Hierarchy (`SB28-07`)**: Styled unselected `[pending]` / `[discarded]` tabs with `0.50` secondary title ink and `0.62` softened favicons.
  - **Zone 4 Space `'...'` Button & Zone 7 Floating Scroll Pill / MiniPlayer (`SB28-08`)**: Refined Space Header `.zen-workspaces-actions` to `24x26pt` (`7px` radius, steady `GrayA11`, `0.1s` delayed reveal), `.zen-workspace-scroll-to-tab` to `26pt` height with `0.5px` neutral hairline border, and `#zen-media-controls-toolbar .zen-media-card` to `--arc-active` surface elevation with `26x26pt` `6px`-radius controls.

## [1.0.221] - 2026-12-24

### Fixed
- **Eliminated Double `2px` Inline Margin Between `#tabbrowser-arrowscrollbox-periphery` and `#tabs-newtab-button` (`SB27d`)**: Zeroed `#tabbrowser-arrowscrollbox-periphery` `margin-inline: 0` (`x = 6.0..266.0pt`, `w = 260.0pt`) while keeping a single `margin-inline: 2px` on `#tabs-newtab-button#tabs-newtab-button`, locking `+ New Tab` to exact `x = 8.0..264.0pt` (`w = 256.0pt`), `+` icon to `x = 18.0..34.0pt`, and `New Tab` label to `x = 44.0pt`.

## [1.0.220] - 2026-12-24

### Fixed
- **Zero-Centering Anchor on `#tabbrowser-arrowscrollbox-periphery` & Live Hot-Reload Divider Width Guard (`SB27c`)**: Forced `justify-content: flex-start` and `margin-inline: 0 auto` on `#tabbrowser-arrowscrollbox-periphery > #tabs-newtab-button` so XUL `pack="center"` does not shift the `256pt` `+ New Tab` row `+2pt` to `x = 10..266pt` (locking exact `x = 8.0..264.0pt`, icon `x = 18.0pt`, text `x = 44.0pt`), and pinned `.pinned-tabs-container-separator` `max-width: 260px` (`x = 18.0..254.0pt`) across live stylesheet hot-reloads.

## [1.0.219] - 2026-12-24

### Fixed
- **Live Mac mini `@2x` DOM Zero-Delta Micro-Calibrations (`SB27b`)**:
  - **Zone 1 Top-Right Navigation Cluster `x = 168..264pt` Rail Lock on macOS**: Removed the `:not([zen-window-buttons-reversed="true"])` guard (which evaluates false on macOS left-traffic-light windows where Zen sets `zen-window-buttons-reversed="true"`) and calibrated `#zen-sidebar-top-buttons-customization-target` `padding-inline-end: 2px` inside `x = 6..266pt` `#zen-sidebar-top-buttons`, locking `Back` / `Forward` / `Reload` to `x = 168..196 / 202..230 / 236..264pt` (`cx = 182.0 / 216.0 / 250.0pt`, `Reload` flush with `264.0pt` right sidebar rail).
  - **Zone 6 `+ New Tab` (`#tabs-newtab-button`) Exact `x = 8..264pt` (`256pt`) Alignment**: Accounted for `#tabbrowser-arrowscrollbox-periphery` starting at `x = 8.0..268.0pt` (`w = 260pt`), using `margin-inline-start: 0; margin-inline-end: 4px; width: calc(100% - 4px);` to lock `#tabs-newtab-button` to `x = 8.0..264.0pt` (`w = 256.0pt`), `+` icon at `x = 18.0..34.0pt`, and text at `x = 44.0pt`.
  - **Zone 8 `#zen-library-download-list` Pre-Allocated Hidden Slots Collapse**: Added flat `:not(:has(> :not([hidden])))` guard to collapse `#zen-library-download-list`'s `10pt` phantom box when all 4 pre-allocated `.zen-library-download-list-download` slots are `[hidden]`.

## [1.0.218] - 2026-12-24

### Fixed
- **Live Mac mini `@2x` DOM & Ghidra-Decompiled Arc `1.178.2` Multi-Zone Closures (`SB27-01..08`)**:
  - **Zone 3 `4x3` Essentials Constant Drop Shadow, Selected `2px` Inner Ring & Press Physics (`SB27-01`)**: Replaced the legacy `0.5px` top inset highlight with Native Arc's constant `0 1px 2px rgba(0, 0, 0, 0.10)` tile drop shadow across all states (`AppTrayItemBackgroundView` `F-03/F-05`), aligned selected tiles to `0.80` (light) / `0.45` (dark) white fill + `inset 0 0 0 2px` inner ring (suppressing `.tab-background::before` favicon wash), and added `scale(0.992)` micro-press feedback.
  - **Zone 4 Space Title Header `0.30 / 0.45` Resting Hierarchy & `x = 42.0pt` Origin (`SB27-02`)**: Calibrated resting `.zen-current-workspace-indicator-icon` (and child SVG/image) from `0.80` to `ForegroundTertiary` `0.30` and resting `.zen-current-workspace-indicator-name` to `SidebarForegroundDarker` `0.45` with `0.1s`-delayed hover elevation to `ForegroundPrimary` (`0.90` light / `0.80` dark), and shifted title start `-1.5pt` (`43.5pt -> 42.0pt`, `2.0pt` left of `44.0pt` tab titles per `spaceHeaderSlot.test.ts`).
  - **Zones 5-6 Pinned-to-Today `x = 18..254pt` Rail, Single `0.5px` `0.15` Hairline & `10pt Bold` `0.30` `Clear` Button (`SB27-03`)**: Corrected `.pinned-tabs-container-separator` `padding-inline` inside the `x = 6..266pt` scroll container from `18px` (`x = 24..248pt` double-inset) to `12px` (`x = 18..254pt`), stripped native XUL `toolbarseparator` border artifacts to a single `0.5px` `0.15`-alpha hairline, and aligned `.zen-workspace-close-unpinned-tabs-button` (`Clear`) from `10px/500` `0.92` to `10px/700 Bold` resting `0.30` (`ForegroundTertiary`, hover `0.90/0.80`, active `0.594/0.528`, zero pill background per `todayHeader.test.ts`).
  - **Zone 6 `+ New Tab` `x = 8..264pt` (`256pt`) Right-Overflow Fix & Resting/Active Row Contrast (`SB27-04`)**: Eliminated `#tabs-newtab-button`'s `+4pt` right overflow (`r = 268pt -> 264pt`, `w = 256pt` while keeping icon `x = 18.0pt` and text `x = 44.0pt` unchanged), and calibrated resting loaded tab/folder labels from `0.92/0.93` in dark mode to `SidebarCellConstants` `0.90` (light) / `0.80` (dark) against `#0E0F10` / `#FFFFFF` active contrast.
  - **Zones 5-6 Multi-Select Contiguous `3px` Corners, `scale(0.992)` Press & Drifted Tooltip Guard (`SB27-05`)**: Merged touching inner corners of adjacent `[multiselected]` tabs to `3px` at `0.10` fill with zero border/shadow (`P-03`), reset individual CSS `scale: none` so `:active` `transform: scale(0.992)` does not compound with Zen's `scale: 0.97` + `0.065` press fill, and suppressed `#tabbrowser-tab-tooltip` when hovering `.tab-reset-pin-button`.
  - **Zone 8 Bottom Footer `32x32pt` `x = 8..40 / 232..264pt` Rail, `ARCUI.PlusMenuIcon` `14.4x2px` Cross & Empty Download-List Collapse (`SB27-06`)**: Expanded outer footer buttons from `28x28pt` (`x = 10..38 / 234..262pt`) to `32x32pt` flush on `x = 8..40pt` and `x = 232..264pt` at `y = 880..912pt` (`8.0pt` bottom inset, zero icon-centroid jump, `6px` `ArcButtonStyle`, plus Zone 1 `Reload` locked to `264.0pt`), replaced `19x19` `plus.svg` with code-drawn `14.4x2px` (`rx=1`) perpendicular rounded bars (`FUN_100af0d74`), and collapsed empty `#zen-library-download-list` (`10pt -> 0pt`).
  - **Zone 8 Bottom Space Switcher `0.50 / 0.35` Grayscale & `6px` Hover Physics (`SB27-07`)**: Updated Space switcher buttons to `6px` radius, full `opacity: 1` unfiltered active icons, `grayscale(1)` at `0.50` (light) / `0.35` (dark) when inactive (`@0x1027d5a6c`), `0.70` + `GrayA4` on inactive hover, and `scale(0.95)` on press.
  - **Zone 7 `ShinyToastView` Surface (`SB27-08`)**: Aligned `#zen-toast-container .zen-toast` to `42px` minimum height, `10px 12px` padding, `12px` radius, subtle top-to-bottom specular highlight gradient, `0.30` border, and `0 4px 16px rgba(0, 0, 0, 0.20)` shadow (`FUN_1018f4418`).

## [1.0.217] - 2026-12-24

### Fixed
- **Deep Multi-Zone Zen-vs-Arc `1.178.2` Decompiled Sidebar Closures (`SB26-01..07`)**:
  - **Docked URL Bar & `4x3` Essentials Zero-Tooltip Parity (`SB26-01`)**: Suppressed hover `<tooltip>` popups on the docked sidebar `#urlbar` and its inner icons (`CommandBarPlaceholderView` / `CommandBarIconView`, `tooltip-urlbar.md`, while preserving Zone 1 `Back`/`Forward`/`Reload` and floating `Cmd+T`/`Cmd+L` tooltips) and suppressed `#tabbrowser-tab-tooltip` / `#tab-preview-panel` on `4x3` Essentials tiles (`tooltip-favorites.md`, while preserving audio mute button tooltips and Zen `1.27b` Integration preview panels); disabled continuous 60fps idle GPU shimmer on `#zen-site-data-icon-button[boosting] .zen-site-data-boost-animation`.
  - **Decompiled `14px` Sidebar Row Typography & `600` Semibold Folder/Space Hierarchy (`SB26-02`)**: Aligned sidebar row typography 1:1 with Native Arc `1.178.2` (`font-sizes.md`): tab titles and tab `#tab-label-input` upgraded from `13px` to `14px / 400` (`500` when selected, `line-height: 18px`), folder titles and folder `#tab-label-input` upgraded from `13px / 400` to `14px / 600` Semibold (`listHeader`), Space Title Header (`.zen-current-workspace-indicator-name`) upgraded from `500` to `13px / 600` Semibold, and `.tab-editor-container` / `#tab-label-input` locked to a `28px` unclipped box for Latin descenders and CJK IME underlines.
  - **Decompiled `SidebarCellButtonCloseContentView` `24x24` Action Box & `14x2px` Rounded `'-'` / `'x'` Glyphs (`SB26-03`)**: Calibrated loaded pinned tab `.tab-reset-button` (`'-'` horizontal minus bar) and unpinned/unloaded `.tab-close-button` (`+-45deg` `'x'` cross) from Zen's spindly `15x1.5px` / `12x1.5px` (`20x20px` box) to Native Arc's crisp even-pixel `14x2px` (`border-radius: 1px`, `4px @2x`) bars inside a `24x24px` (`6px` radius) hover button (`pinned-hover.md S2.4`).
  - **`+ New Tab` `14px` Label, `13.086px` Centered Plus & Split Resting Ink (`SB26-04`)**: Upgraded `#tabs-newtab-button` to `14px / 400` text, centered a `13.1px` medium `+` glyph inside the `16x16px` icon slot (preserving `x = 44.5pt` text start), and applied Native Arc's split resting ink (`0.50 / 0.50` icon vs `0.30` light / `0.45` dark label, `newtab-plus.md S2 & S4`).
  - **Space Title Header `8px` `0.1s`-Delayed Hover Card & `GrayA11` Actions (`SB26-05`)**: Aligned `.zen-current-workspace-indicator::before` to an `8px`-radius card (`rgba(14, 15, 16, 0.05)` light / `rgba(250, 251, 255, 0.10)` dark) with Native Arc's `0.1s` entry delay and `0s` exit delay, plus `GrayA11` trailing `.zen-workspaces-actions` hover wash (`space-header-idle.md S1-S5`).
  - **Pinned-to-Today `16px` Divider Row at `18px` Inset & Empty Folder Gap Guard (`SB26-06`)**: Calibrated `.pinned-tabs-container-separator` to `16px` height, `18px` horizontal inset (`x = 18..254pt`), and `gap: 8px` (`todayHeader.test.ts`), and zeroed collapsed/empty `zen-folder > .tab-group-container` vertical padding/gap (`rowPitch.test.ts`).
  - **Bottom Footer Bar `GrayA11` (`0.565 / 0.592`) Resting Contrast (`SB26-07`)**: Calibrated resting outer `#zen-sidebar-foot-buttons` icons from `0.72 / 0.62` to exact decompiled `GrayA11` (`rgba(0, 0, 0, 0.565)` light / `rgba(255, 255, 255, 0.592)` dark, `bottom-bar.md S5 / S7.4`).

## [1.0.216] - 2026-12-24

### Fixed
- **1:1 Decompiled Native Arc `1.178.2` `ArcTooltip` Geometry, Asymmetric Callout Corners, Neutral `#2B2B2B` / `#FFFFFF` Palette & Spurious `"Group"` Line Suppression (`SB25-01..03`)**:
  - **Decompiled `ArcTooltip` Bubble Shape, Palette & Single Hairline Rim (`SB25-01`)**: Aligned all chrome `<tooltip>` surfaces 1:1 with Native macOS Arc `1.178.2`'s decompiled `ArcTooltip` specification (`FUN_100de71d8`, `FUN_100ddafa0`, `DAT_1036d3790 = [3, 14, 14, 14]`): asymmetric callout corners (`3px 14px 14px 14px` when opening below cursor, automatically flipping to `14px 14px 14px 3px` on `[side="bottom"]` / `[position^="before"]`), pure solid non-material `#FFFFFF` (light) / `#2B2B2B` neutral charcoal (dark, replacing bluish `#1E1E2A`), `12px` weight-`600` (`16px` line-height) title, `11px` weight-`400` (`14px` line-height) `0.66`-alpha subtitle, `min-height: 28px`, `10px` inline padding, and a single `inset 0 0 0 1px` rim (`transparent` in light mode, `rgba(255, 255, 255, 0.10)` in dark mode) with zero outer `2px @2x` grey border ring and zero stepped top inner bevel.
  - **Eliminated Spurious `"\nGroup"` / `"\nUnnamed Group"` Second Bold Line on Pinned Tabs (`SB25-02`)**: Suppressed Firefox `Tabbrowser.sys.mjs:10090` `Tabbrowser.#isFirstOrLastInTabGroup()` `"\nGroup"` / container / audio suffix lines inside `#tabbrowser-tab-tooltip` across both light-DOM and Native Anonymous Content (`> .tooltip-label`) paths preserving `nsMenuPopupFrame` flex layout (`white-space: pre`) with a `0px` `::before` width-strut and `position: absolute` opaque `::after` Row-2 surface shield, reducing expanded 2-line renameable tab tooltip height from `56.5pt` (`113px @2x`) to crisp `41.0pt` (`82px @2x`) and locking 1-line Essential/collapsed tab tooltips to exact `28.0pt` (`56px @2x`).
  - **Unified `#tab-preview-panel` with `ArcTooltip` Variant 1 (`SB25-03`)**: Aligned `#tab-preview-panel` with the same `#FFFFFF` / `#2B2B2B` solid surface, `0.66`-alpha secondary URI ink, and single `1px` `0.10`-alpha inset rim.

## [1.0.215] - 2026-12-24

### Fixed
- **Live Mod Hot-Reload (`ZenStyleSheetCache`) Tooltip Parsing & 1:1 Arc `SidebarCellTooltipView` Subtitle (`SB24-01..02`)**:
  - **Eliminated `@-moz-document` Silent Drop in `zen-themes.css` (`SB24-01`)**: Unwrapped all chrome `<tooltip>` rules from `@-moz-document url("chrome://browser/content/browser.xhtml")` (and migrated the legacy `print.html` block to `:root:has(#print-button)`), achieving `0` `@-moz-document` blocks codebase-wide. `ZenMods.mjs` compiles `chrome/zen-themes.css` via `nsIZenModsBackend.rebuildModsStyles()` (`ZenStyleSheetCache`) at Author-sheet origin where Gecko Stylo silently rejects `@-moz-document` (Bugzilla 1035091); removing `@-moz-document` makes all tooltip rules apply immediately on live mod toggle/reload without restarting Zen.
  - **1:1 Native Arc `1.178.2` `SidebarCellTooltipView` (`Arc/TabCellState.swift`) Two-Line Tab Hover Card (`SB24-02`)**: Replicated Native Arc's two-line hover tooltip on expanded renameable sidebar tabs (`Line 1`: tab title at `12px / 550`; `Line 2`: muted `"Double-click to rename"` plus zh-locale CSS escape subtitle at `11px / 400 / 0.54` matching `ZenTabRenamer.mjs`), collapsed `#tabbrowser-tab-tooltip`'s unpopulated light-DOM `.places-tooltip-box` (`Tabbrowser.sys.mjs:10177`), and switched `#bhTooltip` `.places-tooltip-uri` collapse from `:not(:empty)` to `:not([hidden])` to preserve XUL `[value]` URLs (`browser-places.js:993`).

## [1.0.214] - 2026-12-23

### Fixed
- **1:1 Native Arc `1.178.2` Chrome Hover Tooltips & Tab Hover Preview Alignment (`SB23-01..02`)**:
  - **All XUL & Anonymous Chrome `<tooltip>` Surfaces (`SB23-01`)**: Styled `#tabbrowser-tab-tooltip` (active by default in Zen where `browser.tabs.hoverPreview.enabled = false`), `#dynamic-shortcut-tooltip`, `#bhTooltip`, `#aHTMLTooltip`, `#back-button-tooltip`, `#forward-button-tooltip`, `#trust-icon-tooltip`, `#tracking-protection-icon-tooltip`, and document-level native anonymous `browser.xhtml` tooltips (`xul.css:53`) as crisp single-hairline `8px` Arc frosted pills (`5px 10px` padding, `12px` SF Pro Text `500`, `rgba(250, 251, 255, 0.96)` light / `rgba(30, 30, 42, 0.96)` dark, `1px` single border + `0.5px` inner top specular highlight), completely eliminating Firefox's raw `#2B2A33` double-bordered charcoal box without triggering macOS popup-frame outer shadow clipping.
  - **Rich Tab Hover Preview Card & Per-Space Polarity Sync (`SB23-02`)**: Unified `#tab-preview-panel` (`browser.tabs.hoverPreview.enabled = true`) with the same Arc popover palette, typography (`12.5px` title + `11px` `0.58` muted domain), `12px` outer card / `8px` inner thumbnail hairline, and per-Space `[zen-should-be-dark-mode]` `color-scheme` sync; added optional `mod.arc-sidebar-match.tabs.hide_expanded_tooltip` preference (`default: false`).
- **Mac mini `@2x` 8-Zone Zen-vs-Arc Precision Closures (`SB23-03..05` & Default-True Guard)**:
  - **Zone 1 Top Header Right Plumb (`SB23-03`)**: Shifted `Back`, `Forward`, and `Reload` centers by `-2.0pt` from `184.0 / 218.0 / 252.0pt` to exact Native Arc `182.0 / 216.0 / 250.0pt` so `Reload`'s `28pt` hit box aligns flush with the `264.0pt` right sidebar plumb rail.
  - **Zone 2 Resting URL Bar Secondary Domain Contrast (`SB23-04`)**: Calibrated resting docked `--zen-arc-domain-fg` (`0.78 -> 0.64`) to match Native Arc's muted secondary resting domain hierarchy while keeping crisp `0.94 / 0.90` hover/focus contrast.
  - **Zones 4-6 Unified `x = 44.5pt` Left Text Plumb Line (`SB23-05`)**: Tightened folder label `padding-inline-start` (`38px -> 37px`), `#tabs-newtab-button` `gap` (`11px -> 10px`), and `.tab-icon-stack` `margin-inline-end` (`11px -> 10px`) so Space Title, Folder Title, `+ New Tab`, and Tab Title all lock onto Native Arc's exact `x = 44.5pt` text column, and normalized default-`true` `essentials.arc_active_elevation` `@media not -moz-pref(..., false)` evaluation.

## [1.0.213] - 2026-12-23

### Fixed
- **1:1 Native Arc `1.178.2` Folder Collapse, Expand & `FolderPeek` Animation Parity (`SB21-01..03`)**:
  - **Unconditional 3D Folder Flap Hinge (`SB21-01`)**: Promoted `transform-box: view-box`, `transform-origin: 5.625px 22.375px`, and `vector-effect: non-scaling-stroke` onto the unconditional base selector `zen-folder .tab-group-folder-icon svg :is(g, rect, path, .back, .front, .dots, .icon)` across both `state="open"` and `state="close"` states with a synchronized `240ms cubic-bezier(0.2, 0, 0, 1)` flap curve and `150ms` dot/glyph cross-fade, eliminating the `t = 0ms` `(0, 0)` origin teleportation jump when closing folders.
  - **WAAPI Height Unfreezing & Zero-Gap `FolderPeek` Collapse (`SB21-02`)**: Replaced Rank-6 `USER_SHEET` `!important` `height` / `min-height` / `max-height` locks on `.tabbrowser-tab` and `zen-folder > .tab-group-label-container` with custom-property + `.tab-stack` sizing and `min-height: 0` on folder child items so `ZenFolders.mjs` Web Animations API `{ opacity, height }` keyframes and inline `style="height: 0px"` interpolate smoothly from `36px` / `41px` to `0px`, while collapsing non-selected sibling `margin-block` synchronously in `[collapsed][has-active]` mode with `0.0pt` residual ghost gaps.
  - **Folder & Collapsible Pinned Header Overflow-Clip Guard (`SB21-03`)**: Enforced `overflow-y: clip` on `zen-folder > .tab-group-container` (outside `[movingtab]`) and `zen-workspace[collapsedpinnedtabs] .zen-workspace-pinned-tabs-section` so negative `.zen-tab-group-start` `marginTop` shifts never paint child tabs over the folder header pill.
- **Codebase-Wide Analogous Animation, Cascade & State-Origin Fixes (`SB22-01..05`)**:
  - **Dynamic `--zen-folder-indent` Inline JS Bridge (`SB22-01`)**: Gated `--zen-folder-indent: var(--zen-arc-folder-step, 12px)` behind `:not([style*="--zen-folder-indent"])` and bound `margin-inline-start` to `var(--zen-folder-indent, ...)` so `ZenFolders.mjs` `setFolderIndentation()` glides active child tabs cleanly during nested `FolderPeek` collapse and drag-into-folder indentation.
  - **Smooth Vertical Tab Open & Close Slide (`SB22-02`)**: Restored smooth `0px <-> 36px` vertical tab open/close transitions (`[height-animating]`, `:not([fadein])`, and `@starting-style`) while preserving `grid-template-rows` in `transition-property` for `tabs.mjs` `#hasPendingTransition()` completion.
  - **Base `transform-origin`, Idle CPU & Reduced-Motion Guards (`SB22-03..05`)**: Promoted `transform-origin: top center` onto base `.zen-media-card`, paused hidden `.zen-media-notes::before` sprite animations (`gh-16805`), anchored `.zen-workspace-scroll-to-tab[direction="up"|"down"]` `transform-origin` across `[hidden]` exit transitions, isolated `#tabbrowser-tabs[movingtab]` drag-reorder, and enforced `@media (prefers-reduced-motion: reduce)` fallbacks.
- **Universal Classic Scrollbar Compensation & Gecko 162 `USER_SHEET` Shadow-Part Host Bridges (`SB20-01..08`)**:
  - Extended classic scrollbar (`ui.useOverlayScrollbars = 0`) gutter compensation (`+12px` macOS / `+15px` Win & Linux) to Collapsed `48pt` icon-only, Compact floating, Right-side `[zen-right-side="true"]`, and auxiliary strips (`#vertical-pinned-tabs-container`, `#zen-essentials`, `#tab-label-input`, `#allTabsMenu-allTabsView`).
  - Aligned folder-nested Split-View right edge (`(8 + 12*N)pt .. 264.00pt`), bridged host surface tokens for `#confirmation-hint` (`#3139FB`), `#tab-preview-panel` (with `8px` thumbnail canvas clip), `#zen-folder-tabs-popup` (`284px`), `moz-button.searchmode-switcher` (`28px`), and 7 arrow popovers (Bugzilla 1505489), and synced `readme.md` / `README.zh-CN.md` preference option tables 1:1 with `preferences.json`.

## [1.0.212] - 2026-12-23

### Fixed
- **Sidebar Horizontal Plumb Rail under Classic Scrollbars (`SB18-01..02`, `SB19-01`)**:
  - Restored `zen-folder > .tab-group-label-container::before` to `inset-inline: 2px` inside `.zen-workspace-tabs-section` (`padding-inline: 6px`), bringing every folder row back onto the exact `x = 8.00..264.00pt` (`width = 256.00pt`) horizontal plumb rail alongside the URL capsule, `4x3` Essentials grid, Split-View pills, and top-level tab rows (eliminating the `14.0..245.5pt` squeeze and `2.5pt` left folder-icon cramping).
  - Bypassed Gecko 162 `USER_SHEET` Shadow-Part isolation (Bugzilla 1595491) for `zen-workspace > arrowscrollbox[overflowing]::part(scrollbox)`: drove `currentColor` on `arrowscrollbox` to `transparent` (turning `zen-workspaces.css` `scrollbar-color` thumb to `0%` alpha while restoring `var(--toolbox-textcolor)` on slotted light-DOM children) and compensated the `12px` macOS / `15px` cross-platform classic scrollbar track via `--zen-arc-classic-sb-gutter` + `overflow-x: clip` under `@media not (-moz-overlay-scrollbars)` (`ui.useOverlayScrollbars = 0` / external mouse mode).
- **`Ctrl+Tab` Visual Switcher (`#ctrlTab-panel`) 1:1 Arc `LinearTabSwitcher` Redesign (`SB18-03`, `SB19-02`)**:
  - Bridged `popup.css` `&::part(content)` directly via host `--panel-width: fit-content`, `--panel-padding: 12px`, `--panel-border-radius: 20px`, `--panel-background-color`, `--panel-border-color`, and `--panel-box-shadow` custom properties on `panel#ctrlTab-panel`, eliminating the `1.25x` bloated outer dark frame while keeping `openPopupAtScreen` screen centering intact.
  - Replaced Gecko's upscaled blurry `54x54px` bottom-right corner favicon box with a 2-row CSS Grid card featuring a rounded `9px` page thumbnail above a crisp `16x16px` inline favicon + left-aligned `12px` title row (`contain: inline-size`) and Arc's luminous `1.5px` active selection card ring in both Light and Dark Mode.
- **Repository & Metadata Polish**:
  - Added complete bilingual documentation (`readme.md` and `README.zh-CN.md`), Zen Mods `600x400` cover preview (`image.png`), `@2x` visual showcase assets (`assets/`), `LICENSE` (MIT), `CHANGELOG.md`, `.gitignore`, and hardened `install.sh` deduplication.

## [1.0.210] - 2026-12-23

### Fixed
- **Docked URL Bar Right-Half Hover Mask Guard (`SB17-01`)**: Cleared `mask-image: none !important` on `#urlbar-container::after` when pinned WebExtensions are present so hovering the docked URL bar illuminates the full `256.0pt` capsule evenly (`+9..10` RGB).
- **Unfocused Top Control Bar Specificity (`SB17-02`)**: Raised inactive-window header control dimming to `7x #main-window` specificity (`pk 188 -> 129` enabled, `127 -> 96` disabled).

## [1.0.209] - 2026-12-23

### Fixed
- **`zen-floating-urlbar="false"` Attribute Guard (`SB16-01`)**: Narrowed `33` bare `[zen-floating-urlbar]` selectors to `[zen-floating-urlbar="true"]` so closing floating `Cmd+T` never degrades docked URL capsule styling, and suppressed URL hover brightening on `:-moz-window-inactive`.
- **Collapsed Active Folder Hover Progression (`SB16-03`)**: Smoothly stepped collapsed `zen-folder[has-active]:hover` pill luminance from `0.145` to `0.185` (`+5` RGB).
- **Split-View & Peek Host Active Pill Parity (`SB16-04`)**: Unified dark-mode `[has-active]`, `[hasactivetab]`, and `[glance-id]` pills on flat `rgba(255, 255, 255, 0.162)` frosted elevation.
- **Workspace Footer 3-Tier Luminance & Emoji Calibration (`SB16-05`)**: Calibrated `Library` / `+` (`pk = 187`), active SVG workspace icon (`pk = 177`), active Emoji `label.zen-workspace-icon` (`opacity: 0.80`, `pk = 205`), and inactive workspace buttons (`opacity: 0.30`, `pk = 112`).

## [1.0.208] - 2026-12-23

### Fixed
- **8-Zone `@2x` Pixel Audit against Arc 1.178.2 (`SB15-01..06`)**:
  - Locked docked `#urlbar-container` host background to transparent so empty-tab hover never double-stacks over `::after`.
  - Removed non-Arc unread left-gutter white dots and hid Gecko `162.0.1` `#smartwindow-group-tabs-button` / `#ai-window-toggle` outside customize mode.
  - Aligned dark-mode selected tab pill to flat `0.162` translucent fill (`+34, +34, +30` RGB over sidebar glass) and kept expanded `zen-folder[has-active]` header container `100%` transparent.

## [1.0.207] - 2026-12-23

### Added
- **1:1 Arc `TabCellState.modalIcon` `t=0ms` Peek Badge Lifecycle (`SB14-07`)**: Rendered an instant frosted squircle placeholder badge (`EmptyFavicon.svg`) at `t=0ms` when opening a Peek / Glance preview and swapped to the real site favicon immediately on `DOMHeadElementParsed` without waiting for subresource `[busy]` completion.
- **Co-Axial 3D Folder Hinge (`SB14-01`)**: Matched decompiled Arc `FolderIconView` bottom-left coaxial hinge rotation and unclipped SVG puzzle/site-data outlines.

## [1.0.206] - 2026-12-22

### Fixed
- **Compact Floating Sidebar Single-Layer Shadow**: Eliminated `12pt` right-edge shadow bleed and double-shadow stacking in Compact Mode.
