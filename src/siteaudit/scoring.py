"""Turn findings into 0-100 scores."""
from __future__ import annotations

WEIGHTS = {"accessibility": 0.35, "seo": 0.25, "performance": 0.20, "modern": 0.20}
COST = {"error": 10, "warning": 5, "info": 1}
PER_RULE_CAP = 3   # a rule counts at most this many times per page


def category_scores(findings) -> dict:
    penalty = {c: 0 for c in WEIGHTS}
    counts = {}
    for f in findings:
        key = (f.rule_id, f.page)
        counts[key] = counts.get(key, 0) + 1
        if counts[key] <= PER_RULE_CAP:
            penalty[f.category] += COST[f.severity]
    return {c: max(0, 100 - p) for c, p in penalty.items()}


def weighted(scores: dict) -> int:
    return round(sum(scores[c] * w for c, w in WEIGHTS.items()))


def grade(score: int) -> str:
    for cut, g in ((90, "A"), (80, "B"), (70, "C"), (60, "D")):
        if score >= cut:
            return g
    return "F"
