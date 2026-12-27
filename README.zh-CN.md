# Arc Match (Zen Browser 1:1 原生 Arc 视觉对齐模组)

[English](readme.md) | **简体中文**

[![Version](https://img.shields.io/badge/version-v1.0.274-5A67D8?style=flat-square)](CHANGELOG.md)
[![Zen Browser](https://img.shields.io/badge/Zen_Browser-1.24b--1.27.1b%2B-1E1E2E?style=flat-square)](https://zen-browser.app)
[![Arc Baseline](https://img.shields.io/badge/Arc_Baseline-1.178.2_%402x-3B82F6?style=flat-square)](https://arc.net)
[![License: MIT](https://img.shields.io/badge/License-MIT-22C55E?style=flat-square)](LICENSE)

**Arc Match**（`zen-arc-sidebar-match`，Mod ID：`a94f327c-60d0-4a24-b070-2cfcad693f43`）是一款面向 **Zen Browser** 的纯 CSS 像素级对齐模组，以 `@2x` Retina 逐像素实测标准，将 Zen 的 8 大侧边栏分区、悬浮命令栏（`Cmd+T` / `Cmd+L`）、Peek（Zen Glance）预览徽章生命周期以及 `Ctrl+Tab` 可视化标签切换器 1:1 对齐原生 **macOS Arc 1.178.2（`Build 93916`）**。

全程无需注入任何外部 JavaScript 或 `fx-autoconfig`，完全基于 Zen 原生 `chrome.css` / `userChrome.css` 样式引擎运行，并提供 20 项可视化偏好开关。

![Arc Match 预览横幅](https://raw.githubusercontent.com/0-V-linuxdo/zen-arc-sidebar-match/main/assets/preview-banner.png)

## 核心特性与 `@2x` 像素级架构

| 视觉分区 | 原生 Arc 1.178.2 基准规格 | Arc Match 实现细节 |
| :--- | :--- | :--- |
| **1. 侧栏 `256.0pt` 垂直标线** | `272.0pt` 默认栏宽，全宽胶囊严格锁定 `x = 8.0..264.0pt`（`256.0pt`），图标/标题对齐 `31.0pt` 标线 | 地址栏、`4x3` Essentials 外框、固定文件夹、分屏胶囊与普通标签页严丝合缝共线；在轻 DOM 层穿透 Gecko Shadow DOM 经典滚动条槽位（外接鼠标 `Show scroll bars: Always` 下零缩水、零右侧灰条） |
| **2. 停靠地址栏与 `764px` 命令栏** | 单层磨砂地址胶囊；`Cmd+T` 居中 `764px` Spotlight 悬浮卡片与 `46px` 五行韵律 | 消除空标签悬停双层叠加泛白与扩展图标右侧渐变裁切；完整还原 `764px` 命令栏几何与 `Switch to Tab` 键帽徽章 |
| **3. `4x3` Essentials 网格** | `47px` 圆角方块（`12px` 圆角）、激活态立体抬升、未加载图标保持清晰 | 四列网格外沿对齐 `8.0..264.0pt`，`18px` 居中图标在未加载态不发灰，并支持 `2px` 媒体播放高亮环 |
| **4. 3D 文件夹（`zen-folder`）** | 左下共轴铰链翻盖动画（`FolderIconView`）、6 套配色预设、展开态标题零底框 | 内置电光蓝/石板灰/琥珀金/祖母绿/紫罗兰/跟随工作区原生色 6 套 3D 文件夹预设；展开态容器 100% 透明，折叠激活态悬停平滑递进提亮 |
| **5. Peek / Glance 预览生命周期** | `t=0ms` 即时磨砂圆角占位徽章（`EmptyFavicon.svg`），解析头部即刻切换站点图标 | 打开 Peek 瞬间呈现磨砂占位块，无需等待子资源 `[busy]` 结束即可提前切换真实站点图标，宿主行统一 `0.162` 平面磨砂选中态 |
| **6. `Ctrl+Tab` 可视化切换面板** | 紧凑磨砂玻璃 HUD（`20px` 圆角）、激活卡片发光描边、`16x16` 行内高清图标+左对齐标题 | 通过 `popup.css` `--panel-*` 宿主变量驱动 `fit-content` 紧凑包裹，彻底移除原生 `1.25x` 宽大黑框与右下角 `54x54` 模糊放大图标，自适应浅色/深色模式 |
| **7. 顶部控制栏与底部空间栏** | 聚焦/禁用/失焦三级亮度标定（启用峰值 `188`、禁用 `125`、失焦窗口 `0.50x` 柔化） | 精确标定底部 `Library` / `+`、SVG 空间图标、Emoji 空间图标（`0.80` 不刺眼）与非激活空间图标（`0.30`）对比度 |
| **8. 紧凑悬浮侧栏与网页视口卡片** | 单层悬浮投影零右溢、`1px` 网页视口圆角描边、空间主题明暗极性联动 | 消除紧凑模式右侧 `12pt` 双重阴影溢出，支持跟随每个 Space 的深浅主题极性（`[zen-should-be-dark-mode]`）自动切换 |

### 实测效果展示

#### 侧边栏 `256.0pt` 统一水平标线（`x = 8.0..264.0pt`）

![Arc Match 272pt 侧边栏标线实测](https://raw.githubusercontent.com/0-V-linuxdo/zen-arc-sidebar-match/main/assets/sidebar-rail.png)

#### `Ctrl+Tab`（`#ctrlTab-panel`）1:1 Arc `LinearTabSwitcher` 磨砂切换面板

![Arc Match Ctrl+Tab 磨砂玻璃 HUD 实测](https://raw.githubusercontent.com/0-V-linuxdo/zen-arc-sidebar-match/main/assets/ctrl-tab-hud.png)

## 安装方式

> **说明：** 鉴于官方 `zen-browser/theme-store` 仓库已于 2026 年 7 月归档只读，本仓库提供一键无损安装脚本、**Sine** 模组管理器直装以及原生 `zen-themes` / `userChrome.css` 安装方式，完整保留 Zen 设置页内的 20 项可视化开关。

### 方式一：终端一键安装 / 更新（macOS & Linux，推荐）

自动识别本机所有 Zen Browser 配置文件，将 **Arc Match** 写入 `chrome/zen-themes/a94f327c-60d0-4a24-b070-2cfcad693f43/`，注册 20 项偏好设置，并完整保留您原有的其他 Zen Mods（如 *Transparent Zen*）与个人 `userChrome.css` 自定义规则：

```bash
curl -fsSL https://raw.githubusercontent.com/0-V-linuxdo/zen-arc-sidebar-match/main/install.sh | bash
# 国内网络或 GitHub Raw 受限时可直接走 jsDelivr CDN 镜像（零限流）：
curl -fsSL https://cdn.jsdelivr.net/gh/0-V-linuxdo/zen-arc-sidebar-match@main/install.sh | bash
```

也可以克隆仓库后在本地执行：

```bash
git clone https://github.com/0-V-linuxdo/zen-arc-sidebar-match.git
cd zen-arc-sidebar-match
./install.sh --local
```

首次安装完成后重启一次 Zen Browser，即可在设置 -> **Zen Mods** 中看到 **Arc Match** 及其偏好开关。后续升级无需重启浏览器：运行上方一键脚本后，在 Zen 设置 -> **Zen Mods** 页面点击一次 **检查更新（Check for updates）** 即可触发本地热重载并刷新版本号。macOS 用户还可附加 `--enable-auto-update`（或 `--disable-auto-update`）开启 `launchd` 后台自动同步：

```bash
curl -fsSL https://raw.githubusercontent.com/0-V-linuxdo/zen-arc-sidebar-match/main/install.sh | bash -s -- --enable-auto-update
```

### 方式二：通过 Sine 模组管理器安装

1. 在 Zen Browser 中打开 **Sine** 管理器。
2. 添加 GitHub 仓库地址：`0-V-linuxdo/zen-arc-sidebar-match`。
3. 启用 **Arc Match**，即可直接在设置面板调整各项参数。

### 方式三：手动放入 `userChrome.css`（macOS / Windows / Linux 通用）

1. 在地址栏输入 `about:config`，将 `toolkit.legacyUserProfileCustomizations.stylesheets` 设为 `true`。
2. 打开 `about:support`，找到 **配置文件夹（Profile Folder）** 并点击在访达/资源管理器中打开。
3. 进入（或新建）`chrome` 目录，下载 [`chrome.css`](https://raw.githubusercontent.com/0-V-linuxdo/zen-arc-sidebar-match/main/chrome.css) 保存为 `chrome/userChrome.css`（或在现有 `userChrome.css` 顶部通过 `@import` 引入）。
4. 重启 Zen Browser 生效。

## 推荐 `about:config` 与系统设置

| 配置项 / 系统选项 | 推荐值 | 作用说明 |
| :--- | :--- | :--- |
| `toolkit.legacyUserProfileCustomizations.stylesheets` | `true` | 手动使用 `userChrome.css` 时必须开启 |
| `zen.view.sidebar-expanded` | `true` | 启用 `272pt` 完整展开态垂直侧边栏 |
| `zen.widget.macos.window-vibrancy` | `true` | 开启 macOS 原生窗口毛玻璃通透材质 |
| `browser.ctrlTab.sortByRecentlyUsed` | `true` | 开启按最近使用排序的 `Ctrl+Tab` 可视化缩略图切换面板 |
| `browser.nova.enabled` | `false` | 匹配 Zen `1.24b-1.27.1b+` 稳定版侧边栏 DOM 架构 |
| **macOS 系统设置 -> 辅助功能 -> 显示** | **关闭「降低透明度」** | 开启「降低透明度」或低电量模式会导致系统毛玻璃退化为纯灰底色 |

## 可自定义偏好项（共 21 项）

仓库同时内置英文 `preferences.json` 与中文语义对照 `preferences.zh-CN.json`，涵盖以下全部可调参数：

| 偏好键名 (`property`) | 类型 | 默认值 | 功能说明 |
| :--- | :--- | :--- | :--- |
| `mod.arc-sidebar-match.search.height` | `dropdown` | `36px` | 侧栏搜索/地址胶囊高度（`32px` / `36px` / `40px`） |
| `mod.arc-sidebar-match.search.radius` | `dropdown` | `12px` | 侧栏搜索/地址胶囊圆角（`8px` / `12px` / `18px`） |
| `mod.arc-sidebar-match.search.hover_reveal_tools` | `checkbox` | `true` | 悬停地址栏时渐显站点信息、更多工具与固定扩展图标 |
| `mod.arc-sidebar-match.cmdbar.keep_sidebar_pill` | `checkbox` | `true` | 呼出 `Cmd+T` 悬浮命令栏时保留侧栏顶部地址胶囊占位 |
| `mod.arc-sidebar-match.cmdbar.arc_geometry` | `checkbox` | `true` | 启用 1:1 Arc `764px` 居中命令栏、`46px` 五行高度与切换标签键帽 |
| `mod.arc-sidebar-match.cmdbar.zero_query_clean` | `checkbox` | `false` | 输入文字前隐藏零输入默认推荐列表 |
| `mod.arc-sidebar-match.essentials.height` | `dropdown` | `47px` | `4x3` Essentials 磁贴高度（`40px` / `47px` / `52px`） |
| `mod.arc-sidebar-match.essentials.radius` | `dropdown` | `12px` | Essentials 磁贴圆角（`8px` / `12px` / `16px`） |
| `mod.arc-sidebar-match.essentials.arc_active_elevation` | `checkbox` | `true` | 激活态磁贴立体阴影抬升与 `18px` 均衡图标尺寸 |
| `mod.arc-sidebar-match.essentials.unloaded_icon_guard` | `checkbox` | `true` | 未加载 Essentials 磁贴保持全清图标亮度不发灰 |
| `mod.arc-sidebar-match.folder.icon_preset` | `dropdown` | `arc` | 3D 文件夹配色预设（`arc` 电光蓝 / `slate` 石板灰 / `amber` 琥珀金 / `emerald` 祖母绿 / `violet` 紫罗兰 / `native` 原生色） |
| `mod.arc-sidebar-match.folder.tree_indent` | `dropdown` | `12px` | 文件夹及子标签每级树状缩进（`8px` / `12px` / `16px` / `20px`） |
| `mod.arc-sidebar-match.tabs.pill_radius` | `dropdown` | `12px` | 标签与文件夹行悬停/选中胶囊圆角（`6px` / `8px` / `10px` / `12px` Arc 默认 / `14px`） |
| `mod.arc-sidebar-match.tabs.hide_expanded_tooltip` | `checkbox` | `false` | 展开侧边栏时隐藏标签标题重复悬停提示（保留关闭/静音按钮、顶部收藏网格与折叠窄栏提示） |
| `mod.arc-sidebar-match.splitview.unified_pill` | `checkbox` | `true` | 分屏视图合并为 `36px` 双列一体式 Arc 胶囊 |
| `mod.arc-sidebar-match.footer.height` | `dropdown` | `32px` | 底部工作区空间栏高度（`28px` / `32px` / `36px`） |
| `mod.arc-sidebar-match.footer.compact_spacing` | `checkbox` | `true` | 紧凑空间图标间距与两端按钮 `8px` 内边距对齐 |
| `mod.arc-sidebar-match.visual.contrast_polish` | `checkbox` | `true` | 高对比度工具栏 SVG 图标与浅色模式选中白卡立体投影 |
| `mod.arc-sidebar-match.shell.follow_space_theme` | `checkbox` | `false` | 将 Zen 工作区自定义主题色融入侧栏半透明毛玻璃背景 |
| `mod.arc-sidebar-match.shell.viewport_card_border` | `checkbox` | `true` | 网页主视口 `1px` 圆角卡片描边与柔和投影 |
| `mod.arc-sidebar-match.shell.inactive_dim_foreground` | `checkbox` | `true` | 窗口失焦时柔化文字与控件对比度并保持网站图标清晰 |

## 常见问题排查

- **在 Zen 设置页点击「检查更新」（或「导入」）无法获取 GitHub 新版本（版本号停留在旧版）：** Zen 原生更新器与 JSON 导入器（`ZenMods.mjs` `#composeModApiUrl`，上游 `zen-browser/desktop#8789`）出于安全策略硬编码请求 `https://zen-browser.github.io/theme-store/themes/<id>/theme.json`（官方商店仓库已于 2026 年 7 月归档只读，第三方 Mod 返回 `HTTP 404`），不会读取 `theme.json` 中的 GitHub 地址。请运行一键更新命令（支持 jsDelivr 零限流镜像，或启用 `--enable-auto-update` / **Sine** 管理器）拉取最新提交，随后在 Zen Mods 页面点击一次「检查更新」即可无重启热重载最新样式与版本号。
- **外接鼠标后标签页或文件夹右侧变窄、出现竖向滚动条：** 请更新至 **`v1.0.212` 及以上版本**。Gecko 162 的 `USER_SHEET` 不会穿透 Shadow DOM 匹配 `::part(scrollbox)`，`v1.0.213` 已通过轻 DOM 宽度补偿与 `currentColor` 透明桥接彻底消除外接鼠标（`ui.useOverlayScrollbars = 0`）下的 `12pt` 经典滚动条挤压，所有标签与文件夹均严丝合缝锁定 `256.0pt`（`x = 8.0..264.0pt`）。
- **按下 `Ctrl+Tab` 直接切走了标签，没弹出可视化缩略图面板：** 请确认 `about:config` 中 `browser.ctrlTab.sortByRecentlyUsed` 为 `true`；快速轻按 `Ctrl+Tab`（`<200ms` 松开）为快速闪切上一个标签，按住 `Ctrl` 不放再按 `Tab`（`>200ms`）即会呼出 Arc 磨砂缩略图面板。

## 开源许可

本项目基于 [MIT License](LICENSE) 开源发布。
