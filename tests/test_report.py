import json

from siteaudit import audit_target
from siteaudit.report import render_html, write_html, write_json


def test_json_schema(bad_site, tmp_path):
    rep = audit_target(str(bad_site))
    path = write_json(rep, tmp_path / "r.json")
    d = json.loads(path.read_text())
    assert d["schema_version"] == 1
    assert set(d) >= {"overall_score", "grade", "category_scores", "pages", "site_findings", "features", "totals", "generated_at"}
    assert d["totals"]["error"] > 0
    first = d["pages"][0]["findings"][0]
    assert set(first) == {"rule_id", "category", "severity", "message", "page", "line", "hint"}


def test_json_counts_match(bad_site, tmp_path):
    rep = audit_target(str(bad_site))
    d = json.loads(write_json(rep, tmp_path / "r.json").read_text())
    n = len(d["site_findings"]) + sum(len(p["findings"]) for p in d["pages"])
    assert n == sum(d["totals"].values())


def test_html_report_content(bad_site, tmp_path):
    rep = audit_target(str(bad_site))
    h = write_html(rep, tmp_path / "r.html").read_text()
    assert h.startswith("<!DOCTYPE html>") and 'lang="en"' in h
    assert f"{rep.overall}/100" in h and "Modern features detected" in h and "A02" in h
    assert 'name="viewport"' in h and "prefers-color-scheme" in h


def test_html_report_escapes_page_content(make_site):
    site = make_site({"index.html": '<!DOCTYPE html><html lang=en><head><title><script>alert(1)</script></title></head><body><img src="<b>x</b>.png"></body></html>'})
    h = render_html(audit_target(str(site)))
    assert "<script>alert(1)</script>" not in h


def test_html_report_for_clean_site(good_site):
    h = render_html(audit_target(str(good_site)))
    assert "No issues found." in h and "Grade A" in h


def test_html_lists_worst_page_first(bad_site):
    h = render_html(audit_target(str(bad_site)))
    assert h.index("<b>index.html</b>") < h.index("<b>about.html</b>")
