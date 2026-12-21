#!/bin/sh
# Arc Sidebar Match -- Direct GitHub Installer & Updater for Zen Browser
# Zero-CLT macOS (JXA osascript) & Linux (python3/node) compatible updater.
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

sync_with_jxa() {
  osascript -l JavaScript - "$TMP_DIR" "$MOD_ID" << 'JXAEOF'
ObjC.import("Foundation");
function run(argv) {
  var tmpDir = argv[0];
  var modId = argv[1];
  var fm = $.NSFileManager.defaultManager;
  var home = ObjC.unwrap($.NSHomeDirectory());

  function readUtf8(p) {
    var s = $.NSString.stringWithContentsOfFileEncodingError(p, $.NSUTF8StringEncoding, null);
    return s.isNil() ? null : ObjC.unwrap(s);
  }
  function writeUtf8(p, content) {
    $(content).writeToFileAtomicallyEncodingError(p, true, $.NSUTF8StringEncoding, null);
  }
  function exists(p) {
    return fm.fileExistsAtPath(p);
  }

  var themeMeta = JSON.parse(readUtf8(tmpDir + "/theme.json"));
  var modCss = readUtf8(tmpDir + "/chrome.css").replace(/\n+$/, "");
  var roots = [
    home + "/Library/Application Support/zen/Profiles",
    home + "/.zen",
    home + "/.config/zen"
  ];
  var updated = 0;

  for (var r = 0; r < roots.length; r++) {
    var root = roots[r];
    if (!exists(root)) continue;
    var items = fm.contentsOfDirectoryAtPathError(root, null);
    if (items.isNil()) continue;
    var count = items.count;
    for (var i = 0; i < count; i++) {
      var name = ObjC.unwrap(items.objectAtIndex(i));
      var prof = root + "/" + name;
      if (!exists(prof + "/prefs.js") && !exists(prof + "/zen-themes.json")) continue;

      var modDir = prof + "/chrome/zen-themes/" + modId;
      fm.createDirectoryAtPathWithIntermediateDirectoriesAttributesError(modDir, true, null, null);
      var files = ["theme.json", "chrome.css", "readme.md", "preferences.json", "preferences.zh-CN.json"];
      for (var k = 0; k < files.length; k++) {
        writeUtf8(modDir + "/" + files[k], readUtf8(tmpDir + "/" + files[k]));
      }

      var ztPaths = [prof + "/zen-themes.json", prof + "/chrome/zen-themes.json"];
      for (var z = 0; z < ztPaths.length; z++) {
        var zp = ztPaths[z];
        if (z === 0 || exists(zp)) {
          var data = {};
          var raw = readUtf8(zp);
          if (raw) {
            try { data = JSON.parse(raw); } catch (e) { data = {}; }
          }
          var prevEnabled = (data[modId] && typeof data[modId].enabled === "boolean") ? data[modId].enabled : true;
          var entry = JSON.parse(JSON.stringify(themeMeta));
          entry.enabled = prevEnabled;
          data[modId] = entry;
          writeUtf8(zp, JSON.stringify(data, null, 2) + "\n");
        }
      }

      var ztCssPath = prof + "/chrome/zen-themes.css";
      var startMarker = "/* Name: Arc Sidebar Match */\n";
      var ztOld = readUtf8(ztCssPath);
      if (ztOld && ztOld.indexOf(startMarker) !== -1) {
        var i0 = ztOld.indexOf(startMarker);
        var after = i0 + startMarker.length;
        var pName = ztOld.indexOf("/* Name: ", after);
        var pEnd = ztOld.indexOf("/* End of Zen Mods */", after);
        var i1 = -1;
        if (pName !== -1 && pEnd !== -1) i1 = Math.min(pName, pEnd);
        else if (pName !== -1) i1 = pName;
        else if (pEnd !== -1) i1 = pEnd;
        if (i1 !== -1) {
          writeUtf8(ztCssPath, ztOld.slice(0, after) + modCss + "\n\n" + ztOld.slice(i1));
        }
      }

      var ucPath = prof + "/chrome/userChrome.css";
      var pMarker = "/* === Personal Profile Overrides";
      var ucOld = readUtf8(ucPath);
      if (ucOld && ucOld.lastIndexOf(pMarker) !== -1) {
        var idx = ucOld.lastIndexOf(pMarker);
        writeUtf8(ucPath, modCss + "\n\n" + ucOld.slice(idx));
      }

      console.log("Updated profile: " + prof + " -> v" + themeMeta.version);
      updated++;
    }
  }
  if (updated === 0) {
    throw new Error("No Zen Browser profiles found.");
  }
}
JXAEOF
}

if [ "$(uname -s)" = "Darwin" ] && command -v osascript >/dev/null 2>&1; then
  sync_with_jxa
elif command -v python3 >/dev/null 2>&1; then
  python3 - "$TMP_DIR" "$MOD_ID" << 'PYEOF'
import json, shutil, sys
from pathlib import Path

tmp_dir, mod_id = Path(sys.argv[1]), sys.argv[2]
theme_meta = json.loads((tmp_dir / "theme.json").read_text(encoding="utf-8"))
mod_css = (tmp_dir / "chrome.css").read_text(encoding="utf-8").rstrip("
")
updated = 0
for r in [Path.home() / ".zen", Path.home() / ".config/zen", Path.home() / "Library/Application Support/zen/Profiles"]:
    if not r.is_dir():
        continue
    for prof in sorted(r.iterdir()):
        if not prof.is_dir() or not ((prof / "prefs.js").exists() or (prof / "zen-themes.json").exists()):
            continue
        mod_dir = prof / "chrome/zen-themes" / mod_id
        mod_dir.mkdir(parents=True, exist_ok=True)
        for fn in ["theme.json", "chrome.css", "readme.md", "preferences.json", "preferences.zh-CN.json"]:
            shutil.copy2(tmp_dir / fn, mod_dir / fn)
        for zp in [prof / "zen-themes.json", prof / "chrome/zen-themes.json"]:
            if zp == prof / "zen-themes.json" or zp.exists():
                data = json.loads(zp.read_text(encoding="utf-8")) if zp.exists() else {}
                entry = dict(theme_meta)
                entry["enabled"] = data.get(mod_id, {}).get("enabled", True)
                data[mod_id] = entry
                zp.write_text(json.dumps(data, indent=2) + "
", encoding="utf-8")
        print(f"Updated profile: {prof} -> v{theme_meta['version']}")
        updated += 1
if updated == 0:
    sys.exit("No Zen Browser profiles found.")
PYEOF
else
  echo "Error: Neither macOS osascript nor python3 is available." >&2
  exit 1
fi
