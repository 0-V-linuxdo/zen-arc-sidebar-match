#!/usr/bin/env python3
"""Arc Match 13-Gate CSS, Tooltip, Inline-Style, Popup Corner, Peek Lifecycle & Metadata Validator.

Enforces Standing Quality Gates 1..8, Gate 9 (Tooltip Host-to-Shield Coupling,
Asymmetric 3px/14px Callout Corners, Inset-Only Rim & Zero-Clip Row-2 ::after
Geometry), Gate 10 (WebExtension Badge & Dynamic Inline-Style / Custom-Var
Preservation + Compact Docked #urlbar Badge Geometry), and Gate 11 (Non-Native
<panel> & <menupopup> Rounded-Corner Floor, Zero-Spandrel Host/Inner Clipping,
Folder-Preview Hidden Scrollbar & W3C :not(#id) Specificity-Bloat Ban).
"""
import hashlib
import json
import pathlib
import re
import sys
import urllib.parse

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



def parse_rules_with_media(code_no_comments: str, media_ctx=()):
    """Yield (media_ctx_tuple, selector_text, body_text) for all CSS rules."""
    i, n = 0, len(code_no_comments)
    while i < n:
        while i < n and code_no_comments[i].isspace():
            i += 1
        if i >= n:
            break
        brace = code_no_comments.find("{", i)
        semi = code_no_comments.find(";", i)
        if semi != -1 and (brace == -1 or semi < brace):
            i = semi + 1
            continue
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
            yield from parse_rules_with_media(body, media_ctx + (head,))
        elif not head.startswith("@"):
            yield media_ctx, head, body
        i = j


def _extract_balanced_parens(s: str, open_idx: int):
    depth, quote, i, n = 0, None, open_idx, len(s)
    while i < n:
        ch = s[i]
        if quote:
            if ch == "\\" and i + 1 < n:
                i += 1
            elif ch == quote:
                quote = None
        else:
            if ch in ('"', "'"):
                quote = ch
            elif ch == "(":
                depth += 1
            elif ch == ")":
                depth -= 1
                if depth == 0:
                    return s[open_idx + 1:i], i + 1
        i += 1
    return s[open_idx + 1:], n


def w3c_specificity(selector: str):
    """Exact W3C Selectors Level 4 (A, B, C) specificity."""
    a = b = c = 0
    i, n = 0, len(selector)
    while i < n:
        ch = selector[i]
        if ch == "[":
            end = selector.find("]", i + 1)
            b += 1
            i = n if end < 0 else end + 1
            continue
        if ch == "#":
            m = re.match(r"#[A-Za-z0-9_-]+", selector[i:])
            if m:
                a += 1
                i += len(m.group(0))
                continue
        if ch == ".":
            m = re.match(r"\.[A-Za-z0-9_-]+", selector[i:])
            if m:
                b += 1
                i += len(m.group(0))
                continue
        if ch == ":":
            if selector.startswith("::", i):
                m = re.match(r"::[A-Za-z0-9_-]+", selector[i:])
                if m:
                    c += 1
                    i += len(m.group(0))
                    continue
            m = re.match(r":([A-Za-z0-9_-]+)", selector[i:])
            if m:
                pc = m.group(1).lower()
                i += len(m.group(0))
                if i < n and selector[i] == "(":
                    inner, end = _extract_balanced_parens(selector, i)
                    i = end
                    if pc == "where":
                        continue
                    if pc in ("is", "not", "has"):
                        alts = split_top_level_commas(inner)
                        if alts:
                            ba, bb, bc = max(w3c_specificity(alt) for alt in alts)
                            a += ba
                            b += bb
                            c += bc
                        continue
                b += 1
                continue
        if ch.isalpha() or ch == "_":
            m = re.match(r"[A-Za-z_][A-Za-z0-9_-]*", selector[i:])
            if m:
                c += 1
                i += len(m.group(0))
                continue
        i += 1
    return (a, b, c)


def _strip_not_clauses(sel: str) -> str:
    out, i, n = [], 0, len(sel)
    while i < n:
        if sel[i:].lower().startswith(":not("):
            _, end = _extract_balanced_parens(sel, i + 4)
            i = end
            continue
        out.append(sel[i])
        i += 1
    return "".join(out)


def _split_combinators(sel: str):
    parts, buf, p, b, q, i, n = [], [], 0, 0, None, 0, len(sel)
    while i < n:
        ch = sel[i]
        if q:
            buf.append(ch)
            if ch == "\\" and i + 1 < n:
                i += 1
                buf.append(sel[i])
            elif ch == q:
                q = None
        else:
            if ch in ('"', "'"):
                q = ch
                buf.append(ch)
            elif ch == "(":
                p += 1
                buf.append(ch)
            elif ch == ")":
                p = max(0, p - 1)
                buf.append(ch)
            elif ch == "[":
                b += 1
                buf.append(ch)
            elif ch == "]":
                b = max(0, b - 1)
                buf.append(ch)
            elif p == 0 and b == 0 and (ch.isspace() or ch in (">", "+", "~")):
                tok = "".join(buf).strip()
                if tok:
                    parts.append(tok)
                buf = []
                while i + 1 < n and (sel[i + 1].isspace() or sel[i + 1] in (">", "+", "~")):
                    i += 1
                i += 1
                continue
            else:
                buf.append(ch)
        i += 1
    tail = "".join(buf).strip()
    if tail:
        parts.append(tail)
    return parts


def _compound_matches(compound: str, token: str) -> bool:
    cleaned = _strip_not_clauses(compound)
    if "::" in cleaned:
        return False
    m = re.search(r":(?:is|where)\(", cleaned, flags=re.I)
    if m:
        inner, end_idx = _extract_balanced_parens(cleaned, m.end() - 1)
        prefix, suffix = cleaned[:m.start()], cleaned[end_idx:]
        for alt in split_top_level_commas(inner):
            ac = _split_combinators(alt)
            subj = ac[-1] if ac else alt
            if _compound_matches(prefix + subj + suffix, token):
                return True
        return False
    if token.startswith("#") or token.startswith("."):
        return bool(re.search(rf"{re.escape(token)}(?![A-Za-z0-9_-])", cleaned))
    if "[" in token:
        tag, attr = token.split("[", 1)
        attr = "[" + attr
        tag_ok = bool(re.match(rf"^{re.escape(tag)}(?![A-Za-z0-9_-])", cleaned)) if tag else True
        return tag_ok and (attr.lower() in cleaned.lower())
    return bool(re.search(rf"(?:^|[^A-Za-z0-9_#.\-]){re.escape(token)}(?![A-Za-z0-9_-])", cleaned))


def _subject_matches(selector: str, tokens) -> bool:
    comps = _split_combinators(selector)
    return bool(comps) and any(_compound_matches(comps[-1], tok) for tok in tokens)


def _min_px_radius(val: str):
    v = val.strip().lower()
    if v in ("0", "0px", "none", "initial", "unset"):
        return 0.0
    if "var(" in v:
        return None
    v = v.split("/")[0].strip()
    nums = re.findall(r"(-?\d*\.?\d+)(px)?", v)
    if not nums:
        return None
    vals = []
    for ns, unit in nums:
        num = float(ns)
        if num == 0.0 or unit == "px":
            vals.append(num)
        else:
            return None
    return min(vals) if vals else None


def run_gate11_static(no_comments: str) -> dict:
    """Gate 11A: True-W3C-specificity popup corner radius, spandrel, scrollbar & ID-bloat audit."""
    popup_targets = {
        "#zen-folder-tabs-popup": (12.0, True, True, ["panel[nonnative]"]),
        "#zen-integrations-panel": (12.0, True, True, ["panel[nonnative]"]),
        "#zen-split-view-actions": (12.0, True, True, ["panel[nonnative]"]),
        "#tab-preview-panel": (12.0, True, True, ["panel[nonnative]"]),
        "#ctrlTab-panel": (16.0, True, True, ["panel[nonnative]"]),
        "#PanelUI-zen-gradient-generator": (12.0, True, False, ['panel[type="arrow"]']),
        "#PanelUI-zen-emojis-picker": (12.0, True, False, ['panel[type="arrow"]']),
        "#downloadsPanel": (12.0, True, False, ['panel[type="arrow"]']),
        "#appMenu-popup": (12.0, True, False, ['panel[type="arrow"]']),
        "#unified-extensions-panel": (12.0, True, False, ['panel[type="arrow"]']),
        "#zen-unified-site-data-panel": (12.0, True, False, ['panel[type="arrow"]']),
        "#tabgroup-preview-panel": (12.0, True, False, ['panel[type="arrow"]']),
        "#tab-note-preview-panel": (12.0, True, False, ['panel[type="arrow"]']),
        "#identity-popup": (12.0, True, False, ['panel[type="arrow"]']),
        "#permission-popup": (12.0, True, False, ['panel[type="arrow"]']),
        "#protections-popup": (12.0, True, False, ['panel[type="arrow"]']),
        "#zen-browser-toolbar-capture": (12.0, True, False, ['panel[type="arrow"]']),
        "menupopup": (10.0, False, False, ["menupopup"]),
    }

    parsed_macos_rules = []
    order = 0
    for media_ctx, raw_sel, body in parse_rules_with_media(no_comments):
        joined_media = " ".join(media_ctx).lower()
        is_non_macos = "not (-moz-platform: macos)" in joined_media or (
            "-moz-platform" in joined_media and "macos" not in joined_media
        )
        decls = []
        for raw_d in body.split(";"):
            if ":" not in raw_d:
                continue
            p, v = raw_d.split(":", 1)
            p = p.strip().lower()
            v = v.strip()
            if not p or not v:
                continue
            imp = bool(re.search(r"!\s*important\s*$", v, flags=re.I))
            vc = re.sub(r"\s*!\s*important\s*$", "", v, flags=re.I).strip()
            decls.append((p, vc, imp))
        if not decls:
            continue
        for sel in split_top_level_commas(raw_sel):
            spec = w3c_specificity(sel)
            mwd = sel.count("#main-window")
            # Gate 11A-5: Ban hidden :not(#id) specificity bombs inflating W3C A > mwd + 5 or chaining :not(#id):not(#id)
            if "#tabbrowser-tab-tooltip" not in sel and mwd >= 50:
                assert spec[0] <= mwd + 5 and len(re.findall(r":not\(#[A-Za-z0-9_-]+\)", sel)) <= 2, (
                    f"Gate 11A-5 FAIL: Hidden :not(#id) specificity bomb! Selector at {mwd}x has W3C ID count {spec[0]}: {sel[:140]}"
                )
            if not is_non_macos:
                comps = _split_combinators(sel)
                subj_comp = comps[-1] if comps else sel
                parsed_macos_rules.append((order, sel, subj_comp, spec, mwd, dict((p, (vc, imp)) for p, vc, imp in decls)))
            order += 1

    def winner(tokens, prop, extra_pred=None):
        fast_keys = [t.split("[", 1)[0] if "[" in t else t for t in tokens]
        best = None
        for ord_i, sel, subj_comp, spec, mwd, decl_map in parsed_macos_rules:
            if prop not in decl_map:
                continue
            if not any(fk in subj_comp for fk in fast_keys):
                continue
            if extra_pred and not extra_pred(sel):
                continue
            if not any(_compound_matches(subj_comp, tok) for tok in tokens):
                continue
            vc, imp = decl_map[prop]
            key = (1 if imp else 0, spec, ord_i)
            if best is None or key > best[0]:
                best = (key, sel, spec, mwd, vc)
        return best

    checked_targets = 0
    for target, (min_px, is_panel, is_nonnative, generics) in popup_targets.items():
        tokens = [target] + generics
        w_app = winner(tokens, "appearance")
        w_mapp = winner(tokens, "-moz-default-appearance")
        none_specs = [w[2] for w in (w_app, w_mapp) if w and w[4].lower() == "none"]
        assert none_specs, f"Gate 11A-1 FAIL: {target} missing winning appearance/-moz-default-appearance: none on macOS"
        app_spec = max(none_specs)

        for r_prop in (("--panel-border-radius", "--arrowpanel-border-radius", "border-radius") if is_panel else ("--panel-border-radius", "border-radius")):
            w_r = winner(tokens, r_prop)
            assert w_r is not None, f"Gate 11A-1 FAIL: {target} missing winning {r_prop}"
            px = _min_px_radius(w_r[4])
            assert px is not None and px >= min_px, (
                f"Gate 11A-1 FAIL: {target} {r_prop} resolves to '{w_r[4]}' (< {min_px}px) via {w_r[2]}: {w_r[1][:120]}"
            )
            assert w_r[2] >= app_spec, (
                f"Gate 11A-1 FAIL: {target} {r_prop} specificity {w_r[2]} < appearance:none specificity {app_spec}"
            )

        w_bgc = winner(tokens, "background-color")
        w_bg = winner(tokens, "background")
        bg_win = w_bgc if (w_bg is None or (w_bgc and w_bgc[0] >= w_bg[0])) else w_bg
        assert bg_win is not None, f"Gate 11A-2 FAIL: {target} missing host background control"
        bg_val = bg_win[4].lower()
        if is_nonnative:
            assert bg_val in ("transparent", "none", "rgba(0, 0, 0, 0)"), (
                f"Gate 11A-2 FAIL: [nonnative] {target} host background '{bg_win[4]}' must be transparent so ::part(content) owns the 12px rounded card without square spandrels!"
            )
        elif bg_val not in ("transparent", "none", "rgba(0, 0, 0, 0)"):
            w_ov = winner(tokens, "overflow")
            w_br = winner(tokens, "border-radius")
            assert w_ov and w_ov[4].lower() in ("clip", "hidden"), (
                f"Gate 11A-2 FAIL: Opaque host {target} winning overflow is not clip/hidden (got {w_ov})"
            )
            assert w_br and (_min_px_radius(w_br[4]) or 0.0) >= min_px, (
                f"Gate 11A-2 FAIL: Opaque host {target} winning border-radius < {min_px}px (got {w_br})"
            )
        checked_targets += 1

    # Gate 11A-3 & 11A-4: Inner view containers & #zen-folder-tabs-popup scrollbars
    for inner_tok in ("#zen-folder-tabs-list", ".zen-folder-tabs-list-scrollbox", "panelmultiview", "panelview", ".panel-viewcontainer", ".tab-preview-container"):
        w_ibr = winner([inner_tok], "border-radius")
        w_ibg = winner([inner_tok], "background-color")
        w_ishd = winner([inner_tok], "box-shadow")
        if w_ibr and _min_px_radius(w_ibr[4]) == 0.0 and w_ibg and w_ibg[4].lower() not in ("transparent", "none", "rgba(0, 0, 0, 0)"):
            raise AssertionError(
                f"Gate 11A-3 FAIL: Inner container {inner_tok} combines border-radius:0px ({w_ibr[2]}) with opaque background '{w_ibg[4]}' ({w_ibg[2]}) -> sharp corner bleed!"
            )
        if w_ishd and w_ishd[4].lower() != "none":
            for m_ring in OPAQUE_RING_RE.finditer(w_ishd[4]):
                if float(m_ring.group(1)) > 0 and is_opaque_cutout_color(m_ring.group(2)):
                    raise AssertionError(
                        f"Gate 11A-3 FAIL: Inner container {inner_tok} has opaque spread ring '{w_ishd[4]}' -> bleeds outside rounded corners!"
                    )

    for sb_tok in (".zen-folder-tabs-list-scrollbox", "#zen-folder-tabs-list"):
        w_sw = winner([sb_tok], "scrollbar-width", extra_pred=lambda s: "#zen-folder-tabs-popup" in s)
        w_sbg = winner([sb_tok], "background-color", extra_pred=lambda s: "#zen-folder-tabs-popup" in s)
        assert w_sw and w_sw[4].lower() == "none" and w_sw[0][0] == 1, (
            f"Gate 11A-4 FAIL: #zen-folder-tabs-popup {sb_tok} lacks winning scrollbar-width: none !important (got {w_sw})"
        )
        assert w_sbg and w_sbg[4].lower() in ("transparent", "none", "rgba(0, 0, 0, 0)"), (
            f"Gate 11A-4 FAIL: #zen-folder-tabs-popup {sb_tok} background must be transparent (got {w_sbg})"
        )

    return {"targets_checked": checked_targets, "rules_evaluated": len(parsed_macos_rules)}



