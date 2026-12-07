"""Small CSS helpers: rule parsing, colour maths and modern-feature detection."""
from __future__ import annotations

import re

NAMED = {
    "white": (255, 255, 255), "black": (0, 0, 0), "red": (255, 0, 0), "green": (0, 128, 0),
    "blue": (0, 0, 255), "yellow": (255, 255, 0), "gray": (128, 128, 128), "grey": (128, 128, 128),
    "silver": (192, 192, 192), "orange": (255, 165, 0), "lightgray": (211, 211, 211),
    "lightgrey": (211, 211, 211), "navy": (0, 0, 128), "purple": (128, 0, 128), "teal": (0, 128, 128),
    "pink": (255, 192, 203), "lime": (0, 255, 0), "aqua": (0, 255, 255), "darkgray": (169, 169, 169),
}


def strip_comments(css: str) -> str:
    return re.sub(r"/\*.*?\*/", "", css, flags=re.S)


def parse_rules(css: str):
    """Yield (selector, {prop: value}) for each declaration block (nesting is flattened)."""
    css = strip_comments(css)
    for m in re.finditer(r"([^{}]+)\{([^{}]*)\}", css):
        sel = " ".join(m.group(1).split())
        props = {}
        for decl in m.group(2).split(";"):
            if ":" in decl:
                k, v = decl.split(":", 1)
                props[k.strip().lower()] = v.strip().lower()
        yield sel, props


def parse_color(value: str):
    v = value.strip().lower().replace("!important", "").strip()
    if v in NAMED:
        return NAMED[v]
    m = re.fullmatch(r"#([0-9a-f]{3}|[0-9a-f]{6})", v)
    if m:
        h = m.group(1)
        if len(h) == 3:
            h = "".join(c * 2 for c in h)
        return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))
    m = re.fullmatch(r"rgba?\(\s*(\d+)[\s,]+(\d+)[\s,]+(\d+)\s*(?:[,/]\s*[\d.]+%?\s*)?\)", v)
    if m:
        return tuple(min(255, int(x)) for x in m.groups())
    return None


def luminance(rgb) -> float:
    def ch(c):
        c = c / 255
        return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4
    r, g, b = (ch(c) for c in rgb)
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contrast_ratio(fg, bg) -> float:
    a, b = luminance(fg), luminance(bg)
    hi, lo = max(a, b), min(a, b)
    return (hi + 0.05) / (lo + 0.05)


def low_contrast_pairs(css: str, minimum: float = 4.5):
    """Return [(selector, fg, bg, ratio)] for rules that set both colours and fail WCAG AA."""
    out = []
    for sel, props in parse_rules(css):
        fg = parse_color(props.get("color", ""))
        bgv = props.get("background-color") or props.get("background", "")
        bg = parse_color(bgv.split()[0]) if bgv and not bgv.startswith(("url", "linear", "radial")) else None
        if fg and bg:
            ratio = contrast_ratio(fg, bg)
            if ratio < minimum:
                out.append((sel, props.get("color"), bgv.split()[0], round(ratio, 2)))
    return out


_FEATURES = {
    "flexbox": r"display\s*:\s*(inline-)?flex",
    "grid": r"display\s*:\s*(inline-)?grid",
    "custom properties": r"--[\w-]+\s*:",
    "media queries": r"@media",
    "clamp()": r"\bclamp\(",
    "container queries": r"@container",
    ":has()": r":has\(",
    ":focus-visible": r":focus-visible",
    "prefers-color-scheme": r"prefers-color-scheme",
    "prefers-reduced-motion": r"prefers-reduced-motion",
    "aspect-ratio": r"aspect-ratio\s*:",
    "logical properties": r"(margin|padding)-(inline|block)|inset-(inline|block)",
    "dynamic viewport units": r"\d(dvh|svh|lvh)\b",
}


def detect_features(css: str) -> dict:
    css = strip_comments(css).lower()
    return {name: bool(re.search(rx, css)) for name, rx in _FEATURES.items()}
