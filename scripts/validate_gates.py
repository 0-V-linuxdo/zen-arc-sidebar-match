#!/usr/bin/env python3
"""Arc Match 10-Gate CSS, Tooltip & Dynamic Inline-Style Anti-Regression Validator.

Enforces Standing Quality Gates 1..8, Gate 9 (Tooltip Host-to-Shield Coupling,
Asymmetric 3px/14px Callout Corners, Inset-Only Rim & Zero-Clip Row-2 ::after
Geometry), and Gate 10 (WebExtension Badge & Dynamic Inline-Style / Custom-Var
Preservation + Compact Docked #urlbar Badge Geometry).
"""
import hashlib
import json
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent


def strip_comments_and_strings(css: str) -> str:
    out = []
    i, n = 0, len(css)
    while i < n:
        if css[i:i + 2] == "/*":
            j = css.find("*/", i + 2)
            if j < 0:
                raise AssertionError("Unclosed CSS comment")
            out.append(" " * (j + 2 - i))
            i = j + 2
        elif css[i] in ('"', "'"):
            q = css[i]
            out.append(" ")
            i += 1
            while i < n and css[i] != q:
                if css[i] == "\\":
                    out.append("  ")
                    i += 2
                else:
                    out.append(" ")
                    i += 1
            out.append(" ")
            i += 1
        else:
            out.append(css[i])
            i += 1
    return "".join(out)


def strip_comments_keep_strings(css: str) -> str:
    out = []
    i, n = 0, len(css)
    while i < n:
        if css[i:i + 2] == "/*":
            j = css.find("*/", i + 2)
            if j < 0:
                raise AssertionError("Unclosed CSS comment")
            out.append("\n" * css[i:j + 2].count("\n"))
            i = j + 2
        elif css[i] in ('"', "'"):
            q = css[i]
            out.append(q)
            i += 1
            while i < n and css[i] != q:
                if css[i] == "\\" and i + 1 < n:
                    out.append(css[i:i + 2])
                    i += 2
                else:
                    out.append(css[i])
                    i += 1
            if i < n:
                out.append(css[i])
                i += 1
        else:
            out.append(css[i])
            i += 1
    return "".join(out)


def split_top_level_commas(selector_list: str):
    parts, buf, depth = [], [], 0
    for ch in selector_list:
        if ch in "([":
            depth += 1
        elif ch in ")]":
            depth = max(0, depth - 1)
        if ch == "," and depth == 0:
            parts.append("".join(buf).strip())
            buf = []
        else:
            buf.append(ch)
    if buf:
        parts.append("".join(buf).strip())
    return parts


OPAQUE_RING_RE = re.compile(
    r"(?<![\w-])(?:0(?:px|rem|em)?\s+){3}([0-9]*\.?[0-9]+)(?:px|rem|em)\s+"
    r"(#[0-9a-fA-F]{3,8}|rgba?\([^)]+\)|light-dark\([^)]+\))",
    re.IGNORECASE,
)


def is_opaque_cutout_color(token: str) -> bool:
    t = token.strip().lower()
    if t.startswith("light-dark("):
        return True
    if t.startswith("#"):
        if len(t) in (4, 7):
            return True
        if len(t) == 5:
            return int(t[4] * 2, 16) / 255.0 >= 0.85
        if len(t) == 9:
            return int(t[7:9], 16) / 255.0 >= 0.85
    if t.startswith("rgb("):
        return True
    if t.startswith("rgba("):
        parts = [p.strip() for p in t[5:-1].replace("/", ",").split(",") if p.strip()]
        if len(parts) >= 4:
            raw_a = parts[3]
            a = float(raw_a.rstrip("%")) / (100.0 if raw_a.endswith("%") else 1.0)
            return a >= 0.85
    return False


