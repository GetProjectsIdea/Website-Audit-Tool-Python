"""Link extraction without building a full tree (used by the crawler)."""
from __future__ import annotations

from html.parser import HTMLParser


class _L(HTMLParser):
    def __init__(self):
        super().__init__()
        self.links = []

    def handle_starttag(self, tag, attrs):
        if tag == "a":
            for k, v in attrs:
                if k == "href" and v:
                    self.links.append(v)


def extract_page_links(html: str):
    p = _L()
    try:
        p.feed(html)
    except Exception:  # pragma: no cover
        pass
    return p.links
