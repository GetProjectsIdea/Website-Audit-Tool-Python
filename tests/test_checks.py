"""One test per rule: a snippet that should trigger it and one that should not."""
import pytest

BIG = b"x" * 400_000
MID = b"x" * 150_000

# (rule, body, head, css, files, should_fire)
CASES = [
    # accessibility
    ("A02", '<img src="a.png">', "", None, None, True),
    ("A02", '<img src="a.png" alt="">', "", None, None, False),
    ("A03", '<img src="a.png" alt="IMG_2041.jpg">', "", None, None, True),
    ("A03", '<img src="a.png" alt="Screenshot of the quiz app">', "", None, None, False),
    ("A04", '<input type="text" name="n">', "", None, None, True),
    ("A04", '<label for="n">Name</label><input id="n" type="text">', "", None, None, False),
    ("A04", '<label>Name <input type="text"></label>', "", None, None, False),
    ("A04", '<input type="text" aria-label="Search">', "", None, None, False),
    ("A04", '<input type="submit" value="Go">', "", None, None, False),
    ("A05", '<a href="x.html"></a>', "", None, None, True),
    ("A05", '<a href="x.html"><img src="a.png" alt="Home"></a>', "", None, None, False),
    ("A06", '<a href="x.html">click here</a>', "", None, None, True),
    ("A06", '<a href="x.html">Read the quiz case study</a>', "", None, None, False),
    ("A07", "<button></button>", "", None, None, True),
    ("A07", '<button aria-label="Close"></button>', "", None, None, False),
    ("A09", "<h1>Two</h1>", "", None, None, True),
    ("A10", "<h2>a</h2><h4>b</h4>", "", None, None, True),
    ("A10", "<h2>a</h2><h3>b</h3>", "", None, None, False),
    ("A12", "", '<meta name="viewport" content="width=device-width, user-scalable=no">', None, None, True),
    ("A12", "", '<meta name="viewport" content="width=device-width, maximum-scale=1">', None, None, True),
    ("A13", "", '<link rel="stylesheet" href="style.css">', "p{color:#bbb;background:#fff}", None, True),
    ("A13", "", '<link rel="stylesheet" href="style.css">', "p{color:#222;background:#fff}", None, False),
    ("A14", '<div tabindex="5">x</div>', "", None, None, True),
    ("A14", '<div tabindex="0">x</div>', "", None, None, False),
    ("A15", '<iframe src="https://example.com"></iframe>', "", None, None, True),
    ("A15", '<iframe src="https://example.com" title="Map"></iframe>', "", None, None, False),
    ("A16", '<p id="x">a</p><p id="x">b</p>', "", None, None, True),
    # seo
    ("S05", "", "", None, None, True),
    ("S05", "", '<link rel="canonical" href="https://a.example/">', None, None, False),
    ("S06", "", "", None, None, True),
    ("S06", "", '<meta property="og:title" content="t"><meta property="og:description" content="d"><meta property="og:image" content="i">', None, None, False),
    ("S09", "", "", None, None, True),
    ("S09", "", '<link rel="icon" href="f.svg">', None, None, False),
    ("S10", '<a href="gone.html">Gone page</a>', "", None, None, True),
    ("S10", '<a href="there.html">There page</a>', "", None, {"there.html": "<p>x"}, False),
    ("S10", '<a href="https://example.com/x">External page</a>', "", None, None, False),
    ("S13", "", "", None, None, True),
    ("S13", "", '<script type="application/ld+json">{}</script>', None, None, False),
    ("S08", "", '<meta name="robots" content="noindex, follow">', None, None, True),
    # performance
    ("P01", '<img src="a.png" alt="A chart of scores">', "", None, None, True),
    ("P01", '<img src="a.png" alt="A chart of scores" width="10" height="10">', "", None, None, False),
    ("P02", '<img src="a.png" alt="First" width="1" height="1"><img src="b.png" alt="Second" width="1" height="1">', "", None, None, True),
    ("P02", '<img src="a.png" alt="First" width="1" height="1"><img src="b.png" alt="Second" width="1" height="1" loading="lazy">', "", None, None, False),
    ("P03", '<img src="big.png" alt="Big picture" width="1" height="1">', "", None, {"big.png": BIG}, True),
    ("P04", '<img src="mid.jpg" alt="Mid picture" width="1" height="1">', "", None, {"mid.jpg": MID}, True),
    ("P04", '<img src="mid.webp" alt="Mid picture" width="1" height="1">', "", None, {"mid.webp": MID}, False),
    ("P05", "", '<script src="a.js"></script>', None, None, True),
    ("P05", "", '<script src="a.js" defer></script>', None, None, False),
    ("P05", "", '<script src="a.js" type="module"></script>', None, None, False),
    ("P09", "", '<link rel="stylesheet" href="style.css">', '@import url("x.css");', None, True),
    ("P10", "", '<link rel="stylesheet" href="style.css">', '@font-face{font-family:A;src:url(a.woff2)}', None, True),
    ("P10", "", '<link rel="stylesheet" href="style.css">', '@font-face{font-family:A;src:url(a.woff2);font-display:swap}', None, False),
    ("P08", "", '<link rel="stylesheet" href="style.css">', "a{color:red}\n" * 20000, None, True),
    # modern
    ("M03", "<center>hi</center>", "", None, None, True),
    ("M03", "<marquee>hi</marquee>", "", None, None, True),
    ("M04", '<table bgcolor="#fff"><tr><td>x</td></tr></table>', "", None, None, True),
    ("M06", '<p style="color:red">x</p>' * 11, "", None, None, True),
    ("M07", '<a href="https://example.com" target="_blank">Example site</a>', "", None, None, True),
    ("M07", '<a href="https://example.com" target="_blank" rel="noopener">Example site</a>', "", None, None, False),
    ("M08", "", '<link rel="stylesheet" href="style.css">', "p{color:#111}", None, True),
    ("M08", "", '<link rel="stylesheet" href="style.css">', "p{color:#111}@media (max-width:600px){p{color:#000}}", None, False),
    ("M09", "", '<link rel="stylesheet" href="style.css">', ".a{float:left}@media (x){}", None, True),
    ("M09", "", '<link rel="stylesheet" href="style.css">', ".a{float:left}.b{display:flex}", None, False),
    ("M10", "", '<link rel="stylesheet" href="style.css">', "a{color:red!important}" * 6, None, True),
    ("M11", '<img src="http://example.com/a.png" alt="Remote" width="1" height="1">', "", None, None, True),
    ("M12", "", '<link rel="stylesheet" href="style.css">', "a{transition:color .2s}@media (x){}", None, True),
    ("M12", "", '<link rel="stylesheet" href="style.css">', "a{transition:color .2s}@media (prefers-reduced-motion: no-preference){}", None, False),
    ("M13", '<button onclick="go()">Go</button>', "", None, None, True),
]