def _split_decls_safe(block: str):
    parts, buf, depth, quote = [], [], 0, None
    i, n = 0, len(block)
    while i < n:
        ch = block[i]
        if quote:
            buf.append(ch)
            if ch == "\\" and i + 1 < n:
                i += 1
                buf.append(block[i])
            elif ch == quote:
                quote = None
        else:
            if ch in ('"', "'"):
                quote = ch
                buf.append(ch)
            elif ch == "(":
                depth += 1
                buf.append(ch)
            elif ch == ")":
                depth = max(0, depth - 1)
                buf.append(ch)
            elif ch == ";" and depth == 0:
                s = "".join(buf).strip()
                if ":" in s:
                    parts.append(s)
                buf = []
            else:
                buf.append(ch)
        i += 1
    tail = "".join(buf).strip()
    if ":" in tail:
        parts.append(tail)
    return parts


def _g12_matches_polarity(sel_lower: str, polarity: str) -> bool:
    has_priv = (
        '[privatebrowsingmode="temporary"]' in sel_lower
        or '[zen-private-window="true"]' in sel_lower
    )
    forbids_priv = (
        ':not([privatebrowsingmode="temporary"])' in sel_lower
        or ':not([zen-private-window="true"])' in sel_lower
    )
    has_dark = '[zen-should-be-dark-mode="true"]' in sel_lower
    has_light = '[zen-should-be-dark-mode="false"]' in sel_lower

    if polarity == "light":
        if has_dark or has_priv:
            return False
        return True
    if polarity == "dark":
        if has_light or (has_priv and not has_dark):
            return False
        return True
    if polarity == "privInLight":
        if forbids_priv or (has_dark and not has_priv):
            return False
        return True
    return True


def _g12_matches_probe(sel: str, probe_key: str, polarity: str) -> bool:
    sl = sel.strip().lower()
    if not _g12_matches_polarity(sl, polarity):
        return False
    # Exclude context-specific size overrides for Split-View, Essentials, or Collapsed Narrow-Rail
    if "split-view-group" in sl or "[zen-essential]" in sl or ':not([zen-sidebar-expanded="true"])' in sl:
        return False
    if ":not([zen-glance-tab])" in sl or ":-moz-window-inactive" in sl:
        return False
    is_before = "::before" in sl or ":before" in sl
    if is_before != (probe_key == "busy_throbber_before"):
        return False
    if probe_key in ("busy_throbber", "busy_throbber_before"):
        if ".tab-throbber" not in sl:
            return False
    else:
        if ".tab-icon-image" not in sl:
            return False

    # Does this rule match an expanded standard host tab > [zen-glance-tab]?
    # Generic .tabbrowser-tab rules AND explicit [zen-glance-tab] rules both match in Gecko!
    if "[zen-glance-tab]" not in sl and ".tabbrowser-tab" not in sl:
        return False

    # Gate 12A probes have NO [image] attribute on [zen-glance-tab], NO [pendingicon], NO [progress], NO [linkedpanel]
    if "[zen-glance-tab][image]" in sl:
        return False

    is_busy = probe_key.startswith("busy_")
    clean_no_not_busy = (
        sl.replace(":not([busy])", "")
        .replace(":not([progress])", "")
        .replace(":not([pendingicon])", "")
        .replace(":not([linkedpanel]:not([bursting]))", "")
    )
    forbids_busy = ":not([busy])" in sl
    has_loading_is = ":is([busy], [progress], [pendingicon], [linkedpanel]:not([bursting]))" in sl
    requires_busy = ("[busy" in clean_no_not_busy) or has_loading_is
    requires_only_other_loading = (
        not has_loading_is
        and "[busy" not in clean_no_not_busy
        and any(tok in clean_no_not_busy for tok in ("[pendingicon", "[progress", "[linkedpanel]"))
    )
    if requires_only_other_loading:
        return False
    if is_busy and forbids_busy:
        return False
    if (not is_busy) and requires_busy:
        return False

    if probe_key in ("busy_icon_no_src", "loaded_icon_no_src"):
        if ".tab-icon-image[src]" in sl:
            return False
    elif probe_key == "busy_icon_with_src":
        # busy_icon_with_src has a real data:image/svg+xml site icon (not empty, broken, defaultFavicon, blank.svg, or globe)
        if ":not([src])" in sl or '[src*="defaultfavicon"]' in sl:
            return False
    return True


def run_gate12_static(no_comments: str) -> dict:
    """Gate 12A: True-W3C-specificity Peek ([zen-glance-tab]) 3-phase favicon & spinner cascade audit."""
    rules = []
    order = 0
    for media_ctx, raw_sel, body in parse_rules_with_media(no_comments):
        joined_media = " ".join(media_ctx).lower()
        if "prefers-reduced-motion" in joined_media or "-moz-pref(" in joined_media:
            if not joined_media.strip().startswith("not (-moz-pref("):
                continue
        if "not (-moz-platform: macos)" in joined_media:
            continue
        decls = []
        for raw_d in _split_decls_safe(body):
            p, v = raw_d.split(":", 1)
            p, v = p.strip().lower(), v.strip()
            if not p or not v:
                continue
            imp = bool(re.search(r"!\s*important\s*$", v, flags=re.I))
            vc = re.sub(r"\s*!\s*important\s*$", "", v, flags=re.I).strip()
            decls.append((p, vc, imp))
        if not decls:
            continue
        for sel in split_top_level_commas(raw_sel):
            if ".tab-throbber" not in sel and ".tab-icon-image" not in sel:
                continue
            rules.append((order, sel, w3c_specificity(sel), decls))
            order += 1

    def resolve(probe_key: str, polarity: str):
        winners = {}
        for ord_i, sel, spec, decls in rules:
            if not _g12_matches_probe(sel, probe_key, polarity):
                continue
            for p, vc, imp in decls:
                key = (1 if imp else 0, spec, ord_i)
                prev = winners.get(p)
                if prev is None or key >= prev[0]:
                    winners[p] = (key, sel, spec, vc)
        return winners

    for pol in ("light", "dark", "privInLight"):
        # 12A-1: [busy] .tab-throbber & ::before spinning ring visible at >=81 IDs
        th = resolve("busy_throbber", pol)
        assert "display" in th and th["display"][3].lower() in ("block", "grid", "flex") and th["display"][2][0] >= 81, (
            f"Gate 12A-1 FAIL [{pol}]: [zen-glance-tab][busy] .tab-throbber display winner invalid: {th.get('display')}"
        )
        assert "visibility" in th and th["visibility"][3].lower() == "visible", (
            f"Gate 12A-1 FAIL [{pol}]: [zen-glance-tab][busy] .tab-throbber visibility != visible: {th.get('visibility')}"
        )
        assert "opacity" in th and th["opacity"][3] in ("1", "1.0"), (
            f"Gate 12A-1 FAIL [{pol}]: [zen-glance-tab][busy] .tab-throbber opacity != 1: {th.get('opacity')}"
        )
        thb = resolve("busy_throbber_before", pol)
        assert not ("display" in thb and thb["display"][3].lower() == "none"), (
            f"Gate 12A-1 FAIL [{pol}]: [zen-glance-tab][busy] .tab-throbber::before is display:none!"
        )
        anim = thb.get("animation") or thb.get("animation-name")
        assert anim and not anim[3].lower().startswith("none") and anim[2][0] >= 81, (
            f"Gate 12A-1 FAIL [{pol}]: [zen-glance-tab][busy] .tab-throbber::before missing >=81x animation: {anim}"
        )
        assert "border-radius" in thb and thb["border-radius"][3].lower() == "999px", (
            f"Gate 12A-1 FAIL [{pol}]: [zen-glance-tab][busy] .tab-throbber::before border-radius != 999px: {thb.get('border-radius')}"
        )

        # 12A-2: [busy] no-src blank square suppressed; [busy] real [src] preserved
        bns = resolve("busy_icon_no_src", pol)
        assert "opacity" in bns and bns["opacity"][3] in ("0", "0.0") and bns["opacity"][2][0] >= 81, (
            f"Gate 12A-2 FAIL [{pol}]: [zen-glance-tab][busy] no-src .tab-icon-image opacity != 0: {bns.get('opacity')}"
        )
        bns_bg = bns.get("background-color") or bns.get("background")
        assert bns_bg and bns_bg[3].lower() in ("transparent", "none", "rgba(0, 0, 0, 0)"), (
            f"Gate 12A-2 FAIL [{pol}]: [zen-glance-tab][busy] no-src .tab-icon-image non-transparent bg: {bns_bg}"
        )
        bws = resolve("busy_icon_with_src", pol)
        assert "opacity" in bws and bws["opacity"][3] in ("1", "1.0") and bws["opacity"][2][0] >= 81, (
            f"Gate 12A-2 FAIL [{pol}]: [zen-glance-tab][busy] [src] .tab-icon-image hidden during load: {bws.get('opacity')}"
        )
        assert not ("display" in bws and bws["display"][3].lower() == "none"), (
            f"Gate 12A-2 FAIL [{pol}]: [zen-glance-tab][busy] [src] .tab-icon-image is display:none!"
        )

        # 12A-3: :not([busy]) no-src renders wireframe globe SVG (<circle), never blank.svg / EmptyFavicon.svg
        lns = resolve("loaded_icon_no_src", pol)
        lns_bg = lns.get("background-color") or lns.get("background")
        assert lns_bg and lns_bg[3].lower() in ("transparent", "none", "rgba(0, 0, 0, 0)") and lns_bg[2][0] >= 81, (
            f"Gate 12A-3 FAIL [{pol}]: loaded no-src Peek icon non-transparent bg: {lns_bg}"
        )
        cnt = lns.get("content")
        assert cnt and cnt[2][0] >= 81, f"Gate 12A-3 FAIL [{pol}]: loaded no-src Peek icon missing >=81x content SVG: {cnt}"
        decoded = urllib.parse.unquote(cnt[3])
        assert "data:image/svg+xml" in decoded.lower() and "<circle" in decoded.lower(), (
            f"Gate 12A-3 FAIL [{pol}]: loaded no-src Peek icon lacks wireframe globe <circle: {decoded[:140]}"
        )
        for bad_svg in ("blank.svg", "emptyfavicon.svg", "m0 6c0 3.17157"):
            assert bad_svg not in decoded.lower(), (
                f"Gate 12A-3 FAIL [{pol}]: loaded no-src Peek icon leaked blank-square '{bad_svg}'!"
            )

    return {"polarities_checked": 3, "peek_rules_scanned": len(rules)}


def run_gate12c_metadata() -> dict:
    """Gate 12C: Official Zen Mods theme.json (<25/<100 chars) & user-friendly preferences copywriting audit."""
    theme = json.loads((ROOT / "theme.json").read_text(encoding="utf-8"))
    name = theme.get("name", "")
    desc = theme.get("description", "")
    assert 0 < len(name) < 25, f"Gate 12C FAIL: theme.json name '{name}' length {len(name)} must be < 25"
    assert 0 < len(desc) < 100, f"Gate 12C FAIL: theme.json description length {len(desc)} must be < 100"

    prefs_en_raw = (ROOT / "preferences.json").read_text(encoding="utf-8")
    bad_en_ascii = [(i, ch, ord(ch)) for i, ch in enumerate(prefs_en_raw) if ord(ch) > 127]
    assert not bad_en_ascii, f"Gate 12C FAIL: preferences.json non-ASCII chars: {bad_en_ascii[:3]}"

    prefs_en = json.loads(prefs_en_raw)
    prefs_zh = json.loads((ROOT / "preferences.zh-CN.json").read_text(encoding="utf-8"))
    assert len(prefs_en) == 21 and len(prefs_zh) == 21, (
        f"Gate 12C FAIL: preferences count mismatch ({len(prefs_en)} vs {len(prefs_zh)}, expected 21)"
    )

    forbidden_jargon = (
        "1.178.2",
        "256pt",
        "764px",
        "#1f2aff",
        "5-row rhythm",
        "suggest.topsites",
        "browsersidebarcontainer",
        "zen-essential",
        "1:1 arc",
    )
    for tok in forbidden_jargon:
        assert tok not in desc.lower(), f"Gate 12C FAIL: technical jargon '{tok}' leaked in theme.json description"

    for idx, (pe, pz) in enumerate(zip(prefs_en, prefs_zh)):
        for k in ("property", "type", "defaultValue"):
            assert pe.get(k) == pz.get(k), f"Gate 12C FAIL: item {idx} '{k}' mismatch: {pe.get(k)} != {pz.get(k)}"
        if pe.get("type") == "dropdown":
            ve = [o["value"] for o in pe.get("options", [])]
            vz = [o["value"] for o in pz.get("options", [])]
            assert ve == vz and len(ve) >= 2, f"Gate 12C FAIL: item {idx} dropdown option values mismatch: {ve} vs {vz}"
        texts = [pe.get("label", ""), pz.get("label", "")]
        for o in pe.get("options", []) + pz.get("options", []):
            texts.append(o.get("label", ""))
        joined = " ".join(texts).lower()
        for tok in forbidden_jargon:
            assert tok not in joined, f"Gate 12C FAIL: technical jargon '{tok}' leaked in preference #{idx+1} ({pe.get('property')})"

    return {"name_len": len(name), "description_len": len(desc), "preferences_count": len(prefs_en)}



def run_gate13_static(no_comments: str) -> dict:
    """Gate 13A: Static W3C-specificity audit for Compact Mode frosted card, docked #urlbar 13px/clip & 1px menuseparator."""
    compact_checked = 0
    urlbar_font_checked = 0
    urlbar_clip_checked = 0
    sep_checked = 0

    for media_ctx, raw_sel, body in parse_rules_with_media(no_comments):
        joined_media = " ".join(media_ctx).lower()
        if "not (-moz-platform: macos)" in joined_media:
            continue
        dmap = {}
        for raw_d in _split_decls_safe(body):
            p, v = raw_d.split(":", 1)
            p, v = p.strip().lower(), v.strip()
            vc = re.sub(r"\s*!\s*important\s*$", "", v, flags=re.I).strip()
            dmap[p] = vc
        for sel in split_top_level_commas(raw_sel):
            mwd = sel.count("#main-window")
            if mwd < 82:
                continue
            sl = sel.lower()
            if '[zen-compact-mode="true"]' in sl and sl.endswith("#navigator-toolbox"):
                if "backdrop-filter" in dmap:
                    assert "blur(" in dmap["backdrop-filter"].lower(), f"Gate 13A-1 FAIL: missing blur() on compact #navigator-toolbox: {dmap}"
                    assert dmap.get("border-radius") == "12px", f"Gate 13A-1 FAIL: compact #navigator-toolbox radius != 12px: {dmap}"
                    assert dmap.get("overflow") != "clip", "Gate 13A-1 FAIL: overflow:clip on #navigator-toolbox clips floating 764px #urlbar[open]!"
                    compact_checked += 1
                if "background-color" in dmap:
                    assert dmap["background-color"].lower() not in ("transparent", "rgba(0, 0, 0, 0)", "none"), (
                        f"Gate 13A-1 FAIL: transparent compact #navigator-toolbox: {dmap}"
                    )
            if "#urlbar-input" in sl and "::placeholder" not in sl and ":not([open])" in sl:
                if "font-size" in dmap:
                    assert dmap["font-size"] == "13px", f"Gate 13A-2 FAIL: docked #urlbar-input font-size != 13px: {dmap}"
                    urlbar_font_checked += 1
                if "text-overflow" in dmap:
                    assert dmap["text-overflow"] == "clip" and dmap.get("mask-image") == "none", (
                        f"Gate 13A-2 FAIL: docked #urlbar-input must use text-overflow:clip & mask-image:none: {dmap}"
                    )
                    urlbar_clip_checked += 1
            if sl.endswith("menuseparator") and "menupopup" in sl:
                if "height" in dmap:
                    assert dmap["height"] == "1px" and dmap.get("border-top-width") in ("0", "0px"), (
                        f"Gate 13A-3 FAIL: menuseparator double-bar regression (height/border-top): {dmap}"
                    )
                    sep_checked += 1

    assert compact_checked >= 1, "Gate 13A-1 FAIL: missing >=82x compact #navigator-toolbox frosted card rule"
    assert urlbar_font_checked >= 1 and urlbar_clip_checked >= 1, "Gate 13A-2 FAIL: missing >=82x docked #urlbar-input 13px/clip rule"
    assert sep_checked >= 1, "Gate 13A-3 FAIL: missing >=82x single-layer 1px menuseparator rule"
    return {
        "compact_rules": compact_checked,
        "urlbar_rules": urlbar_font_checked + urlbar_clip_checked,
        "menuseparator_rules": sep_checked,
    }




