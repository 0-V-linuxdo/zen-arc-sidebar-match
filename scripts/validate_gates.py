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
        "#selection-more-actions-panel": (12.0, True, True, ["panel[nonnative]"]),
        "#chat-shortcuts-options-panel": (12.0, True, True, ["panel[nonnative]"]),
        "#selection-shortcut-action-panel": (12.0, True, True, ["panel[nonnative]"]),
        "#ctrlTab-panel": (20.0, True, True, ["panel[nonnative]"]),
        "#PanelUI-zen-gradient-generator": (12.0, True, False, ['panel[type="arrow"]']),
        "#PanelUI-zen-emojis-picker": (12.0, True, False, ['panel[type="arrow"]']),
        "#downloadsPanel": (12.0, True, False, ['panel[type="arrow"]']),
        "#appMenu-popup": (12.0, True, False, ['panel[type="arrow"]']),
        "#unified-extensions-panel": (12.0, True, False, ['panel[type="arrow"]']),
        "#widget-overflow": (12.0, True, False, ['panel[type="arrow"]']),
        "#sidebar-tools-overflow": (12.0, True, False, ['panel[type="arrow"]']),
        "#sidebar-opentabs-preview": (12.0, True, False, ['panel[type="arrow"]']),
        "#tabNotePanel": (12.0, True, False, ['panel[type="arrow"]']),
        "#zen-unified-site-data-panel": (12.0, True, False, ['panel[type="arrow"]']),
        "#tabgroup-preview-panel": (12.0, True, False, ['panel[type="arrow"]']),
        "#tab-note-preview-panel": (12.0, True, False, ['panel[type="arrow"]']),
        "#identity-popup": (12.0, True, False, ['panel[type="arrow"]']),
        "#permission-popup": (12.0, True, False, ['panel[type="arrow"]']),
        "#protections-popup": (12.0, True, False, ['panel[type="arrow"]']),
        "#zen-browser-toolbar-capture": (12.0, True, False, ['panel[type="arrow"]']),
        "menupopup": (12.0, False, False, ["menupopup"]),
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


