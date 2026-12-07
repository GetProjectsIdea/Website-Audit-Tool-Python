import re

from ..css import detect_features, strip_comments

DEPRECATED = {"font", "center", "marquee", "blink", "big", "strike", "tt", "frame", "frameset", "acronym", "basefont", "u"}
DEPRECATED.discard("u")
PRESENTATIONAL = ("bgcolor", "align", "valign", "cellpadding", "cellspacing", "background", "hspace", "vspace")
SEMANTIC = {"header", "nav", "main", "section", "article", "footer", "aside", "figure"}


def check(ctx):
    d = ctx.doc
    if d.doctype is None or "html" not in d.doctype.lower():
        ctx.add("M01", "No <!DOCTYPE html> at the top of the file.")
    has_charset = any(n.has("charset") for n in d.find_all("meta")) or \
        "charset" in (d.meta(name="content-type") or "").lower() or \
        any(n.get("http-equiv", "").lower() == "content-type" for n in d.find_all("meta"))
    if not has_charset:
        ctx.add("M02", "No charset declaration.")
    seen = set()
    for n in d.nodes:
        if n.tag in DEPRECATED and n.tag not in seen:
            seen.add(n.tag)
            ctx.add("M03", f"<{n.tag}> is obsolete.", n.line)
    shown = 0
    for n in d.nodes:
        for a in PRESENTATIONAL:
            if n.has(a) and n.tag in ("body", "table", "td", "tr", "th", "div", "img", "p", "h1", "h2", "h3") and shown < 5:
                shown += 1
                ctx.add("M04", f"<{n.tag} {a}=...> is a presentational attribute.", n.line)
    divs = len(d.find_all("div"))
    if divs >= 5 and not any(n.tag in SEMANTIC for n in d.nodes):
        ctx.add("M05", f"{divs} <div> elements and no semantic elements.")
    inline = sum(1 for n in d.nodes if n.has("style") and n.tag not in ("html",))
    if inline > 10:
        ctx.add("M06", f"{inline} elements use style=\"...\".")
    for a in d.find_all("a"):
        if a.get("target", "").lower() == "_blank" and "noopener" not in a.get("rel", "").lower() \
                and "noreferrer" not in a.get("rel", "").lower():
            ctx.add("M07", f"Link to {a.get('href', '')} opens a new tab without rel.", a.line)
    css = strip_comments(ctx.css_all)
    feats = detect_features(css)
    uses_layout = feats["flexbox"] or feats["grid"]
    if ctx.css and not feats["media queries"] and not feats["clamp()"] and not uses_layout:
        ctx.add("M08", "No @media queries, flexbox, grid or clamp() found.")
    elif ctx.css and not feats["media queries"] and not d.meta(name="viewport"):
        ctx.add("M08", "No @media queries and no viewport meta tag.")
    if re.search(r"float\s*:\s*(left|right)", css) and not uses_layout:
        ctx.add("M09", "float is used for layout and there is no flexbox or grid.")
    n_imp = len(re.findall(r"!important", css))
    if n_imp > 5:
        ctx.add("M10", f"{n_imp} !important declarations.")
    for n in d.nodes:
        for attr in ("src", "href"):
            v = n.get(attr, "")
            if v.startswith("http://") and n.tag in ("img", "script", "link", "iframe", "source", "video", "audio"):
                ctx.add("M11", f"<{n.tag}> loads {v}.", n.line)
    if re.search(r"@keyframes|animation\s*:|transition\s*:", css) and not feats["prefers-reduced-motion"]:
        ctx.add("M12", "Animations or transitions with no prefers-reduced-motion rule.")
    handlers = [n for n in d.nodes if any(k.startswith("on") and len(k) > 3 and k[2:].isalpha() for k in n.attrs)]
    if handlers:
        ctx.add("M13", f"{len(handlers)} element(s) use inline event handlers such as onclick.", handlers[0].line)