def run_gate14_static(no_comments: str) -> dict:
    """Gate 14A: Static verification of Rounds 31 & 32 (SB99-01..07) at >= 83x #main-window."""
    checks = {
        "SB99-01_urlbar_padding": False,
        "SB99-01_urlbar_hover_mask": False,
        "SB99-02_tab_hover_fade_14px": False,
        "SB99-03_split_group_outer": False,
        "SB99-03_split_group_inner_radius": False,
        "SB99-04_right_side_border_reset": False,
        "SB99-04_right_side_buttons_hidden": False,
        "SB99-05_container_fallback_var": False,
        "SB99-05_container_context_line": False,
        "SB99-06_ctrltab_blur": False,
        "SB99-06_ctrltab_shadow_light_dark": False,
        "SB99-06_ctrltab_shadow_light": False,
        "SB99-06_ctrltab_shadow_dark": False,
        "SB99-06_ctrltab_shadow_private": False,
        "SB99-07_splitter_guide": False,
    }
    for _media_ctx, raw_sel, body in parse_rules_with_media(no_comments):
        for sel in split_top_level_commas(raw_sel):
            if sel.count("#main-window") < 83:
                continue
            if ".urlbar-input-container" in sel and re.search(r"padding-inline\s*:\s*12px\s+6px", body):
                checks["SB99-01_urlbar_padding"] = True
            if ".urlbar-input-box" in sel and ":hover" in sel and "--zen-arc-pill-mask-start" in body and "--zen-arc-pill-mask-end" in body and "mask-image" in body:
                checks["SB99-01_urlbar_hover_mask"] = True
            if ".tabbrowser-tab" in sel and ":hover" in sel and ".tab-label-container" in sel and "mask-image" in body and "14px" in body:
                checks["SB99-02_tab_hover_fade_14px"] = True
            if "tab-group[split-view-group]" in sel and ".tab-background" not in sel and re.search(r"width\s*:\s*calc\(100%\s*-\s*4px\)", body) and re.search(r"height\s*:\s*36px", body) and re.search(r"border-radius\s*:\s*10px", body):
                checks["SB99-03_split_group_outer"] = True
            if "tab-group[split-view-group]" in sel and ".tab-background" in sel and re.search(r"border-radius\s*:\s*8px", body):
                checks["SB99-03_split_group_inner_radius"] = True
            if '[zen-right-side="true"]' in sel and "#navigator-toolbox" in sel and re.search(r"border(?:-inline-start)?\s*:\s*0(?:\s|;|!|$)", body):
                checks["SB99-04_right_side_border_reset"] = True
            if '[zen-right-side="true"]' in sel and "#zen-sidebar-top-buttons" in sel and ".titlebar-buttonbox-container" in sel and re.search(r"display\s*:\s*none", body):
                checks["SB99-04_right_side_buttons_hidden"] = True
            if '.tabbrowser-tab[usercontextid="1"]' in sel and "--identity-tab-color" in body:
                checks["SB99-05_container_fallback_var"] = True
            if ".tab-context-line" in sel and ':not([usercontextid="0"])' in sel and re.search(r"var\(\s*--identity-tab-color\s*,", body):
                checks["SB99-05_container_context_line"] = True
            if "#ctrlTab-panel" in sel and ".ctrlTab-" not in sel:
                if re.search(r"backdrop-filter\s*:\s*[^;]*blur\(", body):
                    checks["SB99-06_ctrltab_blur"] = True
                if "[zen-should-be-dark-mode=" not in sel and "privatebrowsingmode" not in sel and re.search(r"box-shadow\s*:\s*(?!none\b)[^;]*light-dark\(", body):
                    checks["SB99-06_ctrltab_shadow_light_dark"] = True
                if '[zen-should-be-dark-mode="false"]' in sel and re.search(r"box-shadow\s*:\s*(?!none\b)", body):
                    checks["SB99-06_ctrltab_shadow_light"] = True
                if '[zen-should-be-dark-mode="true"]' in sel and re.search(r"box-shadow\s*:\s*(?!none\b)", body):
                    checks["SB99-06_ctrltab_shadow_dark"] = True
                if 'privatebrowsingmode="temporary"' in sel and 'zen-private-window="true"' in sel and re.search(r"box-shadow\s*:\s*(?!none\b)", body):
                    checks["SB99-06_ctrltab_shadow_private"] = True
            if "#zen-sidebar-splitter::before" in sel and "width: 2px" in body:
                checks["SB99-07_splitter_guide"] = True
    failed = [k for k, v in checks.items() if not v]
    assert not failed, f"Gate 14A FAIL: missing >=83x SB99 rules: {failed}"
    return checks




def run_gate15_static(no_comments: str) -> dict:
    """Gate 15A: Static verification of Round 33 (SB100-01..07) at >= 84x #main-window."""
    checks = {
        "SB100-00_splitter_abs_out_of_flow": False,
        "SB100-00_footer_bottom_pin": False,
        "SB100-01_label_clip": False,
        "SB100-01_resting_fade_16px": False,
        "SB100-01_split_fade_12px": False,
        "SB100-02_drop_indicator_geo": False,
        "SB100-02_drop_indicator_3pol": 0,
        "SB100-03_clear_can_close_guard": False,
        "SB100-03_clear_can_close_reveal": False,
        "SB100-04_media_hover_expand": False,
        "SB100-04_media_rest_close_hide": False,
        "SB100-04_media_title_clip_fade": False,
        "SB100-05_collapsed_urlbar_center": False,
        "SB100-05_download_list_zero_pad": False,
        "SB100-06_multisel_ring_base": False,
        "SB100-06_multisel_ring_light": False,
        "SB100-06_multisel_ring_dark": False,
        "SB100-06_multisel_ring_priv": False,
        "SB100-07_docked_focus_ring_3pol": 0,
        "SB100-08_peek_badge_borderless": False,
        "SB100-08_peek_badge_borderless_3pol": 0,
        "SB100-08_peek_spinner_centered": False,
        "SB100-08_peek_spinner_round_svg_3pol": 0,
    }
    for _media_ctx, raw_sel, body in parse_rules_with_media(no_comments):
        for sel in split_top_level_commas(raw_sel):
            if "#zen-sidebar-splitter" in sel and "::before" not in sel and "::after" not in sel:
                assert not re.search(r"position\s*:\s*(?:relative|static)\b", body), (
                    f"Gate 15A FAIL: #zen-sidebar-splitter must stay position:absolute out-of-flow (never relative/static, which halves #titlebar and floats #zen-sidebar-foot-buttons!): {sel}"
                )
                if sel.count("#main-window") >= 84 and re.search(r"position\s*:\s*absolute\b", body):
                    checks["SB100-00_splitter_abs_out_of_flow"] = True
            if sel.count("#main-window") >= 84 and "#zen-sidebar-foot-buttons" in sel and "margin-block-start: auto" in body:
                checks["SB100-00_footer_bottom_pin"] = True
            if sel.count("#main-window") < 84:
                continue
            if ".tab-label" in sel and re.search(r"text-overflow\s*:\s*clip", body):
                checks["SB100-01_label_clip"] = True
            if ".tab-label-container" in sel and ":not(:hover)" in sel and "16px" in body and "mask-image" in body:
                checks["SB100-01_resting_fade_16px"] = True
            if "tab-group[split-view-group]" in sel and ".tab-label-container" in sel and "12px" in body and "mask-image" in body:
                checks["SB100-01_split_fade_12px"] = True
            if ".tab-drop-indicator" in sel and "::before" not in sel:
                if re.search(r"width\s*:\s*calc\(100%\s*-\s*12px\)", body) and re.search(r"margin-inline\s*:\s*6px", body):
                    checks["SB100-02_drop_indicator_geo"] = True
                if "box-shadow" in body:
                    checks["SB100-02_drop_indicator_3pol"] += 1
            if ".zen-workspace-close-unpinned-tabs-button:not([can-close])" in sel and "max-width: 0px" in body:
                checks["SB100-03_clear_can_close_guard"] = True
            if '.zen-workspace-close-unpinned-tabs-button:is([can-close="true"], [can-close])' in sel and "margin-inline-start: 6px" in body:
                checks["SB100-03_clear_can_close_reveal"] = True
            if '[zen-sidebar-expanded="true"]' in sel and "#zen-media-controls-toolbar" in sel and ".show-on-hover" in sel and "max-height: 56px" in body:
                checks["SB100-04_media_hover_expand"] = True
            if "#zen-media-controls-toolbar" in sel and ".zen-media-close-button" in sel and "opacity: 0" in body:
                checks["SB100-04_media_rest_close_hide"] = True
            if ".zen-media-title" in sel and "text-overflow: clip" in body and "mask-image" in body:
                checks["SB100-04_media_title_clip_fade"] = True
            if ':not([zen-sidebar-expanded="true"])' in sel and ".urlbar-input-container" in sel and "padding-inline: 0px" in body:
                checks["SB100-05_collapsed_urlbar_center"] = True
            if "#zen-library-download-list" in sel and ">" not in sel and "padding: 0px" in body:
                checks["SB100-05_download_list_zero_pad"] = True
            if "multiselected" in sel and ":not([selected])" in sel and ":not(:hover)" in sel and ".tab-background" in sel and ".tabbrowser-tab:not([zen-essential])" in sel:
                if "light-dark(" in body and "inset 0 0 0 1px" in body:
                    checks["SB100-06_multisel_ring_base"] = True
                if '[zen-should-be-dark-mode="false"]' in sel:
                    checks["SB100-06_multisel_ring_light"] = True
                if '[zen-should-be-dark-mode="true"]' in sel:
                    checks["SB100-06_multisel_ring_dark"] = True
                if 'privatebrowsingmode="temporary"' in sel:
                    checks["SB100-06_multisel_ring_priv"] = True
            if "#urlbar:is([focused]" in sel and ".urlbar-background" in sel and "inset 0 0 0 1.5px" in body:
                checks["SB100-07_docked_focus_ring_3pol"] += 1
            if "[zen-glance-tab]" in sel and ".tab-background" in sel and ":hover" not in sel and ":active" not in sel:
                if "border-width: 0px" in body and "box-shadow: none" in body:
                    checks["SB100-08_peek_badge_borderless"] = True
                if "background-color:" in body:
                    checks["SB100-08_peek_badge_borderless_3pol"] += 1
            if "[zen-glance-tab]" in sel and ".tab-throbber" in sel and "::before" in sel:
                if "position: static" in body and "border-width: 0px" in body:
                    checks["SB100-08_peek_spinner_centered"] = True
                if "background-image:" in body and "stroke-linecap" in urllib.parse.unquote(body):
                    checks["SB100-08_peek_spinner_round_svg_3pol"] += 1
    assert checks["SB100-02_drop_indicator_3pol"] >= 4, f"Gate 15A FAIL: SB100-02 3-polarity incomplete: {checks}"
    assert checks["SB100-07_docked_focus_ring_3pol"] >= 4, f"Gate 15A FAIL: SB100-07 3-polarity incomplete: {checks}"
    failed = [k for k, v in checks.items() if (v is False if isinstance(v, bool) else v < 4)]
    assert not failed, f"Gate 15A FAIL: missing >=84x SB100 rules: {failed}"
    return checks


def run_gate16_static(no_comments: str) -> dict:
    """Gate 16A: Static verification of Round 34 (SB101-01..06) at >= 85x #main-window."""
    checks = {
        "SB101-01_peek_loading_union_spinner": False,
        "SB101-01_peek_loading_spinner_3pol": 0,
        "SB101-01_peek_loading_suppress_default_globe": False,
        "SB101-01_peek_real_image_hide_throbber": False,
        "SB101-01_peek_real_image_full_16px": False,
        "SB101-01_peek_settled_globe_guard_3pol": 0,
        "SB101-02_ctrltab_fit_content": False,
        "SB101-02_ctrltab_part_transparent_tokens": False,
        "SB101-02_ctrltab_3pol": 0,
        "SB101-03_glance_rail_int_6px": False,
        "SB101-03_glance_rail_frosted_3pol": 0,
        "SB101-04_statuspanel_10px_anchor": False,
        "SB101-04_statuspanel_mirror": False,
        "SB101-04_statuspanel_frosted_3pol": 0,
        "SB101-05_pref_pill_radius_85x": 0,
        "SB101-05_pref_footer_height_85x": 0,
        "SB101-05_inactive_dim_85x": 0,
        "SB101-06_right_compact_shadow_3pol": 0,
        "SB101-06_narrow_folder_zero_indent": False,
    }
    for media_ctx, raw_sel, body in parse_rules_with_media(no_comments):
        joined_media = " ".join(media_ctx)
        for sel in split_top_level_commas(raw_sel):
            if sel.count("#main-window") < 85:
                continue
            if "mod.arc-sidebar-match.tabs.pill_radius" in joined_media and "border-radius:" in body:
                checks["SB101-05_pref_pill_radius_85x"] += 1
            if "mod.arc-sidebar-match.footer.height" in joined_media and "height:" in body:
                checks["SB101-05_pref_footer_height_85x"] += 1
            if "mod.arc-sidebar-match.shell.inactive_dim_foreground" in joined_media and ":-moz-window-inactive" in sel:
                checks["SB101-05_inactive_dim_85x"] += 1
            if "[zen-glance-tab]:is([busy], [progress], [pendingicon], [linkedpanel]:not([bursting]))" in sel:
                if sel.endswith(".tab-throbber") and "display: grid" in body and "opacity: 1" in body:
                    checks["SB101-01_peek_loading_union_spinner"] = True
                if sel.endswith(".tab-throbber::before") and "background-image:" in body and "prefers-reduced-motion" not in joined_media:
                    checks["SB101-01_peek_loading_spinner_3pol"] += 1
                if ".tab-icon-image" in sel and '[src*="defaultFavicon"]' in sel and "content: none" in body and "opacity: 0" in body:
                    checks["SB101-01_peek_loading_suppress_default_globe"] = True
            if '[zen-glance-tab][image]:not([image=""])' in sel:
                if sel.endswith(".tab-throbber") and "display: none" in body:
                    checks["SB101-01_peek_real_image_hide_throbber"] = True
                if ".tab-icon-image" in sel and "width: 16px" in body and "height: 16px" in body:
                    checks["SB101-01_peek_real_image_full_16px"] = True
            if "[zen-glance-tab]:not([busy]):not([progress]):not([pendingicon]):not([linkedpanel]:not([bursting]))" in sel:
                if "split-view-group" not in sel and "[zen-essential]" not in sel and ':not([zen-sidebar-expanded="true"])' not in sel and "content:" in body:
                    checks["SB101-01_peek_settled_globe_guard_3pol"] += 1
            if sel.endswith("#ctrlTab-panel"):
                if "width: fit-content" in body and "--panel-width: fit-content" in body:
                    checks["SB101-02_ctrltab_fit_content"] = True
                if "--panel-background: transparent" in body and "--panel-border-color: transparent" in body:
                    checks["SB101-02_ctrltab_part_transparent_tokens"] = True
                if "background-color:" in body:
                    checks["SB101-02_ctrltab_3pol"] += 1
            if ".zen-glance-sidebar-container)" in sel and "margin: 6px" in body:
                checks["SB101-03_glance_rail_int_6px"] = True
            if ".zen-glance-sidebar-container)" in sel and "toolbarbutton" in sel and ":hover" not in sel and "background-color:" in body:
                checks["SB101-03_glance_rail_frosted_3pol"] += 1
            if sel.endswith("#statuspanel") and "inset-inline-start: 10px" in body and "bottom: 10px" in body:
                checks["SB101-04_statuspanel_10px_anchor"] = True
            if sel.endswith("#statuspanel[mirror]") and "inset-inline-end: 10px" in body:
                checks["SB101-04_statuspanel_mirror"] = True
            if "#statuspanel-label)" in sel and "background-color:" in body:
                checks["SB101-04_statuspanel_frosted_3pol"] += 1
            if '[zen-compact-mode="true"][zen-right-side="true"] #navigator-toolbox' in sel and "-10px 0 32px" in body:
                checks["SB101-06_right_compact_shadow_3pol"] += 1
            if ':not([zen-sidebar-expanded="true"]) #navigator-toolbox zen-folder' in sel and "--zen-folder-indent: 0px" in body:
                checks["SB101-06_narrow_folder_zero_indent"] = True
    failed = [k for k, v in checks.items() if (v is False if isinstance(v, bool) else v < 4)]
    assert not failed, f"Gate 16A FAIL: missing >=85x SB101 rules: {failed} ({checks})"
    return checks


