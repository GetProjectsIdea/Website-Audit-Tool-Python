import re
from collections import Counter

from ..css import low_contrast_pairs

VAGUE = {"click here", "here", "read more", "more", "link", "this", "learn more", "click"}
BAD_ALT = re.compile(r"^(image|img|photo|picture|screenshot|untitled|banner|logo)?[\s_-]*\d*$|\.(png|jpe?g|gif|webp|svg)$|^(img|dsc|image)[_-]?\d+", re.I)
SKIP_TYPES = {"hidden", "submit", "button", "reset", "image"}


def _name_of(n):
    return (n.text() or n.get("aria-label", "") or n.get("title", "")
            or n.get("aria-labelledby", "")).strip()


def check(ctx):
    d = ctx.doc
    html = d.first("html")
    if html is not None and not html.get("lang", "").strip():
        ctx.add("A01", "The <html> element has no lang attribute.", html.line)
    for img in d.find_all("img"):
        alt = img.get("alt")
        if alt is None:
            ctx.add("A02", f"<img src=\"{img.get('src', '')}\"> has no alt attribute.", img.line)
        elif alt.strip() and BAD_ALT.search(alt.strip()):
            ctx.add("A03", f"Alt text \"{alt}\" does not describe the image.", img.line)
    labels_for = {n.get("for") for n in d.find_all("label") if n.get("for")}
    for inp in d.find_all("input", "select", "textarea"):
        if inp.tag == "input" and inp.get("type", "text").lower() in SKIP_TYPES:
            continue
        wrapped = any(a.tag == "label" for a in inp.ancestors())
        if not (wrapped or inp.get("id") in labels_for and inp.get("id") or inp.get("aria-label")
                or inp.get("aria-labelledby") or inp.get("title")):
            ctx.add("A04", f"<{inp.tag} name=\"{inp.get('name', '')}\"> has no label.", inp.line)
    for a in d.find_all("a"):
        if not a.has("href"):
            continue
        txt = a.text()
        imgs = [i for i in a.iter() if i.tag == "img" and i.get("alt", "").strip()]
        if not (txt or a.get("aria-label") or a.get("title") or imgs):
            ctx.add("A05", f"Link to \"{a.get('href')}\" has no text.", a.line)
        elif txt.lower().strip(" .!>»→") in VAGUE:
            ctx.add("A06", f"Link text \"{txt}\" is vague (goes to {a.get('href')}).", a.line)
    for b in d.find_all("button"):
        if not _name_of(b) and not any(i.get("alt", "").strip() for i in b.iter() if i.tag == "img"):
            ctx.add("A07", "<button> has no text or aria-label.", b.line)
    heads = [n for n in d.nodes if re.fullmatch(r"h[1-6]", n.tag)]
    h1s = [h for h in heads if h.tag == "h1"]
    if not h1s:
        ctx.add("A08", "No <h1> found.")
    elif len(h1s) > 1:
        ctx.add("A09", f"{len(h1s)} <h1> elements found.", h1s[1].line)
    prev = 0
    for h in heads:
        lvl = int(h.tag[1])
        if prev and lvl > prev + 1:
            ctx.add("A10", f"<{h.tag}> follows <h{prev}> with no <h{prev + 1}> in between.", h.line)
        prev = lvl
    if d.first("main") is None and not any(n.get("role") == "main" for n in d.nodes):
        ctx.add("A11", "No <main> element or role=\"main\".")
    for vp in [n.get("content", "") for n in d.find_all("meta") if n.get("name", "").lower() == "viewport"]:
        v = vp.lower().replace(" ", "")
        m = re.search(r"maximum-scale=([\d.]+)", v)
        if "user-scalable=no" in v or "user-scalable=0" in v or (m and float(m.group(1)) < 2):
            ctx.add("A12", f"Viewport \"{vp}\" prevents zooming.")
            break
            break
    for label, css in ctx.css:
        for sel, fg, bg, ratio in low_contrast_pairs(css)[:5]:
            ctx.add("A13", f"{sel}: {fg} on {bg} is {ratio}:1 (needs 4.5:1) in {label}.")
    for n in d.nodes:
        t = n.get("tabindex", "")
        if t.lstrip("-").isdigit() and int(t) > 0:
            ctx.add("A14", f"tabindex=\"{t}\" on <{n.tag}>.", n.line)
    for f in d.find_all("iframe"):
        if not f.get("title", "").strip():
            ctx.add("A15", f"<iframe src=\"{f.get('src', '')}\"> has no title.", f.line)
    ids = Counter(n.get("id") for n in d.nodes if n.get("id"))
    for i, c in ids.items():
        if c > 1:
            ctx.add("A16", f"id=\"{i}\" is used {c} times.")