def run_gate19_static(no_comments: str) -> dict:
    """Gate 19A: Static verification of Round 37 (Wave-17 SB104-01..05) at >= 88x #main-window & systemic anti-regression audits."""
    pure_color_props = {
        "color",
        "background-color",
        "border-color",
        "border-top-color",
        "border-right-color",
        "border-bottom-color",
        "border-left-color",
        "border-inline-color",
        "border-inline-start-color",
        "border-inline-end-color",
        "border-block-color",
        "border-block-start-color",
        "border-block-end-color",
        "outline-color",
        "text-decoration-color",
        "caret-color",
        "column-rule-color",
        "fill",
        "stroke",
        "-webkit-text-fill-color",
        "scrollbar-color",
    }
    checks = {
        "SB104-01_separator_zero_gap": False,
        "SB104-01_clear_direct_rest_display": False,
        "SB104-01_clear_hide_on_hide_separator": False,
        "SB104-01_clear_rest_3pol": 0,
        "SB104-01_clear_hover_3pol": 0,
        "SB104-01_clear_active_3pol": 0,
        "SB104-01_clear_inactive_3pol": 0,
        "SB104-02_newtab_mask_ink_restored": False,
        "SB104-02_newtab_plumbline_10px_8px": False,
        "SB104-02_newtab_rest_3pol": 0,
        "SB104-02_newtab_hover_3pol": 0,
        "SB104-02_newtab_inactive_3pol": 0,
        "SB104-03_switchtab_action_unboxed": False,
        "SB104-03_switchtab_keycap_after_3pol": 0,
        "SB104-03_urlbar_nowrap_72pct_restored": False,
        "SB104-03_other_actions_unboxed": False,
        "SB104-03_searchmode_dual_pill_dedup_88x": False,
        "SB104-04_ws_chevron_zero_box": False,
        "SB104-04_reset_pin_chip_centered": False,
        "SB104-04_split_active_preset_3pol": 0,
        "SB104-04_findbar_disabled_3pol": 0,
        "SB104-05_prefs_88x_pill_radius": 0,
        "SB104-05_prefs_88x_inactive_dim": 0,
        "SB104-05_prefs_88x_essential_var": False,
        "SB104-05_prefs_88x_splitview_unified": 0,
        "SB104-06_tab_hover_zero_pad_end": False,
        "SB104-06_sharing_margin_end_rest_hover": 0,
        "SB104-06_ws_header_hover_pad36": False,
        "SB104-06_folder_hover_fade_mask": False,
        "SB104-07_menupopup_panel_05px_rim_3pol": 0,
        "SB104-07_nonnative_panel_rim_vars": 0,
        "SB104-07_floating_cards_rim_3pol": 0,
        "SB105-01_native_nspopover_zero_host_border_3pol": 0,
        "SB105-02_nonarrow_and_panel_list_rim_3pol": 0,
        "SB105-03_nonnative_panel_arc_rim_vars": 0,
        "SB105-04_menupopup_12px_arc_rim_3pol": 0,
        "SB105-05_floating_and_dialogs_arc_rim_3pol": 0,
        "SB106-01_today_divider_16px_12pad_8gap": False,
        "SB106-02_today_hairline_05px_015_3pol": 0,
        "SB106-03_clear_10pt_bold_zero_pill": False,
        "SB106-03_clear_arrow_down_bold_mask": False,
        "SB106-03_clear_arrow_active_translate3px": False,
        "SB106-04_hide_separator_zero_box": False,
        "SB106-05_clear_rest_030_3pol": 0,
        "SB106-05_clear_hover_transparent_3pol": 0,
        "SB106-05_clear_active_x066_transparent_3pol": 0,
        "SB106-05_clear_inactive_3pol": 0,
        "SB107-01_folder_header_no_after": False,
        "SB107-01_folder_header_05px_3pol": 0,
        "SB107-01_folder_item_hover_3pol": 0,
        "SB107-01_folder_labels_clip_fade": 0,
        "SB107-02_cmdbar_no_before": False,
        "SB107-02_cmdbar_single_05px_top_3pol": 0,
        "SB107-03_splitview_borderless_rest": False,
        "SB107-03_splitview_folder_indent": False,
        "SB107-03_splitview_center_sep_05px_3pol": 0,
        "SB108-01_orphan_norm_rest_transparent": False,
        "SB108-01_orphan_norm_hover_3pol": 0,
        "SB108-01_orphan_label_3pol": 0,
        "SB108-01_orphan_inactive_dim_3pol": 0,
        "SB108-01_orphan_split_rest_and_sep": 0,
        "SB108-01_orphan_split_hover_3pol": 0,
        "SB108-01_orphan_essential_rest_3pol": 0,
        "SB108-01_orphan_essential_hover_3pol": 0,
        "SB108-02_split_label_col_axis": False,
        "SB108-02_split_sublabel_collapsed": False,
        "SB108-02_split_label_line18": False,
        "SB109-01_split_default_12px_radius": False,
        "SB109-03_split_child_pane_transparent": False,
        "SB109-03_split_unified_hover_3pol": 0,
        "SB109-03_split_unified_press_3pol": 0,
        "SB109-03_split_unified_active_3pol": 0,
        "SB109-03_split_active_sep_visible": False,
        "SB109-03_split_active_labels_symmetric_3pol": 0,
        "SB110-01_split_nonlast_close_hidden": False,
        "SB110-01_split_group_label_container_fullw": False,
        "SB110-01_split_group_reset_mask_14px": False,
        "SB110-02_split_multiselect_ring_3pol": 0,
        "SB110-03_narrow_rail_split_active_3pol": 0,
        "SB110-04_essential_split_child_bg_transparent": False,
        "SB110-05_multiselect_orphan_recovery_3pol": 0,
        "SB110-06_essential_press_3pol": 0,
        "SB110-07_newtab_peek_zero_shrink": False,
        "SB110-08_folder_popup_orphan_guard": False,
        "SB110-09_cmdbar_row_press_3pol": 0,
        "SB110-10_toolbar_ws_press_3pol": 0,
        "SB111-01_split_viewport_pane_abs": 0,
        "SB111-02_unread_and_active_split_dot_none": 0,
        "SB111-02_outofflow_attention_dot_abs": False,
        "SB111-02_attention_dot_3pol": 0,
        "SB111-03_active_split_text_fill_3pol": 0,
        "SB112-01_cmdbar_header_arc_mag_3pol": 0,
        "SB112-01_cmdbar_search_row_arc_mag_3pol": 0,
        "SB112-02_web_html_tooltip_5px": False,
        "SB112-02_chrome_nontab_tooltip_8px": False,
        "SB112-02_web_form_panels_var_reset": False,
        "SB112-03_xul_image_reset_minus_bgimg_3pol": 0,
        "SB112-03_xul_image_overlay_bgimg": 0,
        "SB113-01_sitedata_panelview_scroll_guard": False,
        "SB113-02_sitedata_addons_zero_pad_8gap_392max": False,
        "SB113-03_sitedata_tile_32px_8rad": False,
        "SB113-04_sitedata_inner_btn_transparent": False,
        "SB113-05_sitedata_icon_16px_plus_14px": 0,
        "SB113-06_sitedata_footer_05px_3pol": 0,
        "SB113-07_glance_overlay_zero_rim": False,
        "SB113-08_glance_stack_single_05px_3pol": 0,
        "SB113-09_inactive_tabpanel_zero_shadow": False,
        "SB113-10_pinned_changed_slash_3pol": 0,
        "SB113-11_collapsed_active_folder_transparent": False,
        "SB113-12_folder_icon_semantic_palette_3pol": 0,
        "SB114-01_folder_3d_blue_lock": False,
        "SB114-02_pinned_slash_suppressed": False,
        "SB114-03_sidebar_scrollbar_restored_3pol": 0,
        "SB114-04_classic_scrollbar_gutter_reset": False,
    }
    max_cmdbar_arc_mag_mwd = 0
    max_cmdbar_zen_searchglass_mwd = 0
    max_split_viewport_abs_mwd = 0
    max_split_viewport_rel_mwd = 0
    max_newtab_icon_currentcolor_mwd = 0
    max_newtab_icon_transparent_mwd = 0
    max_sep_arc_pad12_mwd = 0
    max_sep_bad_pad2_mwd = 0
    max_sep_hairline_05px_mwd = 0
    max_sep_hairline_1px_mwd = 0
    max_clear_icon_visible_mwd = 0
    max_clear_icon_hidden_mwd = 0
    max_clear_transparent_hover_mwd = 0
    max_clear_pill_hover_mwd = 0
    max_urlbarview_before_none_mwd = 0
    max_urlbarview_before_line_mwd = 0
    max_split_rest_noborder_mwd = 0
    max_split_rest_border_mwd = 0
    max_split_lbl_col_mwd = 0
    max_split_lbl_row_mwd = 0

    for media_ctx, raw_sel, body in parse_rules_with_media(no_comments):
        joined_media = " ".join(media_ctx)
        decls = []
        for raw_d in _split_decls_safe(body):
            p, v = raw_d.split(":", 1)
            p_l = p.strip().lower()
            v_c = re.sub(r"\s*!\s*important\s*$", "", v.strip(), flags=re.I).strip()
            decls.append((p_l, v_c))
        dmap = dict(decls)

        for sel in split_top_level_commas(raw_sel):
            mwd = sel.count("#main-window")
            sl = sel.lower()
            if (
                ("#tabs-newtab-button" in sl or ".tabs-newtab-button" in sl or "#vertical-tabs-newtab-button" in sl)
                and ".toolbarbutton-icon" in sl
                and ":hover" not in sl
                and ":active" not in sl
            ):
                bg_c = dmap.get("background-color", "").lower()
                if bg_c == "currentcolor":
                    max_newtab_icon_currentcolor_mwd = max(max_newtab_icon_currentcolor_mwd, mwd)
                elif bg_c in ("transparent", "rgba(0, 0, 0, 0)", "none"):
                    max_newtab_icon_transparent_mwd = max(max_newtab_icon_transparent_mwd, mwd)

            if (
                ".pinned-tabs-container-separator" in sl
                and ".zen-workspace-close-unpinned-tabs-button" not in sl
                and "toolbarseparator" not in sl
                and ":is([hide-separator" not in sl
                and ".zen-workspace-pinned-tabs-section[hide-separator]" not in sl
                and ':not([zen-sidebar-expanded="true"])' not in sl
            ):
                pad_in = dmap.get("padding-inline", "")
                if pad_in == "12px" and dmap.get("height") == "16px" and dmap.get("gap") == "8px":
                    max_sep_arc_pad12_mwd = max(max_sep_arc_pad12_mwd, mwd)
                elif pad_in == "2px" or dmap.get("min-height") == "20px":
                    max_sep_bad_pad2_mwd = max(max_sep_bad_pad2_mwd, mwd)

            if ".pinned-tabs-container-separator" in sl and "toolbarseparator" in sl:
                if dmap.get("height") == "0.5px":
                    max_sep_hairline_05px_mwd = max(max_sep_hairline_05px_mwd, mwd)
                elif dmap.get("height") == "1px":
                    max_sep_hairline_1px_mwd = max(max_sep_hairline_1px_mwd, mwd)

            if (
                ".zen-workspace-close-unpinned-tabs-button" in sl
                and ".toolbarbutton-icon" in sl
                and ":is([hide-separator" not in sl
                and ':not([zen-sidebar-expanded="true"])' not in sl
                and ":active" not in sl
            ):
                if dmap.get("display") == "block" and dmap.get("background-color", "").lower() == "currentcolor" and "url(" in dmap.get("mask-image", ""):
                    max_clear_icon_visible_mwd = max(max_clear_icon_visible_mwd, mwd)
                elif dmap.get("display") == "none":
                    max_clear_icon_hidden_mwd = max(max_clear_icon_hidden_mwd, mwd)

            if ".zen-workspace-close-unpinned-tabs-button:hover:not(:active)" in sl and "background-color" in dmap:
                if dmap.get("background-color", "").lower() in ("transparent", "rgba(0, 0, 0, 0)"):
                    max_clear_transparent_hover_mwd = max(max_clear_transparent_hover_mwd, mwd)
                else:
                    max_clear_pill_hover_mwd = max(max_clear_pill_hover_mwd, mwd)

            if ".urlbarview::before" in sl and "zero_query_clean" not in joined_media:
                if dmap.get("content") == "none" and dmap.get("display") == "none":
                    max_urlbarview_before_none_mwd = max(max_urlbarview_before_none_mwd, mwd)
                elif "background-color" in dmap or dmap.get("display") == "block":
                    max_urlbarview_before_line_mwd = max(max_urlbarview_before_line_mwd, mwd)

            if (
                sl.endswith("tab-group[split-view-group]:not([zen-essential])")
                and "zen-folder" not in sl
                and "splitview.unified_pill" not in joined_media
            ):
                if dmap.get("border-width") == "0px" and dmap.get("background-color") == "transparent":
                    max_split_rest_noborder_mwd = max(max_split_rest_noborder_mwd, mwd)
                elif "border" in dmap and not dmap.get("border", "").startswith("0"):
                    max_split_rest_border_mwd = max(max_split_rest_border_mwd, mwd)

            if mwd < 88:
                continue

            for p_l, v_c in decls:
                if "light-dark(" in v_c.lower():
                    assert p_l in pure_color_props or p_l.startswith("--"), (
                        f"Gate 19A FAIL: composite/non-color light-dark() '{p_l}: {v_c}' in >=88x rule: {sel[:120]}"
                    )

            if "#urlbar#urlbar[searchmode]" in sel and ":has(" in sel and "#urlbar-search-mode-indicator" in sel and dmap.get("display") == "none":
                checks["SB104-03_searchmode_dual_pill_dedup_88x"] = True

            if "mod.arc-sidebar-match.tabs.pill_radius" in joined_media and "border-radius" in dmap:
                checks["SB104-05_prefs_88x_pill_radius"] += 1
            if "mod.arc-sidebar-match.shell.inactive_dim_foreground" in joined_media and ":-moz-window-inactive" in sel:
                checks["SB104-05_prefs_88x_inactive_dim"] += 1
            if "[zen-essential]" in sel and "--zen-arc-essential-height" in dmap.get("min-height", ""):
                checks["SB104-05_prefs_88x_essential_var"] = True
            if "mod.arc-sidebar-match.splitview.unified_pill" in joined_media and "split-view-group" in sel:
                checks["SB104-05_prefs_88x_splitview_unified"] += 1

            if ".pinned-tabs-container-separator" in sel and ".zen-workspace-close-unpinned-tabs-button" not in sel and dmap.get("gap") == "0px":
                checks["SB104-01_separator_zero_gap"] = True
            if (
                ':not([hide-separator="true"]):not([hide-separator])' in sel
                and ".zen-workspace-close-unpinned-tabs-button:not([disabled]):not([hidden])" in sel
                and ":hover" not in sel
                and "> :is(" not in sel
                and dmap.get("opacity") == "1"
                and dmap.get("max-width") == "72px"
                and dmap.get("margin-inline-start") == "6px"
                and dmap.get("-webkit-text-fill-color", "").lower() == "currentcolor"
            ):
                checks["SB104-01_clear_direct_rest_display"] = True
            if ':is([hide-separator="true"], [hide-separator])' in sel and ".zen-workspace-close-unpinned-tabs-button" in sel:
                if dmap.get("max-width") == "0px" and dmap.get("opacity") == "0":
                    checks["SB104-01_clear_hide_on_hide_separator"] = True
            if ".zen-workspace-close-unpinned-tabs-button:not(:hover):not(:active)" in sel and "color" in dmap:
                if ":-moz-window-inactive" in sel and ":not(:-moz-window-inactive)" not in sel:
                    checks["SB104-01_clear_inactive_3pol"] += 1
                else:
                    checks["SB104-01_clear_rest_3pol"] += 1
            if ".zen-workspace-close-unpinned-tabs-button:hover:not(:active)" in sel and "background-color" in dmap:
                checks["SB104-01_clear_hover_3pol"] += 1
            if ".zen-workspace-close-unpinned-tabs-button:hover:active" in sel and "background-color" in dmap:
                checks["SB104-01_clear_active_3pol"] += 1

            if (
                "#tabs-newtab-button" in sel
                and ".tabs-newtab-button" in sel
                and "#vertical-tabs-newtab-button" in sel
                and ".toolbarbutton-icon" in sel
                and dmap.get("background-color", "").lower() == "currentcolor"
                and dmap.get("list-style-image") == "none"
                and "url(" in dmap.get("mask-image", "")
            ):
                checks["SB104-02_newtab_mask_ink_restored"] = True
            if (
                "#tabs-newtab-button" in sel
                and ".tabs-newtab-button" in sel
                and "#vertical-tabs-newtab-button" in sel
                and ".toolbarbutton-icon" not in sel
                and ".toolbarbutton-text" not in sel
                and dmap.get("padding-inline") == "10px"
                and dmap.get("gap") == "8px"
            ):
                checks["SB104-02_newtab_plumbline_10px_8px"] = True
            if "#tabs-newtab-button" in sel and ".tabs-newtab-button" in sel and ":not(:hover):not(:active)" in sel and "color" in dmap:
                if ":-moz-window-inactive" not in sel or ":not(:-moz-window-inactive)" in sel:
                    checks["SB104-02_newtab_rest_3pol"] += 1
            if "#tabs-newtab-button:not(:hover)" in sel and ".tabs-newtab-button:not(:hover)" in sel and ":-moz-window-inactive" in sel and "color" in dmap:
                checks["SB104-02_newtab_inactive_3pol"] += 1
            if "#tabs-newtab-button" in sel and ".tabs-newtab-button" in sel and ":hover:not(:active)" in sel and "background-color" in dmap:
                checks["SB104-02_newtab_hover_3pol"] += 1

            if (
                '[type="switchtab"]' in sel
                and ".urlbarView-action" in sel
                and "::after" not in sel
                and dmap.get("background-color") == "transparent"
                and dmap.get("border-width") == "0px"
                and dmap.get("border-radius") == "0px"
            ):
                checks["SB104-03_switchtab_action_unboxed"] = True
            if '[type="switchtab"]' in sel and ".urlbarView-action" in sel and "::after" in sel and ":not([selected])" in sel and "background-color" in dmap:
                checks["SB104-03_switchtab_keycap_after_3pol"] += 1
            if ".urlbarView-no-wrap" in sel and dmap.get("max-width") == "72%" and dmap.get("flex") == "0 1 auto":
                checks["SB104-03_urlbar_nowrap_72pct_restored"] = True
            if '[dynamicType="calculator"]' in sel and ".urlbarView-action" in sel and dmap.get("background-color") == "transparent" and dmap.get("border-width") == "0px":
                checks["SB104-03_other_actions_unboxed"] = True

            if ".zen-current-workspace-indicator-chevron" in sel and dmap.get("display") == "none" and dmap.get("width") == "0px":
                checks["SB104-04_ws_chevron_zero_box"] = True
            if ".tab-reset-pin-button::before" in sel and dmap.get("inset") == "0px" and dmap.get("width") == "24px" and dmap.get("height") == "24px":
                checks["SB104-04_reset_pin_chip_centered"] = True
            if "#zen-split-view-actions" in sel and '[checked="true"]' in sel and "background-color" in dmap:
                checks["SB104-04_split_active_preset_3pol"] += 1
            if "findbar" in sel and ':is([disabled], [disabled="true"])' in sel and "color" in dmap:
                checks["SB104-04_findbar_disabled_3pol"] += 1

            if ".tab-label-container:not(.tab-label-container-editing)" in sel and ":hover" in sel and dmap.get("padding-inline-end") == "0px":
                checks["SB104-06_tab_hover_zero_pad_end"] = True
            if "[sharing]" in sel and ".tab-label-container:not(.tab-label-container-editing)" in sel and dmap.get("margin-inline-end") in ("28px", "54px"):
                checks["SB104-06_sharing_margin_end_rest_hover"] += 1
            if ".zen-current-workspace-indicator:is(:hover, :focus-within)" in sel and ".zen-current-workspace-indicator-name" not in sel and ".zen-current-workspace-indicator-chevron" not in sel and dmap.get("padding-inline-end") == "36px":
                checks["SB104-06_ws_header_hover_pad36"] = True
            if "zen-folder:not([split-view-group])" in sel and ".tab-group-label-container:hover" in sel and ".tab-group-label" in sel and "12px" in dmap.get("mask-image", ""):
                checks["SB104-06_folder_hover_fade_mask"] = True

            if ("menupopup:not(:where(" in sel or "#appMenu-popup" in sel) and dmap.get("border-color") in (
                "light-dark(rgba(14, 15, 16, 0.08), rgba(255, 255, 255, 0.07))",
                "rgba(14, 15, 16, 0.08)",
                "rgba(255, 255, 255, 0.07)",
            ):
                checks["SB104-07_menupopup_panel_05px_rim_3pol"] += 1
            if "#zen-folder-tabs-popup" in sel and "#ctrlTab-panel" in sel and dmap.get("--panel-border-color") in (
                "rgba(14, 15, 16, 0.08)",
                "rgba(255, 255, 255, 0.07)",
            ):
                checks["SB104-07_nonnative_panel_rim_vars"] += 1
            if ".zen-workspace-scroll-to-tab:not([hidden])" in sel and dmap.get("border-color") in (
                "light-dark(rgba(14, 15, 16, 0.08), rgba(255, 255, 255, 0.07))",
                "rgba(14, 15, 16, 0.08)",
                "rgba(255, 255, 255, 0.07)",
            ):
                checks["SB104-07_floating_cards_rim_3pol"] += 1

            if mwd >= 89:
                if "#zen-unified-site-data-panel" in sel and "#sidebar-tools-overflow" in sel and dmap.get("--panel-border-color") == "transparent":
                    checks["SB105-01_native_nspopover_zero_host_border_3pol"] += 1
                if "panel-list:not([inxulpanel])" in sel and "panel panel-list" not in sel and dmap.get("border-color") in (
                    "light-dark(rgba(14, 15, 16, 0.055), rgba(255, 255, 255, 0.05))",
                    "rgba(14, 15, 16, 0.055)",
                    "rgba(255, 255, 255, 0.05)",
                ):
                    checks["SB105-02_nonarrow_and_panel_list_rim_3pol"] += 1
                if "#zen-folder-tabs-popup" in sel and "#selection-more-actions-panel" in sel and dmap.get("--panel-border-color") in (
                    "rgba(14, 15, 16, 0.045)",
                    "rgba(255, 255, 255, 0.04)",
                ):
                    checks["SB105-03_nonnative_panel_arc_rim_vars"] += 1
                if "menupopup:not(:where(" in sel and dmap.get("border-color") in (
                    "light-dark(rgba(14, 15, 16, 0.05), rgba(255, 255, 255, 0.045))",
                    "rgba(14, 15, 16, 0.05)",
                    "rgba(255, 255, 255, 0.045)",
                ):
                    checks["SB105-04_menupopup_12px_arc_rim_3pol"] += 1
                if ".dialogBox" in sel and "#editBMPanel_workspaceList" in sel and dmap.get("border-color") in (
                    "light-dark(rgba(14, 15, 16, 0.055), rgba(255, 255, 255, 0.05))",
                    "rgba(14, 15, 16, 0.055)",
                    "rgba(255, 255, 255, 0.05)",
                ):
                    checks["SB105-05_floating_and_dialogs_arc_rim_3pol"] += 1

            if mwd >= 90:
                if (
                    ".pinned-tabs-container-separator" in sel
                    and ".zen-workspace-close-unpinned-tabs-button" not in sel
                    and "toolbarseparator" not in sel
                    and dmap.get("height") == "16px"
                    and dmap.get("padding-inline") == "12px"
                    and dmap.get("gap") == "8px"
                ):
                    checks["SB106-01_today_divider_16px_12pad_8gap"] = True
                if ".pinned-tabs-container-separator" in sel and "toolbarseparator" in sel and dmap.get("background-color") in (
                    "light-dark(rgba(0, 0, 0, 0.15), rgba(255, 255, 255, 0.15))",
                    "rgba(0, 0, 0, 0.15)",
                    "rgba(255, 255, 255, 0.15)",
                ):
                    checks["SB106-02_today_hairline_05px_015_3pol"] += 1
                if (
                    ".zen-workspace-close-unpinned-tabs-button:not([disabled]):not([hidden])" in sel
                    and "> :is(" not in sel
                    and ":hover" not in sel
                    and dmap.get("padding") == "0px"
                    and dmap.get("border-radius") == "0px"
                    and dmap.get("gap") == "2px"
                    and dmap.get("font-size") == "10px"
                    and dmap.get("font-weight") == "700"
                    and dmap.get("margin-inline-start") == "0px"
                ):
                    checks["SB106-03_clear_10pt_bold_zero_pill"] = True
                if (
                    ".zen-workspace-close-unpinned-tabs-button:not([disabled]):not([hidden]) > :is(.toolbarbutton-icon, image)" in sel
                    and ":active" not in sel
                    and dmap.get("width") == "7.837px"
                    and dmap.get("height") == "9.351px"
                    and dmap.get("background-color", "").lower() == "currentcolor"
                    and "viewBox%3D%22255%20-1679%201605%201915%22" in dmap.get("mask-image", "")
                ):
                    checks["SB106-03_clear_arrow_down_bold_mask"] = True
                if (
                    ".zen-workspace-close-unpinned-tabs-button:not([disabled]):not([hidden]):hover:active > :is(.toolbarbutton-icon, image)" in sel
                    and dmap.get("transform") == "translateY(3px)"
                ):
                    checks["SB106-03_clear_arrow_active_translate3px"] = True
                if (
                    ':is([hide-separator="true"], [hide-separator])' in sel
                    and ".pinned-tabs-container-separator" in sel
                    and ".zen-workspace-close-unpinned-tabs-button" not in sel
                    and dmap.get("height") == "0px"
                    and dmap.get("opacity") == "0"
                ):
                    checks["SB106-04_hide_separator_zero_box"] = True
                if ".zen-workspace-close-unpinned-tabs-button:not(:hover):not(:active)" in sel and dmap.get("background-color") == "transparent":
                    if ":-moz-window-inactive" in sel and ":not(:-moz-window-inactive)" not in sel:
                        checks["SB106-05_clear_inactive_3pol"] += 1
                    elif dmap.get("color") in (
                        "light-dark(rgba(0, 0, 0, 0.30), rgba(255, 255, 255, 0.30))",
                        "rgba(0, 0, 0, 0.30)",
                        "rgba(255, 255, 255, 0.30)",
                    ):
                        checks["SB106-05_clear_rest_030_3pol"] += 1
                if (
                    ".zen-workspace-close-unpinned-tabs-button:hover:not(:active)" in sel
                    and dmap.get("background-color") == "transparent"
                    and dmap.get("color") in (
                        "light-dark(rgba(14, 15, 16, 0.90), rgba(255, 255, 255, 0.80))",
                        "rgba(14, 15, 16, 0.90)",
                        "rgba(255, 255, 255, 0.80)",
                    )
                ):
                    checks["SB106-05_clear_hover_transparent_3pol"] += 1
                if (
                    ".zen-workspace-close-unpinned-tabs-button:hover:active" in sel
                    and dmap.get("background-color") == "transparent"
                    and dmap.get("color") in (
                        "light-dark(rgba(14, 15, 16, 0.594), rgba(255, 255, 255, 0.528))",
                        "rgba(14, 15, 16, 0.594)",
                        "rgba(255, 255, 255, 0.528)",
                    )
                ):
                    checks["SB106-05_clear_active_x066_transparent_3pol"] += 1

            if mwd >= 91:
                if "#zen-folder-tabs-popup .tabs-list-header" in sel and "::after" in sel and dmap.get("content") == "none" and dmap.get("display") == "none":
                    checks["SB107-01_folder_header_no_after"] = True
                if "#zen-folder-tabs-popup .tabs-list-header" in sel and "::after" not in sel and "::before" not in sel and dmap.get("border-bottom-color") in (
                    "light-dark(rgba(14, 15, 16, 0.08), rgba(255, 255, 255, 0.09))",
                    "rgba(14, 15, 16, 0.08)",
                    "rgba(255, 255, 255, 0.09)",
                ):
                    checks["SB107-01_folder_header_05px_3pol"] += 1
                if (
                    "#zen-folder-tabs-popup .folders-tabs-list-item:not([selected]):not([visuallyselected]):not([active]):hover > .folders-tabs-list-item-content" in sel
                    and dmap.get("background-color") in (
                        "light-dark(rgba(14, 15, 16, 0.06), rgba(255, 255, 255, 0.08))",
                        "rgba(14, 15, 16, 0.06)",
                        "rgba(255, 255, 255, 0.08)",
                    )
                ):
                    checks["SB107-01_folder_item_hover_3pol"] += 1
                if (
                    ("#zen-folder-tabs-popup .folders-tabs-list-item-label" in sel or "#zen-folder-tabs-popup .tab-list-item-secondary-label" in sel)
                    and "rtl" not in sel
                    and dmap.get("text-overflow") == "clip"
                    and "calc(100% - 16px)" in dmap.get("mask-image", "")
                ):
                    checks["SB107-01_folder_labels_clip_fade"] += 1
                if "#urlbar[open] > .urlbarView::before" in sel and dmap.get("content") == "none" and dmap.get("display") == "none":
                    checks["SB107-02_cmdbar_no_before"] = True
                if "#urlbar[open]:not([noresults])" in sel and "> .urlbarView" in sel and dmap.get("border-top-color") in (
                    "light-dark(rgba(14, 15, 16, 0.08), rgba(255, 255, 255, 0.09))",
                    "rgba(14, 15, 16, 0.08)",
                    "rgba(255, 255, 255, 0.09)",
                ):
                    checks["SB107-02_cmdbar_single_05px_top_3pol"] += 1
                if (
                    sel.endswith("tab-group[split-view-group]:not([zen-essential])")
                    and "zen-folder" not in sel
                    and dmap.get("background-color") == "transparent"
                    and dmap.get("border-width") == "0px"
                    and dmap.get("border-style") == "none"
                ):
                    checks["SB107-03_splitview_borderless_rest"] = True
                if (
                    "zen-folder:not([collapsed]):not([collapsed=\"true\"]) > .tab-group-container > tab-group[split-view-group]:not([zen-essential])" in sel
                    and "--zen-arc-folder-step" in dmap.get("margin-inline-start", "")
                ):
                    checks["SB107-03_splitview_folder_indent"] = True
                if (
                    "tab-group[split-view-group]:not([zen-essential]) > .tab-group-container > .tabbrowser-tab:not(:last-child)::after" in sel
                    and dmap.get("background-color") in (
                        "light-dark(rgba(14, 15, 16, 0.15), rgba(255, 255, 255, 0.15))",
                        "rgba(14, 15, 16, 0.15)",
                        "rgba(255, 255, 255, 0.15)",
                    )
                ):
                    checks["SB107-03_splitview_center_sep_05px_3pol"] += 1

            if "tab-group[split-view-group]" in sl and sl.endswith("> .tab-label-container"):
                fd = dmap.get("flex-direction", "").lower()
                if fd == "column":
                    max_split_lbl_col_mwd = max(max_split_lbl_col_mwd, mwd)
                elif fd == "row":
                    max_split_lbl_row_mwd = max(max_split_lbl_row_mwd, mwd)

            if mwd >= 92:
                is_orphan = ':not([selected]):not([selected="true"]):is([visuallyselected], [visuallyselected="true"])' in sel
                if (
                    is_orphan
                    and ":not(tab-group[split-view-group] *)" in sel
                    and ":not(:hover) > .tab-stack > .tab-background" in sel
                    and dmap.get("background-color") == "transparent"
                    and dmap.get("box-shadow") == "none"
                ):
                    checks["SB108-01_orphan_norm_rest_transparent"] = True
                if (
                    is_orphan
                    and ":not(tab-group[split-view-group] *)" in sel
                    and ":hover:not(:active) > .tab-stack > .tab-background" in sel
                    and dmap.get("background-color") in (
                        "light-dark(rgba(14, 15, 16, 0.05), rgba(250, 251, 255, 0.10))",
                        "rgba(14, 15, 16, 0.05)",
                        "rgba(250, 251, 255, 0.10)",
                    )
                ):
                    checks["SB108-01_orphan_norm_hover_3pol"] += 1
                if (
                    is_orphan
                    and ":is(.tab-label, .tab-text)" in sel
                    and ":-moz-window-inactive" not in sel
                    and dmap.get("color") in (
                        "light-dark(rgba(14, 15, 16, 0.90), rgba(255, 255, 255, 0.80))",
                        "rgba(14, 15, 16, 0.90)",
                        "rgba(255, 255, 255, 0.80)",
                    )
                ):
                    checks["SB108-01_orphan_label_3pol"] += 1
                if (
                    is_orphan
                    and ":-moz-window-inactive" in sel
                    and ":is(.tab-label, .tab-text)" in sel
                    and "inactive_dim_foreground" in joined_media
                    and dmap.get("color") in (
                        "light-dark(rgba(14, 15, 16, 0.42), rgba(255, 255, 255, 0.42))",
                        "rgba(14, 15, 16, 0.42)",
                        "rgba(255, 255, 255, 0.42)",
                    )
                ):
                    checks["SB108-01_orphan_inactive_dim_3pol"] += 1
                if (
                    is_orphan
                    and "tab-group[split-view-group]:not([zen-essential]) > .tab-group-container > .tabbrowser-tab" in sel
                    and (
                        (":not(:hover) > .tab-stack > .tab-background" in sel and dmap.get("background-color") == "transparent")
                        or (":not(:hover):not(:last-child)::after" in sel and dmap.get("opacity") == "1")
                    )
                ):
                    checks["SB108-01_orphan_split_rest_and_sep"] += 1
                if (
                    is_orphan
                    and "tab-group[split-view-group]:not([zen-essential]) > .tab-group-container > .tabbrowser-tab" in sel
                    and ":hover > .tab-stack > .tab-background" in sel
                    and dmap.get("background-color") in (
                        "light-dark(rgba(14, 15, 16, 0.06), rgba(255, 255, 255, 0.08))",
                        "rgba(14, 15, 16, 0.06)",
                        "rgba(255, 255, 255, 0.08)",
                    )
                ):
                    checks["SB108-01_orphan_split_hover_3pol"] += 1
                if (
                    is_orphan
                    and ".tabbrowser-tab[zen-essential]" in sel
                    and ":not(:hover) > .tab-stack > .tab-background" in sel
                    and dmap.get("background-color") in (
                        "light-dark(rgba(255, 255, 255, 0.36), rgba(255, 255, 255, 0.08))",
                        "rgba(255, 255, 255, 0.36)",
                        "rgba(255, 255, 255, 0.08)",
                    )
                ):
                    checks["SB108-01_orphan_essential_rest_3pol"] += 1
                if (
                    is_orphan
                    and ".tabbrowser-tab[zen-essential]" in sel
                    and ":hover > .tab-stack > .tab-background" in sel
                    and dmap.get("background-color") in (
                        "light-dark(rgba(255, 255, 255, 0.54), rgba(255, 255, 255, 0.13))",
                        "rgba(255, 255, 255, 0.54)",
                        "rgba(255, 255, 255, 0.13)",
                    )
                ):
                    checks["SB108-01_orphan_essential_hover_3pol"] += 1
                if (
                    "tab-group[split-view-group]:not([zen-essential]) > .tab-group-container > .tabbrowser-tab > .tab-stack > .tab-content > .tab-label-container" in sel
                    and sel.endswith(".tab-label-container")
                    and dmap.get("flex-direction") == "column"
                    and dmap.get("justify-content") == "center"
                ):
                    checks["SB108-02_split_label_col_axis"] = True
                if (
                    "tab-group[split-view-group]:not([zen-essential]) > .tab-group-container > .tabbrowser-tab > .tab-stack > .tab-content > .tab-label-container > :is(.zen-tab-sublabel, .tab-secondary-label)" in sel
                    and dmap.get("display") == "none"
                ):
                    checks["SB108-02_split_sublabel_collapsed"] = True
                if (
                    "tab-group[split-view-group]:not([zen-essential]) > .tab-group-container > .tabbrowser-tab > .tab-stack > .tab-content > .tab-label-container > :is(.tab-label, .tab-text)" in sel
                    and dmap.get("line-height") == "18px"
                    and dmap.get("margin") == "0px"
                ):
                    checks["SB108-02_split_label_line18"] = True

            if mwd >= 93:
                if (
                    sel.endswith("tab-group[split-view-group]:not([zen-essential])")
                    and "tabs.pill_radius" not in joined_media
                    and dmap.get("border-radius") == "12px"
                ):
                    checks["SB109-01_split_default_12px_radius"] = True
                if (
                    "unified_pill" in joined_media
                    and "tab-group[split-view-group]:not([zen-essential]) > .tab-group-container > .tabbrowser-tab:not([multiselected])" in sel
                    and ":is(:hover, :active, [selected]" in sel
                    and dmap.get("background-color") == "transparent"
                    and dmap.get("box-shadow") == "none"
                ):
                    checks["SB109-03_split_child_pane_transparent"] = True
                if (
                    "unified_pill" in joined_media
                    and 'tab-group[split-view-group]:not([zen-essential]):not([hasactivetab]):not([hasactivetab="true"]):hover:not(:active)' in sel
                    and dmap.get("background-color") in (
                        "light-dark(rgba(14, 15, 16, 0.05), rgba(250, 251, 255, 0.10))",
                        "rgba(14, 15, 16, 0.05)",
                        "rgba(250, 251, 255, 0.10)",
                    )
                ):
                    checks["SB109-03_split_unified_hover_3pol"] += 1
                if (
                    "unified_pill" in joined_media
                    and 'tab-group[split-view-group]:not([zen-essential]):not([hasactivetab]):not([hasactivetab="true"]):hover:active' in sel
                    and dmap.get("background-color") in (
                        "light-dark(rgba(14, 15, 16, 0.065), rgba(250, 251, 255, 0.065))",
                        "rgba(14, 15, 16, 0.065)",
                        "rgba(250, 251, 255, 0.065)",
                    )
                ):
                    checks["SB109-03_split_unified_press_3pol"] += 1
                if (
                    "unified_pill" in joined_media
                    and "contrast_polish" not in joined_media
                    and sel.endswith('tab-group[split-view-group]:not([zen-essential]):is([hasactivetab], [hasactivetab="true"])')
                    and dmap.get("background-color") in (
                        "light-dark(rgba(255, 255, 255, 0.95), rgba(255, 255, 255, 0.16))",
                        "rgba(255, 255, 255, 0.95)",
                        "rgba(255, 255, 255, 0.16)",
                    )
                ):
                    checks["SB109-03_split_unified_active_3pol"] += 1
                if (
                    "unified_pill" in joined_media
                    and ":is(:hover, :active, [selected], [visuallyselected], [multiselected]):not(:last-child)::after" in sel
                    and dmap.get("opacity") == "1"
                ):
                    checks["SB109-03_split_active_sep_visible"] = True
                if (
                    "unified_pill" in joined_media
                    and "inactive_dim_foreground" not in joined_media
                    and 'tab-group[split-view-group]:not([zen-essential]):is([hasactivetab], [hasactivetab="true"]) .tabbrowser-tab:not([zen-glance-tab]) :is(.tab-label, .tab-text)' in sel
                    and dmap.get("color") in (
                        "light-dark(#0e0f10, #ffffff)",
                        "#0e0f10",
                        "#ffffff",
                    )
                ):
                    checks["SB109-03_split_active_labels_symmetric_3pol"] += 1

            if mwd >= 94:
                if (
                    "tab-group[split-view-group]:not([zen-essential]) > .tab-group-container > .tabbrowser-tab:not(:last-child) > .tab-stack > .tab-content > :is(.tab-close-button, .tab-reset-button)" in sel
                    and dmap.get("display") == "none"
                ):
                    checks["SB110-01_split_nonlast_close_hidden"] = True
                if (
                    sel.endswith("tab-group[split-view-group]:not([zen-essential]) > .tab-group-label-container")
                    and dmap.get("width") == "100%"
                    and dmap.get("height") == "100%"
                ):
                    checks["SB110-01_split_group_label_container_fullw"] = True
                if (
                    sel.endswith("tab-group[split-view-group]:not([zen-essential]) > .tab-group-label-container > .tab-reset-button::before")
                    and dmap.get("width") == "14px"
                    and dmap.get("background-color", "").lower() == "currentcolor"
                ):
                    checks["SB110-01_split_group_reset_mask_14px"] = True
                if (
                    'tab-group[split-view-group]:not([zen-essential]) > .tab-group-container > .tabbrowser-tab:is([multiselected], [multiselected="true"]):not([selected]):not([selected="true"]):not(:hover) > .tab-stack > .tab-background' in sel
                    and dmap.get("background-color") in (
                        "light-dark(rgba(49, 57, 251, 0.10), rgba(133, 137, 255, 0.14))",
                        "rgba(49, 57, 251, 0.10)",
                        "rgba(133, 137, 255, 0.14)",
                    )
                ):
                    checks["SB110-02_split_multiselect_ring_3pol"] += 1
                if (
                    ':not([zen-sidebar-expanded="true"]) #navigator-toolbox tab-group[split-view-group]:not([zen-essential]):is([hasactivetab], [hasactivetab="true"]) > .tab-group-container' in sel
                    and "not (-moz-pref" in joined_media
                    and dmap.get("background-color") in (
                        "light-dark(rgba(255, 255, 255, 0.95), rgba(255, 255, 255, 0.16))",
                        "rgba(255, 255, 255, 0.95)",
                        "rgba(255, 255, 255, 0.16)",
                    )
                ):
                    checks["SB110-03_narrow_rail_split_active_3pol"] += 1
                if (
                    'tab-group[split-view-group]:is([zen-essential], [zen-essential="true"]) > .tab-group-container > .tabbrowser-tab:is(:hover, :active, [selected]' in sel
                    and dmap.get("background-color") == "transparent"
                ):
                    checks["SB110-04_essential_split_child_bg_transparent"] = True
                if (
                    '.tabbrowser-tab:not([zen-essential]):not([zen-glance-tab]):not(tab-group[split-view-group] *):is([multiselected], [multiselected="true"]):not([selected]):not([selected="true"]):not(:hover) > .tab-stack > .tab-background' in sel
                    and ":not([visuallyselected])" not in sel
                    and dmap.get("background-color") in (
                        "light-dark(rgba(49, 57, 251, 0.10), rgba(133, 137, 255, 0.14))",
                        "rgba(49, 57, 251, 0.10)",
                        "rgba(133, 137, 255, 0.14)",
                    )
                ):
                    checks["SB110-05_multiselect_orphan_recovery_3pol"] += 1
                if (
                    '.tabbrowser-tab[zen-essential]:not(tab-group[split-view-group] *):not([selected]):not([selected="true"]):not([multiselected]):not([multiselected="true"]):hover:active > .tab-stack > .tab-background' in sel
                    and dmap.get("background-color") in (
                        "light-dark(rgba(255, 255, 255, 0.66), rgba(255, 255, 255, 0.17))",
                        "rgba(255, 255, 255, 0.66)",
                        "rgba(255, 255, 255, 0.17)",
                    )
                ):
                    checks["SB110-06_essential_press_3pol"] += 1
                if (
                    ":is(#tabs-newtab-button, .tabs-newtab-button, #vertical-tabs-newtab-button):active" in sel
                    and dmap.get("scale") == "1"
                    and dmap.get("transform") == "none"
                ):
                    checks["SB110-07_newtab_peek_zero_shrink"] = True
                if (
                    '#zen-folder-tabs-popup .folders-tabs-list-item:not([selected]):not([selected="true"]):not([active]):not([active="true"]):is([visuallyselected], [visuallyselected="true"]):not(:hover) > .folders-tabs-list-item-content' in sel
                    and dmap.get("background-color") == "transparent"
                ):
                    checks["SB110-08_folder_popup_orphan_guard"] = True
                if (
                    "#urlbar[open] .urlbarView-row:not([selected]):hover:active" in sel
                    and ".urlbarView-row-inner" not in sel
                    and dmap.get("background-color") in (
                        "light-dark(rgba(14, 15, 16, 0.085), rgba(255, 255, 255, 0.095))",
                        "rgba(14, 15, 16, 0.085)",
                        "rgba(255, 255, 255, 0.095)",
                    )
                ):
                    checks["SB110-09_cmdbar_row_press_3pol"] += 1
                if (
                    ".zen-current-workspace-indicator:hover:active" in sel
                    and dmap.get("background-color") in (
                        "light-dark(rgba(14, 15, 16, 0.08), rgba(255, 255, 255, 0.10))",
                        "rgba(14, 15, 16, 0.08)",
                        "rgba(255, 255, 255, 0.10)",
                    )
                ):
                    checks["SB110-10_toolbar_ws_press_3pol"] += 1

            if "#tabbrowser-tabpanels" in sl and ".browsersidebarcontainer" in sl:
                pos_v = dmap.get("position", "").lower()
                if pos_v == "absolute":
                    max_split_viewport_abs_mwd = max(max_split_viewport_abs_mwd, mwd)
                elif pos_v == "relative" and "zen-split" in sl:
                    max_split_viewport_rel_mwd = max(max_split_viewport_rel_mwd, mwd)

            if mwd >= 95:
                if (
                    "#tabbrowser-tabpanels" in sel
                    and '.browserSidebarContainer:is([is-zen-split="true"], [zen-split="true"]):not(.zen-glance-overlay)' in sel
                    and dmap.get("position") == "absolute"
                ):
                    checks["SB111-01_split_viewport_pane_abs"] += 1
                if (
                    ("::after" in sel)
                    and dmap.get("display") == "none"
                    and dmap.get("content") == "none"
                    and ("[unread]" in sel or "tab-group[split-view-group]:is([hasactivetab]" in sel)
                ):
                    checks["SB111-02_unread_and_active_split_dot_none"] += 1
                if (
                    ".tab-label-container::after" in sel
                    and "[titlechanged]" in sel
                    and dmap.get("position") == "absolute"
                    and dmap.get("width") == "5px"
                    and dmap.get("height") == "5px"
                ):
                    checks["SB111-02_outofflow_attention_dot_abs"] = True
                if (
                    ".tab-label-container::after" in sel
                    and "[titlechanged]" in sel
                    and dmap.get("background-color") in (
                        "light-dark(#3139fb, #8589ff)",
                        "#3139fb",
                        "#8589ff",
                    )
                ):
                    checks["SB111-02_attention_dot_3pol"] += 1
                if (
                    "tab-group[split-view-group]:not([zen-essential]):is([hasactivetab]" in sel
                    and ":not(:-moz-window-inactive)" in sel
                    and ":is(.tab-label, .tab-text)" in sel
                    and dmap.get("-webkit-text-fill-color") in ("currentColor", "#0e0f10", "#ffffff")
                ):
                    checks["SB111-03_active_split_text_fill_3pol"] += 1

            if "#urlbar" in sl and "#identity-icon" in sl and "#identity-icon-box" not in sl.split()[-1]:
                lsi = dmap.get("list-style-image", "")
                if "M684%20262" in lsi or "M684 262" in lsi:
                    max_cmdbar_arc_mag_mwd = max(max_cmdbar_arc_mag_mwd, mwd)
                elif "search-glass.svg" in lsi:
                    max_cmdbar_zen_searchglass_mwd = max(max_cmdbar_zen_searchglass_mwd, mwd)

            if mwd >= 96:
                if (
                    "#urlbar:not([searchmode])" in sel
                    and "#identity-icon" in sel
                    and "M684%20262" in dmap.get("list-style-image", "")
                ):
                    checks["SB112-01_cmdbar_header_arc_mag_3pol"] += 1
                if (
                    ".urlbarView-row" in sel
                    and '[type="search"]' in sel
                    and ".urlbarView-favicon" in sel
                    and "M684%20262" in dmap.get("content", "")
                ):
                    checks["SB112-01_cmdbar_search_row_arc_mag_3pol"] += 1
                if (
                    "#remoteBrowserTooltip" in sel
                    and "#aHTMLTooltip" in sel
                    and dmap.get("border-radius") == "5px"
                    and dmap.get("font-size") == "11px"
                    and dmap.get("font-weight") == "400"
                ):
                    checks["SB112-02_web_html_tooltip_5px"] = True
                if (
                    "#dynamic-shortcut-tooltip" in sel
                    and dmap.get("border-radius") == "8px"
                    and dmap.get("font-weight") == "500"
                ):
                    checks["SB112-02_chrome_nontab_tooltip_8px"] = True
                if (
                    "#ContentSelectDropdownPopup" in sel
                    and "#DateTimePickerPanel" in sel
                    and "#invalid-form-popup" in sel
                    and dmap.get("--panel-border-radius") == "initial"
                ):
                    checks["SB112-02_web_form_panels_var_reset"] = True
                if (
                    "tab-group[split-view-group]:not([zen-essential])" in sel
                    and "zen-folder:not([split-view-group])" in sel
                    and sel.endswith("> .tab-group-label-container > .tab-reset-button")
                    and "M382%20592H1817" in dmap.get("background-image", "")
                ):
                    checks["SB112-03_xul_image_reset_minus_bgimg_3pol"] += 1
                if (
                    ".tab-icon-overlay" in sel
                    and "::before" not in sel
                    and "data:image/svg+xml" in dmap.get("background-image", "")
                ):
                    checks["SB112-03_xul_image_overlay_bgimg"] += 1

            if mwd >= 97:
                if (
                    "#zen-unified-site-data-panel" in sel
                    and "#unified-extensions-view" in sel
                    and dmap.get("overflow-y") == "auto"
                    and dmap.get("scrollbar-width") == "none"
                ):
                    checks["SB113-01_sitedata_panelview_scroll_guard"] = True
                if (
                    "#zen-unified-site-data-panel" in sel
                    and '#zen-site-data-addons[overflowing="true"]' in sel
                    and dmap.get("padding") == "0px"
                    and dmap.get("gap") == "8px"
                    and "392px" in dmap.get("max-height", "")
                    and dmap.get("mask-image") == "none"
                ):
                    checks["SB113-02_sitedata_addons_zero_pad_8gap_392max"] = True
                if (
                    "#zen-unified-site-data-panel #zen-site-data-addons" in sel
                    and "#zen-site-data-new-addon-button-container" in sel
                    and sel.endswith("> *")
                    and dmap.get("height") == "32px"
                    and dmap.get("padding") == "0px"
                    and dmap.get("border-radius") == "8px"
                ):
                    checks["SB113-03_sitedata_tile_32px_8rad"] = True
                if (
                    "#zen-unified-site-data-panel #zen-site-data-addons .unified-extensions-item" in sel
                    and ".unified-extensions-item-action-button" in sel
                    and dmap.get("background-color") == "transparent"
                    and dmap.get("height") == "32px"
                ):
                    checks["SB113-04_sitedata_inner_btn_transparent"] = True
                if (
                    "#zen-unified-site-data-panel #zen-site-data-addons" in sel
                    and (
                        (".unified-extensions-item-icon" in sel and dmap.get("width") == "16px" and dmap.get("height") == "16px")
                        or ("#zen-site-data-new-addon-button" in sel and dmap.get("width") == "14px" and dmap.get("height") == "14px")
                    )
                ):
                    checks["SB113-05_sitedata_icon_16px_plus_14px"] += 1
                if (
                    sel.endswith("#zen-unified-site-data-panel #zen-site-data-footer")
                    and "border-top-color" in dmap
                ):
                    checks["SB113-06_sitedata_footer_05px_3pol"] += 1
                if (
                    ".zen-glance-overlay" in sel
                    and "#zen-glance-detached" in sel
                    and ".browserStack" not in sel
                    and dmap.get("box-shadow") == "none"
                    and dmap.get("outline") == "none"
                    and dmap.get("overflow") == "visible"
                ):
                    checks["SB113-07_glance_overlay_zero_rim"] = True
                if (
                    ".zen-glance-overlay" in sel
                    and ".browserStack" in sel
                    and "0 0 0 0.5px" in dmap.get("box-shadow", "")
                ):
                    checks["SB113-08_glance_stack_single_05px_3pol"] += 1
                if (
                    "#tabbrowser-tabpanels > .browserSidebarContainer:not(.deck-selected)" in sel
                    and ":not(.zen-glance-background)" in sel
                    and dmap.get("box-shadow") == "none"
                ):
                    checks["SB113-09_inactive_tabpanel_zero_shadow"] = True
                if (
                    '.tabbrowser-tab[zen-pinned-changed="true"]:not([zen-essential])' in sel
                    and sel.endswith(".tab-reset-pin-button::after")
                    and ":is([selected]" not in sel
                    and "rotate(-16deg)" not in dmap.get("transform", "")
                    and "background-color" in dmap
                ):
                    checks["SB113-10_pinned_changed_slash_3pol"] += 1
                if (
                    "zen-folder:not([split-view-group]):is([collapsed]" in sel
                    and ":is([has-active]" in sel
                    and sel.endswith("> .tab-group-label-container::before")
                    and dmap.get("background-color") == "transparent"
                    and dmap.get("box-shadow") == "none"
                ):
                    checks["SB113-11_collapsed_active_folder_transparent"] = True
                if (
                    "zen-folder:is(:hover, [selected], [has-active])" in sel
                    and "icon_preset" not in sel
                    and "--zen-folder-stroke" in dmap
                    and "--zen-folder-front-bgcolor" in dmap
                ):
                    checks["SB113-12_folder_icon_semantic_palette_3pol"] += 1
            if mwd >= 98:
                if (
                    "zen-folder:is(:hover, [selected], [has-active])" in sel
                    and "icon_preset" not in sel
                    and dmap.get("--zen-folder-behind-bgcolor", "").lower() == "#868cff"
                    and dmap.get("--zen-folder-front-bgcolor", "").lower() == "#1f2aff"
                    and dmap.get("--zen-folder-stroke", "").lower() == "#ffffff"
                ):
                    checks["SB114-01_folder_3d_blue_lock"] = True
                if (
                    '.tabbrowser-tab[zen-pinned-changed="true"]:not([zen-essential])' in sel
                    and ".tab-reset-pin-button::after" in sel
                    and dmap.get("content") == "none"
                    and dmap.get("display") == "none"
                ):
                    checks["SB114-02_pinned_slash_suppressed"] = True
                if (
                    "zen-workspace > arrowscrollbox" in sel
                    and "overflowing" not in sel
                    and "scrollbar-color" in dmap
                ):
                    checks["SB114-03_sidebar_scrollbar_restored_3pol"] += 1
                if (
                    "zen-workspace > arrowscrollbox[overflowing]" in sel
                    and dmap.get("width") == "100%"
                    and dmap.get("margin-inline-end") in ("0", "0px")
                ):
                    checks["SB114-04_classic_scrollbar_gutter_reset"] = True

    assert max_newtab_icon_currentcolor_mwd > max_newtab_icon_transparent_mwd, (
        f"Gate 19A FAIL: newtab .toolbarbutton-icon currentColor ({max_newtab_icon_currentcolor_mwd}x) <= transparent ({max_newtab_icon_transparent_mwd}x)!"
    )
    assert max_sep_arc_pad12_mwd > max_sep_bad_pad2_mwd, (
        f"Gate 19A FAIL: Today divider 16px/12px-inset/8px-gap ({max_sep_arc_pad12_mwd}x) <= regressed 2px-inset/20px ({max_sep_bad_pad2_mwd}x)!"
    )
    assert max_sep_hairline_05px_mwd > max_sep_hairline_1px_mwd, (
        f"Gate 19A FAIL: Today divider 0.5px hairline ({max_sep_hairline_05px_mwd}x) <= regressed 1px hairline ({max_sep_hairline_1px_mwd}x)!"
    )
    assert max_clear_icon_visible_mwd > max_clear_icon_hidden_mwd, (
        f"Gate 19A FAIL: Clear SF arrow.down 10pt Bold visible mask ({max_clear_icon_visible_mwd}x) <= display:none ({max_clear_icon_hidden_mwd}x)!"
    )
    assert max_clear_transparent_hover_mwd > max_clear_pill_hover_mwd, (
        f"Gate 19A FAIL: Clear transparent hover ({max_clear_transparent_hover_mwd}x) <= non-Arc pill hover ({max_clear_pill_hover_mwd}x)!"
    )
    assert max_urlbarview_before_none_mwd > max_urlbarview_before_line_mwd, (
        f"Gate 19A FAIL: .urlbarView::before suppression ({max_urlbarview_before_none_mwd}x) <= duplicate divider ({max_urlbarview_before_line_mwd}x)!"
    )
    assert max_split_rest_noborder_mwd > max_split_rest_border_mwd, (
        f"Gate 19A FAIL: split-view borderless resting parity ({max_split_rest_noborder_mwd}x) <= regressed resting border ({max_split_rest_border_mwd}x)!"
    )
    assert max_split_lbl_col_mwd > max_split_lbl_row_mwd, (
        f"Gate 19A FAIL: split-view .tab-label-container column axis ({max_split_lbl_col_mwd}x) <= regressed row axis ({max_split_lbl_row_mwd}x) under UA xul.css [align=start][pack=center]!"
    )
    assert max_split_viewport_abs_mwd > max_split_viewport_rel_mwd, (
        f"Gate 19A FAIL: split-view .browserSidebarContainer position:absolute ({max_split_viewport_abs_mwd}x) <= regressed position:relative ({max_split_viewport_rel_mwd}x)!"
    )
    assert max_cmdbar_arc_mag_mwd > max_cmdbar_zen_searchglass_mwd, (
        f"Gate 19A FAIL: Command Bar #identity-icon Arc U+E9CC magnifier ({max_cmdbar_arc_mag_mwd}x) <= Zen search-glass.svg ({max_cmdbar_zen_searchglass_mwd}x)!"
    )
    min_req = {
        "SB104-05_prefs_88x_splitview_unified": 2,
        "SB104-06_sharing_margin_end_rest_hover": 2,
        "SB104-07_nonnative_panel_rim_vars": 3,
        "SB105-03_nonnative_panel_arc_rim_vars": 3,
        "SB107-01_folder_labels_clip_fade": 2,
        "SB108-01_orphan_split_rest_and_sep": 2,
        "SB111-01_split_viewport_pane_abs": 2,
        "SB111-02_unread_and_active_split_dot_none": 5,
        "SB113-05_sitedata_icon_16px_plus_14px": 2,
        "SB114-03_sidebar_scrollbar_restored_3pol": 3,
    }
    failed = [
        k for k, v in checks.items()
        if (v is False if isinstance(v, bool) else v < min_req.get(k, 4))
    ]
    assert not failed, f"Gate 19A FAIL: missing >=88x SB104 rules: {failed} ({checks})"
    checks["newtab_icon_currentcolor_vs_transparent"] = f"{max_newtab_icon_currentcolor_mwd}x>{max_newtab_icon_transparent_mwd}x"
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
  const gate18b = {}, gate19b = {};
  if (window.ctrlTab) { try { void window.ctrlTab.panel; } catch (e) {} }
  const g11PopupIds = [
    "zen-folder-tabs-popup",
    "zen-integrations-panel",
    "tab-preview-panel",
    "selection-more-actions-panel",
    "chat-shortcuts-options-panel",
    "selection-shortcut-action-panel",
    "ctrlTab-panel",
    "PanelUI-zen-gradient-generator",
    "downloadsPanel",
    "appMenu-popup",
    "sidebar-tools-overflow",
    "widget-overflow",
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
        tg14.setAttribute("hasactivetab", "");
        const spT = document.createElementNS(XUL_NS, "hbox"); spT.className = "tabbrowser-tab"; spT.setAttribute("selected", "true"); spT.setAttribute("visuallyselected", "true");
        const spS = document.createElementNS(XUL_NS, "stack"); spS.className = "tab-stack";
        const spB = document.createElementNS(XUL_NS, "vbox"); spB.className = "tab-background";
        spB.style.setProperty("transition", "none", "important");
        spS.appendChild(spB); spT.appendChild(spS); tg14.appendChild(spT);
        tabsBox14.appendChild(tg14);
        try {
          for (const anim of tg14.getAnimations()) { try { anim.finish(); } catch (e) {} }
          const tgCS = getComputedStyle(tg14), bgCS = getComputedStyle(spB);
          g14.sb99_03 = { h: tgCS.height, rad: tgCS.borderTopLeftRadius, tgBg: tgCS.backgroundColor, inRad: bgCS.borderTopLeftRadius, inBg: bgCS.backgroundColor };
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
      // SB100-03 / SB104-01: .pinned-tabs-container-separator direct resting "Clear" display & [hide-separator] collapse
      const pSep15 = document.querySelector("#navigator-toolbox .pinned-tabs-container-separator");
      const pSec15 = pSep15 ? pSep15.closest(".zen-workspace-pinned-tabs-section") : null;
      const clr15 = pSep15 ? pSep15.querySelector(".zen-workspace-close-unpinned-tabs-button") : null;
      if (pSep15 && clr15) {
        const hadCanClose = clr15.hasAttribute("can-close");
        const prevCanClose = clr15.getAttribute("can-close");
        const hadHideSep = pSec15 ? pSec15.hasAttribute("hide-separator") : false;
        const prevHideSep = pSec15 ? pSec15.getAttribute("hide-separator") : null;
        const prevExp15c = root.getAttribute("zen-sidebar-expanded");
        root.setAttribute("zen-sidebar-expanded", "true");
        try {
          if (pSec15) pSec15.removeAttribute("hide-separator");
          clr15.removeAttribute("can-close");
          const noCloseRestMaxW = getComputedStyle(clr15).maxWidth;
          const noCloseRestOp = getComputedStyle(clr15).opacity;
          clr15.setAttribute("can-close", "true");
          const clrCS15 = getComputedStyle(clr15);
          const canCloseMaxW = clrCS15.maxWidth;
          const canCloseOp = clrCS15.opacity;
          const canCloseMS = clrCS15.marginInlineStart;
          const sepGap = getComputedStyle(pSep15).gap;
          const txtFill = clrCS15.webkitTextFillColor;
          const txtCol = clrCS15.color;
          let hideSepMaxW = "0px", hideSepOp = "0";
          if (pSec15) {
            pSec15.setAttribute("hide-separator", "true");
            hideSepMaxW = getComputedStyle(clr15).maxWidth;
            hideSepOp = getComputedStyle(clr15).opacity;
          }
          g15.sb100_03 = { noCloseRestMaxW, noCloseRestOp, canCloseMaxW, canCloseOp, canCloseMS, sepGap, txtFillMatchesColor: txtFill === txtCol, hideSepMaxW, hideSepOp };
        } finally {
          if (prevExp15c === null) root.removeAttribute("zen-sidebar-expanded"); else root.setAttribute("zen-sidebar-expanded", prevExp15c);
          if (pSec15) { if (hadHideSep) pSec15.setAttribute("hide-separator", prevHideSep); else pSec15.removeAttribute("hide-separator"); }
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
        const ntIco18 = document.querySelector("#navigator-toolbox :is(#tabs-newtab-button, .tabs-newtab-button, #vertical-tabs-newtab-button) .toolbarbutton-icon");
        const urlIn18 = document.getElementById("urlbar-input");
        const ntIcoCS18 = ntIco18 ? getComputedStyle(ntIco18) : null;
        g18.sb103_02 = {
          tabFs: tabLbl18 ? getComputedStyle(tabLbl18).fontSize : null,
          ntFs: ntTxt18 ? getComputedStyle(ntTxt18).fontSize : null,
          urlFs: urlIn18 ? getComputedStyle(urlIn18).fontSize : null,
          ntIcoW: ntIcoCS18 ? ntIcoCS18.width : null,
          ntIcoH: ntIcoCS18 ? ntIcoCS18.height : null,
          ntIcoMask: ntIcoCS18 ? ntIcoCS18.maskImage : null,
          ntIcoLsi: ntIcoCS18 ? ntIcoCS18.listStyleImage : null,
          ntIcoBg: ntIcoCS18 ? ntIcoCS18.backgroundColor : null,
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
          bc18.appendChild(pFb18);
          pFb18.style.setProperty("transition", "none", "important");
          pFb18.removeAttribute("hidden");
          const qCnt18 = pFb18.querySelector(".findbar-container");
          if (qCnt18) qCnt18.removeAttribute("hidden");
          try {
            void pFb18.offsetHeight;
            const fbCS18 = getComputedStyle(pFb18);
            const fbR18 = pFb18.getBoundingClientRect();
            const cntR18 = qCnt18 ? qCnt18.getBoundingClientRect() : { width: 0 };
            const qTb18 = pFb18.querySelector(".findbar-textbox");
            const qCls18 = pFb18.querySelector(".findbar-closebutton");
            const tbR18 = qTb18 ? qTb18.getBoundingClientRect() : { right: 0 };
            const clsR18 = qCls18 ? qCls18.getBoundingClientRect() : { left: 0 };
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
        const row18 = document.createElementNS(HTML_NS, "div"); row18.className = "urlbarView-row"; row18.setAttribute("type", "switchtab"); row18.setAttribute("has-action", "");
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
          const afCS18 = getComputedStyle(act18, "::after");
          g18.sb103_04 = {
            actH: aCS18.height,
            actRad: aCS18.borderTopLeftRadius,
            actBdrW: aCS18.borderTopWidth,
            sepDisp: getComputedStyle(sep18).display,
            actBg: aCS18.backgroundColor,
            afterW: afCS18.width,
            afterH: afCS18.height,
            afterRad: afCS18.borderTopLeftRadius,
            afterBg: afCS18.backgroundColor,
            afterBgImg: afCS18.backgroundImage,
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

      // Gate 19B: Live systemic mask-ink audit, plumb-line alignment, CommandBar Switch-to-Tab right-edge & 72% nowrap, chevron/split/findbar checks
      const g19 = { maskInkCollisions: [] };
      const prevExp19 = root.getAttribute("zen-sidebar-expanded");
      root.setAttribute("zen-sidebar-expanded", "true");
      try {
        const scanNodes = document.querySelectorAll("#navigator-toolbox *, #zen-appcontent-wrapper *");
        for (const el of scanNodes) {
          const cs19 = getComputedStyle(el);
          if (cs19.display === "none" || cs19.visibility === "hidden" || parseFloat(cs19.opacity) === 0) continue;
          const r19 = el.getBoundingClientRect();
          if (r19.width <= 0.5 || r19.height <= 0.5) continue;
          if (cs19.maskImage && cs19.maskImage.startsWith("url(")) {
            if (cs19.backgroundColor === "rgba(0, 0, 0, 0)" && cs19.backgroundImage === "none" && (!cs19.listStyleImage || cs19.listStyleImage === "none")) {
              g19.maskInkCollisions.push((el.id ? "#" + el.id : el.tagName) + "." + [...el.classList].join("."));
            }
          }
          for (const ps of ["::before", "::after"]) {
            const pcs = getComputedStyle(el, ps);
            if (!pcs || pcs.content === "none" || pcs.content === "normal" || pcs.display === "none" || pcs.visibility === "hidden" || parseFloat(pcs.opacity) === 0) continue;
            if (pcs.maskImage && pcs.maskImage.startsWith("url(")) {
              if (pcs.backgroundColor === "rgba(0, 0, 0, 0)" && pcs.backgroundImage === "none") {
                g19.maskInkCollisions.push((el.id ? "#" + el.id : el.tagName) + "." + [...el.classList].join(".") + ps);
              }
            }
          }
        }
        // New Tab vs Unpinned Top-Level Tab icon & label x-plumb-line alignment
        const ws19 = document.querySelector("zen-workspace[active]") || document.querySelector("zen-workspace");
        const ntBtn19 = [...(ws19 || document).querySelectorAll(":is(#tabs-newtab-button, .tabs-newtab-button, #vertical-tabs-newtab-button)")].find(b => b.getBoundingClientRect().width > 40);
        let tab19 = [...(ws19 || document).querySelectorAll(".tabbrowser-tab:not([zen-essential]):not([zen-glance-tab]):not([zen-pinned-changed='true'])")].find(t => !t.closest("zen-folder") && !t.closest("tab-group[split-view-group]") && t.getBoundingClientRect().width > 40);
        let tmpTab19 = false;
        if (!tab19 && ntBtn19 && ntBtn19.parentNode) {
          tab19 = document.createElementNS(XUL_NS, "tab");
          tab19.className = "tabbrowser-tab";
          const st19 = document.createElementNS(XUL_NS, "stack"); st19.className = "tab-stack";
          const bg19 = document.createElementNS(XUL_NS, "hbox"); bg19.className = "tab-background";
          const ct19 = document.createElementNS(XUL_NS, "hbox"); ct19.className = "tab-content";
          const is19 = document.createElementNS(XUL_NS, "stack"); is19.className = "tab-icon-stack";
          const lc19 = document.createElementNS(XUL_NS, "hbox"); lc19.className = "tab-label-container";
          const lb19 = document.createElementNS(XUL_NS, "label"); lb19.className = "tab-text tab-label"; lb19.textContent = "Plumb Test";
          lc19.appendChild(lb19); ct19.append(is19, lc19); st19.append(bg19, ct19); tab19.appendChild(st19);
          ntBtn19.parentNode.insertBefore(tab19, ntBtn19);
          tmpTab19 = true;
        }
        try {
          if (ntBtn19 && tab19) {
            const ntIcoR = ntBtn19.querySelector(".toolbarbutton-icon").getBoundingClientRect();
            const ntTxtR = ntBtn19.querySelector(".toolbarbutton-text").getBoundingClientRect();
            const tbIcoEl = tab19.querySelector(".tab-icon-stack") || tab19.querySelector(".tab-icon-image");
            const tbLblEl = tab19.querySelector(".tab-label-container") || tab19.querySelector(".tab-label");
            const tbIcoR = tbIcoEl.getBoundingClientRect();
            const tbLblR = tbLblEl.getBoundingClientRect();
            g19.plumbLine = {
              ntIcoW: Math.round(ntIcoR.width),
              ntIcoH: Math.round(ntIcoR.height),
              dxIcon: +(ntIcoR.left - tbIcoR.left).toFixed(2),
              dxText: +(ntTxtR.left - tbLblR.left).toFixed(2),
            };
          }
          // Today Section Divider & [v Clear] 1:1 Native Arc.app 1.178.2 geometric & interactive parity (SB106)
          const ntb19 = document.getElementById("navigator-toolbox");
          const pSec19 = (ws19 || document).querySelector(".zen-workspace-pinned-tabs-section");
          const pSep19 = pSec19 ? pSec19.querySelector(".pinned-tabs-container-separator") : null;
          const pLine19 = pSep19 ? pSep19.querySelector("toolbarseparator") : null;
          const pBtn19 = pSep19 ? pSep19.querySelector(".zen-workspace-close-unpinned-tabs-button") : null;
          const pIco19 = pBtn19 ? pBtn19.querySelector(".toolbarbutton-icon") : null;
          const pTxt19 = pBtn19 ? pBtn19.querySelector(".toolbarbutton-text") : null;
          if (ntb19 && tab19 && pSec19 && pSep19 && pLine19 && pBtn19 && pIco19 && pTxt19) {
            const hadHS19 = pSec19.hasAttribute("hide-separator");
            const prevHS19 = pSec19.getAttribute("hide-separator");
            const hadCol19 = ws19 && ws19.hasAttribute("collapsedpinnedtabs");
            pSec19.removeAttribute("hide-separator");
            if (ws19) ws19.removeAttribute("collapsedpinnedtabs");
            const flushClearAnims = () => {
              if (pBtn19.getAnimations) pBtn19.getAnimations({ subtree: true }).forEach(a => a.finish());
            };
            try {
              flushClearAnims();
              const ntbR19 = ntb19.getBoundingClientRect();
              const tbIcoR19 = (tab19.querySelector(".tab-icon-stack") || tab19.querySelector(".tab-icon-image")).getBoundingClientRect();
              const sepR19 = pSep19.getBoundingClientRect();
              const lineR19 = pLine19.getBoundingClientRect();
              const btnR19 = pBtn19.getBoundingClientRect();
              const icoR19 = pIco19.getBoundingClientRect();
              const txtR19 = pTxt19.getBoundingClientRect();
              const lineCS19 = getComputedStyle(pLine19);
              const btnCS19 = getComputedStyle(pBtn19);
              const icoCS19 = getComputedStyle(pIco19);
              const txtCS19 = getComputedStyle(pTxt19);
              const lineCy19 = (lineR19.top + lineR19.bottom) / 2;
              const icoCy19 = (icoR19.top + icoR19.bottom) / 2;
              const txtCy19 = (txtR19.top + txtR19.bottom) / 2;

              const restCol19 = btnCS19.color;
              const restBg19 = btnCS19.backgroundColor;
              const restIcoBg19 = icoCS19.backgroundColor;
              const restIcoMask19 = icoCS19.maskImage;

              InspectorUtils.addPseudoClassLock(pBtn19, ":hover");
              flushClearAnims();
              const hovCS19 = getComputedStyle(pBtn19);
              const hovCol19 = hovCS19.color;
              const hovBg19 = hovCS19.backgroundColor;

              InspectorUtils.addPseudoClassLock(pBtn19, ":active");
              flushClearAnims();
              const actCS19 = getComputedStyle(pBtn19);
              const actCol19 = actCS19.color;
              const actBg19 = actCS19.backgroundColor;
              const actIcoTf19 = getComputedStyle(pIco19).transform;
              const actTxtTf19 = getComputedStyle(pTxt19).transform;
              InspectorUtils.clearPseudoClassLocks(pBtn19);
              flushClearAnims();

              root.removeAttribute("zen-sidebar-expanded");
              const cSepR19 = pSep19.getBoundingClientRect();
              const cLineR19 = pLine19.getBoundingClientRect();
              const collapsedBtnW19 = Math.round(pBtn19.getBoundingClientRect().width);
              const collapsedIcoDisp19 = getComputedStyle(pIco19).display;
              const collapsedLineDx19 = +(((cLineR19.left + cLineR19.right) / 2) - ((cSepR19.left + cSepR19.right) / 2)).toFixed(2);
              const collapsedLineH19 = +cLineR19.height.toFixed(2);
              const collapsedLineBg19 = getComputedStyle(pLine19).backgroundColor;
              root.setAttribute("zen-sidebar-expanded", "true");

              g19.todayDivider = {
                dxLeftPlumb: +(lineR19.left - tbIcoR19.left).toFixed(2),
                rightInset: +(ntbR19.right - btnR19.right).toFixed(2),
                sepH: +sepR19.height.toFixed(2),
                lineH: +lineR19.height.toFixed(2),
                lineBg: lineCS19.backgroundColor,
                divToBtnGap: +(btnR19.left - lineR19.right).toFixed(2),
                icoW: +icoR19.width.toFixed(2),
                icoH: +icoR19.height.toFixed(2),
                icoToTxtGap: +(txtR19.left - icoR19.right).toFixed(2),
                dyIcoVsLine: +(icoCy19 - lineCy19).toFixed(2),
                dyTxtVsLine: +(txtCy19 - lineCy19).toFixed(2),
                fs: txtCS19.fontSize,
                fw: txtCS19.fontWeight,
                lh: txtCS19.lineHeight,
                restCol: restCol19,
                restBg: restBg19,
                restIcoBgMatchesCol: restIcoBg19 === restCol19,
                hasArrowMask: restIcoMask19.startsWith("url("),
                hovCol: hovCol19,
                hovBg: hovBg19,
                actCol: actCol19,
                actBg: actBg19,
                actIcoTf: actIcoTf19,
                actTxtTf: actTxtTf19,
                collapsedBtnW: collapsedBtnW19,
                collapsedIcoDisp: collapsedIcoDisp19,
                collapsedLineDx: collapsedLineDx19,
                collapsedLineH: collapsedLineH19,
                collapsedLineBg: collapsedLineBg19,
              };
            } finally {
              InspectorUtils.clearPseudoClassLocks(pBtn19);
              flushClearAnims();
              root.setAttribute("zen-sidebar-expanded", "true");
              if (hadHS19) pSec19.setAttribute("hide-separator", prevHS19); else pSec19.removeAttribute("hide-separator");
              if (hadCol19 && ws19) ws19.setAttribute("collapsedpinnedtabs", "");
            }
          }
        } finally {
          if (tmpTab19 && tab19) tab19.remove();
        }
        // Workspace chevron 0px ghost box
        const chv19 = document.querySelector("#navigator-toolbox .zen-current-workspace-indicator-chevron");
        g19.wsChevron = chv19 ? { disp: getComputedStyle(chv19).display, w: Math.round(chv19.getBoundingClientRect().width) } : { disp: "none", w: 0 };

        // Command Bar: Switch-to-Tab right-edge vs selected URL row right-edge + 72% nowrap budget
        if (ub18 && ubRes18) {
          const hadOpen19 = ub18.hasAttribute("open");
          const prevFloat19 = ub18.getAttribute("zen-floating-urlbar");
          const prevTyp19 = ub18.getAttribute("usertyping");
          const prevNoRes19 = ub18.getAttribute("noresults");
          const ubView19 = ub18.querySelector(".urlbarView");
          const prevViewHid19 = ubView19 ? ubView19.getAttribute("hidden") : null;
          ub18.setAttribute("open", "true");
          ub18.setAttribute("zen-floating-urlbar", "true");
          ub18.setAttribute("usertyping", "");
          ub18.removeAttribute("noresults");
          if (ubView19) { ubView19.hidden = false; ubView19.removeAttribute("hidden"); }
          const rSel = document.createElementNS(HTML_NS, "div"); rSel.className = "urlbarView-row"; rSel.setAttribute("type", "bookmark"); rSel.setAttribute("selected", "");
          const riSel = document.createElementNS(HTML_NS, "span"); riSel.className = "urlbarView-row-inner"; riSel.setAttribute("selected", "");
          const nwSel = document.createElementNS(HTML_NS, "span"); nwSel.className = "urlbarView-no-wrap";
          const tiSel = document.createElementNS(HTML_NS, "span"); tiSel.className = "urlbarView-title"; tiSel.textContent = "Very Long Command Bar Result Title ".repeat(6);
          const spSel = document.createElementNS(HTML_NS, "span"); spSel.className = "urlbarView-title-separator";
          const urSel = document.createElementNS(HTML_NS, "span"); urSel.className = "urlbarView-url"; urSel.textContent = "https://bilibili.com/video/BV11cE46wENu/?p=12";
          nwSel.append(tiSel, spSel); riSel.append(nwSel, urSel); rSel.appendChild(riSel);

          const rSw = document.createElementNS(HTML_NS, "div"); rSw.className = "urlbarView-row"; rSw.setAttribute("type", "switchtab"); rSw.setAttribute("has-action", "");
          const riSw = document.createElementNS(HTML_NS, "span"); riSw.className = "urlbarView-row-inner";
          const nwSw = document.createElementNS(HTML_NS, "span"); nwSw.className = "urlbarView-no-wrap";
          const tiSw = document.createElementNS(HTML_NS, "span"); tiSw.className = "urlbarView-title"; tiSw.textContent = "Paranata";
          const spSw = document.createElementNS(HTML_NS, "span"); spSw.className = "urlbarView-title-separator";
          const acSw = document.createElementNS(HTML_NS, "span"); acSw.className = "urlbarView-action"; acSw.textContent = "Switch to Tab";
          nwSw.append(tiSw, spSw); riSw.append(nwSw, acSw); rSw.appendChild(riSw);

          ubRes18.append(rSel, rSw);
          try {
            const riSelR = riSel.getBoundingClientRect();
            const riSelPadE = parseFloat(getComputedStyle(riSel).paddingInlineEnd) || 0;
            const selKeycapRight = riSelR.right - riSelPadE;
            const acSwR = acSw.getBoundingClientRect();
            const acSwPadE = parseFloat(getComputedStyle(acSw).paddingInlineEnd) || 0;
            const acSwAfME = parseFloat(getComputedStyle(acSw, "::after").marginInlineEnd) || 0;
            const swKeycapRight = acSwR.right - acSwPadE - acSwAfME;
            const nwCS = getComputedStyle(nwSel);
            const urR = urSel.getBoundingClientRect();
            g19.commandBar = {
              dxKeycapRight: +(swKeycapRight - selKeycapRight).toFixed(2),
              actPadE: getComputedStyle(acSw).paddingInlineEnd,
              afterMarginE: getComputedStyle(acSw, "::after").marginInlineEnd,
              nowrapMaxW: nwCS.maxWidth,
              urlVisibleW: Math.round(urR.width),
            };
          } finally {
            rSel.remove();
            rSw.remove();
            if (!hadOpen19) ub18.removeAttribute("open");
            if (prevFloat19 === null) ub18.removeAttribute("zen-floating-urlbar"); else ub18.setAttribute("zen-floating-urlbar", prevFloat19);
            if (prevTyp19 === null) ub18.removeAttribute("usertyping"); else ub18.setAttribute("usertyping", prevTyp19);
            if (prevNoRes19 !== null) ub18.setAttribute("noresults", prevNoRes19);
            if (ubView19) {
              if (prevViewHid19 === null) ubView19.removeAttribute("hidden"); else ubView19.setAttribute("hidden", prevViewHid19);
            }
          }
        }

        // Split-view checked button pill & Findbar disabled button contrast
        if (sva18) {
          const svBtn = document.createElementNS(XUL_NS, "toolbarbutton");
          svBtn.setAttribute("checked", "true");
          sva18.appendChild(svBtn);
          try {
            g19.splitActiveBg = getComputedStyle(svBtn).backgroundColor;
          } finally {
            svBtn.remove();
          }
        }
        const bc19 = (window.gBrowser && gBrowser.selectedBrowser && gBrowser.selectedBrowser.closest(".browserContainer")) || document.querySelector("#tabbrowser-tabpanels .browserContainer");
        if (bc19) {
          let fb19 = bc19.querySelector("findbar");
          let tmpFb19 = false;
          if (!fb19) {
            fb19 = document.createElementNS(XUL_NS, "findbar");
            bc19.appendChild(fb19);
            tmpFb19 = true;
          }
          const disBtn = document.createElementNS(XUL_NS, "toolbarbutton");
          disBtn.className = "findbar-find-next tabbable";
          disBtn.setAttribute("disabled", "true");
          fb19.appendChild(disBtn);
          try {
            g19.findbarDisabledColor = getComputedStyle(disBtn).color;
          } finally {
            disBtn.remove();
            if (tmpFb19) fb19.remove();
          }
        }

        // Tab hover right-edge de-occlusion & Workspace header hover de-occlusion & Popup 0.5px subtle rim checks
        const hTab19 = [...(ws19 || document).querySelectorAll(".tabbrowser-tab:not([zen-essential]):not([zen-glance-tab]):not([soundplaying]):not([muted]):not([activemedia-blocked]):not([pictureinpicture]):not([sharing]):not([glance-id])")].find(t => !t.closest("zen-folder") && !t.closest("tab-group[split-view-group]") && t.getBoundingClientRect().width > 40);
        if (hTab19) {
          const hLc = hTab19.querySelector(".tab-label-container");
          const hLb = hTab19.querySelector(".tab-label");
          const hCl = hTab19.querySelector(".tab-close-button");
          const prevTxt = hLb ? hLb.textContent : null;
          if (hLb) hLb.textContent = "Hover Right Edge Full Width No Double Reservation Check 1234567890";
          InspectorUtils.addPseudoClassLock(hTab19, ":hover");
          try {
            void hTab19.offsetWidth;
            const lcCS = getComputedStyle(hLc);
            const lcR = hLc.getBoundingClientRect();
            const lbR = hLb.getBoundingClientRect();
            const clR = hCl ? hCl.getBoundingClientRect() : null;
            g19.tabHover = {
              padE: lcCS.paddingInlineEnd,
              marE: lcCS.marginInlineEnd,
              lblToContainerRightGap: +(lcR.right - lbR.right).toFixed(2),
              closeGap: clR && clR.width > 0 ? +(clR.left - lcR.right).toFixed(2) : 2.0,
            };
          } finally {
            InspectorUtils.removePseudoClassLock(hTab19, ":hover");
            if (hLb && prevTxt !== null) hLb.textContent = prevTxt;
          }
        }
        const wsInd19 = document.querySelector("#navigator-toolbox .zen-current-workspace-indicator");
        if (wsInd19) {
          InspectorUtils.addPseudoClassLock(wsInd19, ":hover");
          try {
            const wsNm19 = wsInd19.querySelector(".zen-current-workspace-indicator-name");
            g19.wsHover = {
              padE: getComputedStyle(wsInd19).paddingInlineEnd,
              nmMask: wsNm19 ? getComputedStyle(wsNm19).maskImage : "none",
            };
          } finally {
            InspectorUtils.removePseudoClassLock(wsInd19, ":hover");
          }
        }
        const wsMore19 = document.getElementById("zenWorkspaceMoreActions") || document.getElementById("tabContextMenu");
        const appPop19 = document.getElementById("appMenu-popup");
        const siteData19 = document.getElementById("zen-unified-site-data-panel");
        const sbOvf19 = document.getElementById("sidebar-tools-overflow");
        const ctrlPop19 = document.getElementById("ctrlTab-panel");
        const selMore19 = document.getElementById("selection-more-actions-panel");
        const ubMenu19 = document.querySelector(".urlbarView-result-menu") || document.querySelector("panel-list:not(panel panel-list)");
        const innerPl19 = document.getElementById("searchmode-switcher-panel-list-urlbar") || document.querySelector("panel panel-list");
        const autoComp19 = document.getElementById("PopupAutoComplete");
        const brightPopupLeaks = [];
        for (const pel of document.querySelectorAll("panel, menupopup, panel-list")) {
          if (pel.id === "ContentSelectDropdownPopup" || (pel.id && pel.id.startsWith("ContentSelectDropdown")) || pel.closest("#main-menubar")) continue;
          const hcs = getComputedStyle(pel);
          const checkRim = (wStr, colStr, label) => {
            const w = parseFloat(wStr) || 0;
            if (w <= 0) return;
            const m = colStr && colStr.match(/rgba?\\(\\s*(\\d+)\\s*,\\s*(\\d+)\\s*,\\s*(\\d+)(?:\\s*,\\s*([0-9.]+))?\\s*\\)/);
            if (!m) return;
            const a = m[4] === undefined ? 1.0 : parseFloat(m[4]);
            if (a > 0.065) {
              brightPopupLeaks.push(label + ":" + wStr + " " + colStr);
            }
          };
          checkRim(hcs.borderTopWidth, hcs.borderTopColor, (pel.tagName + "#" + (pel.id || pel.className)).slice(0, 55) + "[host]");
          const part = pel.shadowRoot && pel.shadowRoot.querySelector('[part="content"]');
          if (part) {
            const pcs = getComputedStyle(part);
            checkRim(pcs.borderTopWidth, pcs.borderTopColor, (pel.tagName + "#" + (pel.id || pel.className)).slice(0, 55) + "[part]");
          }
        }
        g19.popupRim = {
          moreBdrW: wsMore19 ? getComputedStyle(wsMore19).borderTopWidth : null,
          moreBdrCol: wsMore19 ? getComputedStyle(wsMore19).borderTopColor : null,
          moreRad: wsMore19 ? getComputedStyle(wsMore19).borderTopLeftRadius : null,
          moreOutlineStyle: wsMore19 ? getComputedStyle(wsMore19).outlineStyle : null,
          appBdrW: appPop19 ? getComputedStyle(appPop19).borderTopWidth : null,
          siteDataBdrW: siteData19 ? getComputedStyle(siteData19).borderTopWidth : null,
          sbOvfBdrW: sbOvf19 ? getComputedStyle(sbOvf19).borderTopWidth : null,
          ctrlPanelBdrVar: ctrlPop19 ? getComputedStyle(ctrlPop19).getPropertyValue("--panel-border-color").trim() : null,
          selMoreHostBg: selMore19 ? getComputedStyle(selMore19).backgroundColor : null,
          selMoreBdrVar: selMore19 ? getComputedStyle(selMore19).getPropertyValue("--panel-border-color").trim() : null,
          ubMenuBdrW: ubMenu19 ? getComputedStyle(ubMenu19).borderTopWidth : null,
          ubMenuBdrCol: ubMenu19 ? getComputedStyle(ubMenu19).borderTopColor : null,
          innerPlBdrW: innerPl19 ? getComputedStyle(innerPl19).borderTopWidth : null,
          autoCompBdrVar: autoComp19 ? getComputedStyle(autoComp19).getPropertyValue("--panel-border-color").trim() : null,
          brightPopupLeaks,
        };

        // SB107-01 live 3-polarity Folder Preview Popup check
        const fp19 = document.getElementById("zen-folder-tabs-popup");
        if (fp19) {
          const fpHdr = fp19.querySelector(".tabs-list-header");
          const fpLst = document.getElementById("zen-folder-tabs-list");
          const fpSBox = fp19.querySelector(".zen-folder-tabs-list-scrollbox");
          const savedFpHTML = fpLst ? fpLst.innerHTML : "";
          try {
            if (fpLst) {
              fpLst.textContent = "";
              const fItem = document.createElementNS(HTML_NS, "div");
              fItem.className = "folders-tabs-list-item";
              const fCont = document.createElementNS(HTML_NS, "div");
              fCont.className = "folders-tabs-list-item-content";
              const fIco = document.createElementNS(HTML_NS, "img");
              fIco.className = "folders-tabs-list-item-icon";
              fIco.src = "chrome://branding/content/icon32.png";
              const fLbls = document.createElementNS(HTML_NS, "div");
              fLbls.className = "folders-tabs-list-item-labels";
              const fL1 = document.createElementNS(HTML_NS, "div");
              fL1.className = "folders-tabs-list-item-label";
              fL1.textContent = "Long Folder Project Title Example";
              const fL2 = document.createElementNS(HTML_NS, "div");
              fL2.className = "tab-list-item-secondary-label";
              fL2.textContent = "20 days ago - AI";
              fLbls.append(fL1, fL2);
              fCont.append(fIco, fLbls);
              fItem.appendChild(fCont);
              fpLst.appendChild(fItem);

              const hdrCS19 = fpHdr ? getComputedStyle(fpHdr) : null;
              const hdrAft19 = fpHdr ? getComputedStyle(fpHdr, "::after") : null;
              const restItemBg = getComputedStyle(fCont).backgroundColor;
              InspectorUtils.addPseudoClassLock(fItem, ":hover");
              fCont.getAnimations({ subtree: true }).forEach(a => a.finish());
              const hovItemBg = getComputedStyle(fCont).backgroundColor;
              InspectorUtils.addPseudoClassLock(fItem, ":active");
              fCont.getAnimations({ subtree: true }).forEach(a => a.finish());
              const actItemBg = getComputedStyle(fCont).backgroundColor;
              InspectorUtils.clearPseudoClassLocks(fItem);
              fItem.setAttribute("selected", "true");
              fCont.getAnimations({ subtree: true }).forEach(a => a.finish());
              const selItemBg = getComputedStyle(fCont).backgroundColor;
              fItem.removeAttribute("selected");

              g19.folderPopup = {
                hdrAfterContent: hdrAft19 ? hdrAft19.content : null,
                hdrAfterDisp: hdrAft19 ? hdrAft19.display : null,
                hdrBdrW: hdrCS19 ? hdrCS19.borderBottomWidth : null,
                hdrBdrCol: hdrCS19 ? hdrCS19.borderBottomColor : null,
                hdrPadLeft: hdrCS19 ? hdrCS19.paddingLeft : null,
                hdrGap: hdrCS19 ? hdrCS19.gap : null,
                lstPadLeft: getComputedStyle(fpLst).paddingLeft,
                itemPadLeft: getComputedStyle(fCont).paddingLeft,
                itemGap: getComputedStyle(fCont).gap,
                restItemBg,
                hovItemBg,
                actItemBg,
                selItemBg,
                l1To: getComputedStyle(fL1).textOverflow,
                l1Mask: getComputedStyle(fL1).maskImage,
                l2To: getComputedStyle(fL2).textOverflow,
                l2Mask: getComputedStyle(fL2).maskImage,
                lstOvfY: getComputedStyle(fpLst).overflowY,
                sBoxPadB: fpSBox ? getComputedStyle(fpSBox).paddingBottom : null,
              };
            }
          } finally {
            if (fpLst) fpLst.innerHTML = savedFpHTML;
          }
        }

        // SB107-02 live 3-polarity Command Bar single 0.5px top divider check
        const ub19 = document.getElementById("urlbar");
        const ubv19 = ub19 ? ub19.querySelector(".urlbarView") : null;
        if (ub19 && ubv19) {
          const pOpen = ub19.getAttribute("open");
          const pFloat = ub19.getAttribute("zen-floating-urlbar");
          const pTyp = ub19.getAttribute("usertyping");
          const pNoR = ub19.getAttribute("noresults");
          try {
            ub19.setAttribute("open", "true");
            ub19.setAttribute("zen-floating-urlbar", "true");
            ub19.setAttribute("usertyping", "");
            ub19.removeAttribute("noresults");
            const uvCS = getComputedStyle(ubv19);
            const uvBef = getComputedStyle(ubv19, "::before");
            const uvInn = ubv19.querySelector(".urlbarView-body-inner");
            const uvRes = ubv19.querySelector(".urlbarView-results");
            g19.cmdBarDivider = {
              bdrTopW: uvCS.borderTopWidth,
              bdrTopCol: uvCS.borderTopColor,
              pad: uvCS.padding,
              befContent: uvBef.content,
              befDisp: uvBef.display,
              innBdrW: uvInn ? getComputedStyle(uvInn).borderTopWidth : "0px",
              resBdrW: uvRes ? getComputedStyle(uvRes).borderTopWidth : "0px",
            };
          } finally {
            if (pOpen === null) ub19.removeAttribute("open"); else ub19.setAttribute("open", pOpen);
            if (pFloat === null) ub19.removeAttribute("zen-floating-urlbar"); else ub19.setAttribute("zen-floating-urlbar", pFloat);
            if (pTyp === null) ub19.removeAttribute("usertyping"); else ub19.setAttribute("usertyping", pTyp);
            if (pNoR !== null) ub19.setAttribute("noresults", pNoR);
          }
        }

        // SB107-03 live 3-polarity Split-View borderless resting parity, 0.00pt vertical center & folder indentation
        const sec19 = (ws19 && (ws19.querySelector(".zen-workspace-normal-tabs-section") || ws19.querySelector(".zen-workspace-pinned-tabs-section"))) || ws19;
        const baseTab19 = tab19 || (ws19 && [...ws19.querySelectorAll(".tabbrowser-tab:not([zen-essential]):not([zen-glance-tab])")].find(t => t.getBoundingClientRect().width > 40));
        if (sec19 && baseTab19) {
          const rootIcoX = baseTab19.querySelector(".tab-icon-stack").getBoundingClientRect().x;
          const makeSafeTab19 = txt => {
            const p = document.createElementNS(XUL_NS, "hbox");
            p.className = "tabbrowser-tab";
            const st = document.createElementNS(XUL_NS, "stack");
            st.className = "tab-stack";
            const bg = document.createElementNS(XUL_NS, "vbox");
            bg.className = "tab-background";
            bg.style.setProperty("transition", "none", "important");
            const ct = document.createElementNS(XUL_NS, "hbox");
            ct.className = "tab-content";
            const ic = document.createElementNS(XUL_NS, "stack");
            ic.className = "tab-icon-stack";
            const im = document.createElementNS(XUL_NS, "image");
            im.className = "tab-icon-image";
            ic.appendChild(im);
            const lc = document.createElementNS(XUL_NS, "vbox");
            lc.className = "tab-label-container";
            lc.setAttribute("align", "start");
            lc.setAttribute("pack", "center");
            const lb = document.createElementNS(XUL_NS, "label");
            lb.className = "tab-text tab-label";
            lb.textContent = txt;
            const subLb = document.createElementNS(XUL_NS, "label");
            subLb.className = "zen-tab-sublabel";
            subLb.textContent = "Back to pinned url";
            lc.append(lb, subLb);
            const clsB = document.createElementNS(XUL_NS, "box");
            clsB.className = "tab-close-button close-icon";
            ct.append(ic, lc, clsB);
            st.append(bg, ct);
            p.appendChild(st);
            return p;
          };
          const measureSplit19 = parentNode => {
            const tgS = document.createElementNS(HTML_NS, "tab-group");
            tgS.setAttribute("split-view-group", "true");
            const lblC = document.createElementNS(XUL_NS, "vbox");
            lblC.className = "tab-group-label-container";
            const lblEl = document.createElementNS(XUL_NS, "label");
            lblEl.className = "tab-group-label";
            const rstEl = document.createElementNS(XUL_NS, "image");
            rstEl.className = "tab-reset-button reset-icon";
            lblC.append(lblEl, rstEl);
            const tgcS = document.createElementNS(HTML_NS, "div");
            tgcS.className = "tab-group-container";
            const gStart = document.createElementNS(HTML_NS, "div");
            gStart.className = "zen-tab-group-start";
            const p1 = makeSafeTab19("00");
            const p2 = makeSafeTab19("01");
            tgcS.append(gStart, p1, p2);
            tgS.append(lblC, tgcS);
            parentNode.appendChild(tgS);
            try {
              const tgb = tgS.getBoundingClientRect();
              const tgcy = tgb.y + tgb.height / 2;
              const p1b = p1.getBoundingClientRect();
              const p2b = p2.getBoundingClientRect();
              const i1b = p1.querySelector(".tab-icon-stack").getBoundingClientRect();
              const i2b = p2.querySelector(".tab-icon-stack").getBoundingClientRect();
              const l1b = p1.querySelector(".tab-label-container").getBoundingClientRect();
              const innerL1b = p1.querySelector(".tab-label").getBoundingClientRect();
              const innerL2b = p2.querySelector(".tab-label").getBoundingClientRect();
              const tgCS = getComputedStyle(tgS);
              const restBg = tgCS.backgroundColor;
              const bdrW = tgCS.borderTopWidth;
              const shd = tgCS.boxShadow;
              const rowRad = tgCS.borderTopLeftRadius;
              const ca = getComputedStyle(p1, "::after");
              const sepW = ca.width;
              const sepH = ca.height;
              const sepBg = ca.backgroundColor;
              const bg1 = p1.querySelector(".tab-background");
              const bg2 = p2.querySelector(".tab-background");
              const lb1El = p1.querySelector(".tab-label");
              const lb2El = p2.querySelector(".tab-label");
              const finishSplitAnims = () => {
                for (const el of [tgS, tgcS, bg1, bg2]) {
                  for (const anim of el.getAnimations()) { try { anim.finish(); } catch (e) {} }
                }
              };

              InspectorUtils.addPseudoClassLock(tgS, ":hover");
              InspectorUtils.addPseudoClassLock(p1, ":hover");
              finishSplitAnims();
              const rowHovBg = getComputedStyle(tgS).backgroundColor;
              const paneHovBg = getComputedStyle(bg1).backgroundColor;
              const hovSepOp = getComputedStyle(p1, "::after").opacity;

              InspectorUtils.addPseudoClassLock(tgS, ":active");
              InspectorUtils.addPseudoClassLock(p1, ":active");
              finishSplitAnims();
              const rowPressBg = getComputedStyle(tgS).backgroundColor;
              const panePressScale = getComputedStyle(p1).scale;
              InspectorUtils.clearPseudoClassLocks(p1);
              InspectorUtils.clearPseudoClassLocks(tgS);
              finishSplitAnims();

              p1.setAttribute("visuallyselected", "true");
              finishSplitAnims();
              const orphanRowBg = getComputedStyle(tgS).backgroundColor;
              const orphanSplitBg = getComputedStyle(bg1).backgroundColor;
              const orphanSplitSepOp = getComputedStyle(p1, "::after").opacity;
              p1.removeAttribute("visuallyselected");

              tgS.setAttribute("hasactivetab", "");
              p1.setAttribute("selected", "true");
              p1.setAttribute("visuallyselected", "true");
              finishSplitAnims();
              const selRowBg = getComputedStyle(tgS).backgroundColor;
              const selPane1Bg = getComputedStyle(bg1).backgroundColor;
              const selPane2Bg = getComputedStyle(bg2).backgroundColor;
              const selSepOp = getComputedStyle(p1, "::after").opacity;
              const selLbl1Col = getComputedStyle(lb1El).color;
              const selLbl2Col = getComputedStyle(lb2El).color;
              const selLbl1Fill = getComputedStyle(lb1El).webkitTextFillColor;
              const selLbl2Fill = getComputedStyle(lb2El).webkitTextFillColor;
              const selLbl1Fw = getComputedStyle(lb1El).fontWeight;
              const selLbl2Fw = getComputedStyle(lb2El).fontWeight;

              // SB111-02 & SB111-03: Secondary active split pane with [unread] + [pending] must never show purple dot, shift label, or dim fill
              p2.setAttribute("unread", "true");
              p2.setAttribute("pending", "true");
              finishSplitAnims();
              const selP2UnreadFill = getComputedStyle(lb2El).webkitTextFillColor;
              const selP2UnreadDotDisp = getComputedStyle(p2.querySelector(".tab-label-container"), "::after").display;
              const unreadL2b = lb2El.getBoundingClientRect();
              const unreadI2b = p2.querySelector(".tab-icon-stack").getBoundingClientRect();
              const dyUnreadInnerLbl2 = +((unreadL2b.y + unreadL2b.height / 2) - (unreadI2b.y + unreadI2b.height / 2)).toFixed(2);
              p2.removeAttribute("unread");
              p2.removeAttribute("pending");

              // SB110-01: Hovering left pane of active unpinned split-view hides left close & shows single right close at 8pt
              InspectorUtils.addPseudoClassLock(tgS, ":hover");
              InspectorUtils.addPseudoClassLock(p1, ":hover");
              finishSplitAnims();
              const cls1El = p1.querySelector(".tab-close-button");
              const cls2El = p2.querySelector(".tab-close-button");
              const actHovB1Disp = getComputedStyle(cls1El).display;
              const actHovB2Disp = getComputedStyle(cls2El).display;
              const cls2R = cls2El.getBoundingClientRect();
              const actHovB2W = Math.round(cls2R.width);
              const actHovB2RightInset = +(tgb.right - cls2R.right).toFixed(2);
              const actHovLbl1MarE = getComputedStyle(p1.querySelector(".tab-label-container")).marginInlineEnd;
              const actHovLbl2MarE = getComputedStyle(p2.querySelector(".tab-label-container")).marginInlineEnd;

              // SB110-01: [has-active] group-level .tab-reset-button full-width anchor at 8pt
              tgS.setAttribute("has-active", "true");
              finishSplitAnims();
              const grpResetDisp = getComputedStyle(rstEl).display;
              const grpResetB1Disp = getComputedStyle(cls1El).display;
              const grpResetB2Disp = getComputedStyle(cls2El).display;
              const rstR = rstEl.getBoundingClientRect();
              const grpResetW = Math.round(rstR.width);
              const grpResetRightInset = +(tgb.right - rstR.right).toFixed(2);
              const grpResetBgImg = getComputedStyle(rstEl).backgroundImage;
              const grpResetBefContent = getComputedStyle(rstEl, "::before").content;
              tgS.removeAttribute("has-active");
              InspectorUtils.clearPseudoClassLocks(p1);
              InspectorUtils.clearPseudoClassLocks(tgS);

              // SB110-02: Split-view [multiselected]:not([selected]) BrandBlue ring instead of white card
              tgS.removeAttribute("hasactivetab");
              p1.removeAttribute("selected");
              p1.removeAttribute("visuallyselected");
              p2.setAttribute("multiselected", "true");
              finishSplitAnims();
              const splitMsRestBg = getComputedStyle(bg2).backgroundColor;
              const splitMsRestShd = getComputedStyle(bg2).boxShadow;
              p2.removeAttribute("multiselected");

              // SB110-03: Collapsed narrow-rail unified split-view stack pill
              tgS.setAttribute("hasactivetab", "");
              p1.setAttribute("selected", "true");
              const ntbS = document.getElementById("navigator-toolbox");
              const prevTbExpS = ntbS ? ntbS.getAttribute("zen-sidebar-expanded") : null;
              root.removeAttribute("zen-sidebar-expanded");
              if (ntbS && prevTbExpS !== null) ntbS.removeAttribute("zen-sidebar-expanded");
              finishSplitAnims();
              const narrowCgcBg = getComputedStyle(tgcS).backgroundColor;
              const narrowCgcOutline = getComputedStyle(tgcS).outlineStyle;
              const narrowP1Bg = getComputedStyle(bg1).backgroundColor;
              const narrowP2Bg = getComputedStyle(bg2).backgroundColor;
              const narrowSepOp = getComputedStyle(p1, "::after").opacity;
              root.setAttribute("zen-sidebar-expanded", "true");
              if (ntbS && prevTbExpS !== null) ntbS.setAttribute("zen-sidebar-expanded", prevTbExpS);

              return {
                restBg,
                bdrW,
                shd,
                rowRad,
                leftIcoX: +i1b.x.toFixed(2),
                pad1: +(i1b.x - p1b.x).toFixed(2),
                pad2: +(i2b.x - p2b.x).toFixed(2),
                dyIco1: +((i1b.y + i1b.height / 2) - tgcy).toFixed(2),
                dyIco2: +((i2b.y + i2b.height / 2) - tgcy).toFixed(2),
                dyLbl1: +((l1b.y + l1b.height / 2) - tgcy).toFixed(2),
                dyInnerLbl1: +((innerL1b.y + innerL1b.height / 2) - (i1b.y + i1b.height / 2)).toFixed(2),
                dyInnerLbl2: +((innerL2b.y + innerL2b.height / 2) - (i2b.y + i2b.height / 2)).toFixed(2),
                sepW,
                sepH,
                sepBg,
                rowHovBg,
                paneHovBg,
                hovSepOp,
                rowPressBg,
                panePressScale,
                orphanRowBg,
                orphanSplitBg,
                orphanSplitSepOp,
                selRowBg,
                selPane1Bg,
                selPane2Bg,
                selSepOp,
                selLbl1Col,
                selLbl2Col,
                selLbl1Fill,
                selLbl2Fill,
                selP2UnreadFill,
                selP2UnreadDotDisp,
                dyUnreadInnerLbl2,
                selLbl1Fw,
                selLbl2Fw,
                actHovB1Disp,
                actHovB2Disp,
                actHovB2W,
                actHovB2RightInset,
                actHovLbl1MarE,
                actHovLbl2MarE,
                grpResetDisp,
                grpResetB1Disp,
                grpResetB2Disp,
                grpResetW,
                grpResetRightInset,
                grpResetBgImg,
                grpResetBefContent,
                splitMsRestBg,
                splitMsRestShd,
                narrowCgcBg,
                narrowCgcOutline,
                narrowP1Bg,
                narrowP2Bg,
                narrowSepOp,
              };
            } finally {
              tgS.remove();
            }
          };
          const tmpFld = document.createElementNS(HTML_NS, "zen-folder");
          tmpFld.setAttribute("label", "Chat01");
          const fCont = document.createElementNS(HTML_NS, "div");
          fCont.className = "tab-group-container";
          tmpFld.appendChild(fCont);
          sec19.appendChild(tmpFld);
          let fldIcoX = rootIcoX + 16;
          let inFolderRes = null;
          try {
            const fTab = makeSafeTab19("FolderChild");
            fCont.appendChild(fTab);
            fldIcoX = +fTab.querySelector(".tab-icon-stack").getBoundingClientRect().x.toFixed(2);
            inFolderRes = measureSplit19(fCont);
          } finally {
            tmpFld.remove();
          }
          g19.splitViewParity = {
            rootIcoX: +rootIcoX.toFixed(2),
            fldIcoX,
            atRoot: measureSplit19(sec19),
            inFolder: inFolderRes,
          };
          const orphTab = makeSafeTab19("Telegram");
          orphTab.setAttribute("pinned", "true");
          orphTab.setAttribute("visuallyselected", "true");
          const essHost19 = sec19;
          const orphEss = makeSafeTab19("Ess");
          orphEss.setAttribute("zen-essential", "true");
          orphEss.setAttribute("visuallyselected", "true");
          sec19.appendChild(orphTab);
          essHost19.appendChild(orphEss);
          try {
            const obg = orphTab.querySelector(".tab-background");
            const olb = orphTab.querySelector(".tab-label");
            const ebg = orphEss.querySelector(".tab-background");
            const restOrphBg = getComputedStyle(obg).backgroundColor;
            const restOrphShd = getComputedStyle(obg).boxShadow;
            const restOrphFw = getComputedStyle(olb).fontWeight;
            const restOrphCol = getComputedStyle(olb).color;
            InspectorUtils.addPseudoClassLock(orphTab, ":hover");
            const hovOrphBg = getComputedStyle(obg).backgroundColor;
            InspectorUtils.clearPseudoClassLocks(orphTab);
            orphTab.setAttribute("selected", "true");
            const trueSelBg = getComputedStyle(obg).backgroundColor;
            const trueSelFw = getComputedStyle(olb).fontWeight;
            const restEssOrphBg = getComputedStyle(ebg).backgroundColor;
            InspectorUtils.addPseudoClassLock(orphEss, ":hover");
            for (const anim of ebg.getAnimations()) { try { anim.finish(); } catch (e) {} }
            const hovEssOrphBg = getComputedStyle(ebg).backgroundColor;
            InspectorUtils.clearPseudoClassLocks(orphEss);

            // SB110-04..10: Multi-select + orphaned visuallyselected, Essential Split-View, Essential/NewTab/WsHeader press
            orphTab.removeAttribute("selected");
            orphTab.setAttribute("visuallyselected", "true");
            orphTab.setAttribute("multiselected", "true");
            for (const anim of obg.getAnimations()) { try { anim.finish(); } catch (e) {} }
            const msOrphRestBg = getComputedStyle(obg).backgroundColor;
            const msOrphRestShd = getComputedStyle(obg).boxShadow;
            InspectorUtils.addPseudoClassLock(orphTab, ":hover");
            InspectorUtils.addPseudoClassLock(orphTab, ":active");
            for (const anim of obg.getAnimations()) { try { anim.finish(); } catch (e) {} }
            const msOrphPressBg = getComputedStyle(obg).backgroundColor;
            const msOrphPressScale = getComputedStyle(orphTab).scale;
            InspectorUtils.clearPseudoClassLocks(orphTab);
            orphTab.removeAttribute("multiselected");

            orphEss.removeAttribute("visuallyselected");
            InspectorUtils.addPseudoClassLock(orphEss, ":hover");
            InspectorUtils.addPseudoClassLock(orphEss, ":active");
            for (const anim of ebg.getAnimations()) { try { anim.finish(); } catch (e) {} }
            const essPressBg = getComputedStyle(ebg).backgroundColor;
            const essPressScale = getComputedStyle(orphEss).scale;
            InspectorUtils.clearPseudoClassLocks(orphEss);

            const tgEss = document.createElementNS(HTML_NS, "tab-group");
            tgEss.setAttribute("split-view-group", "true");
            tgEss.setAttribute("zen-essential", "true");
            tgEss.setAttribute("hasactivetab", "");
            const tgcEss = document.createElementNS(HTML_NS, "div");
            tgcEss.className = "tab-group-container";
            const ep1 = makeSafeTab19("E1"); ep1.setAttribute("zen-essential", "true"); ep1.setAttribute("selected", "true");
            const ep2 = makeSafeTab19("E2"); ep2.setAttribute("zen-essential", "true");
            tgcEss.append(ep1, ep2);
            tgEss.appendChild(tgcEss);
            sec19.appendChild(tgEss);
            let essSplitChildBg = null, essSplitTile1Bg = null, essSplitTile2Bg = null;
            try {
              essSplitChildBg = getComputedStyle(ep1.querySelector(".tab-background")).backgroundColor;
              essSplitTile1Bg = getComputedStyle(ep1).backgroundColor;
              essSplitTile2Bg = getComputedStyle(ep2).backgroundColor;
            } finally {
              tgEss.remove();
            }

            const ntBtn19 = document.getElementById("tabs-newtab-button") || document.querySelector("#navigator-toolbox .tabs-newtab-button");
            let ntPressTf = "none", ntPressSc = "1";
            if (ntBtn19) {
              InspectorUtils.addPseudoClassLock(ntBtn19, ":hover");
              InspectorUtils.addPseudoClassLock(ntBtn19, ":active");
              if (ntBtn19.getAnimations) ntBtn19.getAnimations().forEach(a => a.finish());
              ntPressTf = getComputedStyle(ntBtn19).transform;
              ntPressSc = getComputedStyle(ntBtn19).scale;
              InspectorUtils.clearPseudoClassLocks(ntBtn19);
            }

            const whEl19 = document.querySelector("#navigator-toolbox .zen-current-workspace-indicator");
            let whHovBg19 = null, whActBg19 = null;
            if (whEl19) {
              InspectorUtils.addPseudoClassLock(whEl19, ":hover");
              if (whEl19.getAnimations) whEl19.getAnimations().forEach(a => a.finish());
              whHovBg19 = getComputedStyle(whEl19).backgroundColor;
              InspectorUtils.addPseudoClassLock(whEl19, ":active");
              if (whEl19.getAnimations) whEl19.getAnimations().forEach(a => a.finish());
              whActBg19 = getComputedStyle(whEl19).backgroundColor;
              InspectorUtils.clearPseudoClassLocks(whEl19);
            }

            // SB111-01 & SB111-02: Zero-[unread] purple dot, out-of-flow [titlechanged] dot (0.00pt label shift), and split viewport position:absolute
            orphTab.removeAttribute("visuallyselected");
            orphTab.removeAttribute("selected");
            const baseOrphLblY = olb.getBoundingClientRect().y;
            const olc19 = orphTab.querySelector(".tab-label-container");
            orphTab.setAttribute("unread", "true");
            const unreadOnlyDotDisp = getComputedStyle(olc19, "::after").display;
            const unreadLblShiftDy = +(olb.getBoundingClientRect().y - baseOrphLblY).toFixed(2);
            orphTab.removeAttribute("unread");
            orphTab.setAttribute("titlechanged", "true");
            const attnAfterCs = getComputedStyle(olc19, "::after");
            const attnDotDisp = attnAfterCs.display;
            const attnDotPos = attnAfterCs.position;
            const attnDotW = attnAfterCs.width;
            const attnDotBg = attnAfterCs.backgroundColor;
            const attnLblShiftDy = +(olb.getBoundingClientRect().y - baseOrphLblY).toFixed(2);
            orphTab.removeAttribute("titlechanged");

            const realSplitPane19 = document.querySelector('#tabbrowser-tabpanels .browserSidebarContainer[is-zen-split="true"]:not(.zen-glance-overlay)');
            const realSplitPanePos = realSplitPane19 ? getComputedStyle(realSplitPane19).position : "absolute";
            const simTp19 = document.createElementNS(HTML_NS, "div");
            simTp19.id = "tabbrowser-tabpanels";
            simTp19.setAttribute("zen-split-view", "true");
            const simBsc19 = document.createElementNS(HTML_NS, "div");
            simBsc19.className = "browserSidebarContainer";
            simBsc19.setAttribute("is-zen-split", "true");
            simBsc19.setAttribute("zen-split", "true");
            simTp19.appendChild(simBsc19);
            sec19.appendChild(simTp19);
            let simSplitTpPos = null, simSplitPanePos = null;
            try {
              simSplitTpPos = getComputedStyle(simTp19).position;
              simSplitPanePos = getComputedStyle(simBsc19).position;
            } finally {
              simTp19.remove();
            }

            // SB112-01..03 live checks: zero <xul:image> dead ::before/::after, webpage tooltip 5px isolation, Command Bar Arc U+E9CC magnifier
            const brokenXulImgPseudos19 = [];
            const seenXul19 = new Set();
            for (const imgEl of document.getElementsByTagNameNS(XUL_NS, "image")) {
              const pk = (imgEl.parentElement ? imgEl.parentElement.tagName + "." + String(imgEl.parentElement.className || "").trim().split(/\\s+/)[0] : "") + ">" + (imgEl.id || "") + "." + String(imgEl.className || "").trim().replace(/\\s+/g, ".");
              if (seenXul19.has(pk)) continue;
              seenXul19.add(pk);
              const bc = getComputedStyle(imgEl, "::before").content;
              const ac = getComputedStyle(imgEl, "::after").content;
              if ((bc && bc !== "none") || (ac && ac !== "none")) brokenXulImgPseudos19.push(pk);
            }
            const rbt19 = document.getElementById("remoteBrowserTooltip");
            const aht19 = document.getElementById("aHTMLTooltip");
            const dst19 = document.getElementById("dynamic-shortcut-tooltip");
            const webTtRad = rbt19 ? getComputedStyle(rbt19).borderRadius : "5px";
            const webTtFs = rbt19 ? getComputedStyle(rbt19).fontSize : "11px";
            const webTtFw = rbt19 ? getComputedStyle(rbt19).fontWeight : "400";
            const webTtAft = rbt19 ? getComputedStyle(rbt19, "::after").content : "none";
            const ahtTtRad = aht19 ? getComputedStyle(aht19).borderRadius : "5px";
            const chromeNonTabTtRad = dst19 ? getComputedStyle(dst19).borderRadius : "8px";

            const ubProbe19 = document.getElementById("urlbar");
            let cmdBarArcMag = false, cmdBarNoZenGlass = true, cmdBarInpFs = "18px", cmdBarPhFs = "18px", cmdBarBoxPe = "none";
            if (ubProbe19) {
              const pFl = ubProbe19.getAttribute("zen-floating-urlbar");
              const pOp = ubProbe19.getAttribute("open");
              const pSm = ubProbe19.getAttribute("searchmode");
              ubProbe19.setAttribute("zen-floating-urlbar", "true");
              ubProbe19.setAttribute("open", "true");
              ubProbe19.removeAttribute("searchmode");
              try {
                const idIco19 = document.getElementById("identity-icon");
                const idBox19 = document.getElementById("identity-icon-box");
                const inp19 = document.getElementById("urlbar-input");
                const ibx19 = ubProbe19.querySelector(".urlbar-input-box");
                const lsi19 = idIco19 ? getComputedStyle(idIco19).listStyleImage : "";
                cmdBarArcMag = lsi19.includes("M684%20262");
                cmdBarNoZenGlass = !lsi19.includes("search-glass.svg");
                cmdBarBoxPe = idBox19 ? getComputedStyle(idBox19).pointerEvents : "none";
                cmdBarInpFs = inp19 ? getComputedStyle(inp19).fontSize : "18px";
                cmdBarPhFs = ibx19 ? getComputedStyle(ibx19, "::after").fontSize : "18px";
              } finally {
                if (pFl === null) ubProbe19.removeAttribute("zen-floating-urlbar"); else ubProbe19.setAttribute("zen-floating-urlbar", pFl);
                if (pOp === null) ubProbe19.removeAttribute("open"); else ubProbe19.setAttribute("open", pOp);
                if (pSm !== null) ubProbe19.setAttribute("searchmode", pSm);
              }
            }

            g19.orphanVisuallySelected = {
              restOrphBg,
              restOrphShd,
              restOrphFw,
              restOrphCol,
              hovOrphBg,
              trueSelBg,
              trueSelFw,
              restEssOrphBg,
              hovEssOrphBg,
              msOrphRestBg,
              msOrphRestShd,
              msOrphPressBg,
              msOrphPressScale,
              essPressBg,
              essPressScale,
              essSplitChildBg,
              essSplitTile1Bg,
              essSplitTile2Bg,
              ntPressTf,
              ntPressSc,
              whHovBg19,
              whActBg19,
              unreadOnlyDotDisp,
              unreadLblShiftDy,
              attnDotDisp,
              attnDotPos,
              attnDotW,
              attnDotBg,
              attnLblShiftDy,
              realSplitPanePos,
              simSplitTpPos,
              simSplitPanePos,
              brokenXulImgPseudos19,
              webTtRad,
              webTtFs,
              webTtFw,
              webTtAft,
              ahtTtRad,
              chromeNonTabTtRad,
              cmdBarArcMag,
              cmdBarNoZenGlass,
              cmdBarBoxPe,
              cmdBarInpFs,
              cmdBarPhFs,
            };

            // SB113 live check: #zen-unified-site-data-panel 4x 48x32 @ 8px co-linear grid & zero Row-6 bottom occlusion
            const sdPanel19 = document.getElementById("zen-unified-site-data-panel");
            const sdView19 = sdPanel19 && sdPanel19.querySelector("panelview");
            const sdHdr19 = document.getElementById("zen-site-data-header");
            const sdAddons19 = document.getElementById("zen-site-data-addons");
            const sdNewBtn19 = document.getElementById("zen-site-data-new-addon-button");
            const sdFtr19 = document.getElementById("zen-site-data-footer");
            if (sdPanel19 && sdView19 && sdHdr19 && sdAddons19 && sdNewBtn19) {
              const adCs = getComputedStyle(sdAddons19);
              const vwCs = getComputedStyle(sdView19);
              const nbCs = getComputedStyle(sdNewBtn19);
              const ftCs = sdFtr19 ? getComputedStyle(sdFtr19) : null;
              const uea19 = sdAddons19.querySelector("#unified-extensions-area, #overflowed-extensions-list, .unified-extensions-list") || sdAddons19;
              const existingCount = [...sdAddons19.querySelectorAll(".unified-extensions-item")].filter(e => !e.hidden).length;
              const need6Rows = Math.max(0, 21 - existingCount);
              const probes19 = [];
              for (let i = 0; i < need6Rows; i++) {
                const ti = document.createElementNS(XUL_NS, "toolbaritem");
                ti.className = "toolbaritem-combined-buttons unified-extensions-item chromeclass-toolbar-additional";
                const rw = document.createElementNS(XUL_NS, "box");
                rw.className = "unified-extensions-item-row-wrapper";
                const tb = document.createElementNS(XUL_NS, "toolbarbutton");
                tb.className = "unified-extensions-item-action-button toolbarbutton-1 panel-no-padding webextension-browser-action";
                const st = document.createElementNS(XUL_NS, "stack");
                st.className = "toolbarbutton-badge-stack";
                const im = document.createElementNS(XUL_NS, "image");
                im.className = "toolbarbutton-icon";
                const bg = document.createElementNS(HTML_NS, "label");
                bg.className = "toolbarbutton-badge";
                st.append(im, bg);
                tb.appendChild(st);
                rw.appendChild(tb);
                ti.appendChild(rw);
                uea19.appendChild(ti);
                probes19.push(ti);
              }
              let row6Fits = false, colAligned = false, tileW = 0, tileH = 0, innerBtnBg = null, addonsClientH = 0, addonsScrollH = 0;
              try {
                void sdAddons19.offsetHeight;
                addonsClientH = sdAddons19.clientHeight;
                addonsScrollH = sdAddons19.scrollHeight;
                const pRect = sdPanel19.getBoundingClientRect();
                const aRect = sdAddons19.getBoundingClientRect();
                const nbRect = sdNewBtn19.getBoundingClientRect();
                const hdrRect = sdHdr19.getBoundingClientRect();
                const hdrBtns = [...sdHdr19.querySelectorAll("toolbarbutton")].filter(b => !b.hidden);
                const firstTile = sdAddons19.querySelector(".unified-extensions-item");
                const ftRect = firstTile ? firstTile.getBoundingClientRect() : nbRect;
                tileW = +ftRect.width.toFixed(2);
                tileH = +ftRect.height.toFixed(2);
                row6Fits = (addonsClientH >= 231.5) && (addonsScrollH <= addonsClientH + 0.5) && (nbRect.bottom <= aRect.bottom + 0.5);
                const hdrRelLeft = hdrBtns.length >= 1 ? (hdrBtns[0].getBoundingClientRect().left - hdrRect.left) : -99;
                const tileRelLeft = ftRect.left - pRect.left;
                colAligned = hdrBtns.length >= 1 && Math.abs(hdrRelLeft - tileRelLeft) <= 0.5 && Math.abs(hdrBtns[0].getBoundingClientRect().width - ftRect.width) <= 0.5;
                const actBtn = firstTile && firstTile.querySelector(".unified-extensions-item-action-button");
                innerBtnBg = actBtn ? getComputedStyle(actBtn).backgroundColor : "rgba(0, 0, 0, 0)";
              } finally {
                for (const p of probes19) p.remove();
              }
              // SB113-B live Peek (.zen-glance-overlay / .browserStack) & inactive background panel probe
              const tPanels113 = document.getElementById("tabbrowser-tabpanels");
              if (tPanels113) {
                const glOv = document.createElementNS(XUL_NS, "vbox");
                glOv.className = "browserSidebarContainer deck-selected zen-glance-overlay";
                const glBc = document.createElementNS(XUL_NS, "vbox");
                glBc.className = "browserContainer";
                const glBs = document.createElementNS(XUL_NS, "stack");
                glBs.className = "browserStack";
                glBc.appendChild(glBs);
                glOv.appendChild(glBc);
                const bgInactive = document.createElementNS(XUL_NS, "vbox");
                bgInactive.className = "browserSidebarContainer";
                tPanels113.append(glOv, bgInactive);
                try {
                  const ovCs = getComputedStyle(glOv);
                  const bsCs = getComputedStyle(glBs);
                  const inCs = getComputedStyle(bgInactive);
                  g19.glanceSingleRim113 = {
                    ovShd: ovCs.boxShadow,
                    ovOut: ovCs.outlineStyle,
                    ovBdrT: ovCs.borderTopWidth,
                    ovRad: ovCs.borderTopLeftRadius,
                    ovOvf: ovCs.overflowX,
                    bsBdrT: bsCs.borderTopWidth,
                    bsRad: bsCs.borderTopLeftRadius,
                    bsShd: bsCs.boxShadow,
                    inactiveShd: inCs.boxShadow,
                    inactiveOut: inCs.outlineStyle,
                  };
                } finally {
                  glOv.remove();
                  bgInactive.remove();
                }
              }
              // SB113-C live [zen-pinned-changed="true"] "/" separator & hover original-favicon swap probe
              const pinChgTab = makeSafeTab19("PinnedNav");
              pinChgTab.setAttribute("pinned", "true");
              pinChgTab.setAttribute("zen-pinned-changed", "true");
              pinChgTab.style.setProperty("--zen-original-tab-icon", 'url("chrome://branding/content/icon32.png")');
              const rpb = document.createElementNS(XUL_NS, "box");
              rpb.className = "tab-reset-pin-button";
              const rpbImg = document.createElementNS(XUL_NS, "image");
              rpb.appendChild(rpbImg);
              const pinTc = pinChgTab.querySelector(".tab-content");
              pinTc.insertBefore(rpb, pinTc.firstChild);
              sec19.appendChild(pinChgTab);
              const pinHovTab = makeSafeTab19("PinnedNavHov");
              pinHovTab.setAttribute("pinned", "true");
              pinHovTab.setAttribute("zen-pinned-changed", "true");
              pinHovTab.style.setProperty("--zen-original-tab-icon", 'url("chrome://branding/content/icon32.png")');
              const rpbHov = document.createElementNS(XUL_NS, "box");
              rpbHov.className = "tab-reset-pin-button";
              const rpbHovImg = document.createElementNS(XUL_NS, "image");
              rpbHov.appendChild(rpbHovImg);
              const pinHovTc = pinHovTab.querySelector(".tab-content");
              pinHovTc.insertBefore(rpbHov, pinHovTc.firstChild);
              InspectorUtils.addPseudoClassLock(rpbHov, ":hover");
              sec19.appendChild(pinHovTab);
              try {
                const aftRest = getComputedStyle(rpb, "::after");
                const imgRest = getComputedStyle(rpbImg);
                const stkEl = pinChgTab.querySelector(".tab-icon-stack");
                const stkRest = getComputedStyle(stkEl);
                const rpbRect = rpb.getBoundingClientRect();
                const lblX = +pinChgTab.querySelector(".tab-label-container").getBoundingClientRect().x.toFixed(2);
                const normLblX = +orphTab.querySelector(".tab-label-container").getBoundingClientRect().x.toFixed(2);
                const stkHovEl = pinHovTab.querySelector(".tab-icon-stack");
                const aftHovOp = getComputedStyle(rpbHov, "::after").opacity;
                const imgHovOp = getComputedStyle(rpbHovImg).opacity;
                const stkHovOp = getComputedStyle(stkHovEl).opacity;
                const rpbHovBg = getComputedStyle(rpbHov).backgroundColor;
                const lblHovTf = getComputedStyle(pinHovTab.querySelector(".tab-label")).transform;
                g19.pinnedChangedSlash113 = {
                  aftDisp: aftRest.display,
                  aftOp: aftRest.opacity,
                  aftBg: aftRest.backgroundColor,
                  aftW: aftRest.width,
                  aftH: aftRest.height,
                  aftTf: aftRest.transform,
                  aftMask: aftRest.maskImage.slice(0, 40),
                  btnW: +rpbRect.width.toFixed(1),
                  btnH: +rpbRect.height.toFixed(1),
                  imgFilter: imgRest.filter,
                  imgRestOp: imgRest.opacity,
                  stkRestOp: stkRest.opacity,
                  aftHovOp,
                  imgHovOp,
                  stkHovOp,
                  rpbHovBg,
                  lblHovTf,
                  lblDelta: +(lblX - normLblX).toFixed(2),
                };
              } finally {
                InspectorUtils.clearPseudoClassLocks(rpbHov);
                pinHovTab.remove();
                pinChgTab.remove();
              }
              // SB113-D live zen-folder[collapsed][has-active] single card & FolderIconView probe
              const colFld = document.createElementNS(HTML_NS, "zen-folder");
              colFld.setAttribute("collapsed", "true");
              colFld.setAttribute("has-active", "true");
              const cfLc = document.createElementNS(XUL_NS, "hbox");
              cfLc.className = "tab-group-label-container";
              const cfIc = document.createElementNS(HTML_NS, "div");
              cfIc.className = "tab-group-folder-icon";
              const SVG_NS = "http://www.w3.org/2000/svg";
              const cfSvg = document.createElementNS(SVG_NS, "svg");
              cfSvg.setAttribute("viewBox", "0 0 27 27");
              cfSvg.setAttribute("active", "true");
              const cfFront = document.createElementNS(SVG_NS, "rect");
              cfFront.setAttribute("class", "front");
              cfFront.setAttribute("style", "stroke-width: 1.5px; stroke: var(--zen-folder-stroke);");
              const cfDots = document.createElementNS(SVG_NS, "g");
              cfDots.setAttribute("class", "dots");
              const cfCustom = document.createElementNS(SVG_NS, "g");
              cfCustom.setAttribute("class", "icon");
              cfSvg.append(cfFront, cfDots, cfCustom);
              cfIc.appendChild(cfSvg);
              const cfLb = document.createElementNS(XUL_NS, "label");
              cfLb.className = "tab-group-label";
              cfLb.setAttribute("value", "Arc Browser");
              cfLc.append(cfIc, cfLb);
              colFld.appendChild(cfLc);
              sec19.appendChild(colFld);
              try {
                const befRest = getComputedStyle(cfLc, "::before");
                const lbCs = getComputedStyle(cfLb);
                const fldCs = getComputedStyle(colFld);
                const frCs = getComputedStyle(cfFront);
                const dtCs = getComputedStyle(cfDots);
                const cuCs = getComputedStyle(cfCustom);
                InspectorUtils.addPseudoClassLock(cfLc, ":hover");
                const befHovBg = getComputedStyle(cfLc, "::before").backgroundColor;
                InspectorUtils.clearPseudoClassLocks(cfLc);
                g19.collapsedActiveFolder113 = {
                  restBg: befRest.backgroundColor,
                  restShd: befRest.boxShadow,
                  hovBg: befHovBg,
                  lblFs: lbCs.fontSize,
                  lblFw: lbCs.fontWeight,
                  lblCol: lbCs.color,
                  strokeVar: fldCs.getPropertyValue("--zen-folder-stroke").trim(),
                  frontVar: fldCs.getPropertyValue("--zen-folder-front-bgcolor").trim(),
                  behindVar: fldCs.getPropertyValue("--zen-folder-behind-bgcolor").trim(),
                  frontSw: frCs.strokeWidth,
                  dotsDisp: dtCs.display,
                  dotsOp: dtCs.opacity,
                  customOp: cuCs.opacity,
                };
              } finally {
                colFld.remove();
              }
              // SB114-C live sidebar scrollbar visibility probe
              const ws114 = document.querySelector('zen-workspace[active="true"]') || document.querySelector("zen-workspace");
              const asb114 = ws114 ? ws114.querySelector(":scope > arrowscrollbox") : null;
              const asbCs114 = asb114 ? getComputedStyle(asb114) : null;
              g19.sidebarScrollbar114 = asbCs114 ? {
                sbW: asbCs114.scrollbarWidth,
                sbC: asbCs114.scrollbarColor,
                color: asbCs114.color,
              } : null;
              g19.siteDataGrid113 = {
                viewOvfY: vwCs.overflowY,
                viewSw: vwCs.scrollbarWidth,
                addonsPadT: adCs.paddingTop,
                addonsPadB: adCs.paddingBottom,
                addonsGap: adCs.rowGap,
                addonsMask: adCs.maskImage,
                newBtnBg: nbCs.backgroundColor,
                newBtnH: nbCs.height,
                newBtnRad: nbCs.borderTopLeftRadius,
                innerBtnBg,
                ftrBdrT: ftCs ? ftCs.borderTopWidth : "0.5px",
                tileW,
                tileH,
                addonsClientH,
                addonsScrollH,
                row6Fits,
                colAligned,
              };
            }
          } finally {
            orphTab.remove();
            orphEss.remove();
          }
        }
      } finally {
        if (prevExp19 === null) root.removeAttribute("zen-sidebar-expanded"); else root.setAttribute("zen-sidebar-expanded", prevExp19);
      }
      gate19b[name] = g19;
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
  return { polarities, quadrants, gate10c, gate11b, gate12b, gate13b, gate14b, gate15b, gate16b, gate17b, gate18b, gate19b };
`;
sock.on("data", chunk => {
  buf = Buffer.concat([buf, chunk]);
  let m;
  while ((m = nextMsg())) {
    if (step === 0) { step = 1; send(sock, [0, 1, "WebDriver:NewSession", {}]); }
    else if (step === 1) { step = 2; send(sock, [0, 2, "Marionette:SetContext", { value: "chrome" }]); }
    else if (step === 2) { step = 3; send(sock, [0, 3, "WebDriver:ExecuteScript", { script: syncScript, args: [] }]); }
    else if (step === 3) {
      globalThis._syncErr = m[2];
      globalThis._syncRes = m[3];
      step = 4;
      const asyncSiteData = `
        const [resolve] = arguments;
        (async () => {
          const out = {};
          const root = document.documentElement;
          const origDark = root.getAttribute("zen-should-be-dark-mode");
          const origPriv = root.getAttribute("privatebrowsingmode");
          const origZPriv = root.getAttribute("zen-private-window");
          const sdPanel = document.getElementById("zen-unified-site-data-panel");
          const sdHdr = document.getElementById("zen-site-data-header");
          const sdAddons = document.getElementById("zen-site-data-addons");
          const sdNewBtn = document.getElementById("zen-site-data-new-addon-button");
          const btn = document.getElementById("zen-site-data-icon-button") || document.getElementById("urlbar");
          const XUL_NS = "http://www.mozilla.org/keymaster/gatekeeper/there.is.only.xul";
          const probes = [];
          try {
            if (sdPanel && sdHdr && sdAddons && sdNewBtn && btn) {
              const uea = sdAddons.querySelector("#unified-extensions-area, #overflowed-extensions-list, .unified-extensions-list") || sdAddons;
              const existing = [...sdAddons.querySelectorAll(".unified-extensions-item")].filter(e => !e.hidden).length;
              for (let i = 0; i < Math.max(0, 21 - existing); i++) {
                const ti = document.createElementNS(XUL_NS, "toolbaritem");
                ti.className = "toolbaritem-combined-buttons unified-extensions-item chromeclass-toolbar-additional";
                const rw = document.createElementNS(XUL_NS, "box");
                rw.className = "unified-extensions-item-row-wrapper";
                const tb = document.createElementNS(XUL_NS, "toolbarbutton");
                tb.className = "unified-extensions-item-action-button toolbarbutton-1 panel-no-padding webextension-browser-action";
                rw.appendChild(tb); ti.appendChild(rw); uea.appendChild(ti);
                probes.push(ti);
              }
              sdPanel.removeAttribute("hidden");
              if (window.PanelMultiView && PanelMultiView.openPopup) {
                PanelMultiView.openPopup(sdPanel, btn, { position: "bottomleft topleft" });
              } else if (sdPanel.openPopup) {
                sdPanel.openPopup(btn, "bottomleft topleft", 0, 0, false, false);
              }
              await new Promise(r => setTimeout(r, 240));
              for (const [name, dVal, pVal] of [["dark","true",null],["light","false",null],["privInLight","false","temporary"]]) {
                root.setAttribute("zen-should-be-dark-mode", dVal);
                if (pVal) { root.setAttribute("privatebrowsingmode", pVal); root.setAttribute("zen-private-window", "true"); }
                else { root.removeAttribute("privatebrowsingmode"); root.removeAttribute("zen-private-window"); }
                const pRect = sdPanel.getBoundingClientRect();
                const aRect = sdAddons.getBoundingClientRect();
                const nbRect = sdNewBtn.getBoundingClientRect();
                const hdrRect = sdHdr.getBoundingClientRect();
                const hdrBtns = [...sdHdr.querySelectorAll("toolbarbutton")].filter(b => !b.hidden);
                const firstTile = sdAddons.querySelector(".unified-extensions-item");
                const ftRect = firstTile ? firstTile.getBoundingClientRect() : nbRect;
                const tileW = +ftRect.width.toFixed(2);
                const tileH = +ftRect.height.toFixed(2);
                const addonsClientH = sdAddons.clientHeight;
                const addonsScrollH = sdAddons.scrollHeight;
                const row6Fits = (addonsClientH >= 231.5) && (addonsScrollH <= addonsClientH + 0.5) && (nbRect.bottom <= aRect.bottom + 0.5);
                const colAligned = Math.abs(aRect.width - 216.0) <= 0.5 && Math.abs(aRect.left - (hdrRect.left + 10.0)) <= 0.5 && Math.abs(aRect.right - (hdrRect.right - 10.0)) <= 0.5 && (hdrBtns.length === 0 || Math.abs(hdrBtns[0].getBoundingClientRect().width - ftRect.width) <= 0.5);
                const actBtn = firstTile && firstTile.querySelector(".unified-extensions-item-action-button");
                out[name] = {
                  tileW, tileH, addonsClientH, addonsScrollH, row6Fits, colAligned,
                  innerBtnBg: actBtn ? getComputedStyle(actBtn).backgroundColor : "rgba(0, 0, 0, 0)",
                };
              }
            }
          } finally {
            for (const p of probes) p.remove();
            if (sdPanel) {
              try {
                if (window.PanelMultiView && PanelMultiView.hidePopup) PanelMultiView.hidePopup(sdPanel);
                else if (sdPanel.hidePopup) sdPanel.hidePopup();
              } catch (e) {}
            }
            if (origDark === null) root.removeAttribute("zen-should-be-dark-mode"); else root.setAttribute("zen-should-be-dark-mode", origDark);
            if (origPriv === null) root.removeAttribute("privatebrowsingmode"); else root.setAttribute("privatebrowsingmode", origPriv);
            if (origZPriv === null) root.removeAttribute("zen-private-window"); else root.setAttribute("zen-private-window", origZPriv);
          }
          resolve(out);
        })();
      `;
      send(sock, [0, 4, "WebDriver:ExecuteAsyncScript", { script: asyncSiteData, args: [] }]);
    }
    else if (step === 4) {
      const aOut = m[3] && m[3].value ? m[3].value : {};
      if (globalThis._syncRes && globalThis._syncRes.value && globalThis._syncRes.value.gate19b) {
        for (const pol of Object.keys(aOut)) {
          if (globalThis._syncRes.value.gate19b[pol] && globalThis._syncRes.value.gate19b[pol].siteDataGrid113) {
            Object.assign(globalThis._syncRes.value.gate19b[pol].siteDataGrid113, aOut[pol]);
          }
        }
      }
      console.log(JSON.stringify({ err: globalThis._syncErr, res: globalThis._syncRes }));
      step = 5;
      send(sock, [0, 5, "WebDriver:DeleteSession", {}]);
    }
    else { sock.end(); process.exit(0); }
  }
});
""";
    res = None
    import time as _time
    for _attempt in range(6):
        try:
            res = sp.run(
                ["ssh", "-C", "-o", "ConnectTimeout=25", "-o", "ServerAliveInterval=15", "-o", "ServerAliveCountMax=4", "-o", "BatchMode=yes", "-o", "ControlMaster=no", "-o", "ControlPath=none", "mac-mini", "/Users/m2mini/.local/bin/node", "-"],
                input=js, text=True, capture_output=True, timeout=95
            )
            if res.returncode == 0:
                break
        except sp.TimeoutExpired:
            res = None
        _time.sleep(2)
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
        ("light", "rgb(252, 252, 254)", "rgba(14, 15, 16, 0.045)"),
        ("dark", "rgb(36, 38, 38)", "rgba(255, 255, 255, 0.04)"),
        ("privInLight", "rgb(36, 38, 38)", "rgba(255, 255, 255, 0.04)"),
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
            exp_r = "20px/20px/20px/20px" if pid == "ctrlTab-panel" else "12px/12px/12px/12px"
            assert pinfo["hostApp"] == "none" and pinfo["hostRad"] == exp_r, (
                f"Gate 11B {pol} {pid} sharp corner regression: {pinfo}"
            )
            if pinfo["nonnative"]:
                assert pinfo["hostBg"] == "rgba(0, 0, 0, 0)" and pinfo["partRad"] == exp_r, (
                    f"Gate 11B {pol} [nonnative] {pid} spandrel/part radius regression: {pinfo}"
                )
            elif pid == "ctrlTab-panel":
                assert pinfo["hostBg"] == "rgba(0, 0, 0, 0)" and (
                    pinfo["partRad"] is None or (pinfo["partRad"] == exp_r and pinfo["partBg"] == exp_surf)
                ), (
                    f"Gate 11B {pol} ctrlTab-panel spandrel/part radius regression: {pinfo}"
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
        assert s14 and s14["h"] == "36px" and s14["rad"] in ("10px", "12px") and s14["inRad"] == "8px" and s14["tgBg"] != "rgba(0, 0, 0, 0)" and s14["inBg"] == "rgba(0, 0, 0, 0)", f"Gate 14B {pol} SB99-03/SB109 unified split pill fail: {s14}"
        r14 = g14.get("sb99_04")
        assert r14 and r14["blw"] == "0px" and r14["tbDisp"] == "none", f"Gate 14B {pol} SB99-04 fail: {r14}"
        c14 = g14.get("sb99_05")
        assert c14 and c14["disp"] == "block" and c14["bg"] == "rgb(55, 173, 255)", f"Gate 14B {pol} SB99-05 fail: {c14}"
        ct14 = g14.get("sb99_06")
        assert ct14 and ct14["bg"] == "rgba(0, 0, 0, 0)" and ct14["shd"] == "none" and ct14["blur"] == "none" and ct14["rad"] == "20px", f"Gate 14B {pol} SB99-06/SB103-00 anti-spandrel fail: {ct14}"
        sp14 = g14.get("sb99_07")
        assert sp14 and sp14["w"] == "4px" and sp14["bg"] != "rgba(0, 0, 0, 0)", f"Gate 14B {pol} SB116-B Arc 4px splitter pill fail: {sp14}"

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
        assert (
            s03
            and s03["noCloseRestMaxW"] == "72px"
            and s03["noCloseRestOp"] == "1"
            and s03["canCloseMaxW"] == "72px"
            and s03["canCloseOp"] == "1"
            and s03["canCloseMS"] == "0px"
            and s03["sepGap"] == "8px"
            and s03["txtFillMatchesColor"] is True
            and s03["hideSepMaxW"] == "0px"
            and s03["hideSepOp"] == "0"
        ), f"Gate 15B {pol} SB106 direct resting [v Clear] / 8px gap / hide-separator fail: {s03}"
        s04 = g15.get("sb100_04")
        assert s04 and s04["restMaxH"] == "0px" and s04["restCloseOp"] == "0" and s04["hovMaxH"] == "56px" and s04["hovCloseOp"] == "1" and s04["ttlTO"] == "clip" and "14px" in s04["ttlMask"], f"Gate 15B {pol} SB100-04 fail: {s04}"
        s05 = g15.get("sb100_05")
        assert s05 and s05["cPadS"] == "0px" and s05["cPadE"] == "0px" and s05["dlPadT"] == "0px", f"Gate 15B {pol} SB100-05 fail: {s05}"
        s06 = g15.get("sb100_06")
        exp_s06_bg = "rgba(0, 0, 0, 0.1)" if pol == "light" else "rgba(250, 251, 255, 0.1)"
        assert s06 and s06["bg"] == exp_s06_bg and s06["shd"] == "none", f"Gate 15B {pol} SB100-06/SB122-03 fail: {s06}"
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
            and ct16["hostRad"] == "20px"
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
            and sp16["lblRad"] in ("7px", "999px")
            and sp16["lblBdrW"] in ("0.5px", "1px")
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
            and isinstance(c18["nonnative"], bool)
            and c18["hostBg"] == "rgba(0, 0, 0, 0)"
            and c18["hostBlur"] == "none"
            and c18["hostShd"] == "none"
            and c18["hostBdrW"] == "0px"
            and (c18["partBg"] is None or c18["partBg"] == exp_ct_rgb)
            and (c18["partBlur"] is None or c18["partBlur"] == "none")
            and (c18["partShd"] is None or c18["partShd"] == "none")
            and (c18["partRad"] is None or c18["partRad"] == "20px")
        ), f"Gate 18B {pol} SB103-00 #ctrlTab-panel 4-corner spandrel fail: {c18}"
        w18 = g18.get("sb103_01")
        assert w18 and w18["chvOp"] == "0" and w18["chvVis"] == "hidden" and w18["nmFs"] == "13px" and w18["actOp"] == "0", (
            f"Gate 18B {pol} SB103-01 workspace header de-collision fail: {w18}"
        )
        t18 = g18.get("sb103_02")
        assert (
            t18
            and t18["tabFs"] == "14px"
            and t18["ntFs"] == "14px"
            and t18["urlFs"] == "13px"
            and t18["ntIcoW"] == "16px"
            and t18["ntIcoH"] == "16px"
            and t18["ntIcoMask"] not in (None, "none")
            and t18["ntIcoLsi"] == "none"
            and t18["ntIcoBg"] != "rgba(0, 0, 0, 0)"
        ), (
            f"Gate 18B {pol} SB118/SB104-02 Arc 14px tab/newtab rhythm & visible + mask icon fail: {t18}"
        )
        fb18 = g18.get("sb103_03")
        assert fb18 and fb18["pos"] == "absolute" and fb18["top"] == "10px" and fb18["rad"] == "12px" and fb18["fbW"] >= 300 and fb18["cntW"] >= 200 and fb18["noOverlap"] is True, (
            f"Gate 18B {pol} SB103-03 findbar collapse/overlap fail: {fb18}"
        )
        ub18 = g18.get("sb103_04")
        assert (
            ub18
            and ub18["actH"] == "24px"
            and ub18["actRad"] == "0px"
            and ub18["actBdrW"] == "0px"
            and ub18["actBg"] == "rgba(0, 0, 0, 0)"
            and ub18["sepDisp"] == "none"
            and ub18["afterW"] == "24px"
            and ub18["afterH"] == "24px"
            and ub18["afterRad"] == "6px"
            and ub18["afterBg"] != "rgba(0, 0, 0, 0)"
            and ub18["afterBgImg"] != "none"
        ), (
            f"Gate 18B {pol} SB103-04/SB104-03 switchtab unboxed text + single 24x24 ::after keycap fail: {ub18}"
        )
        sv18 = g18.get("sb103_05")
        assert sv18 and sv18["fs"] == "12.5px" and sv18["rad"] == "999px", (
            f"Gate 18B {pol} SB103-05 split-view actions fail: {sv18}"
        )
        ts18 = g18.get("sb103_06")
        assert ts18 and ts18["fs"] == "12.5px" and ts18["rad"] == "10px" and ts18["bg"] != "rgba(0, 0, 0, 0)", (
            f"Gate 18B {pol} SB103-06 zen-toast fail: {ts18}"
        )

    for pol in ("light", "dark", "privInLight"):
        g19 = val.get("gate19b", {}).get(pol)
        assert g19 is not None, f"Gate 19B missing {pol}"
        assert g19["maskInkCollisions"] == [], f"Gate 19B {pol} transparent mask-image icon ink collision(s): {g19['maskInkCollisions']}"
        pl19 = g19.get("plumbLine")
        assert pl19 and pl19["ntIcoW"] == 16 and pl19["ntIcoH"] == 16 and abs(pl19["dxIcon"]) <= 0.5 and abs(pl19["dxText"]) <= 0.5, (
            f"Gate 19B {pol} New Tab vs Tab plumb-line drift: {pl19}"
        )
        ch19 = g19.get("wsChevron")
        assert ch19 and ch19["disp"] == "none" and ch19["w"] == 0, f"Gate 19B {pol} workspace chevron ghost layout box: {ch19}"
        cb19 = g19.get("commandBar")
        assert (
            cb19
            and abs(cb19["dxKeycapRight"]) <= 0.5
            and cb19["actPadE"] == "0px"
            and cb19["afterMarginE"] == "0px"
            and cb19["nowrapMaxW"] == "72%"
            and cb19["urlVisibleW"] >= 40
        ), f"Gate 19B {pol} CommandBar Switch-to-Tab right-edge / 72% nowrap fail: {cb19}"
        assert g19.get("splitActiveBg") not in (None, "rgba(0, 0, 0, 0)"), f"Gate 19B {pol} split-view active preset pill transparent: {g19}"
        exp_dis_col = "rgb(171, 171, 171)" if pol == "light" else "rgb(121, 120, 129)"
        assert g19.get("findbarDisabledColor") == exp_dis_col, f"Gate 19B {pol} findbar [disabled] dimming fail: {g19}"
        th19 = g19.get("tabHover")
        if th19 is not None:
            assert th19["padE"] == "0px" and th19["marE"] == "26px" and abs(th19["lblToContainerRightGap"]) <= 1.0 and th19["closeGap"] >= 1.5, (
                f"Gate 19B {pol} tab hover double-reservation / button occlusion regression: {th19}"
            )
        wh19 = g19.get("wsHover")
        assert wh19 and wh19["padE"] == "36px" and wh19["nmMask"] != "none", f"Gate 19B {pol} workspace header hover occlusion fail: {wh19}"
        pr19 = g19.get("popupRim")
        exp_menu_rim = "rgba(14, 15, 16, 0.05)" if pol == "light" else "rgba(255, 255, 255, 0.045)"
        exp_nn_rim = "rgba(14, 15, 16, 0.045)" if pol == "light" else "rgba(255, 255, 255, 0.04)"
        exp_pl_rim = "rgba(14, 15, 16, 0.055)" if pol == "light" else "rgba(255, 255, 255, 0.05)"
        assert (
            pr19
            and pr19["brightPopupLeaks"] == []
            and pr19["moreBdrW"] == "0.5px"
            and pr19["moreBdrCol"] == exp_menu_rim
            and pr19["moreRad"] == "12px"
            and pr19["moreOutlineStyle"] == "none"
            and pr19["appBdrW"] == "0px"
            and pr19["siteDataBdrW"] == "0px"
            and (pr19["sbOvfBdrW"] is None or pr19["sbOvfBdrW"] == "0px")
            and pr19["ctrlPanelBdrVar"] == exp_nn_rim
            and (pr19["selMoreHostBg"] is None or pr19["selMoreHostBg"] == "rgba(0, 0, 0, 0)")
            and (pr19["selMoreBdrVar"] is None or pr19["selMoreBdrVar"] == exp_nn_rim)
            and (pr19["ubMenuBdrW"] is None or (pr19["ubMenuBdrW"] == "0.5px" and pr19["ubMenuBdrCol"] == exp_pl_rim))
            and (pr19["innerPlBdrW"] is None or pr19["innerPlBdrW"] == "0px")
            and (pr19["autoCompBdrVar"] is None or pr19["autoCompBdrVar"] == exp_nn_rim)
        ), f"Gate 19B {pol} 'More' popup / panel 1:1 Arc rim parity fail: {pr19}"
        td19 = g19.get("todayDivider")
        exp_line_bg = "rgba(0, 0, 0, 0.15)" if pol == "light" else "rgba(255, 255, 255, 0.15)"
        exp_rest_col = "rgba(0, 0, 0, 0.3)" if pol == "light" else "rgba(255, 255, 255, 0.3)"
        exp_hov_col = "rgba(14, 15, 16, 0.9)" if pol == "light" else "rgba(255, 255, 255, 0.8)"
        exp_act_cols = (
            ("rgba(14, 15, 16, 0.594)", "rgba(14, 15, 16, 0.592)", "rgba(14, 15, 16, 0.59)")
            if pol == "light"
            else ("rgba(255, 255, 255, 0.528)", "rgba(255, 255, 255, 0.529)", "rgba(255, 255, 255, 0.53)")
        )
        assert (
            td19
            and abs(td19["dxLeftPlumb"]) <= 0.35
            and abs(td19["rightInset"] - 18.0) <= 0.35
            and abs(td19["sepH"] - 16.0) <= 0.25
            and abs(td19["lineH"] - 0.5) <= 0.15
            and td19["lineBg"] == exp_line_bg
            and abs(td19["divToBtnGap"] - 8.0) <= 0.35
            and abs(td19["icoW"] - 7.84) <= 0.25
            and abs(td19["icoH"] - 9.35) <= 0.25
            and abs(td19["icoToTxtGap"] - 2.0) <= 0.35
            and abs(td19["dyIcoVsLine"]) <= 0.25
            and abs(td19["dyTxtVsLine"]) <= 0.25
            and td19["fs"] == "10px"
            and td19["fw"] == "700"
            and td19["lh"] == "12px"
            and td19["restCol"] == exp_rest_col
            and td19["restBg"] == "rgba(0, 0, 0, 0)"
            and td19["restIcoBgMatchesCol"] is True
            and td19["hasArrowMask"] is True
            and td19["hovCol"] == exp_hov_col
            and td19["hovBg"] == "rgba(0, 0, 0, 0)"
            and td19["actCol"] in exp_act_cols
            and td19["actBg"] == "rgba(0, 0, 0, 0)"
            and td19["actIcoTf"].endswith(", 3)")
            and td19["actTxtTf"] == "none"
            and td19["collapsedBtnW"] == 0
            and td19["collapsedIcoDisp"] == "none"
            and abs(td19["collapsedLineDx"]) <= 0.25
            and abs(td19["collapsedLineH"] - 0.5) <= 0.15
            and td19["collapsedLineBg"] == exp_line_bg
        ), f"Gate 19B {pol} Today Divider & [v Clear] 1:1 Arc.app 1.178.2 parity fail: {td19}"

        fp19 = g19.get("folderPopup")
        exp_hdr_bdr = "rgba(14, 15, 16, 0.08)" if pol == "light" else "rgba(255, 255, 255, 0.09)"
        exp_fp_hov = "rgba(14, 15, 16, 0.06)" if pol == "light" else "rgba(255, 255, 255, 0.08)"
        exp_fp_act = "rgba(14, 15, 16, 0.1)" if pol == "light" else "rgba(255, 255, 255, 0.12)"
        exp_fp_sel = "rgba(14, 15, 16, 0.09)" if pol == "light" else "rgba(255, 255, 255, 0.13)"
        assert (
            fp19
            and fp19["hdrAfterContent"] == "none"
            and fp19["hdrAfterDisp"] == "none"
            and fp19["hdrBdrW"] == "0.5px"
            and fp19["hdrBdrCol"] == exp_hdr_bdr
            and fp19["hdrPadLeft"] == "16px"
            and fp19["hdrGap"] == "10px"
            and fp19["lstPadLeft"] == "6px"
            and fp19["itemPadLeft"] == "10px"
            and fp19["itemGap"] == "10px"
            and fp19["restItemBg"] == "rgba(0, 0, 0, 0)"
            and fp19["hovItemBg"] == exp_fp_hov
            and fp19["actItemBg"] == exp_fp_act
            and fp19["selItemBg"] == exp_fp_sel
            and fp19["l1To"] == "clip"
            and "16px" in fp19["l1Mask"]
            and fp19["l2To"] == "clip"
            and "16px" in fp19["l2Mask"]
            and fp19["lstOvfY"] == "auto"
            and fp19["sBoxPadB"] == "4px"
        ), f"Gate 19B {pol} Folder Preview Popup 1:1 Arc parity fail: {fp19}"

        cbd19 = g19.get("cmdBarDivider")
        assert (
            cbd19
            and cbd19["bdrTopW"] == "0.5px"
            and cbd19["bdrTopCol"] == exp_hdr_bdr
            and cbd19["pad"] == "8px"
            and cbd19["befContent"] == "none"
            and cbd19["befDisp"] == "none"
            and cbd19["innBdrW"] == "0px"
            and cbd19["resBdrW"] == "0px"
        ), f"Gate 19B {pol} Command Bar duplicate top divider regression: {cbd19}"

        sv19 = g19.get("splitViewParity")
        exp_sv_sep = "rgba(14, 15, 16, 0.15)" if pol == "light" else "rgba(255, 255, 255, 0.15)"
        exp_sv_row_hov = "rgba(14, 15, 16, 0.05)" if pol == "light" else "rgba(250, 251, 255, 0.1)"
        exp_sv_row_press = "rgba(14, 15, 16, 0.065)" if pol == "light" else "rgba(250, 251, 255, 0.065)"
        exp_sv_sel = "rgba(255, 255, 255, 0.95)" if pol == "light" else "rgba(255, 255, 255, 0.16)"
        exp_sv_act_lbl = "rgb(14, 15, 16)" if pol == "light" else "rgb(255, 255, 255)"
        assert sv19 and sv19["atRoot"] and sv19["inFolder"], f"Gate 19B {pol} missing splitViewParity: {sv19}"
        for mode_k, exp_x in (("atRoot", sv19["rootIcoX"]), ("inFolder", sv19["fldIcoX"])):
            sr = sv19[mode_k]
            assert (
                sr["restBg"] == "rgba(0, 0, 0, 0)"
                and sr["bdrW"] == "0px"
                and sr["shd"] == "none"
                and sr["rowRad"] == "12px"
                and abs(sr["leftIcoX"] - exp_x) <= 0.35
                and abs(sr["pad1"] - 8.0) <= 0.25
                and abs(sr["pad2"] - 8.0) <= 0.25
                and abs(sr["dyIco1"]) <= 0.25
                and abs(sr["dyIco2"]) <= 0.25
                and abs(sr["dyLbl1"]) <= 0.25
                and abs(sr["dyInnerLbl1"]) <= 0.35
                and abs(sr["dyInnerLbl2"]) <= 0.35
                and sr["sepW"] == "0.5px"
                and sr["sepH"] == "16px"
                and sr["sepBg"] == exp_sv_sep
                and sr["rowHovBg"] == exp_sv_row_hov
                and sr["paneHovBg"] == "rgba(0, 0, 0, 0)"
                and sr["hovSepOp"] == "1"
                and sr["rowPressBg"] == exp_sv_row_press
                and sr["panePressScale"] in ("1", "none")
                and sr["orphanRowBg"] == "rgba(0, 0, 0, 0)"
                and sr["orphanSplitBg"] == "rgba(0, 0, 0, 0)"
                and sr["orphanSplitSepOp"] == "1"
                and sr["selRowBg"] == exp_sv_sel
                and sr["selPane1Bg"] == "rgba(0, 0, 0, 0)"
                and sr["selPane2Bg"] == "rgba(0, 0, 0, 0)"
                and sr["selSepOp"] == "1"
                and sr["selLbl1Col"] == exp_sv_act_lbl
                and sr["selLbl2Col"] == exp_sv_act_lbl
                and sr["selLbl1Fill"] == exp_sv_act_lbl
                and sr["selLbl2Fill"] == exp_sv_act_lbl
                and sr["selP2UnreadFill"] == exp_sv_act_lbl
                and sr["selP2UnreadDotDisp"] == "none"
                and abs(sr["dyUnreadInnerLbl2"]) <= 0.35
                and sr["selLbl1Fw"] == "400"
                and sr["selLbl2Fw"] == "400"
                and sr["actHovB1Disp"] == "none"
                and sr["actHovB2Disp"] == "flex"
                and sr["actHovB2W"] == 20
                and abs(sr["actHovB2RightInset"] - 8.0) <= 0.5
                and sr["actHovLbl1MarE"] == "0px"
                and sr["actHovLbl2MarE"] == "0px"
                and sr["grpResetDisp"] == "flex"
                and sr["grpResetB1Disp"] == "none"
                and sr["grpResetB2Disp"] == "none"
                and sr["grpResetW"] == 20
                and abs(sr["grpResetRightInset"] - 8.0) <= 0.5
                and "M382%20592H1817" in sr["grpResetBgImg"]
                and (("%230e0f10" in sr["grpResetBgImg"]) if pol == "light" else ("%23ffffff" in sr["grpResetBgImg"]))
                and sr["grpResetBefContent"] == "none"
                and sr["splitMsRestBg"] == ("rgba(0, 0, 0, 0.1)" if pol == "light" else "rgba(250, 251, 255, 0.1)")
                and sr["splitMsRestShd"] == "none"
                and sr["narrowCgcBg"] == exp_sv_sel
                and sr["narrowCgcOutline"] == "none"
                and sr["narrowP1Bg"] == "rgba(0, 0, 0, 0)"
                and sr["narrowP2Bg"] == "rgba(0, 0, 0, 0)"
                and sr["narrowSepOp"] == "1"
            ), f"Gate 19B {pol} Split-View ({mode_k}) 1:1 Arc unified active/hover/press/trailing-action/narrow-rail parity fail (exp_x={exp_x}): {sr}"

        ov19 = g19.get("orphanVisuallySelected")
        exp_orph_col = "rgba(14, 15, 16, 0.9)" if pol == "light" else "rgba(255, 255, 255, 0.8)"
        exp_orph_hov = "rgba(14, 15, 16, 0.05)" if pol == "light" else "rgba(250, 251, 255, 0.1)"
        exp_ess_rest = "rgba(255, 255, 255, 0.36)" if pol == "light" else "rgba(255, 255, 255, 0.08)"
        exp_ess_hov = "rgba(255, 255, 255, 0.54)" if pol == "light" else "rgba(255, 255, 255, 0.13)"
        exp_ess_press = "rgba(255, 255, 255, 0.66)" if pol == "light" else "rgba(255, 255, 255, 0.17)"
        exp_ess_split_act = "rgba(255, 255, 255, 0.96)" if pol == "light" else "rgba(255, 255, 255, 0.22)"
        exp_ms_rest = "rgba(0, 0, 0, 0.1)" if pol == "light" else "rgba(250, 251, 255, 0.1)"
        exp_ms_press = "rgba(0, 0, 0, 0.14)" if pol == "light" else "rgba(250, 251, 255, 0.14)"
        exp_wh_act = "rgba(14, 15, 16, 0.08)" if pol == "light" else "rgba(255, 255, 255, 0.1)"
        assert (
            ov19
            and ov19["restOrphBg"] == "rgba(0, 0, 0, 0)"
            and ov19["restOrphShd"] == "none"
            and ov19["restOrphFw"] == "400"
            and ov19["restOrphCol"] == exp_orph_col
            and ov19["hovOrphBg"] == exp_orph_hov
            and ov19["trueSelBg"] == exp_sv_sel
            and ov19["trueSelFw"] == "400"
            and ov19["restEssOrphBg"] == exp_ess_rest
            and ov19["hovEssOrphBg"] == exp_ess_hov
            and ov19["msOrphRestBg"] == exp_ms_rest
            and ov19["msOrphRestShd"] == "none"
            and ov19["msOrphPressBg"] == exp_ms_press
            and ov19["msOrphPressScale"] in ("1", "none")
            and ov19["essPressBg"] == exp_ess_press
            and ov19["essPressScale"] in ("1", "none")
            and ov19["essSplitChildBg"] == "rgba(0, 0, 0, 0)"
            and ov19["essSplitTile1Bg"] == exp_ess_split_act
            and ov19["essSplitTile2Bg"] == exp_ess_split_act
            and ov19["ntPressTf"] == "none"
            and ov19["ntPressSc"] in ("1", "none")
            and (ov19["whActBg19"] is None or (ov19["whActBg19"] == exp_wh_act and ov19["whActBg19"] != ov19["whHovBg19"]))
            and ov19["unreadOnlyDotDisp"] == "none"
            and abs(ov19["unreadLblShiftDy"]) <= 0.1
            and ov19["attnDotDisp"] == "block"
            and ov19["attnDotPos"] == "absolute"
            and ov19["attnDotW"] == "5px"
            and ov19["attnDotBg"] == ("rgb(49, 57, 251)" if pol == "light" else "rgb(133, 137, 255)")
            and abs(ov19["attnLblShiftDy"]) <= 0.1
            and ov19["realSplitPanePos"] == "absolute"
            and ov19["simSplitTpPos"] == "relative"
            and ov19["simSplitPanePos"] == "absolute"
            and ov19["brokenXulImgPseudos19"] == []
            and ov19["webTtRad"] == "5px"
            and ov19["ahtTtRad"] == "5px"
            and ov19["webTtFs"] == "11px"
            and ov19["webTtFw"] == "400"
            and ov19["webTtAft"] == "none"
            and ov19["chromeNonTabTtRad"] in ("3px 14px 14px", "3px 14px 14px 14px")
            and ov19["cmdBarArcMag"] is True
            and ov19["cmdBarNoZenGlass"] is True
            and ov19["cmdBarBoxPe"] == "none"
            and ov19["cmdBarInpFs"] == "18px"
            and ov19["cmdBarPhFs"] == "18px"
        ), f"Gate 19B {pol} SB108/SB110/SB111/SB112 parity regression: {ov19}"
        sd113 = g19.get("siteDataGrid113")
        exp_tile_bg113 = "rgba(14, 15, 16, 0.06)" if pol == "light" else "rgba(255, 255, 255, 0.075)"
        assert (
            sd113
            and sd113["viewOvfY"] == "auto"
            and sd113["viewSw"] == "none"
            and sd113["addonsPadT"] == "0px"
            and sd113["addonsPadB"] == "0px"
            and sd113["addonsGap"] == "8px"
            and sd113["addonsMask"] == "none"
            and sd113["newBtnBg"] == exp_tile_bg113
            and sd113["newBtnH"] == "32px"
            and sd113["newBtnRad"] == "8px"
            and sd113["innerBtnBg"] == "rgba(0, 0, 0, 0)"
            and sd113["ftrBdrT"] == "0.5px"
            and abs(sd113["tileW"] - 48.0) <= 0.5
            and abs(sd113["tileH"] - 32.0) <= 0.5
            and sd113["row6Fits"] is True
            and sd113["colAligned"] is True
        ), f"Gate 19B {pol} SB113 #zen-unified-site-data-panel zero-occlusion & 48x32 Arc parity fail: {sd113}"
        gl113 = g19.get("glanceSingleRim113")
        assert (
            gl113
            and gl113["ovShd"] == "none"
            and gl113["ovOut"] == "none"
            and gl113["ovBdrT"] == "0px"
            and gl113["ovRad"] == "0px"
            and gl113["ovOvf"] == "visible"
            and gl113["bsBdrT"] == "0px"
            and gl113["bsRad"] == "12px"
            and "0.5px" in gl113["bsShd"]
            and gl113["inactiveShd"] == "none"
            and gl113["inactiveOut"] == "none"
        ), f"Gate 19B {pol} SB113-B Peek single-rim & inactive-deck zero-shadow fail: {gl113}"
        pc113 = g19.get("pinnedChangedSlash113")
        exp_slash_bg = "rgba(0, 0, 0, 0.3)" if pol == "light" else "rgba(255, 255, 255, 0.3)"
        exp_rpb_hov = "rgba(14, 15, 16, 0.05)" if pol == "light" else "rgba(250, 251, 255, 0.1)"
        assert (
            pc113
            and pc113["aftDisp"] == "block"
            and pc113["aftOp"] == "1"
            and pc113["aftBg"] == exp_slash_bg
            and pc113["aftW"] == "4px"
            and pc113["aftH"] == "15px"
            and pc113["aftTf"] == "matrix(1, 0, 0, 1, 0, -7.5)"
            and "data:image/svg+xml" in pc113["aftMask"]
            and pc113["btnW"] == 36.0
            and pc113["btnH"] == 36.0
            and pc113["imgFilter"] == "none"
            and pc113["imgRestOp"] == "0"
            and pc113["stkRestOp"] == "1"
            and pc113["aftHovOp"] == "0"
            and pc113["imgHovOp"] == "1"
            and pc113["stkHovOp"] == "0"
            and pc113["rpbHovBg"] == exp_rpb_hov
            and pc113["lblHovTf"] == "matrix(1, 0, 0, 1, 0, -6.5)"
            and 3.5 <= pc113["lblDelta"] <= 4.5
        ), f"Gate 19B {pol} SB116-A [zen-pinned-changed] Arc SlashView & 36x36 region0 fail: {pc113}"
        cf113 = g19.get("collapsedActiveFolder113")
        exp_fld_hov113 = "rgba(14, 15, 16, 0.05)" if pol == "light" else "rgba(250, 251, 255, 0.1)"
        exp_fld_col113 = "rgba(14, 15, 16, 0.85)" if pol == "light" else "rgba(255, 255, 255, 0.8)"
        assert (
            cf113
            and cf113["restBg"] == "rgba(0, 0, 0, 0)"
            and cf113["restShd"] == "none"
            and cf113["hovBg"] == exp_fld_hov113
            and cf113["lblFs"] == "14px"
            and cf113["lblFw"] == "600"
            and cf113["lblCol"] == exp_fld_col113
            and cf113["strokeVar"].lower() == "#ffffff"
            and cf113["frontVar"].lower() == "#1f2aff"
            and cf113["behindVar"].lower() == "#868cff"
            and cf113["frontSw"] in ("1.25px", "1.5px")
            and cf113["dotsDisp"] != "none"
            and cf113.get("dotsOp") == "1"
            and cf113["customOp"] == "0"
        ), f"Gate 19B {pol} SB114-A collapsed active folder & 3D blue FolderIconView fail: {cf113}"
        sb114 = g19.get("sidebarScrollbar114")
        assert (
            sb114
            and sb114["sbW"] == "thin"
            and sb114["color"] != "rgba(0, 0, 0, 0)"
            and "rgba(" in sb114["sbC"]
        ), f"Gate 19B {pol} SB114-C sidebar scrollbar visibility fail: {sb114}"
    return val


def run_gate20_release_and_updater_lock(raw_css: str) -> dict:
    """Gate 20: 5-way release version parity lock & install.sh semver/local-pin anti-downgrade audit."""
    theme = json.loads((ROOT / "theme.json").read_text(encoding="utf-8"))
    t_ver = theme.get("version", "")
    assert re.match(r"^\d+\.\d+\.\d+$", t_ver), f"Gate 20 FAIL: invalid theme.json version '{t_ver}'"

    cl_text = (ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
    m_cl = re.search(r"^## \[(\d+\.\d+\.\d+)\]\s*-\s*(\d{4}-\d{2}-\d{2})", cl_text, flags=re.M)
    assert m_cl, "Gate 20 FAIL: missing top '## [X.Y.Z] - YYYY-MM-DD' header in CHANGELOG.md"
    cl_ver = m_cl.group(1)

    rm_en = (ROOT / "readme.md").read_text(encoding="utf-8")
    m_en = re.search(r"badge/version-v(\d+\.\d+\.\d+)-", rm_en)
    assert m_en, "Gate 20 FAIL: missing version badge in readme.md"
    en_ver = m_en.group(1)

    rm_zh = (ROOT / "README.zh-CN.md").read_text(encoding="utf-8")
    m_zh = re.search(r"badge/version-v(\d+\.\d+\.\d+)-", rm_zh)
    assert m_zh, "Gate 20 FAIL: missing version badge in README.zh-CN.md"
    zh_ver = m_zh.group(1)

    wave_vers = re.findall(r"WAVE-\d+\s+SB\d+.*?\(v(\d+\.\d+\.\d+)\)", raw_css)
    assert wave_vers, "Gate 20 FAIL: no WAVE-N SB* (vX.Y.Z) version headers found in chrome.css"
    highest_css_ver = max(wave_vers, key=lambda s: tuple(int(x) for x in s.split(".")))

    assert t_ver == cl_ver == en_ver == zh_ver == highest_css_ver, (
        f"Gate 20 FAIL: 5-way version drift! theme.json={t_ver}, CHANGELOG={cl_ver}, "
        f"readme.md={en_ver}, README.zh-CN.md={zh_ver}, chrome.css={highest_css_ver}"
    )

    inst_sh = (ROOT / "install.sh").read_text(encoding="utf-8")
    assert '!= "${REMOTE_VER}"' not in inst_sh and "!= $REMOTE_VER" not in inst_sh, (
        "Gate 20 FAIL: install.sh auto-update.sh uses '!=' version check which downgrades newer local installs!"
    )
    assert "install-state.json" in inst_sh and '[ "${INST_MODE}" = "local" ] && exit 0' in inst_sh, (
        "Gate 20 FAIL: install.sh missing --local install-state.json pin guard in auto-update.sh!"
    )
    assert 'if [ "${CMP}" = "1" ]; then' in inst_sh, (
        "Gate 20 FAIL: install.sh missing strict numeric semver '>' comparison in auto-update.sh!"
    )
    return {
        "locked_version": t_ver,
        "changelog_date": m_cl.group(2),
        "auto_updater_semver_guard": True,
        "local_install_pin_guard": True,
    }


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
    gate19a_info = run_gate19_static(no_comments)
    gate20_info = run_gate20_release_and_updater_lock(css)

    sha16 = hashlib.sha256(css.encode("utf-8")).hexdigest()[:16]
    summary = {
        "status": "ALL_20_GATES_GREEN",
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
        "gate19a_round37_static": gate19a_info,
        "gate20_release_and_updater_lock": gate20_info,
    }
    if "--live-mini" in sys.argv:
        summary["live_mini_gate9d_10c_11b_12b_13b_14b_15b_16b_17b_18b_19b"] = run_live_mini_check()
    print(json.dumps(summary, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