def run_gate17_static(no_comments: str) -> dict:
    """Gate 17A: Static verification of Round 35 (SB102-01..04) at >= 86x #main-window."""
    checks = {
        "SB102-01_menu_4px_concentric_pad": False,
        "SB102-01_adjacent_menusep_collapse": False,
        "SB102-01_destructive_coral_3pol": 0,
        "SB102-02_scheme_tray_3pol": 0,
        "SB102-02_scheme_unselected_transparent_3pol": 0,
        "SB102-02_scheme_selected_pill_3pol": 0,
        "SB102-02_emoji_search_focus_3pol": 0,
        "SB102-03_sitedata_12_5px": False,
        "SB102-03_primary_cta_brandblue_3pol": 0,
        "SB102-03_secondary_cta_graya4_3pol": 0,
        "SB102-03_bookmark_focus_ring_3pol": 0,
        "SB102-04_downloads_row_hover_3pol": 0,
        "SB102-04_mini_download_card_3pol": 0,
        "SB102-04_mini_download_clip_fade": False,
        "SB102-04_sidebar_header_hairline_3pol": 0,
    }
    for _media_ctx, raw_sel, body in parse_rules_with_media(no_comments):
        for sel in split_top_level_commas(raw_sel):
            if sel.count("#main-window") < 86:
                continue
            if "#zenWorkspaceMoreActions" in sel and "padding: 4px" in body:
                checks["SB102-01_menu_4px_concentric_pad"] = True
            if "+ menuseparator" in sel and "display: none" in body:
                checks["SB102-01_adjacent_menusep_collapse"] = True
            if "#context_zenFolderDelete" in sel and "background-color:" in body:
                checks["SB102-01_destructive_coral_3pol"] += 1
            if "#PanelUI-zen-gradient-generator-scheme," in sel and "background-color:" in body and "> button" not in sel:
                checks["SB102-02_scheme_tray_3pol"] += 1
            if "#PanelUI-zen-gradient-generator-scheme > button" in sel and ":not(.selected)" in sel and ":hover" not in sel and "background-color: transparent" in body:
                checks["SB102-02_scheme_unselected_transparent_3pol"] += 1
            if "#PanelUI-zen-gradient-generator-scheme > button" in sel and ":is(.selected," in sel and "background-color:" in body:
                checks["SB102-02_scheme_selected_pill_3pol"] += 1
            if "#PanelUI-zen-emojis-picker-search:focus-visible" in sel and "1.5px" in body:
                checks["SB102-02_emoji_search_focus_3pol"] += 1
            if "#zen-unified-site-data-panel" in sel and "font-size: 12.5px" in body:
                checks["SB102-03_sitedata_12_5px"] = True
            if ".popup-notification-primary-button" in sel and "background-color:" in body:
                checks["SB102-03_primary_cta_brandblue_3pol"] += 1
            if ".popup-notification-secondary-button" in sel and "background-color:" in body:
                checks["SB102-03_secondary_cta_graya4_3pol"] += 1
            if "#editBMPanel_namePicker" in sel and ":focus-visible" in sel and "1.5px" in body:
                checks["SB102-03_bookmark_focus_ring_3pol"] += 1
            if "#downloadsPanel #downloadsListBox richlistitem:is(:hover" in sel and "background-color:" in body:
                checks["SB102-04_downloads_row_hover_3pol"] += 1
            if ".zen-library-download-list-download:not([hidden])" in sel and "background-color:" in body:
                checks["SB102-04_mini_download_card_3pol"] += 1
            if ".zen-library-download-list-download :is(label, description)" in sel and "text-overflow: clip" in body and "14px" in body:
                checks["SB102-04_mini_download_clip_fade"] = True
            if sel.endswith("#sidebar-header") and "border-bottom:" in body:
                checks["SB102-04_sidebar_header_hairline_3pol"] += 1
    failed = [k for k, v in checks.items() if (v is False if isinstance(v, bool) else v < 4)]
    assert not failed, f"Gate 17A FAIL: missing >=86x SB102 rules: {failed} ({checks})"
    return checks