def parse_top_level_rules(code_no_comments: str):
    """Yield (selector_text, body_text) for top-level and @media-nested rules."""
    i, n = 0, len(code_no_comments)
    while i < n:
        while i < n and code_no_comments[i].isspace():
            i += 1
        if i >= n:
            break
        brace = code_no_comments.find("{", i)
        if brace < 0:
            break
        head = code_no_comments[i:brace].strip()
        depth = 1
        j = brace + 1
        while j < n and depth > 0:
            c = code_no_comments[j]
            if c in ('"', "'"):
                q = c
                j += 1
                while j < n and code_no_comments[j] != q:
                    j += 2 if code_no_comments[j] == "\\" else 1
            elif c == "{":
                depth += 1
            elif c == "}":
                depth -= 1
            j += 1
        body = code_no_comments[brace + 1:j - 1]
        if head.startswith("@media") or head.startswith("@supports"):
            yield from parse_top_level_rules(body)
        elif not head.startswith("@"):
            yield head, body
        i = j


def mw_depth(sel: str) -> int:
    return max((part.count("#main-window") for part in sel.split(",")), default=0)


def extract_prop(body: str, prop: str):
    m = re.findall(rf"(?:^|;)\s*{re.escape(prop)}\s*:\s*([^;]+)", body)
    return m[-1].strip() if m else None



