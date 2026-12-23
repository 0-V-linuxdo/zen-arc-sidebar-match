# Changelog

All notable changes to **Arc Match** (`zen-arc-sidebar-match`) are documented in this file.
Every visual and geometric milestone is verified at `@2x` Retina resolution against native macOS **Arc 1.178.2 (`Build 93916`)** on **Zen Browser 1.27.1b** (Gecko 162.0.1).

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
