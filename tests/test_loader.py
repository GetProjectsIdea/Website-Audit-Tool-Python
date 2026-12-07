import pytest

from siteaudit.loader import LocalSite, RemoteSite, open_site


def test_local_pages_index_first(make_site):
    root = make_site({"zeta.html": "<p>z", "index.html": "<p>i", "sub/page.html": "<p>s", "node_modules/x.html": "<p>n"})
    keys = [p.key for p in LocalSite(str(root)).pages()]
    assert keys[0] == "index.html" and "sub/page.html" in keys and "node_modules/x.html" not in keys


def test_local_single_file(make_site):
    root = make_site({"a.html": "<p>a", "b.html": "<p>b"})
    assert [p.key for p in LocalSite(str(root / "a.html")).pages()] == ["a.html"]


def test_local_max_pages(make_site):
    root = make_site({f"p{i}.html": "<p>x" for i in range(6)})
    assert len(LocalSite(str(root), max_pages=3).pages()) == 3


def test_missing_target():
    with pytest.raises(FileNotFoundError):
        LocalSite("/definitely/not/here")


@pytest.mark.parametrize("page,ref,expected", [
    ("index.html", "about.html", "about.html"),
    ("sub/p.html", "../img/a.png", "img/a.png"),
    ("sub/p.html", "/css/a.css", "css/a.css"),
    ("index.html", "about.html#top", "about.html"),
    ("index.html", "about.html?x=1", "about.html"),
    ("index.html", "https://example.com/x", None),
    ("index.html", "//cdn.example.com/x.js", None),
    ("index.html", "mailto:me@example.com", None),
    ("index.html", "#section", None),
    ("index.html", "../../etc/passwd", "../escaped"),
])
def test_resolve(make_site, page, ref, expected):
    site = LocalSite(str(make_site({"index.html": "<p>"})))
    assert site.resolve(page, ref) == expected


def test_resolve_directory_to_index(make_site):
    site = LocalSite(str(make_site({"index.html": "x", "blog/index.html": "y"})))
    assert site.resolve("index.html", "blog/") == "blog/index.html"
    assert site.resolve("index.html", "blog") == "blog/index.html"


def test_exists_and_size_do_not_escape_root(make_site):
    site = LocalSite(str(make_site({"index.html": "x"})))
    assert site.exists("index.html") and site.size("index.html") == 1
    assert not site.exists("../escaped") and site.size("../escaped") is None


def test_open_site_dispatch(make_site):
    assert isinstance(open_site(str(make_site({"index.html": "x"}))), LocalSite)
    assert isinstance(open_site("http://127.0.0.1:1/"), RemoteSite)


def test_remote_requires_http():
    with pytest.raises(ValueError):
        RemoteSite("ftp://example.com")


def test_remote_crawl_follows_same_origin_links(make_site, served):
    root = make_site({"index.html": '<a href="a.html">a</a> <a href="https://other.example/">o</a> <a href="pic.png">p</a>',
                      "a.html": '<a href="index.html">home</a>', "pic.png": b"x" * 10})
    site = RemoteSite(served(root))
    keys = [p.key.rsplit("/", 1)[-1] for p in site.pages()]
    assert "a.html" in keys and len(keys) == 3 - 1


def test_remote_unreachable_raises():
    with pytest.raises(RuntimeError):
        RemoteSite("http://127.0.0.1:9/", timeout=1).pages()


def test_remote_exists_size_and_cache(make_site, served):
    root = make_site({"index.html": "<p>hi", "img.bin": b"x" * 123})
    base = served(root)
    site = RemoteSite(base)
    assert site.exists(base + "img.bin") and site.size(base + "img.bin") == 123
    assert not site.exists(base + "nope.html") and site.size(base + "nope.html") is None
    assert site.read_text(base + "index.html") == "<p>hi"
