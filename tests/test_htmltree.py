from siteaudit.htmltree import parse_html


def test_basic_tree_and_text():
    d = parse_html("<html><body><h1>Hi <b>there</b></h1><p>One<p>Two</body></html>")
    assert d.first("h1").text() == "Hi there"
    assert [p.text() for p in d.find_all("p")] == ["One", "Two"]


def test_unclosed_li_are_siblings():
    d = parse_html("<ul><li>a<li>b<li>c</ul>")
    assert len(d.first("ul").children) == 3


def test_void_elements_do_not_nest():
    d = parse_html("<p><img src=a.png><br><input name=x>text</p>")
    assert d.first("p").text() == "text"
    assert d.first("img").parent is d.first("p")


def test_line_numbers():
    d = parse_html("<div>\n<p>x</p>\n\n<span>y</span></div>")
    assert d.first("p").line == 2 and d.first("span").line == 4


def test_doctype_detected():
    assert parse_html("<!DOCTYPE html><html></html>").doctype.lower() == "doctype html"
    assert parse_html("<html></html>").doctype is None


def test_valueless_attributes_and_case():
    n = parse_html('<SCRIPT SRC="a.js" DEFER></SCRIPT>').first("script")
    assert n.get("src") == "a.js" and n.has("defer")


def test_stray_end_tags_ignored():
    d = parse_html("</div><p>ok</span></p>")
    assert d.first("p").text() == "ok"


def test_script_text_not_in_text():
    d = parse_html("<div>hi<script>var x = '<b>';</script></div>")
    assert d.first("div").text() == "hi"


def test_meta_helper():
    d = parse_html('<meta name="description" content="d"><meta property="og:title" content="t">')
    assert d.meta(name="description") == "d" and d.meta(prop="og:title") == "t" and d.meta(name="x") is None


def test_ancestors():
    d = parse_html("<label><span><input></span></label>")
    assert "label" in [a.tag for a in d.first("input").ancestors()]
