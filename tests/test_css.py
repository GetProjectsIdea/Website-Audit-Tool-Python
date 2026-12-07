import pytest

from siteaudit.css import (contrast_ratio, detect_features, low_contrast_pairs, parse_color,
                           parse_rules, strip_comments)


@pytest.mark.parametrize("value,rgb", [("#fff", (255, 255, 255)), ("#000000", (0, 0, 0)),
                                       ("rgb(10, 20, 30)", (10, 20, 30)), ("rgba(1,2,3,0.5)", (1, 2, 3)),
                                       ("white", (255, 255, 255)), ("#FF0000 !important", (255, 0, 0))])
def test_parse_color(value, rgb):
    assert parse_color(value) == rgb


@pytest.mark.parametrize("value", ["var(--x)", "transparent", "inherit", "#12", ""])
def test_parse_color_unknown(value):
    assert parse_color(value) is None


def test_contrast_black_on_white_is_21():
    assert round(contrast_ratio((0, 0, 0), (255, 255, 255)), 1) == 21.0


def test_contrast_symmetrical():
    assert contrast_ratio((10, 10, 10), (200, 200, 200)) == contrast_ratio((200, 200, 200), (10, 10, 10))


def test_low_contrast_found_and_good_ignored():
    css = ".a{color:#aaa;background:#fff} .b{color:#111;background:#fff} .c{color:red}"
    bad = low_contrast_pairs(css)
    assert len(bad) == 1 and bad[0][0] == ".a" and bad[0][3] < 3


def test_gradient_backgrounds_skipped():
    assert low_contrast_pairs(".a{color:#fff;background:linear-gradient(red,blue)}") == []


def test_comments_stripped():
    assert "color" not in strip_comments("/* color: red */ a{}")


def test_parse_rules_inside_media():
    rules = list(parse_rules("@media (min-width:1px){ a{color:red} }"))
    assert rules and rules[0][1]["color"] == "red"


def test_feature_detection():
    f = detect_features(":root{--a:1} .g{display:grid} .f{display:flex} @media (x){} a{width:clamp(1rem,2vw,3rem)} "
                        "@container (min-width:1px){} a:has(img){} @media (prefers-reduced-motion: reduce){}")
    for k in ("custom properties", "grid", "flexbox", "media queries", "clamp()", "container queries", ":has()",
              "prefers-reduced-motion"):
        assert f[k], k
    assert not f["prefers-color-scheme"]
