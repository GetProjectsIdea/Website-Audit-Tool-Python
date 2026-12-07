import re

from ..css import strip_comments
from ..loader import is_external_ref

MODERN = (".webp", ".avif", ".svg")


def check(ctx):
    d, site = ctx.doc, ctx.site
    imgs = d.find_all("img")
    for i, img in enumerate(imgs):
        src = img.get("src", "")
        if not (img.has("width") and img.has("height")) and "aspect-ratio" not in img.get("style", ""):
            ctx.add("P01", f"<img src=\"{src}\"> has no width/height.", img.line)
        if i > 0 and img.get("loading", "").lower() != "lazy":
            ctx.add("P02", f"<img src=\"{src}\"> is not lazy-loaded.", img.line)
        if src and not is_external_ref(src):
            key = site.resolve(ctx.page.key, src)
            sz = site.size(key) if key else None
            if sz and sz > 300_000:
                ctx.add("P03", f"{src} is {sz // 1024} KB.", img.line)
            elif sz and sz > 100_000 and not src.lower().split("?")[0].endswith(MODERN):
                ctx.add("P04", f"{src} ({sz // 1024} KB) is not WebP/AVIF.", img.line)
    head = d.first("head")
    for s in d.find_all("script"):
        if s.get("src") and head is not None and head in list(s.ancestors()):
            if not (s.has("defer") or s.has("async") or s.get("type") == "module"):
                ctx.add("P05", f"<script src=\"{s.get('src')}\"> blocks rendering.", s.line)
    sheets = [n for n in d.find_all("link") if "stylesheet" in n.get("rel", "").lower()]
    scripts = [n for n in d.find_all("script") if n.get("src")]
    if len(sheets) + len(scripts) > 8:
        ctx.add("P06", f"{len(sheets)} stylesheets and {len(scripts)} scripts are requested.")
    if ctx.page.size > 100_000:
        ctx.add("P07", f"HTML is {ctx.page.size // 1024} KB.")
    for label, css in ctx.css:
        raw = len(css.encode())
        if raw > 150_000:
            ctx.add("P08", f"{label} is {raw // 1024} KB.")
        if re.search(r"@import\b", strip_comments(css)):
            ctx.add("P09", f"{label} uses @import.")
        for blk in re.findall(r"@font-face\s*\{([^}]*)\}", strip_comments(css)):
            if "font-display" not in blk:
                ctx.add("P10", f"@font-face in {label} has no font-display.")
