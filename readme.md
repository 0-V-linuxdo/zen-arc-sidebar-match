# Arc Match for Zen Browser

**English** | [Simplified Chinese (zh-CN)](README.zh-CN.md)

[![Version](https://img.shields.io/badge/version-v1.0.308-5A67D8?style=flat-square)](CHANGELOG.md)
[![Zen Browser](https://img.shields.io/badge/Zen_Browser-1.24b--1.28b%2B-1E1E2E?style=flat-square)](https://zen-browser.app)
[![Arc Baseline](https://img.shields.io/badge/Arc_Baseline-1.178.2_%402x-3B82F6?style=flat-square)](https://arc.net)
[![License: MIT](https://img.shields.io/badge/License-MIT-22C55E?style=flat-square)](LICENSE)

**Arc Match** brings the clean, familiar **Arc Browser** look and feel to **Zen Browser** -- covering the vertical sidebar, floating Command Bar (`Cmd+T` / `Cmd+L`), Essentials grid, 3D folders, Peek preview badges, Space switcher, and `Ctrl+Tab` tab switcher across Light Mode, Dark Mode, and Private Windows.

It runs as a pure CSS mod inside Zen's native stylesheet engine with **21 customizable settings** in **Settings -> Zen Mods** -- no JavaScript injection or external loader required.

![Arc Match Preview Banner](https://raw.githubusercontent.com/0-V-linuxdo/zen-arc-sidebar-match/main/assets/preview-banner.png)

## Highlights & `@2x` Verified Architecture

| Zone | Native Arc 1.178.2 Specification | Arc Match Implementation |
| :--- | :--- | :--- |
| **1. Sidebar Plumb Rail** | `272.0pt` default sidebar, `x = 8.0..264.0pt` (`256.0pt`) full-width pills, `31.0pt` icon/text spine | Unifies URL pill, `4x3` Essentials outer span, `zen-folder` rows, Split-View pills, and top-level tabs on the exact `256.0pt` rail with zero classic-scrollbar gutter shift (`ui.useOverlayScrollbars = 0` safe) |
| **2. URL Capsule & Command Bar** | Single-layer translucent URL pill; `764px` Spotlight card (`Cmd+T`) with `46px` 5-row rhythm | Eliminates double-stacked hover fills & right-half extension masks; renders 1:1 `764px` floating Spotlight dialog with `Switch to Tab` keycap |
| **3. `4x3` Essentials Grid** | `47px` squircle tiles (`12px` radius), elevated active card, crisp unloaded favicons | Locks 4-column grid to `8.0..264.0pt`, keeps `18px` balanced icons crisp on unloaded tabs, and styles `2px` audio/media rings |
| **4. 3D Folders (`zen-folder`)** | Coaxial bottom-left flap hinge (`FolderIconView`), 6 color presets, zero expanded header box | Matches Arc Electric Blue / Slate / Amber / Emerald / Violet / Native 3D folder icons, transparent expanded headers, and smooth `[has-active]` hover progression |
| **5. Peek / Glance Lifecycle** | Spinning progress ring on load, early favicon swap, globe fallback | Shows an Arc circular loading spinner immediately on Peek open (zero blank grey square), swaps early to the real site favicon, and falls back to a crisp wireframe globe when a page has no icon |
| **6. `Ctrl+Tab` Visual Switcher** | Tight frosted glass HUD (`20px` radius), luminous active card ring, `16x16` inline favicon + title | Drives `popup.css` `--panel-*` tokens for `fit-content` framing, replaces Gecko's blurry `54x54` corner icon with a crisp `16x16` inline favicon + left-aligned title row |
| **7. Top Header & Space Footer** | 3-tier contrast hierarchy (`pk 188` enabled, `125` disabled, `0.50x` unfocused dimming) | Calibrates `Library` / `+`, active SVG Space icons, Emoji `label.zen-workspace-icon` (`0.80`), inactive Space buttons (`0.30`), and unfocused window softening |
| **8. Compact Mode & Viewport** | Single-layer floating sidebar shadow, `1px` web viewport card contour, Space polarity | Eliminates `12pt` right-edge double-shadow bleed and adapts dynamically to Light/Dark Space themes (`[zen-should-be-dark-mode]`) |

### Visual Details

#### Unified `256.0pt` Sidebar Plumb Rail (`x = 8.0..264.0pt`)

![Arc Match 272pt Sidebar Plumb Rail](https://raw.githubusercontent.com/0-V-linuxdo/zen-arc-sidebar-match/main/assets/sidebar-rail.png)

#### `Ctrl+Tab` (`#ctrlTab-panel`) 1:1 Arc `LinearTabSwitcher` Frosted HUD

![Arc Match Ctrl+Tab Frosted Glass HUD](https://raw.githubusercontent.com/0-V-linuxdo/zen-arc-sidebar-match/main/assets/ctrl-tab-hud.png)

## Installation

> **Note on Zen Mods Marketplace:** Because the official `zen-browser/theme-store` repository was archived in July 2026, **Arc Match** ships a one-line cross-platform installer, full **Sine** compatibility, and standard `zen-themes` / `userChrome.css` support so all 21 UI preferences remain editable inside Zen Settings (`about:preferences` -> **Zen Mods**).

### Option 1: One-Line Terminal Installer (macOS & Linux, Recommended)

Automatically locates your Zen Browser profile(s), installs `Arc Match` into `chrome/zen-themes/a94f327c-60d0-4a24-b070-2cfcad693f43/`, registers `preferences.json` (`21` toggleable options in Zen Mods Settings), and preserves any existing Zen Mods (such as *Transparent Zen*) and personal `userChrome.css` overrides:

```bash
curl -fsSL https://raw.githubusercontent.com/0-V-linuxdo/zen-arc-sidebar-match/main/install.sh | bash
# Or via jsDelivr global CDN mirror (recommended when GitHub Raw is throttled):
curl -fsSL https://cdn.jsdelivr.net/gh/0-V-linuxdo/zen-arc-sidebar-match@main/install.sh | bash
```

Or clone the repository and install from your local checkout:

```bash
git clone https://github.com/0-V-linuxdo/zen-arc-sidebar-match.git
cd zen-arc-sidebar-match
./install.sh --local
```

Restart Zen Browser once after first-time installation so `zen-themes.json` and mod preferences initialize cleanly. Because Zen's built-in **Check for updates** button only refreshes local files and cannot pull from GitHub itself, update while Zen is open by running the command above first and then clicking **Check for updates** inside `about:preferences` -> **Zen Mods** to hot-reload the new stylesheet and version badge without restarting. On macOS, pass `--enable-auto-update` (or `--disable-auto-update`) to toggle background GitHub release sync via `launchd`:

```bash
curl -fsSL https://raw.githubusercontent.com/0-V-linuxdo/zen-arc-sidebar-match/main/install.sh | bash -s -- --enable-auto-update
```

### Option 2: Sine Mod Manager

1. Open **Sine** inside Zen Browser.
2. Add a custom mod from GitHub repository: `0-V-linuxdo/zen-arc-sidebar-match`.
3. Enable **Arc Match** and configure preferences directly in Zen Settings.

### Option 3: Manual `userChrome.css` Installation (macOS / Windows / Linux)

1. Open `about:config` in Zen Browser and set `toolkit.legacyUserProfileCustomizations.stylesheets` to `true`.
2. Open `about:support`, find **Profile Folder** (or **Profile Directory**), and click **Open Folder** / **Show in Finder**.
3. Create a `chrome` folder inside your profile directory if it does not exist.
4. Download [`chrome.css`](https://raw.githubusercontent.com/0-V-linuxdo/zen-arc-sidebar-match/main/chrome.css) and save it as `chrome/userChrome.css` (or `@import` it at the top of your existing `userChrome.css`).
5. Restart Zen Browser.

## Recommended `about:config` & System Settings

| Preference / Setting | Recommended Value | Purpose |
| :--- | :--- | :--- |
| `toolkit.legacyUserProfileCustomizations.stylesheets` | `true` | Required when loading via `chrome/userChrome.css` |
| `zen.view.sidebar-expanded` | `true` | Enables the full `272pt` Arc vertical sidebar layout |
| `zen.widget.macos.window-vibrancy` | `true` | Enables native macOS translucent sidebar vibrancy |
| `browser.ctrlTab.sortByRecentlyUsed` | `true` | Enables the visual `Ctrl+Tab` MRU card switcher (`#ctrlTab-panel`) |
| `browser.nova.enabled` | `false` | Targets stable Zen `1.24b-1.27.1b+` sidebar DOM architecture |
| **macOS System Settings -> Accessibility -> Display** | **Reduce transparency: OFF** | Required for macOS window blur/vibrancy instead of opaque grey |

## Mod Preferences (`preferences.json`)

When installed via `install.sh`, Sine, or `chrome/zen-themes/`, all **21 preferences** appear in Zen's **Look and Feel / Zen Mods** settings page (localized Chinese labels are included in `preferences.zh-CN.json`):

| Preference Key | Type | Default | Description |
| :--- | :--- | :--- | :--- |
| `mod.arc-sidebar-match.search.height` | `dropdown` | `36px` | Docked Search / URL pill height (`32px`, `36px`, `40px`) |
| `mod.arc-sidebar-match.search.radius` | `dropdown` | `12px` | Docked Search / URL pill corner radius (`8px`, `12px`, `18px`) |
| `mod.arc-sidebar-match.search.hover_reveal_tools` | `checkbox` | `true` | Reveal site data, More Tools & pinned extensions on URL hover |
| `mod.arc-sidebar-match.cmdbar.keep_sidebar_pill` | `checkbox` | `true` | Keep persistent docked URL pill visible while `Cmd+T` is open |
| `mod.arc-sidebar-match.cmdbar.arc_geometry` | `checkbox` | `true` | 1:1 Arc `764px` Spotlight Command Bar, `46px` 5-row rhythm & `Switch to Tab` keycap |
| `mod.arc-sidebar-match.cmdbar.zero_query_clean` | `checkbox` | `false` | Hide zero-query suggestion dropdown before typing |
| `mod.arc-sidebar-match.essentials.height` | `dropdown` | `47px` | `4x3` Essentials tile height (`40px`, `47px`, `52px`) |
| `mod.arc-sidebar-match.essentials.radius` | `dropdown` | `12px` | Essentials tile corner radius (`8px`, `12px`, `16px`) |
| `mod.arc-sidebar-match.essentials.arc_active_elevation` | `checkbox` | `true` | Active Essentials tile elevation & `18px` balanced icon |
| `mod.arc-sidebar-match.essentials.unloaded_icon_guard` | `checkbox` | `true` | Keep full icon clarity on unloaded Essentials tiles |
| `mod.arc-sidebar-match.folder.icon_preset` | `dropdown` | `arc` | 3D folder color preset (`arc`, `slate`, `amber`, `emerald`, `violet`, `native`) |
| `mod.arc-sidebar-match.folder.tree_indent` | `dropdown` | `12px` | Folder & child tab indentation per nesting level (`8px`, `12px`, `16px`, `20px`) |
| `mod.arc-sidebar-match.tabs.pill_radius` | `dropdown` | `12px` | Tab & folder hover/selected pill radius (`6px`, `8px`, `10px`, `12px` Arc Default, `14px`) |
| `mod.arc-sidebar-match.tabs.hide_expanded_tooltip` | `checkbox` | `false` | Hide hover title tooltip on expanded sidebar tabs while keeping action-button, Essentials, and collapsed-rail tooltips |
| `mod.arc-sidebar-match.splitview.unified_pill` | `checkbox` | `true` | Unified `36px` dual-column Arc Split-View pill |
| `mod.arc-sidebar-match.footer.height` | `dropdown` | `32px` | Workspace Space footer bar height (`28px`, `32px`, `36px`) |
| `mod.arc-sidebar-match.footer.compact_spacing` | `checkbox` | `true` | Tight Space icon rhythm & `8px` end-button inset |
| `mod.arc-sidebar-match.visual.contrast_polish` | `checkbox` | `true` | Calibrated SVG icon contrast & Light-Mode active card shadow |
| `mod.arc-sidebar-match.shell.follow_space_theme` | `checkbox` | `false` | Blend custom Zen Space gradient colors into translucent sidebar glass |
| `mod.arc-sidebar-match.shell.viewport_card_border` | `checkbox` | `true` | Subtle `1px` Arc web viewport contour & soft card shadow |
| `mod.arc-sidebar-match.shell.inactive_dim_foreground` | `checkbox` | `true` | Unfocused window foreground softening while keeping favicons crisp |

## Compatibility Matrix

| Environment | Status | Notes |
| :--- | :--- | :--- |
| **macOS (Apple Silicon & Intel)** | Primary Target (`1:1 @2x`) | Verified on macOS Retina (`@2x`) against native Arc `1.178.2` (`Build 93916`) and Zen `1.27.1b` (Gecko `162.0.1`) |
| **Windows 11** | Supported | Pair with `widget.windows.mica` / Mica translucency; classic non-overlay scrollbar `15px` gutter automatically compensated |
| **Linux (GTK / Wayland / X11)** | Supported | Compositor blur optional; fallback solid/translucent glass tokens work out of the box |
| **Toolbar Layouts** | Single & Multiple Toolbars | Optimized for Single Toolbar / Expanded Vertical Sidebar (`272pt`) and Compact Floating Sidebar |

## Repository Structure

```text
zen-arc-sidebar-match/
|-- chrome.css              # Core 1:1 Arc 1.178.2 stylesheet (100% 7-bit ASCII, 0 nested :has())
|-- theme.json              # Zen Mods manifest (UUID a94f327c-60d0-4a24-b070-2cfcad693f43)
|-- preferences.json        # 21 customizable Zen Mod preferences (English)
|-- preferences.zh-CN.json  # 21 customizable Zen Mod preferences (Simplified Chinese)
|-- install.sh              # Cross-platform non-destructive profile installer & updater
|-- image.png               # 600x400 Zen Mods cover preview
|-- assets/                 # Real @2x Retina verification screenshots & banner
|-- readme.md               # English documentation (lowercase for Zen Mods compatibility)
|-- README.zh-CN.md         # Simplified Chinese documentation
|-- CHANGELOG.md            # @2x verified release history
`-- LICENSE                 # MIT License
```

## Troubleshooting

- **Clicking "Check for updates" (or "Import") in Zen Mods does not fetch new GitHub releases:** Zen Browser's built-in updater and JSON importer (`ZenMods.mjs` `#composeModApiUrl`, upstream `zen-browser/desktop#8789`) intentionally hardcode `https://zen-browser.github.io/theme-store/themes/<id>/theme.json` (archived read-only in July 2026) and ignore custom GitHub URLs in `theme.json`. Run `install.sh` via GitHub Raw or jsDelivr CDN (or enable `--enable-auto-update` / **Sine**) to pull the latest release, then click **Check for updates** once in Zen Mods to hot-reload the updated local CSS and version label live without restarting Zen.
- **Sidebar looks solid grey instead of translucent on macOS:** Check **System Settings -> Accessibility -> Display -> Reduce transparency** (must be **OFF**) and ensure Low Power Mode is disabled.
- **Tabs or folders look narrower when an external mouse is plugged in:** Update to **`v1.0.213+`**. Earlier versions relied on `::part(scrollbox)` inside `USER_SHEET`, which Gecko 162 ignores across Shadow DOM; `v1.0.213` compensates classic scrollbars (`ui.useOverlayScrollbars = 0`) directly in light DOM so all pills remain locked to `256.0pt` (`x = 8.0..264.0pt`).
- **`Ctrl+Tab` switches immediately without showing the visual HUD:** Set `browser.ctrlTab.sortByRecentlyUsed` to `true` in `about:config`, and hold `Ctrl` for `>200ms` after pressing `Tab`.

## License

Released under the [MIT License](LICENSE).
