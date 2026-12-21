#!/bin/sh
# Arc Sidebar Match -- Direct GitHub Installer & Updater for Zen Browser
# Bypasses ZenMods.mjs hardcoded zen-browser.github.io/theme-store lookup for
# self-hosted GitHub mods, syncing <profile>/zen-themes.json, chrome/zen-themes,
# chrome/zen-themes.css, and optional chrome/userChrome.css across all profiles.
set -eu

MOD_ID="a94f327c-60d0-4a24-b070-2cfcad693f43"
RAW_BASE="https://raw.githubusercontent.com/0-V-linuxdo/zen-arc-sidebar-match/main"
TS="$(date +%s)"
TMP_DIR="$(mktemp -d)"
trap 'rm -rf "$TMP_DIR"' EXIT

for f in theme.json chrome.css readme.md preferences.json preferences.zh-CN.json; do
  curl -fsSL -H "Cache-Control: no-cache" "${RAW_BASE}/${f}?t=${TS}" -o "${TMP_DIR}/${f}"
done

python3 - "$TMP_DIR" "$MOD_ID" << 'PYEOF'
import json, shutil, sys
from pathlib import Path

tmp_dir = Path(sys.argv[1])
mod_id = sys.argv[2]
theme_meta = json.loads((tmp_dir / "theme.json").read_text(encoding="utf-8"))
mod_css = (tmp_dir / "chrome.css").read_text(encoding="utf-8")

roots = [
    Path.home() / "Library/Application Support/zen/Profiles",
    Path.home() / ".zen",
    Path.home() / ".config/zen",
]
updated = 0
for r in roots:
    if not r.is_dir():
        continue
    for prof in sorted(r.iterdir()):
        if not prof.is_dir() or not ((prof / "prefs.js").exists() or (prof / "zen-themes.json").exists()):
            continue
        mod_dir = prof / "chrome/zen-themes" / mod_id
        mod_dir.mkdir(parents=True, exist_ok=True)
        for fn in ["theme.json", "chrome.css", "readme.md", "preferences.json", "preferences.zh-CN.json"]:
            shutil.copy2(tmp_dir / fn, mod_dir / fn)

        for zt_json_path in [prof / "zen-themes.json", prof / "chrome/zen-themes.json"]:
            if zt_json_path == prof / "zen-themes.json" or zt_json_path.exists():
                data = {}
                if zt_json_path.exists():
                    try:
                        data = json.loads(zt_json_path.read_text(encoding="utf-8"))
                    except Exception:
                        data = {}
                prev_enabled = data.get(mod_id, {}).get("enabled", True)
                entry = dict(theme_meta)
                entry["enabled"] = prev_enabled
                data[mod_id] = entry
                zt_json_path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")

        zt_css_path = prof / "chrome/zen-themes.css"
        start_marker = "/* Name: Arc Sidebar Match */\n"
        if zt_css_path.exists() and start_marker in zt_css_path.read_text(encoding="utf-8"):
            zt_old = zt_css_path.read_text(encoding="utf-8")
            i0 = zt_old.index(start_marker)
            cands = [zt_old.find(m, i0 + len(start_marker)) for m in ("/* Name: ", "/* End of Zen Mods */")]
            cands = [p for p in cands if p != -1]
            if cands:
                i1 = min(cands)
                zt_new = zt_old[:i0 + len(start_marker)] + mod_css.rstrip("\n") + "\n\n" + zt_old[i1:]
                zt_css_path.write_text(zt_new, encoding="utf-8")

        uc_path = prof / "chrome/userChrome.css"
        p_marker = "/* === Personal Profile Overrides"
        if uc_path.exists() and p_marker in uc_path.read_text(encoding="utf-8"):
            uc_old = uc_path.read_text(encoding="utf-8")
            idx = uc_old.rfind(p_marker)
            uc_path.write_text(mod_css.rstrip("\n") + "\n\n" + uc_old[idx:], encoding="utf-8")

        print(f"Updated profile: {prof} -> v{theme_meta['version']}")
        updated += 1

if updated == 0:
    sys.exit("No Zen Browser profiles found.")
PYEOF
