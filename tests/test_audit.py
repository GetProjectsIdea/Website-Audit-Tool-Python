import json

import pytest

from siteaudit import audit_target
from siteaudit.rules import RULES


def ids(report):
    return {f.rule_id for f in report.all_findings()}


def test_good_site_scores_perfectly(good_site):
    r = audit_target(str(good_site))
    assert r.overall == 100 and r.grade == "A" and not r.all_findings()
    assert len(r.pages) == 2 and r.mode == "folder"


def test_bad_site_scores_poorly(bad_site):
    r = audit_target(str(bad_site))
    assert r.overall < 70 and r.grade in ("D", "F", "C")
    assert r.category_scores["seo"] < 70


def test_bad_site_triggers_wide_range_of_rules(bad_site):
    got = ids(audit_target(str(bad_site)))
    expected = {"A01", "A02", "A03", "A04", "A05", "A06", "A07", "A09", "A13", "A14", "A15", "A16", "M01", "M03",
                "M04", "M07", "M09", "M10", "M11", "M12", "M13", "P05", "P09", "P10", "S01", "S03", "S10", "S11", "S08"}
    assert expected <= got, expected - got


def test_site_wide_duplicate_titles(bad_site):
    r = audit_target(str(bad_site))
    dup = [f for f in r.site_findings if f.rule_id == "S11"]
    assert len(dup) == 1 and "projects.html" in dup[0].message


def test_robots_sitemap_found_in_good_site(good_site):
    assert "S12" not in ids(audit_target(str(good_site)))


def test_robots_sitemap_missing_in_bad_site(bad_site):
    assert "S12" in {f.rule_id for f in audit_target(str(bad_site)).site_findings}


def test_good_beats_sample_beats_bad(good_site, sample_site, bad_site):
    g, s, b = (audit_target(str(p)).overall for p in (good_site, sample_site, bad_site))
    assert g > s > b


def test_sample_portfolio_flags_big_image_and_alt(sample_site):
    got = ids(audit_target(str(sample_site)))
    assert {"P03", "A03", "A04", "A06", "M07", "A13"} <= got


def test_every_finding_uses_registered_rule(bad_site, sample_site):
    for p in (bad_site, sample_site):
        for f in audit_target(str(p)).all_findings():
            r = RULES[f.rule_id]
            assert (f.category, f.severity) == (r.category, r.severity) and f.hint


def test_single_file_audit(good_site):
    r = audit_target(str(good_site / "index.html"))
    assert [p.url for p in r.pages] == ["index.html"]


def test_empty_folder_raises(tmp_path):
    with pytest.raises(RuntimeError):
        audit_target(str(tmp_path))


def test_url_mode(good_site, served):
    r = audit_target(served(good_site))
    assert r.mode == "url" and len(r.pages) == 2 and r.overall >= 95


def test_url_mode_finds_broken_link(bad_site, served):
    r = audit_target(served(bad_site))
    assert "S10" in ids(r)


def test_page_scores_in_range(bad_site):
    for p in audit_target(str(bad_site)).pages:
        assert 0 <= p.score <= 100
        assert all(0 <= v <= 100 for v in p.scores.values())


def test_features_detected(good_site, bad_site):
    g = audit_target(str(good_site)).features
    assert g["flexbox"] and g["grid"] and g["custom properties"] and g["semantic HTML"] and g["lazy loading"]
    b = audit_target(str(bad_site)).features
    assert not b["grid"] and not b["semantic HTML"]


def test_max_pages_respected(bad_site):
    assert len(audit_target(str(bad_site), max_pages=1).pages) == 1


def test_report_is_json_serialisable(bad_site):
    json.dumps(audit_target(str(bad_site)).to_dict())
