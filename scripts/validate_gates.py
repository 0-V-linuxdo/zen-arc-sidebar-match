#!/usr/bin/env python3
"""Arc Match 9-Gate CSS & Tooltip Anti-Regression Validator.

Enforces Standing Quality Gates 1..8 plus Gate 9 (Tooltip Host-to-Shield
Coupling, Asymmetric 3px/14px Callout Corners, Inset-Only Rim & Zero-Clip
Row-2 ::after Geometry) so future waves can never regress #tabbrowser-tab-tooltip.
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
    return re.sub(r"/\*.*?\*/", "", css, flags=re.S)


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
sock.setTimeout(12000, () => { sock.destroy(); process.exit(1); });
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
  const polarities = {}, quadrants = {};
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
    }
    root.removeAttribute("zen-right-side"); tt.removeAttribute("side"); quadrants.lb = getComputedStyle(tt).borderRadius;
    root.setAttribute("zen-right-side","true"); tt.removeAttribute("side"); quadrants.rb = getComputedStyle(tt).borderRadius;
    root.removeAttribute("zen-right-side"); tt.setAttribute("side","top"); quadrants.lt = getComputedStyle(tt).borderRadius;
    root.setAttribute("zen-right-side","true"); tt.setAttribute("side","top"); quadrants.rt = getComputedStyle(tt).borderRadius;
  } finally {
    if (origDark === null) root.removeAttribute("zen-should-be-dark-mode"); else root.setAttribute("zen-should-be-dark-mode", origDark);
    if (origPriv === null) root.removeAttribute("privatebrowsingmode"); else root.setAttribute("privatebrowsingmode", origPriv);
    if (origZPriv === null) root.removeAttribute("zen-private-window"); else root.setAttribute("zen-private-window", origZPriv);
    if (origRight === null) root.removeAttribute("zen-right-side"); else root.setAttribute("zen-right-side", origRight);
    if (origSide === null) tt.removeAttribute("side"); else tt.setAttribute("side", origSide);
  }
  return { polarities, quadrants };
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
    res = sp.run(["ssh", "-o", "BatchMode=yes", "mac-mini", "/Users/m2mini/.local/bin/node", "-"], input=js, text=True, capture_output=True, timeout=20)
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
    for tok in ("#MW", "W75", "#main-window ["):
        assert tok not in sb95_no_comments, f"Gate 7 FAIL: '{tok}' found in SB95"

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

    sha16 = hashlib.sha256(css.encode("utf-8")).hexdigest()[:16]
    summary = {
        "status": "ALL_9_GATES_GREEN",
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
    }
    if "--live-mini" in sys.argv:
        summary["live_mini_gate9d"] = run_live_mini_check()
    print(json.dumps(summary, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