def run_gate18_static(no_comments: str) -> dict:
    """Gate 18A: Static verification of Round 36 (SB103-00..06) at >= 87x #main-window."""
    checks = {
        "SB103-00_ctrltab_host_transparent": False,
        "SB103-00_ctrltab_panel_bg_vars": 0,
        "SB103-00_ctrltab_active_ring_3pol": 0,
        "SB103-01_ws_chevron_hidden": False,
        "SB103-01_ws_name_13px": False,
        "SB103-01_ws_name_3pol": 0,
        "SB103-01_ws_actions_rest_hidden": False,
        "SB103-02_tab_label_13px": False,
        "SB103-02_folder_label_13px": False,
        "SB103-02_newtab_label_13px": False,
        "SB103-03_findbar_abs_top10_3pol": 0,
        "SB103-03_findbar_container_no_collapse": False,
        "SB103-03_findbar_close_order10": False,
        "SB103-04_switchtab_keycap_24px_3pol": 0,
        "SB103-04_searchmode_pill_22px_3pol": 0,
        "SB103-05_split_actions_999px_3pol": 0,
        "SB103-05_split_remove_coral_3pol": 0,
        "SB103-06_tab_preview_title_13px_3pol": 0,
        "SB103-06_tab_note_12_5px_3pol": 0,
        "SB103-06_zen_toast_12_5px_3pol": 0,
    }
    for _media_ctx, raw_sel, body in parse_rules_with_media(no_comments):
        for sel in split_top_level_commas(raw_sel):
            if sel.count("#main-window") < 87:
                continue
            if sel.endswith("#mainPopupSet #ctrlTab-panel"):
                if "background-color: transparent" in body and "backdrop-filter: none" in body and "box-shadow: none" in body:
                    checks["SB103-00_ctrltab_host_transparent"] = True
                if "--panel-background: #fcfcfe" in body or "--panel-background: #242626" in body:
                    checks["SB103-00_ctrltab_panel_bg_vars"] += 1
            if ".ctrlTab-preview:is(:focus" in sel and "> .ctrlTab-preview-inner" in sel and "box-shadow:" in body:
                checks["SB103-00_ctrltab_active_ring_3pol"] += 1
            if ".zen-current-workspace-indicator-chevron" in sel and ":hover" not in sel and "opacity: 0" in body and "visibility: hidden" in body:
                checks["SB103-01_ws_chevron_hidden"] = True
            if sel.endswith(".zen-current-workspace-indicator-name") and "font-size: 13px" in body:
                checks["SB103-01_ws_name_13px"] = True
            if sel.endswith(".zen-current-workspace-indicator-name") and ":hover" not in sel and "color:" in body:
                checks["SB103-01_ws_name_3pol"] += 1
            if sel.endswith(".zen-workspaces-actions") and "opacity: 0" in body:
                checks["SB103-01_ws_actions_rest_hidden"] = True
            if ".tabbrowser-tab:not([zen-essential]):not([zen-glance-tab]) :is(.tab-label, .tab-text)" in sel and "font-size: 13px" in body:
                checks["SB103-02_tab_label_13px"] = True
            if "zen-folder:not([split-view-group]) > .tab-group-label-container .tab-group-label" in sel and "font-size: 13px" in body:
                checks["SB103-02_folder_label_13px"] = True
            if "#tabs-newtab-button" in sel and "> .toolbarbutton-text" in sel and "font-size: 13px" in body:
                checks["SB103-02_newtab_label_13px"] = True
            if "> findbar:not([hidden])" in sel and "background-color:" in body:
                checks["SB103-03_findbar_abs_top10_3pol"] += 1
            if "> findbar > .findbar-container" in sel and "flex: 0 1 auto" in body and "overflow: visible" in body:
                checks["SB103-03_findbar_container_no_collapse"] = True
            if "> findbar > .findbar-closebutton" in sel and "order: 10" in body:
                checks["SB103-03_findbar_close_order10"] = True
            if ".urlbarView-action:not(:empty)" in sel and ":hover" not in sel and "background-color:" in body:
                checks["SB103-04_switchtab_keycap_24px_3pol"] += 1
            if "#urlbar[open][searchmode] #urlbar-search-mode-indicator" in sel and "background-color:" in body:
                checks["SB103-04_searchmode_pill_22px_3pol"] += 1
            if "#zen-split-view-actions .zen-split-view-actions" in sel and "background-color:" in body:
                checks["SB103-05_split_actions_999px_3pol"] += 1
            if ".zen-split-view-actions-remove:not([disabled]):hover" in sel and "background-color:" in body:
                checks["SB103-05_split_remove_coral_3pol"] += 1
            if "#tab-preview-panel .tab-preview-title" in sel and "color:" in body:
                checks["SB103-06_tab_preview_title_13px_3pol"] += 1
            if "#tab-note-preview-panel .tab-note-preview-text" in sel and "color:" in body:
                checks["SB103-06_tab_note_12_5px_3pol"] += 1
            if "#zen-toast-container .zen-toast" in sel and "background-color:" in body:
                checks["SB103-06_zen_toast_12_5px_3pol"] += 1
    failed = [
        k for k, v in checks.items()
        if (v is False if isinstance(v, bool) else (v < 3 if k == "SB103-00_ctrltab_panel_bg_vars" else v < 4))
    ]
    assert not failed, f"Gate 18A FAIL: missing >=87x SB103 rules: {failed} ({checks})"
    return checks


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
  const aws = document.querySelector("zen-workspace[active]");
  const awsHiddenSnap = aws ? [...aws.children].map(c => [c, c.getAttribute("hidden")]) : [];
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
  const polarities = {}, quadrants = {}, gate10c = {}, gate11b = {}, gate12b = {}, gate13b = {}, gate14b = {}, gate15b = {}, gate16b = {}, gate17b = {};
  const origCompactAttr = root.getAttribute("zen-compact-mode");
  const XUL_NS = "http://www.mozilla.org/keymaster/gatekeeper/there.is.only.xul";
  const HTML_NS = "http://www.w3.org/1999/xhtml";
  const tabCont = document.getElementById("navigator-toolbox");
  let g12Host = null;
  const gate18b = {};
  if (window.ctrlTab) { try { void window.ctrlTab.panel; } catch (e) {} }
  const g11PopupIds = [
    "zen-folder-tabs-popup",
    "zen-integrations-panel",
    "tab-preview-panel",
    "ctrlTab-panel",
    "PanelUI-zen-gradient-generator",
    "downloadsPanel",
    "appMenu-popup",
    "zen-unified-site-data-panel",
    "tabContextMenu"
  ];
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
      gate11b[name] = {};
      for (const pid of g11PopupIds) {
        const pel = document.getElementById(pid);
        if (!pel) continue;
        const pcs = getComputedStyle(pel);
        const part = pel.shadowRoot && pel.shadowRoot.querySelector('[part="content"]');
        const kcs = part ? getComputedStyle(part) : null;
        const entry = {
          nonnative: pel.hasAttribute("nonnative"),
          hostApp: pcs.appearance,
          hostBg: pcs.backgroundColor,
          hostRad: pcs.borderTopLeftRadius + "/" + pcs.borderTopRightRadius + "/" + pcs.borderBottomRightRadius + "/" + pcs.borderBottomLeftRadius,
          hostOvf: pcs.overflow,
          hostBdrCol: pcs.borderTopColor,
          partBg: kcs ? kcs.backgroundColor : null,
          partRad: kcs ? (kcs.borderTopLeftRadius + "/" + kcs.borderTopRightRadius + "/" + kcs.borderBottomRightRadius + "/" + kcs.borderBottomLeftRadius) : null,
          partOvf: kcs ? kcs.overflow : null,
          partBdrCol: kcs ? kcs.borderTopColor : null,
        };
        if (pid === "zen-folder-tabs-popup") {
          const sb = pel.querySelector(".zen-folder-tabs-list-scrollbox");
          const lst = pel.querySelector("#zen-folder-tabs-list");
          entry.sbBg = sb ? getComputedStyle(sb).backgroundColor : null;
          entry.sbSw = sb ? getComputedStyle(sb).scrollbarWidth : null;
          entry.lstBg = lst ? getComputedStyle(lst).backgroundColor : null;
          entry.lstSw = lst ? getComputedStyle(lst).scrollbarWidth : null;
          entry.lstShd = lst ? getComputedStyle(lst).boxShadow : null;
        } else {
          const wasHidden = pel.getAttribute("hidden");
          if (wasHidden !== null) pel.removeAttribute("hidden");
          const pmv = pel.querySelector("panelmultiview, .tab-preview-container");
          if (pmv) {
            void pel.offsetHeight;
            const mcs = getComputedStyle(pmv);
            entry.innerRad = mcs.borderTopLeftRadius;
            entry.innerShd = mcs.boxShadow;
          }
          if (wasHidden !== null) pel.setAttribute("hidden", wasHidden);
        }
        gate11b[name][pid] = entry;
      }
      if (tabCont) {
        if (!g12Host) {
          g12Host = document.createElementNS(XUL_NS, "hbox");
          g12Host.className = "tabbrowser-tab";
          g12Host.setAttribute("glance-id", "gate12b-probe");
          g12Host.style.cssText = "position:fixed;left:-9999px;top:-9999px;pointer-events:none;";
          const gt = document.createElementNS(XUL_NS, "hbox");
          gt.className = "tabbrowser-tab";
          gt.setAttribute("zen-glance-tab", "true");
          const st = document.createElementNS(XUL_NS, "stack");
          st.className = "tab-stack";
          const tc = document.createElementNS(XUL_NS, "hbox");
          tc.className = "tab-content";
          const is = document.createElementNS(XUL_NS, "hbox");
          is.className = "tab-icon-stack";
          const th = document.createElementNS(XUL_NS, "hbox");
          th.className = "tab-throbber";
          const im = document.createElementNS(HTML_NS, "img");
          im.className = "tab-icon-image";
          is.appendChild(th);
          is.appendChild(im);
          tc.appendChild(is);
          st.appendChild(tc);
          gt.appendChild(st);
          g12Host.appendChild(gt);
          tabCont.appendChild(g12Host);
        }
        const gt = g12Host.querySelector(".tabbrowser-tab[zen-glance-tab]");
        const th = gt.querySelector(".tab-throbber");
        const im = gt.querySelector(".tab-icon-image");
        // Phase 1: busy, no src
        gt.setAttribute("busy", "true");
        th.setAttribute("busy", "true");
        im.removeAttribute("src");
        void gt.offsetHeight;
        const p1 = {
          thDisp: getComputedStyle(th).display,
          thOp: getComputedStyle(th).opacity,
          thbRad: getComputedStyle(th, "::before").borderTopLeftRadius,
          thbAnim: getComputedStyle(th, "::before").animationName,
          imOp: getComputedStyle(im).opacity,
          imBg: getComputedStyle(im).backgroundColor,
        };
        // Phase 2: busy, real src
        im.setAttribute("src", "data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='16' height='16'%3E%3Crect width='16' height='16' fill='%2300aaff'/%3E%3C/svg%3E");
        void gt.offsetHeight;
        const p2 = {
          thDisp: getComputedStyle(th).display,
          imDisp: getComputedStyle(im).display,
          imOp: getComputedStyle(im).opacity,
        };
        // Phase 3: loaded (:not([busy])), no src -> wireframe globe
        gt.removeAttribute("busy");
        th.removeAttribute("busy");
        im.removeAttribute("src");
        void gt.offsetHeight;
        let decCnt = getComputedStyle(im).content || "";
        try { decCnt = decodeURIComponent(decCnt); } catch (_e) {}
        const p3 = {
          thDisp: getComputedStyle(th).display,
          imOp: getComputedStyle(im).opacity,
          imBg: getComputedStyle(im).backgroundColor,
          hasCircle: decCnt.toLowerCase().includes("<circle"),
          hasBlank: decCnt.toLowerCase().includes("blank.svg") || decCnt.toLowerCase().includes("m0 6c0 3.17157"),
        };
        gate12b[name] = { p1, p2, p3 };
      }
      // Gate 13B: Compact Mode frosted #navigator-toolbox, docked #urlbar-input 13px/clip/none, and 1px menuseparator
      root.setAttribute("zen-compact-mode", "true");
      const ntb = document.getElementById("navigator-toolbox");
      void ntb.offsetHeight;
      const ntbCs = getComputedStyle(ntb);
      const cmpInfo = {
        bg: ntbCs.backgroundColor,
        rad: ntbCs.borderTopLeftRadius,
        blur: ntbCs.backdropFilter,
        shd: ntbCs.boxShadow,
        ovf: ntbCs.overflow,
      };
      if (origCompactAttr === null) root.removeAttribute("zen-compact-mode");
      else root.setAttribute("zen-compact-mode", origCompactAttr);
      void ntb.offsetHeight;

      const uin = document.getElementById("urlbar-input");
      const uinCs = uin ? getComputedStyle(uin) : null;
      const tcm = document.getElementById("tabContextMenu");
      const tcmWasHidden = tcm ? tcm.getAttribute("hidden") : null;
      if (tcm && tcmWasHidden !== null) tcm.removeAttribute("hidden");
      const msep = tcm ? (document.getElementById("context_openAndOrganizeSeparator") || [...tcm.children].find(c => c.tagName === "menuseparator" && !c.hidden && getComputedStyle(c).height !== "")) : null;
      const msepCs = msep ? getComputedStyle(msep) : null;
      const sepInfo = msepCs ? {
        minH: msepCs.minHeight,
        maxH: msepCs.maxHeight,
        bt: msepCs.borderTopWidth,
        bb: msepCs.borderBottomWidth,
        bg: msepCs.backgroundColor,
      } : null;
      if (tcm && tcmWasHidden !== null) tcm.setAttribute("hidden", tcmWasHidden);
      gate13b[name] = {
        compact: cmpInfo,
        urlbarInput: uinCs ? { fs: uinCs.fontSize, to: uinCs.textOverflow, mask: uinCs.maskImage } : null,
        menuseparator: sepInfo,
      };
      // Gate 14B: SB99-01..07 synchronous live verification
      const g14 = {};
      const ub14 = document.getElementById("urlbar");
      const ubc14 = ub14 ? ub14.querySelector(".urlbar-input-container") : null;
      const ubb14 = ub14 ? ub14.querySelector(".urlbar-input-box") : null;
      if (ub14 && ubc14 && ubb14) {
        const hadEmp14 = root.hasAttribute("zen-has-empty-tab");
        const prevEmp14 = root.getAttribute("zen-has-empty-tab");
        const prevPps14 = ub14.getAttribute("pageproxystate");
        try {
          if (hadEmp14) root.removeAttribute("zen-has-empty-tab");
          ub14.setAttribute("pageproxystate", "valid");
          InspectorUtils.addPseudoClassLock(ub14, ":hover");
          const cCS14 = getComputedStyle(ubc14);
          const bCS14 = getComputedStyle(ubb14);
          g14.sb99_01 = { padS: cCS14.paddingInlineStart, padE: cCS14.paddingInlineEnd, mask: bCS14.maskImage };
        } finally {
          InspectorUtils.removePseudoClassLock(ub14, ":hover");
          if (prevPps14 === null) ub14.removeAttribute("pageproxystate");
          else ub14.setAttribute("pageproxystate", prevPps14);
          if (hadEmp14) root.setAttribute("zen-has-empty-tab", prevEmp14);
        }
      }
      const tabsBox14 = document.getElementById("tabbrowser-tabs");
      if (tabsBox14) {
        const tHov = document.createElementNS(XUL_NS, "hbox"); tHov.className = "tabbrowser-tab";
        const tSt = document.createElementNS(XUL_NS, "stack"); tSt.className = "tab-stack";
        const tCt = document.createElementNS(XUL_NS, "hbox"); tCt.className = "tab-content";
        const tLb = document.createElementNS(XUL_NS, "hbox"); tLb.className = "tab-label-container"; tLb.setAttribute("textoverflow", "true");
        const tCl = document.createElementNS(XUL_NS, "hbox"); tCl.className = "tab-close-button";
        tCt.appendChild(tLb); tCt.appendChild(tCl); tSt.appendChild(tCt); tHov.appendChild(tSt);
        tabsBox14.appendChild(tHov);
        try {
          InspectorUtils.addPseudoClassLock(tHov, ":hover");
          g14.sb99_02 = { mask: getComputedStyle(tLb).maskImage, closeRad: getComputedStyle(tCl).borderTopLeftRadius };
        } finally {
          InspectorUtils.removePseudoClassLock(tHov, ":hover");
          tHov.remove();
        }
        const tg14 = document.createElementNS(HTML_NS, "tab-group");
        tg14.setAttribute("split-view-group", "true");
        const spT = document.createElementNS(XUL_NS, "hbox"); spT.className = "tabbrowser-tab"; spT.setAttribute("visuallyselected", "true");
        const spS = document.createElementNS(XUL_NS, "stack"); spS.className = "tab-stack";
        const spB = document.createElementNS(XUL_NS, "vbox"); spB.className = "tab-background";
        spB.style.setProperty("transition", "none", "important");
        spS.appendChild(spB); spT.appendChild(spS); tg14.appendChild(spT);
        tabsBox14.appendChild(tg14);
        try {
          const tgCS = getComputedStyle(tg14), bgCS = getComputedStyle(spB);
          g14.sb99_03 = { h: tgCS.height, rad: tgCS.borderTopLeftRadius, inRad: bgCS.borderTopLeftRadius, inBg: bgCS.backgroundColor };
        } finally {
          tg14.remove();
        }
        const cTab14 = document.createElementNS(XUL_NS, "hbox"); cTab14.className = "tabbrowser-tab"; cTab14.setAttribute("usercontextid", "1");
        const cSt = document.createElementNS(XUL_NS, "stack"); cSt.className = "tab-stack";
        const cBg = document.createElementNS(XUL_NS, "vbox"); cBg.className = "tab-background";
        const cLn = document.createElementNS(XUL_NS, "hbox"); cLn.className = "tab-context-line";
        cBg.appendChild(cLn); cSt.appendChild(cBg); cTab14.appendChild(cSt);
        tabsBox14.appendChild(cTab14);
        try {
          const lnCS = getComputedStyle(cLn);
          g14.sb99_05 = { disp: lnCS.display, w: lnCS.minWidth || lnCS.width, h: lnCS.minHeight || lnCS.height, bg: lnCS.backgroundColor };
        } finally {
          cTab14.remove();
        }
      }
      const nav14 = document.getElementById("navigator-toolbox");
      const tbBox14 = document.querySelector("#zen-sidebar-top-buttons .titlebar-buttonbox-container");
      if (nav14) {
        const prevRS14 = root.getAttribute("zen-right-side");
        try {
          root.removeAttribute("zen-compact-mode");
          root.setAttribute("zen-right-side", "true");
          void nav14.offsetHeight;
          g14.sb99_04 = { blw: getComputedStyle(nav14).borderLeftWidth, tbDisp: tbBox14 ? getComputedStyle(tbBox14).display : "none" };
        } finally {
          if (prevRS14 === null) root.removeAttribute("zen-right-side"); else root.setAttribute("zen-right-side", prevRS14);
          if (origCompactAttr === null) root.removeAttribute("zen-compact-mode"); else root.setAttribute("zen-compact-mode", origCompactAttr);
          void nav14.offsetHeight;
        }
      }
      const ctrl14 = (window.ctrlTab && window.ctrlTab.panel) || document.getElementById("ctrlTab-panel");
      if (ctrl14) {
        const cCS = getComputedStyle(ctrl14);
        g14.sb99_06 = { bg: cCS.backgroundColor, shd: cCS.boxShadow, blur: cCS.backdropFilter, rad: cCS.borderTopLeftRadius };
      }
      const spEl14 = document.getElementById("zen-sidebar-splitter");
      if (spEl14) {
        const spB14 = getComputedStyle(spEl14, "::before");
        g14.sb99_07 = { w: spB14.width, bg: spB14.backgroundColor };
      }
      gate14b[name] = g14;
      // Gate 15B: SB100-01..07 synchronous live verification
      const g15 = {};
      if (tabsBox14) {
        // SB100-01 & SB100-06: tab label clip + unconditional resting 16px mask + multiselected ring
        const t15 = document.createElementNS(XUL_NS, "hbox"); t15.className = "tabbrowser-tab"; t15.setAttribute("multiselected", "true");
        const st15 = document.createElementNS(XUL_NS, "stack"); st15.className = "tab-stack";
        const bg15 = document.createElementNS(XUL_NS, "vbox"); bg15.className = "tab-background";
        bg15.style.setProperty("transition", "none", "important");
        const ct15 = document.createElementNS(XUL_NS, "hbox"); ct15.className = "tab-content";
        const lc15 = document.createElementNS(XUL_NS, "vbox"); lc15.className = "tab-label-container";
        const lb15 = document.createElementNS(XUL_NS, "label"); lb15.className = "tab-text tab-label"; lb15.textContent = "Long Tab Title Overflow Test";
        lc15.appendChild(lb15); ct15.appendChild(lc15); st15.appendChild(bg15); st15.appendChild(ct15); t15.appendChild(st15);
        tabsBox14.appendChild(t15);
        try {
          g15.sb100_01 = { lblTO: getComputedStyle(lb15).textOverflow, restMask: getComputedStyle(lc15).maskImage };
          g15.sb100_06 = { bg: getComputedStyle(bg15).backgroundColor, shd: getComputedStyle(bg15).boxShadow };
        } finally {
          t15.remove();
        }
        // SB100-02: .tab-drop-indicator
        const di15 = tabsBox14.querySelector(".tab-drop-indicator") || document.querySelector("#navigator-toolbox .tab-drop-indicator");
        if (di15) {
          const diCS = getComputedStyle(di15);
          g15.sb100_02 = { mS: diCS.marginInlineStart, mE: diCS.marginInlineEnd, shd: diCS.boxShadow, bg: diCS.backgroundColor };
        }
      }
      // SB100-03: .pinned-tabs-container-separator [can-close] guard
      const pSep15 = document.querySelector("#navigator-toolbox .pinned-tabs-container-separator");
      const clr15 = pSep15 ? pSep15.querySelector(".zen-workspace-close-unpinned-tabs-button") : null;
      if (pSep15 && clr15) {
        const hadCanClose = clr15.hasAttribute("can-close");
        const prevCanClose = clr15.getAttribute("can-close");
        try {
          clr15.removeAttribute("can-close");
          InspectorUtils.addPseudoClassLock(pSep15, ":hover");
          const noCloseMaxW = getComputedStyle(clr15).maxWidth;
          const noCloseOp = getComputedStyle(clr15).opacity;
          clr15.setAttribute("can-close", "true");
          const canCloseMaxW = getComputedStyle(clr15).maxWidth;
          const canCloseOp = getComputedStyle(clr15).opacity;
          const canCloseMS = getComputedStyle(clr15).marginInlineStart;
          g15.sb100_03 = { noCloseMaxW, noCloseOp, canCloseMaxW, canCloseOp, canCloseMS };
        } finally {
          InspectorUtils.removePseudoClassLock(pSep15, ":hover");
          if (hadCanClose) clr15.setAttribute("can-close", prevCanClose); else clr15.removeAttribute("can-close");
        }
      }
      // SB100-04: #zen-media-controls-toolbar .zen-media-card hover expansion & rest close-button suppression
      const mtb15 = document.getElementById("zen-media-controls-toolbar");
      const mtpl15 = document.getElementById("zen-media-card-template");
      if (mtb15 && mtpl15) {
        const frag15 = mtpl15.content.cloneNode(true);
        const card15 = frag15.querySelector(".zen-media-card");
        mtb15.appendChild(card15);
        try {
          const soh15 = card15.querySelector(".show-on-hover");
          const cls15 = card15.querySelector(".zen-media-close-button");
          const ttl15 = card15.querySelector(".zen-media-title");
          soh15.style.setProperty("transition", "none", "important");
          cls15.style.setProperty("transition", "none", "important");
          const restMaxH = getComputedStyle(soh15).maxHeight;
          const restCloseOp = getComputedStyle(cls15).opacity;
          InspectorUtils.addPseudoClassLock(mtb15, ":hover");
          InspectorUtils.addPseudoClassLock(card15, ":hover");
          const hovMaxH = getComputedStyle(soh15).maxHeight;
          const hovCloseOp = getComputedStyle(cls15).opacity;
          const ttlTO = getComputedStyle(ttl15).textOverflow;
          const ttlMask = getComputedStyle(ttl15).maskImage;
          g15.sb100_04 = { restMaxH, restCloseOp, hovMaxH, hovCloseOp, ttlTO, ttlMask };
        } finally {
          InspectorUtils.removePseudoClassLock(card15, ":hover");
          InspectorUtils.removePseudoClassLock(mtb15, ":hover");
          card15.remove();
        }
      }
      // SB100-05 & SB100-07: collapsed narrow-rail #urlbar 0px centering, #zen-library-download-list 0px pad & docked [focused] 1.5px ring
      if (ub14 && ubc14) {
        const prevExp15 = root.getAttribute("zen-sidebar-expanded");
        try {
          root.removeAttribute("zen-sidebar-expanded");
          const cPadS = getComputedStyle(ubc14).paddingInlineStart;
          const cPadE = getComputedStyle(ubc14).paddingInlineEnd;
          const dl15 = document.getElementById("zen-library-download-list");
          const dlPadT = dl15 ? getComputedStyle(dl15).paddingTop : "0px";
          g15.sb100_05 = { cPadS, cPadE, dlPadT };
        } finally {
          if (prevExp15 === null) root.removeAttribute("zen-sidebar-expanded"); else root.setAttribute("zen-sidebar-expanded", prevExp15);
        }
        const ubg15 = ub14.querySelector(".urlbar-background");
        if (ubg15) {
          const prevFoc15 = ub14.getAttribute("focused");
          try {
            ub14.setAttribute("focused", "true");
            g15.sb100_07 = { focShd: getComputedStyle(ubg15).boxShadow };
          } finally {
            if (prevFoc15 === null) ub14.removeAttribute("focused"); else ub14.setAttribute("focused", prevFoc15);
          }
        }
      }

      // SB100-00: Live #zen-sidebar-foot-buttons bottom-pinning & #zen-sidebar-splitter out-of-flow position check
      const foot15 = document.getElementById("zen-sidebar-foot-buttons");
      if (nav14 && foot15 && spEl14) {
        const prevCmp15 = root.getAttribute("zen-compact-mode");
        try {
          root.removeAttribute("zen-compact-mode");
          void nav14.offsetHeight;
          const navRect15 = nav14.getBoundingClientRect();
          const footRect15 = foot15.getBoundingClientRect();
          const spRect15 = spEl14.getBoundingClientRect();
          g15.sb100_00 = {
            spPos: getComputedStyle(spEl14).position,
            navH: Math.round(navRect15.height * 10) / 10,
            spH: Math.round(spRect15.height * 10) / 10,
            footBottomGap: Math.round((navRect15.bottom - footRect15.bottom) * 10) / 10
          };
        } finally {
          if (prevCmp15 === null) root.removeAttribute("zen-compact-mode"); else root.setAttribute("zen-compact-mode", prevCmp15);
          void nav14.offsetHeight;
        }
      }
      // SB100-08: Live Peek [zen-glance-tab][busy] borderless GrayA4 badge (x=234..258pt) & dead-centered round-cap monochrome SVG spinner
      if (tabsBox14) {
        const prevExp08 = root.getAttribute("zen-sidebar-expanded");
        root.setAttribute("zen-sidebar-expanded", "true");
        const host08 = document.createElementNS(XUL_NS, "hbox"); host08.className = "tabbrowser-tab"; host08.setAttribute("glance-id", "g15-sb100-08");
        const hst08 = document.createElementNS(XUL_NS, "stack"); hst08.className = "tab-stack";
        const hbg08 = document.createElementNS(XUL_NS, "vbox"); hbg08.className = "tab-background";
        const hct08 = document.createElementNS(XUL_NS, "hbox"); hct08.className = "tab-content";
        const hlc08 = document.createElementNS(XUL_NS, "vbox"); hlc08.className = "tab-label-container";
        const hlb08 = document.createElementNS(XUL_NS, "label"); hlb08.className = "tab-text tab-label"; hlb08.textContent = "Peek Host";
        hlc08.appendChild(hlb08); hct08.appendChild(hlc08);
        const gt08 = document.createElementNS(XUL_NS, "hbox"); gt08.className = "tabbrowser-tab"; gt08.setAttribute("zen-glance-tab", "true"); gt08.setAttribute("busy", "true");
        const gst08 = document.createElementNS(XUL_NS, "stack"); gst08.className = "tab-stack";
        const gbg08 = document.createElementNS(XUL_NS, "vbox"); gbg08.className = "tab-background";
        const gct08 = document.createElementNS(XUL_NS, "hbox"); gct08.className = "tab-content";
        const gis08 = document.createElementNS(XUL_NS, "hbox"); gis08.className = "tab-icon-stack";
        const gth08 = document.createElementNS(XUL_NS, "hbox"); gth08.className = "tab-throbber"; gth08.setAttribute("busy", "true");
        const gim08 = document.createElementNS(HTML_NS, "img"); gim08.className = "tab-icon-image";
        gis08.appendChild(gth08); gis08.appendChild(gim08); gct08.appendChild(gis08);
        gst08.appendChild(gbg08); gst08.appendChild(gct08); gt08.appendChild(gst08);
        hct08.appendChild(gt08); hst08.appendChild(hbg08); hst08.appendChild(hct08); host08.appendChild(hst08);
        tabsBox14.appendChild(host08);
        try {
          void host08.offsetHeight;
          const gbgR = gbg08.getBoundingClientRect();
          const gthR = gth08.getBoundingClientRect();
          const gtCS = getComputedStyle(gt08);
          const gbgCS = getComputedStyle(gbg08);
          const thbCS = getComputedStyle(gth08, "::before");
          const dx = Math.round(((gthR.left + gthR.width / 2) - (gbgR.left + gbgR.width / 2)) * 100) / 100;
          const dy = Math.round(((gthR.top + gthR.height / 2) - (gbgR.top + gbgR.height / 2)) * 100) / 100;
          g15.sb100_08 = {
            mS: gtCS.marginInlineStart,
            mE: gtCS.marginInlineEnd,
            bdrW: gbgCS.borderTopWidth,
            shd: gbgCS.boxShadow,
            bg: gbgCS.backgroundColor,
            thbPos: thbCS.position,
            thbBdrW: thbCS.borderTopWidth,
            thbW: thbCS.width,
            thbH: thbCS.height,
            thbBgImg: decodeURIComponent(thbCS.backgroundImage || ""),
            dx,
            dy,
          };
        } finally {
          host08.remove();
          if (prevExp08 === null) root.removeAttribute("zen-sidebar-expanded"); else root.setAttribute("zen-sidebar-expanded", prevExp08);
        }
      }
      gate15b[name] = g15;

      // Gate 16B: Round-34 SB101-01..06 synchronous live verification
      const g16 = {};
      if (tabsBox14) {
        const prevExp16 = root.getAttribute("zen-sidebar-expanded");
        root.setAttribute("zen-sidebar-expanded", "true");
        const host16 = document.createElementNS(XUL_NS, "hbox"); host16.className = "tabbrowser-tab"; host16.setAttribute("glance-id", "g16-sb101-01");
        const hst16 = document.createElementNS(XUL_NS, "stack"); hst16.className = "tab-stack";
        const hbg16 = document.createElementNS(XUL_NS, "vbox"); hbg16.className = "tab-background";
        const hct16 = document.createElementNS(XUL_NS, "hbox"); hct16.className = "tab-content";
        const gt16 = document.createElementNS(XUL_NS, "hbox"); gt16.className = "tabbrowser-tab"; gt16.setAttribute("zen-glance-tab", "true");
        const gst16 = document.createElementNS(XUL_NS, "stack"); gst16.className = "tab-stack";
        const gbg16 = document.createElementNS(XUL_NS, "vbox"); gbg16.className = "tab-background";
        const gct16 = document.createElementNS(XUL_NS, "hbox"); gct16.className = "tab-content";
        const gis16 = document.createElementNS(XUL_NS, "hbox"); gis16.className = "tab-icon-stack";
        const gth16 = document.createElementNS(XUL_NS, "hbox"); gth16.className = "tab-throbber";
        const gim16 = document.createElementNS(HTML_NS, "img"); gim16.className = "tab-icon-image";
        gis16.appendChild(gth16); gis16.appendChild(gim16); gct16.appendChild(gis16);
        gst16.appendChild(gbg16); gst16.appendChild(gct16); gt16.appendChild(gst16);
        hct16.appendChild(gt16); hst16.appendChild(hbg16); hst16.appendChild(hct16); host16.appendChild(hst16);
        tabsBox14.appendChild(host16);
        try {
          // Vector 16-1: t=0..250ms pre-busy [linkedpanel]:not([bursting]), label pre-filled with URL
          gt16.setAttribute("linkedpanel", "tabpanel-g16");
          gt16.setAttribute("label", "bilibili.com/");
          void host16.offsetHeight;
          const v1_preBusy = {
            thDisp: getComputedStyle(gth16).display,
            thOp: getComputedStyle(gth16).opacity,
            imOp: getComputedStyle(gim16).opacity,
            imCnt: getComputedStyle(gim16).content,
          };
          // Vector 16-2: mid-busy with Firefox defaultFavicon.svg globe src
          gt16.setAttribute("busy", "true");
          gim16.setAttribute("src", "chrome://global/skin/icons/defaultFavicon.svg");
          void host16.offsetHeight;
          const v2_busyDefaultGlobe = {
            thDisp: getComputedStyle(gth16).display,
            thOp: getComputedStyle(gth16).opacity,
            imOp: getComputedStyle(gim16).opacity,
            imVis: getComputedStyle(gim16).visibility,
          };
          // Vector 16-3: post-busy (STATE_STOP added bursting="true" & removed busy), pendingicon="true" still fetching site favicon
          gt16.removeAttribute("busy");
          gt16.setAttribute("bursting", "true");
          gt16.setAttribute("pendingicon", "true");
          gim16.removeAttribute("src");
          void host16.offsetHeight;
          const v3_postBusyPendingIcon = {
            thDisp: getComputedStyle(gth16).display,
            thOp: getComputedStyle(gth16).opacity,
            imOp: getComputedStyle(gim16).opacity,
            imCnt: getComputedStyle(gim16).content,
          };
          // Vector 16-4: real site favicon [image] resolved (even while busy="true") -> instant Arc single-indicator handoff
          const realSvg = "data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='16' height='16'%3E%3Crect width='16' height='16' fill='%2300aaff'/%3E%3C/svg%3E";
          gt16.removeAttribute("pendingicon");
          gt16.setAttribute("busy", "true");
          gt16.setAttribute("image", realSvg);
          gim16.setAttribute("src", realSvg);
          void host16.offsetHeight;
          const v4_realImageHandoff = {
            thDisp: getComputedStyle(gth16).display,
            thOp: getComputedStyle(gth16).opacity,
            imDisp: getComputedStyle(gim16).display,
            imOp: getComputedStyle(gim16).opacity,
            imW: getComputedStyle(gim16).width,
            imH: getComputedStyle(gim16).height,
            imRad: getComputedStyle(gim16).borderTopLeftRadius,
          };
          g16.sb101_01 = { v1_preBusy, v2_busyDefaultGlobe, v3_postBusyPendingIcon, v4_realImageHandoff };
        } finally {
          host16.remove();
          if (prevExp16 === null) root.removeAttribute("zen-sidebar-expanded"); else root.setAttribute("zen-sidebar-expanded", prevExp16);
        }

        // SB101-06b: narrow-rail zen-folder --zen-folder-indent: 0px
        const prevExp16b = root.getAttribute("zen-sidebar-expanded");
        const zf16 = document.createElementNS(XUL_NS, "zen-folder");
        tabsBox14.appendChild(zf16);
        try {
          root.removeAttribute("zen-sidebar-expanded");
          void zf16.offsetHeight;
          g16.sb101_06_indent = getComputedStyle(zf16).getPropertyValue("--zen-folder-indent").trim();
        } finally {
          zf16.remove();
          if (prevExp16b === null) root.removeAttribute("zen-sidebar-expanded"); else root.setAttribute("zen-sidebar-expanded", prevExp16b);
        }
      }

      // SB101-02: #ctrlTab-panel tight-fit width & transparent ::part(content) (zero double-nested box / zero right-side blank area)
      if (ctrl14) {
        const prevInlineW = ctrl14.style.width;
        ctrl14.style.width = "542.5px";
        try {
          const cCS16 = getComputedStyle(ctrl14);
          const part16 = ctrl14.shadowRoot ? ctrl14.shadowRoot.querySelector("[part='content']") : null;
          const pCS16 = part16 ? getComputedStyle(part16) : null;
          g16.sb101_02 = {
            hostInlineStyleOverridden: cCS16.width !== "542.5px",
            hostRad: cCS16.borderTopLeftRadius,
            hostBlur: cCS16.backdropFilter,
            hostShd: cCS16.boxShadow,
            hostBg: cCS16.backgroundColor,
            panelBgVar: cCS16.getPropertyValue("--panel-background").trim(),
            panelBdrVar: cCS16.getPropertyValue("--panel-border-color").trim(),
            panelPadVar: cCS16.getPropertyValue("--panel-padding").trim(),
            partBg: pCS16 ? pCS16.backgroundColor : null,
            partBdrCol: pCS16 ? pCS16.borderTopColor : null,
            partBlur: pCS16 ? pCS16.backdropFilter : null,
            partShd: pCS16 ? pCS16.boxShadow : null,
            partRad: pCS16 ? pCS16.borderTopLeftRadius : null,
          };
        } finally {
          ctrl14.style.width = prevInlineW;
        }
      }

      // SB101-03: .zen-glance-sidebar-container integer 6px margin & 32x32 0.5px-rim blur(20px) translucent pill
      let gsc16 = document.querySelector(".zen-glance-sidebar-container");
      let tempGsc16 = false;
      if (!gsc16) {
        gsc16 = document.createElementNS(XUL_NS, "vbox");
        gsc16.className = "zen-glance-sidebar-container";
        const gbtn16 = document.createElementNS(XUL_NS, "toolbarbutton");
        gbtn16.id = "zen-glance-sidebar-close";
        gsc16.appendChild(gbtn16);
        document.documentElement.appendChild(gsc16);
        tempGsc16 = true;
      }
      try {
        const gbtn16 = gsc16.querySelector("toolbarbutton:not([hidden])") || gsc16.querySelector("toolbarbutton");
        const gscCS = getComputedStyle(gsc16);
        const gbCS = gbtn16 ? getComputedStyle(gbtn16) : null;
        g16.sb101_03 = {
          marT: gscCS.marginTop,
          marL: gscCS.marginLeft,
          btnW: gbCS ? gbCS.width : null,
          btnH: gbCS ? gbCS.height : null,
          btnBdrW: gbCS ? gbCS.borderTopWidth : null,
          btnBlur: gbCS ? gbCS.backdropFilter : null,
          btnBg: gbCS ? gbCS.backgroundColor : null,
        };
      } finally {
        if (tempGsc16) gsc16.remove();
      }

      // SB101-04: #statuspanel 10px anchor & #statuspanel-label 7px 0.5px-rim blur(20px) pill
      let sp16 = document.getElementById("statuspanel");
      let tempSp16 = false;
      if (!sp16) {
        sp16 = document.createElementNS(XUL_NS, "hbox"); sp16.id = "statuspanel";
        const spl16 = document.createElementNS(XUL_NS, "label"); spl16.id = "statuspanel-label";
        sp16.appendChild(spl16);
        document.documentElement.appendChild(sp16);
        tempSp16 = true;
      }
      try {
        const spl16 = document.getElementById("statuspanel-label") || sp16.querySelector("#statuspanel-label");
        const spCS = getComputedStyle(sp16);
        const splCS = spl16 ? getComputedStyle(spl16) : null;
        g16.sb101_04 = {
          inS: spCS.insetInlineStart,
          bot: spCS.bottom,
          padT: spCS.paddingTop,
          lblRad: splCS ? splCS.borderTopLeftRadius : null,
          lblBdrW: splCS ? splCS.borderTopWidth : null,
          lblBlur: splCS ? splCS.backdropFilter : null,
          lblBg: splCS ? splCS.backgroundColor : null,
        };
      } finally {
        if (tempSp16) sp16.remove();
      }

      // SB101-06a: [zen-compact-mode="true"][zen-right-side="true"] #navigator-toolbox -10px inward shadow
      if (nav14) {
        const prevRS16 = root.getAttribute("zen-right-side");
        const prevCM16 = root.getAttribute("zen-compact-mode");
        try {
          root.setAttribute("zen-compact-mode", "true");
          root.setAttribute("zen-right-side", "true");
          void nav14.offsetHeight;
          g16.sb101_06_shd = getComputedStyle(nav14).boxShadow;
        } finally {
          if (prevRS16 === null) root.removeAttribute("zen-right-side"); else root.setAttribute("zen-right-side", prevRS16);
          if (prevCM16 === null) root.removeAttribute("zen-compact-mode"); else root.setAttribute("zen-compact-mode", prevCM16);
          void nav14.offsetHeight;
        }
      }
      gate16b[name] = g16;

      // Gate 17B: Round-35 SB102-01..04 synchronous live verification
      const g17 = {};
      const wsMenu17 = document.getElementById("zenWorkspaceMoreActions");
      if (wsMenu17 && tcm) {
        const tcmH17 = tcm.getAttribute("hidden");
        if (tcmH17 !== null) tcm.removeAttribute("hidden");
        const sA17 = document.createElementNS(XUL_NS, "menuseparator");
        const sB17 = document.createElementNS(XUL_NS, "menuseparator");
        tcm.appendChild(sA17);
        tcm.appendChild(sB17);
        try {
          void tcm.offsetHeight;
          const seps17 = [...wsMenu17.children].filter(c => c.tagName === "menuseparator" && !c.hidden);
          let wsMatches = true;
          for (let i = 1; i < seps17.length; i++) {
            if (seps17[i].previousElementSibling === seps17[i - 1]) {
              wsMatches = seps17[i].matches('menupopup:not(#ContentSelectDropdownPopup):not([id^="ContentSelectDropdown"]) > menuseparator:not([hidden]):not([hidden="true"]):not([collapsed]):not([collapsed="true"]) + menuseparator:not([hidden]):not([hidden="true"]):not([collapsed]):not([collapsed="true"])');
            }
          }
          const tcmAdjDisp = getComputedStyle(sB17).display;
          g17.sb102_01 = {
            padT: getComputedStyle(wsMenu17).paddingTop,
            adjCollapsed: wsMatches && (tcmAdjDisp === "none" || tcmAdjDisp === ""),
          };
        } finally {
          sB17.remove();
          sA17.remove();
          if (tcmH17 !== null) tcm.setAttribute("hidden", tcmH17);
        }
      }
      const scheme17 = document.getElementById("PanelUI-zen-gradient-generator-scheme");
      if (scheme17 && scheme17.children.length >= 2) {
        const b0 = scheme17.children[0], b1 = scheme17.children[1];
        const b0Had = b0.classList.contains("selected"), b1Had = b1.classList.contains("selected");
        try {
          b0.classList.add("selected");
          b1.classList.remove("selected");
          b1.removeAttribute("selected");
          g17.sb102_02 = {
            selBg: getComputedStyle(b0).backgroundColor,
            selRad: getComputedStyle(b0).borderTopLeftRadius,
            unselBg: getComputedStyle(b1).backgroundColor,
          };
        } finally {
          if (!b0Had) b0.classList.remove("selected");
          if (b1Had) b1.classList.add("selected");
        }
      }
      const sdBtn17 = document.getElementById("zen-site-data-header-share") || document.querySelector("#zen-unified-site-data-panel #zen-site-data-header > toolbarbutton");
      if (sdBtn17) {
        g17.sb102_03 = { fs: getComputedStyle(sdBtn17).fontSize, rad: getComputedStyle(sdBtn17).borderTopLeftRadius };
      }
      const sbHdr17 = document.getElementById("sidebar-header");
      const sbCls17 = document.getElementById("sidebar-close");
      if (sbHdr17 && sbCls17) {
        g17.sb102_04 = {
          bbw: getComputedStyle(sbHdr17).borderBottomWidth,
          clsW: getComputedStyle(sbCls17).width,
          clsRad: getComputedStyle(sbCls17).borderTopLeftRadius,
        };
      }
      gate17b[name] = g17;
      // Gate 18B: SB103-00..06 live 3-polarity verification
      const g18 = {};
      if (ctrl14) {
        const cCS18 = getComputedStyle(ctrl14);
        const part18 = ctrl14.shadowRoot ? ctrl14.shadowRoot.querySelector("[part='content']") : null;
        const pCS18 = part18 ? getComputedStyle(part18) : null;
        g18.sb103_00 = {
          nonnative: ctrl14.getAttribute("nonnative") === "true",
          hostBg: cCS18.backgroundColor,
          hostBlur: cCS18.backdropFilter,
          hostShd: cCS18.boxShadow,
          hostBdrW: cCS18.borderTopWidth,
          partBg: pCS18 ? pCS18.backgroundColor : null,
          partBlur: pCS18 ? pCS18.backdropFilter : null,
          partShd: pCS18 ? pCS18.boxShadow : null,
          partRad: pCS18 ? pCS18.borderTopLeftRadius : null,
        };
      }
      const wsInd18 = document.querySelector("#navigator-toolbox .zen-current-workspace-indicator");
      if (wsInd18) {
        const chv18 = wsInd18.querySelector(".zen-current-workspace-indicator-chevron");
        const nm18 = wsInd18.querySelector(".zen-current-workspace-indicator-name");
        const act18 = wsInd18.querySelector(".zen-workspaces-actions");
        g18.sb103_01 = {
          chvOp: chv18 ? getComputedStyle(chv18).opacity : "0",
          chvVis: chv18 ? getComputedStyle(chv18).visibility : "hidden",
          nmFs: nm18 ? getComputedStyle(nm18).fontSize : null,
          actOp: act18 ? getComputedStyle(act18).opacity : "0",
        };
      }
      const prevExp18 = root.getAttribute("zen-sidebar-expanded");
      root.setAttribute("zen-sidebar-expanded", "true");
      try {
        const tabLbl18 = document.querySelector("#navigator-toolbox .tabbrowser-tab:not([zen-essential]):not([zen-glance-tab]) .tab-label");
        const ntTxt18 = document.querySelector("#navigator-toolbox :is(#tabs-newtab-button, .tabs-newtab-button, #vertical-tabs-newtab-button) > .toolbarbutton-text");
        const urlIn18 = document.getElementById("urlbar-input");
        g18.sb103_02 = {
          tabFs: tabLbl18 ? getComputedStyle(tabLbl18).fontSize : null,
          ntFs: ntTxt18 ? getComputedStyle(ntTxt18).fontSize : null,
          urlFs: urlIn18 ? getComputedStyle(urlIn18).fontSize : null,
        };
      } finally {
        if (prevExp18 === null) root.removeAttribute("zen-sidebar-expanded"); else root.setAttribute("zen-sidebar-expanded", prevExp18);
      }
      if (window.gBrowser && typeof gBrowser.getFindBar === "function") {
        // Test findbar geometry if already instantiated, or create/probe synchronously
        const bc18 = (window.gBrowser && gBrowser.selectedBrowser && gBrowser.selectedBrowser.closest(".browserContainer")) || document.querySelector("#tabbrowser-tabpanels .browserSidebarContainer.deck-selected .browserContainer") || document.querySelector("#tabbrowser-tabpanels .browserContainer");
        let fb18 = bc18 ? bc18.querySelector("findbar") : null;
        if (fb18) {
          const wasHid18 = fb18.hasAttribute("hidden");
          const prevTr18 = fb18.style.transition;
          fb18.style.setProperty("transition", "none", "important");
          fb18.removeAttribute("hidden");
          try {
            void fb18.offsetHeight;
            const fbCS18 = getComputedStyle(fb18);
            const fbR18 = fb18.getBoundingClientRect();
            const cnt18 = fb18.querySelector(".findbar-container");
            const cntR18 = cnt18 ? cnt18.getBoundingClientRect() : { width: 0 };
            const tb18 = fb18.querySelector(".findbar-textbox");
            const cls18 = fb18.querySelector(".findbar-closebutton");
            const tbR18 = tb18 ? tb18.getBoundingClientRect() : { right: 0 };
            const clsR18 = cls18 ? cls18.getBoundingClientRect() : { left: 0 };
            g18.sb103_03 = {
              pos: fbCS18.position,
              top: fbCS18.top,
              rad: fbCS18.borderTopLeftRadius,
              fbW: Math.round(fbR18.width),
              cntW: Math.round(cntR18.width),
              noOverlap: clsR18.left >= tbR18.right - 1,
            };
          } finally {
            if (wasHid18) fb18.setAttribute("hidden", "true");
            fb18.style.transition = prevTr18;
          }
        } else if (bc18) {
          const pFb18 = document.createElementNS(XUL_NS, "findbar");
          const pCnt18 = document.createElementNS(XUL_NS, "hbox"); pCnt18.className = "findbar-container";
          const pTb18 = document.createElementNS(HTML_NS, "input"); pTb18.className = "findbar-textbox";
          const pCls18 = document.createElementNS(XUL_NS, "toolbarbutton"); pCls18.className = "findbar-closebutton close-icon";
          pCnt18.appendChild(pTb18);
          pFb18.appendChild(pCnt18);
          pFb18.appendChild(pCls18);
          bc18.appendChild(pFb18);
          try {
            void pFb18.offsetHeight;
            const fbCS18 = getComputedStyle(pFb18);
            const fbR18 = pFb18.getBoundingClientRect();
            const cntR18 = pCnt18.getBoundingClientRect();
            const tbR18 = pTb18.getBoundingClientRect();
            const clsR18 = pCls18.getBoundingClientRect();
            g18.sb103_03 = {
              pos: fbCS18.position,
              top: fbCS18.top,
              rad: fbCS18.borderTopLeftRadius,
              fbW: Math.round(fbR18.width),
              cntW: Math.round(cntR18.width),
              noOverlap: clsR18.left >= tbR18.right - 1,
            };
          } finally {
            pFb18.remove();
          }
        }
      }
      const ub18 = document.getElementById("urlbar");
      const ubRes18 = document.querySelector("#urlbar .urlbarView-results");
      if (ub18 && ubRes18) {
        const hadOpen18 = ub18.hasAttribute("open");
        ub18.setAttribute("open", "true");
        const row18 = document.createElementNS(HTML_NS, "div"); row18.className = "urlbarView-row"; row18.setAttribute("type", "switchtab");
        const rin18 = document.createElementNS(HTML_NS, "span"); rin18.className = "urlbarView-row-inner";
        const nw18 = document.createElementNS(HTML_NS, "span"); nw18.className = "urlbarView-no-wrap";
        const sep18 = document.createElementNS(HTML_NS, "span"); sep18.className = "urlbarView-title-separator";
        const act18 = document.createElementNS(HTML_NS, "span"); act18.className = "urlbarView-action"; act18.textContent = "Switch to Tab";
        nw18.appendChild(sep18);
        rin18.appendChild(nw18);
        rin18.appendChild(act18);
        row18.appendChild(rin18);
        ubRes18.appendChild(row18);
        try {
          const aCS18 = getComputedStyle(act18);
          g18.sb103_04 = {
            actH: aCS18.height,
            actRad: aCS18.borderTopLeftRadius,
            sepDisp: getComputedStyle(sep18).display,
            actBg: aCS18.backgroundColor,
          };
        } finally {
          row18.remove();
          if (!hadOpen18) ub18.removeAttribute("open");
        }
      }
      const sva18 = document.getElementById("zen-split-view-actions");
      if (sva18) {
        let btn18 = sva18.querySelector("toolbarbutton");
        let tmpBtn18 = false;
        if (!btn18) {
          btn18 = document.createElementNS(XUL_NS, "toolbarbutton");
          sva18.appendChild(btn18);
          tmpBtn18 = true;
        }
        try {
          const bCS18 = getComputedStyle(btn18);
          g18.sb103_05 = { fs: bCS18.fontSize, rad: bCS18.borderTopLeftRadius };
        } finally {
          if (tmpBtn18) btn18.remove();
        }
      }
      let tc18 = document.getElementById("zen-toast-container");
      let tmpTc18 = false;
      if (!tc18) {
        tc18 = document.createElementNS(XUL_NS, "vbox");
        tc18.id = "zen-toast-container";
        document.documentElement.appendChild(tc18);
        tmpTc18 = true;
      }
      const tst18 = document.createElementNS(XUL_NS, "hbox");
      tst18.className = "zen-toast";
      tc18.appendChild(tst18);
      try {
        const tCS18 = getComputedStyle(tst18);
        g18.sb103_06 = { fs: tCS18.fontSize, rad: tCS18.borderTopLeftRadius, bg: tCS18.backgroundColor };
      } finally {
        tst18.remove();
        if (tmpTc18) tc18.remove();
      }
      gate18b[name] = g18;
    }
    root.removeAttribute("zen-right-side"); tt.removeAttribute("side"); quadrants.lb = getComputedStyle(tt).borderRadius;
    root.setAttribute("zen-right-side","true"); tt.removeAttribute("side"); quadrants.rb = getComputedStyle(tt).borderRadius;
    root.removeAttribute("zen-right-side"); tt.setAttribute("side","top"); quadrants.lt = getComputedStyle(tt).borderRadius;
    root.setAttribute("zen-right-side","true"); tt.setAttribute("side","top"); quadrants.rt = getComputedStyle(tt).borderRadius;
  } finally {
    if (origCompactAttr === null) root.removeAttribute("zen-compact-mode"); else root.setAttribute("zen-compact-mode", origCompactAttr);
    if (g12Host && g12Host.parentNode) { g12Host.parentNode.removeChild(g12Host); }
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
    for (const [el, hVal] of awsHiddenSnap) {
      if (hVal === null) el.removeAttribute("hidden"); else el.setAttribute("hidden", hVal);
    }
  }
  return { polarities, quadrants, gate10c, gate11b, gate12b, gate13b, gate14b, gate15b, gate16b, gate17b, gate18b };
