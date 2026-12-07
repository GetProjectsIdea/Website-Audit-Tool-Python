from siteaudit.models import Finding
from siteaudit.scoring import PER_RULE_CAP, WEIGHTS, category_scores, grade, weighted


def f(rule, cat, sev, page="p"):
    return Finding(rule, cat, sev, "m", page)


def test_no_findings_is_perfect():
    s = category_scores([])
    assert s == {c: 100 for c in WEIGHTS} and weighted(s) == 100


def test_severity_costs():
    s = category_scores([f("A1", "accessibility", "error"), f("S1", "seo", "warning"), f("P1", "performance", "info")])
    assert s["accessibility"] == 90 and s["seo"] == 95 and s["performance"] == 99 and s["modern"] == 100


def test_per_rule_cap():
    many = [f("A02", "accessibility", "error") for _ in range(20)]
    assert category_scores(many)["accessibility"] == 100 - 10 * PER_RULE_CAP


def test_cap_is_per_page():
    two = [f("A02", "accessibility", "error", "a")] * 5 + [f("A02", "accessibility", "error", "b")] * 5
    assert category_scores(two)["accessibility"] == 100 - 2 * 10 * PER_RULE_CAP


def test_floor_at_zero():
    lots = [f(f"A{i}", "accessibility", "error") for i in range(30)]
    assert category_scores(lots)["accessibility"] == 0


def test_weights_sum_to_one():
    assert abs(sum(WEIGHTS.values()) - 1) < 1e-9


def test_weighted_mix():
    assert weighted({"accessibility": 0, "seo": 100, "performance": 100, "modern": 100}) == 65


import pytest


@pytest.mark.parametrize("score,g", [(100, "A"), (90, "A"), (89, "B"), (80, "B"), (79, "C"), (70, "C"), (69, "D"), (60, "D"), (59, "F"), (0, "F")])
def test_grade_boundaries(score, g):
    assert grade(score) == g