def run_live_mini_check() -> dict:
    """Gate 9D: Live Mac mini Marionette 3-polarity & 4-quadrant tooltip parity check."""
    import subprocess as sp
    js = r"""
const net = require("net");
function send(sock, obj) { const s = JSON.stringify(obj); sock.write(Buffer.byteLength(s) + ":" + s); }
const sock = net.createConnection({ host: "127.0.0.1", port: 2828 });
sock.setTimeout(25000, () => { sock.destroy(); process.exit(1); });
let buf = Buffer.alloc(0), step = 0;
function nextMsg() {
  const colon = buf.indexOf(58); if (colon < 0) return null;
  const len = parseInt(buf.slice(0, colon).toString(), 10);
  if (buf.length < colon + 1 + len) return null;
  const body = buf.slice(colon + 1, colon + 1 + len).toString();
  buf = buf.slice(colon + 1 + len);
  return JSON.parse(body);
}
const syncScript = `
  const root = document.documentElement;
  const origDark = root.getAttribute("zen-should-be-dark-mode");
  const origPriv = root.getAttribute("privatebrowsingmode");
  const origZPriv = root.getAttribute("zen-private-window");
  const origRight = root.getAttribute("zen-right-side");
  const tt = document.getElementById("tabbrowser-tab-tooltip");
  const origSide = tt.getAttribute("side");
  const lbl = tt.querySelector(".tooltip-label");
  const badgeHost =
    document.querySelector("#urlbar .webextension-browser-action .toolbarbutton-badge") ||
    document.querySelector(".unified-extensions-item-action-button .toolbarbutton-badge") ||
    document.querySelector(".webextension-browser-action .toolbarbutton-badge");
  const prevBadge = badgeHost ? {
    style: badgeHost.getAttribute("style"),
    text: badgeHost.textContent,
    value: badgeHost.getAttribute("value"),
    attention: badgeHost.getAttribute("attention"),
  } : null;
  const badgeVectors = [
    ["vm_active_purple", "5", "rgb(136, 0, 136)", "rgb(255, 255, 255)"],
    ["vm_blocked_grey", "0", "rgb(136, 136, 136)", "rgb(255, 255, 255)"],
    ["fx_default_crimson", "5", "rgb(217, 0, 0)", "rgb(255, 255, 255)"],
    ["custom_amber_dark_fg", "12", "rgb(255, 214, 10)", "rgb(14, 15, 16)"],
  ];
  const polarities = {}, quadrants = {}, gate10c = {};
  try {
    for (const [name, dVal, pVal] of [["dark","true",null],["light","false",null],["privInLight","false","temporary"]]) {
      root.setAttribute("zen-should-be-dark-mode", dVal);
      if (pVal) { root.setAttribute("privatebrowsingmode", pVal); root.setAttribute("zen-private-window", "true"); }
      else { root.removeAttribute("privatebrowsingmode"); root.removeAttribute("zen-private-window"); }
      const cs = getComputedStyle(tt), af = getComputedStyle(tt, "::after"), lc = getComputedStyle(lbl);
      polarities[name] = {
        hostBg: cs.backgroundColor, afterBg: af.backgroundColor,
        hostBdrW: cs.borderTopWidth, afterRad: af.borderRadius,
        lblFw: lc.fontWeight, afterFw: af.fontWeight,
        xOrigin: parseFloat(af.left) + parseFloat(af.paddingLeft)
      };
      gate10c[name] = [];
      if (badgeHost) {
        badgeHost.removeAttribute("attention");
        for (const [vName, txt, bg, fg] of badgeVectors) {
          badgeHost.textContent = txt;
          badgeHost.setAttribute("value", txt);
          badgeHost.setAttribute("style", "background-color: " + bg + "; color: " + fg + ";");
          const bcs = getComputedStyle(badgeHost);
          gate10c[name].push({
            vector: vName,
            expectedBg: bg,
            computedBg: bcs.backgroundColor,
            expectedFg: fg,
            computedFg: bcs.color,
            boxShadow: bcs.boxShadow,
            fontSize: bcs.fontSize,
            lineHeight: bcs.lineHeight,
            borderRadius: bcs.borderRadius,
          });
        }
      }
    }
    root.removeAttribute("zen-right-side"); tt.removeAttribute("side"); quadrants.lb = getComputedStyle(tt).borderRadius;
    root.setAttribute("zen-right-side","true"); tt.removeAttribute("side"); quadrants.rb = getComputedStyle(tt).borderRadius;
    root.removeAttribute("zen-right-side"); tt.setAttribute("side","top"); quadrants.lt = getComputedStyle(tt).borderRadius;
    root.setAttribute("zen-right-side","true"); tt.setAttribute("side","top"); quadrants.rt = getComputedStyle(tt).borderRadius;
  } finally {
    if (badgeHost && prevBadge) {
      if (prevBadge.style === null) badgeHost.removeAttribute("style"); else badgeHost.setAttribute("style", prevBadge.style);
      badgeHost.textContent = prevBadge.text;
      if (prevBadge.value === null) badgeHost.removeAttribute("value"); else badgeHost.setAttribute("value", prevBadge.value);
      if (prevBadge.attention === null) badgeHost.removeAttribute("attention"); else badgeHost.setAttribute("attention", prevBadge.attention);
    }
    if (origDark === null) root.removeAttribute("zen-should-be-dark-mode"); else root.setAttribute("zen-should-be-dark-mode", origDark);
    if (origPriv === null) root.removeAttribute("privatebrowsingmode"); else root.setAttribute("privatebrowsingmode", origPriv);
    if (origZPriv === null) root.removeAttribute("zen-private-window"); else root.setAttribute("zen-private-window", origZPriv);
    if (origRight === null) root.removeAttribute("zen-right-side"); else root.setAttribute("zen-right-side", origRight);
    if (origSide === null) tt.removeAttribute("side"); else tt.setAttribute("side", origSide);
  }
  return { polarities, quadrants, gate10c };
`;
sock.on("data", chunk => {
  buf = Buffer.concat([buf, chunk]);
  let m;
  while ((m = nextMsg())) {
    if (step === 0) { step = 1; send(sock, [0, 1, "WebDriver:NewSession", {}]); }
    else if (step === 1) { step = 2; send(sock, [0, 2, "Marionette:SetContext", { value: "chrome" }]); }
    else if (step === 2) { step = 3; send(sock, [0, 3, "WebDriver:ExecuteScript", { script: syncScript, args: [] }]); }
    else if (step === 3) { console.log(JSON.stringify(m[3])); step = 4; send(sock, [0, 4, "WebDriver:DeleteSession", {}]); }
    else { sock.end(); process.exit(0); }
  }
});
""";
    res = sp.run(["ssh", "-o", "BatchMode=yes", "-o", "ControlMaster=no", "-o", "ControlPath=none", "mac-mini", "/Users/m2mini/.local/bin/node", "-"], input=js, text=True, capture_output=True, timeout=35)
    assert res.returncode == 0, f"Gate 9D SSH failed: {res.stderr}"
    val = json.loads(res.stdout)["value"]
    for pol, expected_bg in (("light", "rgb(255, 255, 255)"), ("dark", "rgb(43, 43, 43)"), ("privInLight", "rgb(43, 43, 43)")):
        d = val["polarities"][pol]
        assert d["hostBg"] == expected_bg and d["afterBg"] == expected_bg, f"Gate 9D {pol} bg mismatch: {d}"
        assert d["hostBdrW"] == "0px" and d["afterRad"] == "0px", f"Gate 9D {pol} border/rad regression: {d}"
        assert d["lblFw"] == "600" and d["afterFw"] == "400" and d["xOrigin"] == 11, f"Gate 9D {pol} typography/xOrigin regression: {d}"
    q = val["quadrants"]
    assert q["lb"] in ("3px 14px 14px", "3px 14px 14px 14px") and q["rb"] == "14px 3px 14px 14px"
    assert q["lt"] == "14px 14px 14px 3px" and q["rt"] in ("14px 14px 3px", "14px 14px 3px 14px")
    for pol in ("light", "dark", "privInLight"):
        vecs = val.get("gate10c", {}).get(pol, [])
        assert len(vecs) == 4, f"Gate 10C missing live badge vectors in {pol}: {vecs}"
        for v in vecs:
            assert v["computedBg"] == v["expectedBg"], f"Gate 10C {pol} {v['vector']} inline bg clobbered: {v}"
            assert v["computedFg"] == v["expectedFg"], f"Gate 10C {pol} {v['vector']} inline color clobbered: {v}"
            assert "30, 32, 32" not in v["boxShadow"] and "242, 242, 245" not in v["boxShadow"], (
                f"Gate 10C {pol} {v['vector']} opaque cutout ring leaked: {v}"
            )
    return val