`;
sock.on("data", chunk => {
  buf = Buffer.concat([buf, chunk]);
  let m;
  while ((m = nextMsg())) {
    if (step === 0) { step = 1; send(sock, [0, 1, "WebDriver:NewSession", {}]); }
    else if (step === 1) { step = 2; send(sock, [0, 2, "Marionette:SetContext", { value: "chrome" }]); }
    else if (step === 2) { step = 3; send(sock, [0, 3, "WebDriver:ExecuteScript", { script: syncScript, args: [] }]); }
    else if (step === 3) { console.log(JSON.stringify({ err: m[2], res: m[3] })); step = 4; send(sock, [0, 4, "WebDriver:DeleteSession", {}]); }
    else { sock.end(); process.exit(0); }
  }
});
""";
    res = None
    for _attempt in range(4):
        res = sp.run(
            ["ssh", "-o", "ConnectTimeout=15", "-o", "ServerAliveInterval=5", "-o", "BatchMode=yes", "-o", "ControlMaster=no", "-o", "ControlPath=none", "mac-mini", "/Users/m2mini/.local/bin/node", "-"],
            input=js, text=True, capture_output=True, timeout=45
        )
        if res.returncode == 0:
            break
    assert res is not None and res.returncode == 0, f"Gate 9D/10C/11B SSH failed: {res.stderr if res else ''}"
    pkt = json.loads(res.stdout)
    assert pkt["err"] is None, f"Gate 9D/10C/11B/12B JS error: {pkt['err']}"
    val = pkt["res"]["value"]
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
    for pol, exp_surf, exp_rim in (
        ("light", "rgb(252, 252, 254)", "rgba(14, 15, 16, 0.12)"),
        ("dark", "rgb(36, 38, 38)", "rgba(255, 255, 255, 0.14)"),
        ("privInLight", "rgb(36, 38, 38)", "rgba(255, 255, 255, 0.14)"),
    ):
        g11 = val.get("gate11b", {}).get(pol, {})
        fp = g11.get("zen-folder-tabs-popup")
        assert fp is not None, f"Gate 11B missing #zen-folder-tabs-popup in {pol}"
        assert fp["hostApp"] == "none" and fp["hostBg"] == "rgba(0, 0, 0, 0)" and fp["hostRad"] == "12px/12px/12px/12px", (
            f"Gate 11B {pol} #zen-folder-tabs-popup host spandrel/radius regression: {fp}"
        )
        assert fp["partRad"] == "12px/12px/12px/12px" and fp["partOvf"] in ("clip", "hidden"), (
            f"Gate 11B {pol} #zen-folder-tabs-popup ::part(content) sharp corner regression: {fp}"
        )
        assert fp["partBg"] == exp_surf and fp["partBdrCol"] == exp_rim, (
            f"Gate 11B {pol} #zen-folder-tabs-popup 3-polarity surface/rim drift: {fp}"
        )
        assert fp["sbSw"] == "none" and fp["lstSw"] == "none" and fp["lstBg"] == "rgba(0, 0, 0, 0)" and fp["lstShd"] == "none", (
            f"Gate 11B {pol} #zen-folder-tabs-popup scrollbar/list-bleed regression: {fp}"
        )
        for pid, pinfo in g11.items():
            exp_r = "10px/10px/10px/10px" if pid == "tabContextMenu" else ("16px/16px/16px/16px" if pid == "ctrlTab-panel" else "12px/12px/12px/12px")
            assert pinfo["hostApp"] == "none" and pinfo["hostRad"] == exp_r, (
                f"Gate 11B {pol} {pid} sharp corner regression: {pinfo}"
            )
            if pinfo["nonnative"]:
                assert pinfo["hostBg"] == "rgba(0, 0, 0, 0)" and pinfo["partRad"] == exp_r, (
                    f"Gate 11B {pol} [nonnative] {pid} spandrel/part radius regression: {pinfo}"
                )
            else:
                assert pinfo["hostBg"] == exp_surf and pinfo["hostOvf"] in ("clip", "hidden"), (
                    f"Gate 11B {pol} {pid} opaque host surface/clip regression: {pinfo}"
                )
            if "innerRad" in pinfo:
                assert pinfo["innerRad"] == "12px" and pinfo["innerShd"] == "none", (
                    f"Gate 11B {pol} {pid} inner container radius/ring regression: {pinfo}"
                )
    for pol in ("light", "dark", "privInLight"):
        g12 = val.get("gate12b", {}).get(pol)
        assert g12 is not None, f"Gate 12B missing {pol} result"
        p1, p2, p3 = g12["p1"], g12["p2"], g12["p3"]
        assert p1["thDisp"] != "none" and p1["thOp"] == "1" and p1["thbRad"] == "999px" and p1["thbAnim"] != "none", (
            f"Gate 12B {pol} Phase-1 spinner regression: {p1}"
        )
        assert p1["imOp"] == "0" and p1["imBg"] == "rgba(0, 0, 0, 0)", (
            f"Gate 12B {pol} Phase-1 blank grey square leaked while loading: {p1}"
        )
        assert p2["thDisp"] != "none" and p2["imDisp"] != "none" and p2["imOp"] == "1", (
            f"Gate 12B {pol} Phase-2 real favicon hidden during busy load: {p2}"
        )
        assert p3["thDisp"] == "none" and p3["imOp"] == "1" and p3["imBg"] == "rgba(0, 0, 0, 0)" and p3["hasCircle"] and not p3["hasBlank"], (
            f"Gate 12B {pol} Phase-3 wireframe globe fallback regression: {p3}"
        )
    for pol in ("light", "dark", "privInLight"):
        g13 = val.get("gate13b", {}).get(pol)
        assert g13 is not None, f"Gate 13B missing {pol}"
        cmp_i = g13["compact"]
        assert cmp_i["bg"] != "rgba(0, 0, 0, 0)" and cmp_i["rad"] == "12px" and "blur(" in cmp_i["blur"] and cmp_i["shd"] != "none", (
            f"Gate 13B {pol} Compact Mode frosted card regression: {cmp_i}"
        )
        assert cmp_i["ovf"] != "clip", f"Gate 13B {pol} Compact Mode #navigator-toolbox overflow:clip clips floating #urlbar: {cmp_i}"
        ui_i = g13["urlbarInput"]
        assert ui_i and ui_i["fs"] == "13px" and ui_i["to"] == "clip" and ui_i["mask"] == "none", (
            f"Gate 13B {pol} docked #urlbar-input typography/ellipsis/mask regression: {ui_i}"
        )
        sp_i = g13["menuseparator"]
        assert sp_i and sp_i["minH"] == "1px" and sp_i["maxH"] == "1px" and sp_i["bt"] == "0px" and sp_i["bb"] == "0px" and sp_i["bg"] != "rgba(0, 0, 0, 0)", (
            f"Gate 13B {pol} menuseparator 2px double-bar regression: {sp_i}"
        )
    for pol in ("light", "dark", "privInLight"):
        g14 = val.get("gate14b", {}).get(pol)
        assert g14 is not None, f"Gate 14B missing {pol}"
        u14 = g14.get("sb99_01")
        assert u14 and u14["padS"] == "12px" and u14["padE"] == "6px" and u14["mask"] != "none", f"Gate 14B {pol} SB99-01 fail: {u14}"
        t14 = g14.get("sb99_02")
        assert t14 and "14px" in t14["mask"] and t14["closeRad"] == "6px", f"Gate 14B {pol} SB99-02 fail: {t14}"
        s14 = g14.get("sb99_03")
        assert s14 and s14["h"] == "36px" and s14["rad"] == "10px" and s14["inRad"] == "8px" and s14["inBg"] != "rgba(0, 0, 0, 0)", f"Gate 14B {pol} SB99-03 fail: {s14}"
        r14 = g14.get("sb99_04")
        assert r14 and r14["blw"] == "0px" and r14["tbDisp"] == "none", f"Gate 14B {pol} SB99-04 fail: {r14}"
        c14 = g14.get("sb99_05")
        assert c14 and c14["disp"] == "block" and c14["bg"] == "rgb(55, 173, 255)", f"Gate 14B {pol} SB99-05 fail: {c14}"
        ct14 = g14.get("sb99_06")
        assert ct14 and ct14["bg"] == "rgba(0, 0, 0, 0)" and ct14["shd"] == "none" and ct14["blur"] == "none" and ct14["rad"] == "16px", f"Gate 14B {pol} SB99-06/SB103-00 anti-spandrel fail: {ct14}"
        sp14 = g14.get("sb99_07")
        assert sp14 and sp14["w"] == "2px" and sp14["bg"] != "rgba(0, 0, 0, 0)", f"Gate 14B {pol} SB99-07 fail: {sp14}"

    for pol, exp_ring_rgb in (("light", "rgb(49, 57, 251)"), ("dark", "rgb(133, 137, 255)"), ("privInLight", "rgb(133, 137, 255)")):
        g15 = val.get("gate15b", {}).get(pol)
        assert g15 is not None, f"Gate 15B missing {pol}"
        s00 = g15.get("sb100_00")
        assert s00 and s00["spPos"] == "absolute" and 0 <= s00["footBottomGap"] <= 24 and s00["spH"] >= s00["navH"] - 20, (
            f"Gate 15B {pol} SB100-00 footer bottom-pin / splitter out-of-flow regression: {s00}"
        )
        s01 = g15.get("sb100_01")
        assert s01 and s01["lblTO"] == "clip" and "16px" in s01["restMask"], f"Gate 15B {pol} SB100-01 fail: {s01}"
        s02 = g15.get("sb100_02")
        assert s02 and s02["mS"] == "6px" and s02["mE"] == "6px" and s02["shd"] != "none", f"Gate 15B {pol} SB100-02 fail: {s02}"
        s03 = g15.get("sb100_03")
        assert s03 and s03["noCloseMaxW"] == "0px" and s03["noCloseOp"] == "0" and s03["canCloseMaxW"] == "72px" and s03["canCloseOp"] == "1" and s03["canCloseMS"] == "6px", f"Gate 15B {pol} SB100-03 fail: {s03}"
        s04 = g15.get("sb100_04")
        assert s04 and s04["restMaxH"] == "0px" and s04["restCloseOp"] == "0" and s04["hovMaxH"] == "56px" and s04["hovCloseOp"] == "1" and s04["ttlTO"] == "clip" and "14px" in s04["ttlMask"], f"Gate 15B {pol} SB100-04 fail: {s04}"
        s05 = g15.get("sb100_05")
        assert s05 and s05["cPadS"] == "0px" and s05["cPadE"] == "0px" and s05["dlPadT"] == "0px", f"Gate 15B {pol} SB100-05 fail: {s05}"
        s06 = g15.get("sb100_06")
        assert s06 and s06["shd"] != "none" and "1px" in s06["shd"], f"Gate 15B {pol} SB100-06 fail: {s06}"
        s07 = g15.get("sb100_07")
        assert s07 and exp_ring_rgb in s07["focShd"] and "1.5px" in s07["focShd"], f"Gate 15B {pol} SB100-07 fail: {s07}"
        s08 = g15.get("sb100_08")
        exp_svg_hex = "#0e0f10" if pol == "light" else "#ffffff"
        assert (
            s08
            and s08["mS"] == "6px"
            and s08["mE"] == "2px"
            and s08["bdrW"] == "0px"
            and s08["shd"] == "none"
            and s08["thbPos"] == "static"
            and s08["thbBdrW"] == "0px"
            and s08["thbW"] == "16px"
            and s08["thbH"] == "16px"
            and abs(s08["dx"]) <= 0.25
            and abs(s08["dy"]) <= 0.25
            and "stroke-linecap='round'" in s08["thbBgImg"]
            and exp_svg_hex in s08["thbBgImg"]
        ), f"Gate 15B {pol} SB100-08 Peek spinner/badge parity fail: {s08}"

    for pol in ("light", "dark", "privInLight"):
        g16 = val.get("gate16b", {}).get(pol)
        assert g16 is not None, f"Gate 16B missing {pol}"
        p16 = g16.get("sb101_01")
        assert p16 is not None, f"Gate 16B {pol} missing sb101_01"
        v1, v2, v3, v4 = p16["v1_preBusy"], p16["v2_busyDefaultGlobe"], p16["v3_postBusyPendingIcon"], p16["v4_realImageHandoff"]
        assert v1["thDisp"] == "grid" and v1["thOp"] == "1" and v1["imOp"] == "0" and v1["imCnt"] in ("none", "normal"), (
            f"Gate 16B {pol} Vector 16-1 pre-busy globe leak: {v1}"
        )
        assert v2["thDisp"] == "grid" and v2["thOp"] == "1" and v2["imOp"] == "0" and v2["imVis"] == "hidden", (
            f"Gate 16B {pol} Vector 16-2 mid-busy defaultFavicon globe leak: {v2}"
        )
        assert v3["thDisp"] == "grid" and v3["thOp"] == "1" and v3["imOp"] == "0" and v3["imCnt"] in ("none", "normal"), (
            f"Gate 16B {pol} Vector 16-3 post-busy pendingicon globe leak: {v3}"
        )
        assert v4["thDisp"] == "none" and v4["imDisp"] == "block" and v4["imOp"] == "1" and v4["imW"] == "16px" and v4["imH"] == "16px" and v4["imRad"] == "4px", (
            f"Gate 16B {pol} Vector 16-4 real-image single-indicator Arc handoff fail: {v4}"
        )
        ct16 = g16.get("sb101_02")
        exp_ct_var = "#fcfcfe" if pol == "light" else "#242626"
        exp_ct_rgb = "rgb(252, 252, 254)" if pol == "light" else "rgb(36, 38, 38)"
        assert (
            ct16
            and ct16["hostInlineStyleOverridden"] is True
            and ct16["hostRad"] == "16px"
            and ct16["hostBg"] == "rgba(0, 0, 0, 0)"
            and ct16["hostBlur"] == "none"
            and ct16["hostShd"] == "none"
            and ct16["panelBgVar"] == exp_ct_var
            and ct16["panelPadVar"] == "12px"
            and (ct16["partBg"] is None or ct16["partBg"] == exp_ct_rgb)
            and (ct16["partBlur"] is None or ct16["partBlur"] == "none")
            and (ct16["partShd"] is None or ct16["partShd"] == "none")
        ), f"Gate 16B {pol} SB101-02/SB103-00 #ctrlTab-panel tight-fit & anti-spandrel fail: {ct16}"
        gr16 = g16.get("sb101_03")
        assert (
            gr16
            and gr16["marT"] == "6px"
            and gr16["marL"] == "6px"
            and gr16["btnW"] == "32px"
            and gr16["btnH"] == "32px"
            and gr16["btnBdrW"] == "0.5px"
            and "blur(20px)" in gr16["btnBlur"]
            and gr16["btnBg"].startswith("rgba(")
        ), f"Gate 16B {pol} SB101-03 .zen-glance-sidebar-container fail: {gr16}"
        sp16 = g16.get("sb101_04")
        assert (
            sp16
            and sp16["inS"] == "10px"
            and sp16["bot"] == "10px"
            and sp16["padT"] == "0px"
            and sp16["lblRad"] == "7px"
            and sp16["lblBdrW"] == "0.5px"
            and "blur(20px)" in sp16["lblBlur"]
            and sp16["lblBg"].startswith("rgba(")
        ), f"Gate 16B {pol} SB101-04 #statuspanel fail: {sp16}"
        assert g16.get("sb101_06_indent") == "0px", f"Gate 16B {pol} SB101-06 narrow folder indent fail: {g16}"
        assert "-10px" in (g16.get("sb101_06_shd") or ""), f"Gate 16B {pol} SB101-06 right-compact shadow fail: {g16}"

    for pol in ("light", "dark", "privInLight"):
        g17 = val.get("gate17b", {}).get(pol)
        assert g17 is not None, f"Gate 17B missing {pol}"
        m17 = g17.get("sb102_01")
        assert m17 and m17["padT"] == "4px" and m17["adjCollapsed"] is True, f"Gate 17B {pol} SB102-01 menu concentric pad / double-sep fail: {m17}"
        sc17 = g17.get("sb102_02")
        assert sc17 and sc17["unselBg"] == "rgba(0, 0, 0, 0)" and sc17["selBg"] != "rgba(0, 0, 0, 0)" and sc17["selRad"] == "6px", (
            f"Gate 17B {pol} SB102-02 scheme switcher active-only fail: {sc17}"
        )
        sd17 = g17.get("sb102_03")
        assert sd17 and sd17["fs"] == "12.5px" and sd17["rad"] == "8px", f"Gate 17B {pol} SB102-03 site-data fail: {sd17}"
        sh17 = g17.get("sb102_04")
        assert sh17 and sh17["bbw"] == "0.5px" and sh17["clsW"] == "24px" and sh17["clsRad"] == "6px", f"Gate 17B {pol} SB102-04 sidebar-header fail: {sh17}"

    for pol in ("light", "dark", "privInLight"):
        g18 = val.get("gate18b", {}).get(pol)
        assert g18 is not None, f"Gate 18B missing {pol}"
        exp_ct_rgb = "rgb(252, 252, 254)" if pol == "light" else "rgb(36, 38, 38)"
        c18 = g18.get("sb103_00")
        assert (
            c18
            and c18["nonnative"] is True
            and c18["hostBg"] == "rgba(0, 0, 0, 0)"
            and c18["hostBlur"] == "none"
            and c18["hostShd"] == "none"
            and c18["hostBdrW"] == "0px"
            and (c18["partBg"] is None or c18["partBg"] == exp_ct_rgb)
            and (c18["partBlur"] is None or c18["partBlur"] == "none")
            and (c18["partShd"] is None or c18["partShd"] == "none")
            and (c18["partRad"] is None or c18["partRad"] == "16px")
        ), f"Gate 18B {pol} SB103-00 #ctrlTab-panel 4-corner spandrel fail: {c18}"
        w18 = g18.get("sb103_01")
        assert w18 and w18["chvOp"] == "0" and w18["chvVis"] == "hidden" and w18["nmFs"] == "13px" and w18["actOp"] == "0", (
            f"Gate 18B {pol} SB103-01 workspace header de-collision fail: {w18}"
        )
        t18 = g18.get("sb103_02")
        assert t18 and t18["tabFs"] == "13px" and t18["ntFs"] == "13px" and t18["urlFs"] == "13px", (
            f"Gate 18B {pol} SB103-02 unified 13px sidebar rhythm fail: {t18}"
        )
        fb18 = g18.get("sb103_03")
        assert fb18 and fb18["pos"] == "absolute" and fb18["top"] == "10px" and fb18["rad"] == "12px" and fb18["fbW"] >= 300 and fb18["cntW"] >= 200 and fb18["noOverlap"] is True, (
            f"Gate 18B {pol} SB103-03 findbar collapse/overlap fail: {fb18}"
        )
        ub18 = g18.get("sb103_04")
        assert ub18 and ub18["actH"] == "24px" and ub18["actRad"] == "6px" and ub18["sepDisp"] == "none" and ub18["actBg"] != "rgba(0, 0, 0, 0)", (
            f"Gate 18B {pol} SB103-04 switchtab keycap fail: {ub18}"
        )
        sv18 = g18.get("sb103_05")
        assert sv18 and sv18["fs"] == "12.5px" and sv18["rad"] == "999px", (
            f"Gate 18B {pol} SB103-05 split-view actions fail: {sv18}"
        )
        ts18 = g18.get("sb103_06")
        assert ts18 and ts18["fs"] == "12.5px" and ts18["rad"] == "10px" and ts18["bg"] != "rgba(0, 0, 0, 0)", (
            f"Gate 18B {pol} SB103-06 zen-toast fail: {ts18}"
        )
    return val


def main() -> int:
    css_path = ROOT / "chrome.css"
    css = css_path.read_text(encoding="utf-8")
    code_only = strip_comments_and_strings(css)
    no_comments = strip_comments_keep_strings(css)

    # Gate 1: Pure ASCII in chrome.css, theme.json, readme.md, and top CHANGELOG section
    for rel in ("chrome.css", "theme.json", "preferences.json", "readme.md"):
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
    for tok in ("#MW", "W75", "W76", "W77", "W81", "W82", "#main-window ["):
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

    # Gate 11A: Non-Native <panel> & <menupopup> Rounded-Corner, Spandrel, Scrollbar & :not(#id)-Bloat Audit
    gate11_info = run_gate11_static(no_comments)
    gate12a_info = run_gate12_static(no_comments)
    gate12c_info = run_gate12c_metadata()
    gate13a_info = run_gate13_static(no_comments)
    gate14a_info = run_gate14_static(no_comments)
    gate15a_info = run_gate15_static(no_comments)
    gate16a_info = run_gate16_static(no_comments)
    gate17a_info = run_gate17_static(no_comments)
    gate18a_info = run_gate18_static(no_comments)

    sha16 = hashlib.sha256(css.encode("utf-8")).hexdigest()[:16]
    summary = {
        "status": "ALL_18_GATES_GREEN",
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
        "gate11_static": gate11_info,
        "gate12a_peek_static": gate12a_info,
        "gate12c_metadata": gate12c_info,
        "gate13a_round30_static": gate13a_info,
        "gate14a_round31_32_static": gate14a_info,
        "gate15a_round33_static": gate15a_info,
        "gate16a_round34_static": gate16a_info,
        "gate17a_round35_static": gate17a_info,
        "gate18a_round36_static": gate18a_info,
    }
    if "--live-mini" in sys.argv:
        summary["live_mini_gate9d_10c_11b_12b_13b_14b_15b_16b_17b_18b"] = run_live_mini_check()
    print(json.dumps(summary, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
