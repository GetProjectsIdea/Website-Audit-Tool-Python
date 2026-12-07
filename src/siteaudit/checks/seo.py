import json
import re

from ..loader import is_external_ref


def check(ctx):
    d = ctx.doc
    title = d.first("title")
    t = title.text() if title else ""
    if not t:
        ctx.add("S01", "No <title> (or it is empty).")
    elif not 10 <= len(t) <= 60:
        ctx.add("S02", f"Title is {len(t)} characters: \"{t}\".", title.line)
    desc = d.meta(name="description")
    if desc is None or not desc.strip():
        ctx.add("S03", "No meta description.")
    elif not 70 <= len(desc.strip()) <= 160:
        ctx.add("S04", f"Meta description is {len(desc.strip())} characters.")
    if not any(n.get("rel", "").lower() == "canonical" for n in d.find_all("link")):
        ctx.add("S05", "No <link rel=\"canonical\">.")
    og = [p for p in ("og:title", "og:description", "og:image") if not d.meta(prop=p)]
    if og:
        ctx.add("S06", "Missing " + ", ".join(og) + ".")
    if d.meta(name="viewport") is None:
        ctx.add("S07", "No viewport meta tag.")
    robots = (d.meta(name="robots") or "").lower()
    if "noindex" in robots:
        ctx.add("S08", f"robots meta is \"{robots}\".")
    if not any("icon" in n.get("rel", "").lower() for n in d.find_all("link")):
        ctx.add("S09", "No favicon link.")
    site = ctx.site
    for a in d.find_all("a"):
        href = a.get("href", "")
        if not href or is_external_ref(href):
            continue
        key = site.resolve(ctx.page.key, href)
        if key is None or key == ctx.page.key:
            continue
        if site.mode == "url" and not site._same_origin(key):
            continue
        if not site.exists(key):
            ctx.add("S10", f"Link to \"{href}\" does not resolve.", a.line)
    if not any(n.get("type", "").lower() == "application/ld+json" for n in d.find_all("script")):
        ctx.add("S13", "No JSON-LD structured data.")
