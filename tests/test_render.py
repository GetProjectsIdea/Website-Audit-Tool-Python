import builtins
import os
import shutil

import pytest

from siteaudit import audit_target, render
from siteaudit.cli import main


def block_playwright(monkeypatch):
    real = builtins.__import__

    def fake(name, *a, **k):
        if name.startswith("playwright"):
            raise ImportError("blocked for test")
        return real(name, *a, **k)
    monkeypatch.setattr(builtins, "__import__", fake)


def test_render_html_without_playwright_returns_reason(monkeypatch):
    block_playwright(monkeypatch)
    html, why = render.render_html("file:///nope.html")
    assert html is None and "not installed" in why


def test_playwright_available_false_when_blocked(monkeypatch):
    block_playwright(monkeypatch)
    assert render.playwright_available() is False


def test_audit_falls_back_to_static(monkeypatch, good_site):
    block_playwright(monkeypatch)
    r = audit_target(str(good_site), render=True)
    assert r.rendered is False and r.notes and "static parsing" in r.notes[0]
    assert r.overall == 100


def test_cli_render_flag_fallback(monkeypatch, good_site, tmp_path, capsys):
    block_playwright(monkeypatch)
    assert main(["audit", str(good_site), "--out", str(tmp_path), "--render"]) == 0
    assert "note:" in capsys.readouterr().out


def test_render_failure_is_reported(monkeypatch, good_site):
    monkeypatch.setattr(render, "render_html", lambda url: (None, "Rendering failed (boom)"))
    r = audit_target(str(good_site), render=True)
    assert not r.rendered and "boom" in r.notes[0]


def test_render_success_uses_rendered_dom(monkeypatch, make_site):
    site = make_site({"index.html": "<html><body>placeholder</body></html>"})
    dom = ('<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><title>Rendered by JS and ready</title></head>'
           "<body><main><h1>Hi</h1></main></body></html>")
    monkeypatch.setattr(render, "render_html", lambda url: (dom, None))
    r = audit_target(str(site), render=True)
    assert r.rendered and r.pages[0].title == "Rendered by JS and ready"
    assert "A01" not in {f.rule_id for f in r.all_findings()}


def test_to_url_for_folder(make_site):
    from siteaudit.loader import LocalSite
    site = LocalSite(str(make_site({"index.html": "x"})))
    assert render.to_url(site, "index.html").startswith("file://")


CHROME = os.environ.get("SITEAUDIT_CHROME") or shutil.which("google-chrome") or shutil.which("chromium")


@pytest.mark.skipif(not (render.playwright_available() and CHROME), reason="Playwright and a Chrome binary are not available")
def test_real_playwright_render(monkeypatch, make_site):
    monkeypatch.setenv("SITEAUDIT_CHROME", CHROME)
    site = make_site({"index.html": '<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><title>Static title text</title></head>'
                                    '<body><main><h1>Hi</h1><div id="x"></div></main><script>document.getElementById("x").innerHTML=\'<img src="a.png">\'</script></body></html>'})
    r = audit_target(str(site), render=True)
    assert r.rendered and "A02" in {f.rule_id for f in r.all_findings()}
