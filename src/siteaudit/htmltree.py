"""A tiny tolerant HTML tree built on the standard library parser.

Student sites are often sloppy (unclosed tags, odd nesting), so the builder
never raises on bad markup. Every node remembers its source line.
"""
from __future__ import annotations

from html.parser import HTMLParser

VOID = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta",
        "param", "source", "track", "wbr", "frame"}
SELF_CLOSING_IMPLIED = {"li", "p", "option", "dt", "dd", "tr", "td", "th"}


class Node:
    __slots__ = ("tag", "attrs", "line", "parent", "children", "chunks")

    def __init__(self, tag, attrs=None, line=0, parent=None):
        self.tag = tag
        self.attrs = attrs or {}
        self.line = line
        self.parent = parent
        self.children = []
        self.chunks = []

    def get(self, name, default=None):
        return self.attrs.get(name, default)

    def has(self, name):
        return name in self.attrs

    def own_text(self):
        return "".join(self.chunks)

    def text(self):
        parts = list(self.chunks)
        for c in self.children:
            if c.tag not in ("script", "style"):
                parts.append(c.text())
        return " ".join("".join(parts).split())

    def ancestors(self):
        n = self.parent
        while n is not None:
            yield n
            n = n.parent

    def iter(self):
        for c in self.children:
            yield c
            yield from c.iter()


class Document:
    def __init__(self):
        self.root = Node("#document")
        self.doctype = None
        self.nodes = []
        self.line_count = 0

    def find_all(self, *tags):
        tags = set(tags)
        return [n for n in self.nodes if n.tag in tags]

    def first(self, tag):
        for n in self.nodes:
            if n.tag == tag:
                return n
        return None

    def meta(self, name=None, prop=None):
        for n in self.find_all("meta"):
            if name and n.get("name", "").lower() == name:
                return n.get("content", "")
            if prop and n.get("property", "").lower() == prop:
                return n.get("content", "")
        return None


class _Builder(HTMLParser):
    def __init__(self, doc):
        super().__init__(convert_charrefs=True)
        self.doc = doc
        self.stack = [doc.root]

    def _line(self):
        return self.getpos()[0]

    def handle_decl(self, decl):
        if decl.lower().startswith("doctype"):
            self.doc.doctype = decl

    def handle_starttag(self, tag, attrs):
        top = self.stack[-1]
        if tag in SELF_CLOSING_IMPLIED and top.tag == tag and len(self.stack) > 1:
            self.stack.pop()
        node = Node(tag, {k.lower(): (v if v is not None else "") for k, v in attrs},
                    self._line(), self.stack[-1])
        self.stack[-1].children.append(node)
        self.doc.nodes.append(node)
        if tag not in VOID:
            self.stack.append(node)

    def handle_startendtag(self, tag, attrs):
        self.handle_starttag(tag, attrs)
        if tag not in VOID and len(self.stack) > 1 and self.stack[-1].tag == tag:
            self.stack.pop()

    def handle_endtag(self, tag):
        for i in range(len(self.stack) - 1, 0, -1):
            if self.stack[i].tag == tag:
                del self.stack[i:]
                return

    def handle_data(self, data):
        self.stack[-1].chunks.append(data)


def parse_html(source: str) -> Document:
    doc = Document()
    doc.line_count = source.count("\n") + 1
    b = _Builder(doc)
    try:
        b.feed(source)
        b.close()
    except Exception:  # pragma: no cover - the stdlib parser is very forgiving
        pass
    return doc