def main() -> int:
    css_path = ROOT / "chrome.css"
    css = css_path.read_text(encoding="utf-8")
    code_only = strip_comments_and_strings(css)
    no_comments = strip_comments_keep_strings(css)

    # Gate 1: Pure ASCII in chrome.css, theme.json, readme.md, and top CHANGELOG section
    for rel in ("chrome.css", "theme.json", "readme.md"):
        txt = (ROOT / rel).read_text(encoding="utf-8")
        bad = [(idx, ch, ord(ch)) for idx, ch in enumerate(txt) if ord(ch) > 127]
        assert not bad, f"Gate 1 FAIL ({rel} non-ASCII): {bad[:3]}"
    cl_top = (ROOT / "CHANGELOG.md").read_text(encoding="utf-8").split("\n## [", 2)[1]
    bad_cl = [(idx, ch, ord(ch)) for idx, ch in enumerate(cl_top) if ord(ch) > 127]
    assert not bad_cl, f"Gate 1 FAIL (CHANGELOG top entry non-ASCII): {bad_cl[:3]}"

    # Gate 2: Brace & paren balance, never negative depth
    b_open = b_close = p_open = p_close = 0
    for ch in code_only:
        if ch == "{":
            b_open += 1
        elif ch == "}":
            b_close += 1
            assert b_open >= b_close, "Gate 2 FAIL: negative brace depth"
        elif ch == "(":
            p_open += 1
        elif ch == ")":
            p_close += 1
            assert p_open >= p_close, "Gate 2 FAIL: negative paren depth"
    assert b_open == b_close, f"Gate 2 FAIL: braces {b_open} != {b_close}"
    assert p_open == p_close, f"Gate 2 FAIL: parens {p_open} != {p_close}"

    # Gate 3: @-moz-document raw == 1, active == 0
    assert css.count("@-moz-document") == 1, f"Gate 3 FAIL: raw @-moz-document = {css.count('@-moz-document')}"
    assert "@-moz-document" not in no_comments, "Gate 3 FAIL: active @-moz-document found"

    # Gate 4: Raw :has( frozen at 385
    assert css.count(":has(") == 385, f"Gate 4 FAIL: raw :has( = {css.count(':has(')} != 385"

    # Gate 5: New tail rules (>= 72x) pure <color> light-dark() & zero --var: light-dark()
    tail_idx = css.find("WAVE-16 SB95")
    assert tail_idx > 0, "SB95 header missing"
    sb95_no_comments = strip_comments_keep_strings(css[tail_idx:])
    assert not re.search(r"--[A-Za-z0-9_-]+\s*:[^;]*light-dark\(", sb95_no_comments), (
        "Gate 5 FAIL: light-dark() assigned to custom property in SB95"
    )
    for m in re.finditer(r"light-dark\(([^()]+(?:\([^()]*\)[^()]*)*)\)", sb95_no_comments):
        inner = m.group(1)
        for forbidden in ("url(", "var(", "inset", "px"):
            assert forbidden not in inner, f"Gate 5 FAIL: forbidden '{forbidden}' inside light-dark({inner})"

    # Gate 6: Raw ::part( frozen at 101
    assert css.count("::part(") == 101, f"Gate 6 FAIL: raw ::part( = {css.count('::part(')} != 101"

    # Gate 7: Token expansion & logical-after-physical hygiene
    for tok in ("#MW", "W75", "W76", "#main-window ["):
        assert tok not in sb95_no_comments, f"Gate 7 FAIL: '{tok}' found in >=SB95 tail"
    assert not re.search(r"\bW\d{2}\b", sb95_no_comments), "Gate 7 FAIL: unexpanded W<NN> token in >=SB95 tail"

    # Gate 8: 0 pseudo-elements (::) inside :is(), :where(), :not() across entire stylesheet
    for fn in (":is(", ":where(", ":not("):
        pos = 0
        while True:
            k = no_comments.find(fn, pos)
            if k < 0:
                break
            d, p = 1, k + len(fn)
            while p < len(no_comments) and d > 0:
                if no_comments[p] == "(":
                    d += 1
                elif no_comments[p] == ")":
                    d -= 1
                p += 1
            seg = no_comments[k:p]
            assert "::" not in seg, f"Gate 8 FAIL: pseudo-element inside {fn}: {seg[:120]}"
            pos = k + len(fn)

    # Gate 9: Tooltip Host-to-Shield Coupling, Asymmetric 3px/14px Callout Corners & Zero-Clip Guard
    host_rules = []
    after_rules = []
    for sel, body in parse_top_level_rules(no_comments):
        d = mw_depth(sel)
        if "#tabbrowser-tab-tooltip" in sel and "::after" in sel:
            after_rules.append((d, sel, body))
        elif "#tabbrowser-tab-tooltip" in sel and "::before" not in sel and ">" not in sel and ".places-tooltip-" not in sel and ".tooltip-label" not in sel:
            host_rules.append((d, sel, body))

    max_host_d = max(r[0] for r in host_rules)
    max_after_d = max(r[0] for r in after_rules)
    assert max_host_d == max_after_d, (
        f"Gate 9A FAIL: #tabbrowser-tab-tooltip host max specificity ({max_host_d}x) != "
        f"::after shield max specificity ({max_after_d}x) -> guaranteed cascade decoupling!"
    )

    top_host = [r for r in host_rules if r[0] == max_host_d]
    top_after = [r for r in after_rules if r[0] == max_after_d]

    def collect_polarity_bgs(rules):
        bgs = {"base": None, "light": None, "dark": None, "priv": None}
        for _, sel, body in rules:
            bg = extract_prop(body, "background-color")
            if not bg:
                continue
            val = bg.replace("!important", "").strip()
            if 'zen-should-be-dark-mode="false"' in sel:
                bgs["light"] = val
            elif 'zen-should-be-dark-mode="true"' in sel or "privatebrowsingmode" in sel:
                if 'zen-should-be-dark-mode="true"' in sel:
                    bgs["dark"] = val
                if "privatebrowsingmode" in sel:
                    bgs["priv"] = val
            else:
                bgs["base"] = val
        return bgs

    host_bgs = collect_polarity_bgs(top_host)
    after_bgs = collect_polarity_bgs(top_after)
    assert host_bgs == after_bgs and all(host_bgs.values()), (
        f"Gate 9A FAIL: Host vs ::after 3-polarity background mismatch! host={host_bgs} vs after={after_bgs}"
    )
    assert host_bgs["light"] == "#ffffff" and host_bgs["dark"] == "#2b2b2b" and host_bgs["priv"] == "#2b2b2b", (
        f"Gate 9A FAIL: Tooltip surface drifted from native ArcTooltip Variant 0 (#ffffff / #2b2b2b): {host_bgs}"
    )

    # Gate 9B: Asymmetric 3px / 14px callout corners + border:0 + inset-only CSS box-shadow + -moz-window-shadow:default
    radii_seen = set()
    base_host_checked = False
    for _, sel, body in top_host:
        rad = extract_prop(body, "border-radius")
        if rad:
            r_clean = rad.replace("!important", "").strip()
            assert r_clean not in ("0", "0px", "8px"), (
                f"Gate 9B FAIL: Forbidden flat/symmetrical tooltip border-radius '{r_clean}' at {max_host_d}x!"
            )
            radii_seen.add(r_clean)
        bdr = extract_prop(body, "border-width") or extract_prop(body, "border")
        if bdr:
            b_clean = bdr.replace("!important", "").strip()
            assert b_clean in ("0", "0px", "none"), f"Gate 9B FAIL: Non-zero outer border '{b_clean}' on tooltip host!"
        shd = extract_prop(body, "box-shadow")
        if shd:
            s_clean = shd.replace("!important", "").strip()
            assert s_clean.startswith("inset "), (
                f"Gate 9B FAIL: Outer/missing CSS box-shadow '{s_clean}' on tooltip host causes macOS corner spandrels or drops rim!"
            )
        wshd = extract_prop(body, "-moz-window-shadow")
        if wshd:
            assert wshd.replace("!important", "").strip() == "default", "Gate 9B FAIL: -moz-window-shadow must be default"
            base_host_checked = True

    expected_quadrants = {
        "3px 14px 14px 14px",
        "14px 3px 14px 14px",
        "14px 14px 14px 3px",
        "14px 14px 3px 14px",
    }
    assert expected_quadrants.issubset(radii_seen), (
        f"Gate 9B FAIL: Missing 4-quadrant Arc callout corner mirrors at {max_host_d}x: got {radii_seen}"
    )
    assert base_host_checked, "Gate 9B FAIL: Missing -moz-window-shadow: default at max specificity"

    # Gate 9C: ::after zero-clip border-radius: 0px & exact x-origin alignment (inset-inline + padding-left == host padding-left)
    host_pad_x = None
    for _, sel, body in top_host:
        pad = extract_prop(body, "padding")
        if pad:
            parts = pad.replace("!important", "").split()
            host_pad_x = int(parts[1].replace("px", ""))
    after_checked = False
    for _, sel, body in top_after:
        arad = extract_prop(body, "border-radius")
        if arad is not None:
            ar_clean = arad.replace("!important", "").strip()
            assert ar_clean in ("0", "0px"), (
                f"Gate 9C FAIL: ::after border-radius '{ar_clean}' != 0px -> clips bottom-left stem of 'D' under overflow:hidden!"
            )
            ins = int(extract_prop(body, "inset-inline").replace("!important", "").strip().replace("px", ""))
            apad = extract_prop(body, "padding").replace("!important", "").split()
            pad_left = int(apad[3].replace("px", "")) if len(apad) == 4 else int(apad[1].replace("px", ""))
            bot = int(extract_prop(body, "bottom").replace("!important", "").strip().replace("px", ""))
            assert ins + pad_left == host_pad_x, (
                f"Gate 9C FAIL: ::after text x-origin ({ins} + {pad_left} = {ins + pad_left}px) != host Line-1 x-origin ({host_pad_x}px)!"
            )
            # Euclidean corner clearance inside 14px outer radius & 1px inset rim (R_inner = 13px)
            dist_sq = (14 - ins) ** 2 + (14 - bot) ** 2
            assert dist_sq < 13 ** 2, (
                f"Gate 9C FAIL: ::after corner ({ins}, H-{bot}) encroaches on 13px inner rim (dist^2={dist_sq} >= 169)!"
            )
            after_checked = True
    assert after_checked, "Gate 9C FAIL: Missing ::after geometry properties at max specificity"

    # Gate 10A & 10B: Dynamic Inline-Style / Custom-Var Preservation & Compact Extension Badge Geometry
    docked_max = {"font-size": 8.5, "line-height": 10.0, "min-width": 11.0, "height": 12.0}
    toolbar_max = {"font-size": 9.0, "line-height": 11.0, "min-width": 12.0, "height": 13.0}
    badge_rules_checked = 0
    for raw_sel, body in parse_top_level_rules(no_comments):
        decls = [x.strip() for x in body.split(";") if ":" in x]
        for sel in split_top_level_commas(raw_sel):
            sl = sel.lower()
            is_badge = ".toolbarbutton-badge" in sl and ".toolbarbutton-badge-stack" not in sl
            is_swatch = "box.no-squircles" in sl
            is_dot = ".zen-theme-picker-dot" in sl and "-custom" not in sl and "-list" not in sl
            for d in decls:
                prop, val = [x.strip() for x in d.split(":", 1)]
                pl = prop.lower()
                vl = val.lower()
                is_imp = "!important" in vl
                v_clean = re.sub(r"!\s*important\s*$", "", val, flags=re.I).strip()

                if is_badge or is_swatch or is_dot:
                    if pl in ("background", "background-color") and is_imp:
                        assert re.search(r':not\([^)]*\[style\*=["\']?background', sl), (
                            f"Gate 10A FAIL: Unguarded !important '{pl}: {val}' on '{sel[:120]}' clobbers inline styles!"
                        )
                    if is_badge and pl == "color" and is_imp:
                        assert re.search(r':not\([^)]*\[style\*=["\']?color', sl), (
                            f"Gate 10A FAIL: Unguarded !important 'color: {val}' on '{sel[:120]}' clobbers WebExtension badge text color!"
                        )
                    if pl == "box-shadow":
                        for m_ring in OPAQUE_RING_RE.finditer(v_clean):
                            spread_v, col_tok = float(m_ring.group(1)), m_ring.group(2)
                            assert not (spread_v > 0 and is_opaque_cutout_color(col_tok)), (
                                f"Gate 10A FAIL: Opaque cutout ring box-shadow '{v_clean}' on '{sel[:120]}' creates dark/light halo over themed surfaces!"
                            )

                if ".tab-context-line" in sl and pl in ("background", "background-color", "--identity-tab-color") and is_imp:
                    assert "--identity-" in vl or v_clean.lower() in ("transparent", "none"), (
                        f"Gate 10A FAIL: Hardcoded '{pl}: {val}' on .tab-context-line clobbers container identity colors!"
                    )

                if "#downloads-indicator-progress-inner" in sl and pl in ("background", "background-image", "--download-progress-pcent") and is_imp:
                    assert "--download-progress-pcent" in vl, (
                        f"Gate 10A FAIL: '{pl}: {val}' on #downloads-indicator-progress-inner breaks dynamic conic-gradient download progress!"
                    )

                if is_badge and ":empty" not in sl or (is_badge and ":not(:empty)" in sl):
                    if is_badge:
                        limits = docked_max if "#urlbar" in sl else toolbar_max
                        m_px = re.match(r"^([0-9]*\.?[0-9]+)px$", v_clean, flags=re.I)
                        if pl in limits and m_px:
                            badge_rules_checked += 1
                            assert float(m_px.group(1)) <= limits[pl], (
                                f"Gate 10B FAIL: '{pl}: {v_clean}' on '{sel[:120]}' exceeds max {limits[pl]}px and occludes 16x16 extension icons!"
                            )
                        if pl in ("min-width", "padding") and v_clean not in ("0", "0px"):
                            assert ":not(:empty)" in sl, (
                                f"Gate 10B FAIL: Badge sizing '{pl}: {v_clean}' on '{sel[:120]}' lacks :not(:empty) guard!"
                            )
    assert badge_rules_checked >= 6, f"Gate 10B FAIL: Expected >=6 checked badge geometry declarations, got {badge_rules_checked}"

    sha16 = hashlib.sha256(css.encode("utf-8")).hexdigest()[:16]
    summary = {
        "status": "ALL_10_GATES_GREEN",
        "lines": len(css.splitlines()),
        "bytes": len(css.encode("utf-8")),
        "sha256_16": sha16,
        "braces": f"{b_open}/{b_close}",
        "parens": f"{p_open}/{p_close}",
        "has_count": css.count(":has("),
        "part_count": css.count("::part("),
        "max_tooltip_specificity": f"{max_host_d}x",
        "tooltip_quadrants": sorted(radii_seen),
        "tooltip_bgs": host_bgs,
        "gate10_badge_decls_checked": badge_rules_checked,
    }
    if "--live-mini" in sys.argv:
        summary["live_mini_gate9d_10c"] = run_live_mini_check()
    print(json.dumps(summary, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
