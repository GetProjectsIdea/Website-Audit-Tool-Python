"""Data classes shared by every part of the audit."""
from __future__ import annotations

from dataclasses import dataclass, field, asdict

CATEGORIES = ("accessibility", "seo", "performance", "modern")
SEVERITIES = ("error", "warning", "info")


@dataclass(frozen=True)
class Rule:
    id: str
    category: str
    severity: str
    title: str
    hint: str


@dataclass
class Finding:
    rule_id: str
    category: str
    severity: str
    message: str
    page: str
    line: int | None = None
    hint: str = ""

    def to_dict(self) -> dict:
        return asdict(self)


@dataclass
class PageResult:
    url: str
    title: str
    bytes: int
    scores: dict
    score: int
    findings: list = field(default_factory=list)

    def to_dict(self) -> dict:
        d = asdict(self)
        d["findings"] = [f.to_dict() if hasattr(f, "to_dict") else f for f in self.findings]
        return d


@dataclass
class Report:
    target: str
    mode: str
    generated_at: str
    overall: int
    grade: str
    category_scores: dict
    pages: list
    site_findings: list
    features: dict
    rendered: bool = False
    notes: list = field(default_factory=list)
    version: str = "1.0.0"

    def all_findings(self) -> list:
        out = list(self.site_findings)
        for p in self.pages:
            out.extend(p.findings)
        return out

    def to_dict(self) -> dict:
        return {
            "schema_version": 1,
            "tool_version": self.version,
            "target": self.target,
            "mode": self.mode,
            "rendered": self.rendered,
            "generated_at": self.generated_at,
            "overall_score": self.overall,
            "grade": self.grade,
            "category_scores": self.category_scores,
            "features": self.features,
            "notes": self.notes,
            "site_findings": [f.to_dict() for f in self.site_findings],
            "pages": [p.to_dict() for p in self.pages],
            "totals": count_by_severity(self.all_findings()),
        }


def count_by_severity(findings) -> dict:
    out = {s: 0 for s in SEVERITIES}
    for f in findings:
        out[f.severity] += 1
    return out