@pytest.mark.parametrize("rule,body,head,css,files,fires", CASES,
                         ids=[f"{c[0]}-{'fires' if c[5] else 'quiet'}-{i}" for i, c in enumerate(CASES)])
def test_rule(rules_for, rule, body, head, css, files, fires):
    got = rules_for(body=body, head=head, css=css, files=files)
    assert (rule in got) == fires, got


def test_page_level_structure_rules(rules_for):
    got = rules_for(full="<html><head><title>x</title></head><body><p>hi</p></body></html>")
    assert {"M01", "M02", "A01", "A08", "A11", "S01" if False else "S02", "S03", "S07"} <= got


def test_missing_title(rules_for):
    got = rules_for(full="<!DOCTYPE html><html lang=en><head><meta charset=utf-8></head><body><main><h1>x</h1></main></body></html>")
    assert "S01" in got and "S02" not in got


def test_title_length_and_description_length(rules_for):
    long_t = "T" * 80
    got = rules_for(full=f'<!DOCTYPE html><html lang=en><head><meta charset=utf-8><title>{long_t}</title>'
                         '<meta name="description" content="short"></head><body><main><h1>x</h1></main></body></html>')
    assert {"S02", "S04"} <= got and "S01" not in got and "S03" not in got


def test_clean_page_has_no_errors_or_warnings(rules_for):
    got = rules_for(body="<p>Hello</p>")
    assert not {r for r in got if r[0] in "AM" or r in {"S01", "S03", "S07"}}


def test_m05_divs_without_semantics(rules_for):
    page = '<!DOCTYPE html><html lang=en><head><meta charset=utf-8><title>Title long enough</title></head><body>%s</body></html>'
    assert "M05" in rules_for(full=page % ("<div>x</div>" * 6))
    assert "M05" not in rules_for(full=page % ("<div>x</div>" * 6 + "<footer>f</footer>"))
