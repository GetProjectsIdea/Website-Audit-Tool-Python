from __future__ import annotations

from ..models import Finding
from ..rules import RULES


class Context:
    """Everything a check needs to know about one page."""

    def __init__(self, site, page, doc, css):
        self.site = site
        self.page = page          # PageSource
        self.doc = doc            # htmltree.Document
        self.css = css            # list of (label, css text)
        self.findings = []

    @property
    def css_all(self) -> str:
        return "\n".join(t for _, t in self.css)

    def add(self, rule_id: str, message: str, line=None):
        r = RULES[rule_id]
        self.findings.append(Finding(rule_id, r.category, r.severity, message,
                                     self.page.key, line, r.hint))
