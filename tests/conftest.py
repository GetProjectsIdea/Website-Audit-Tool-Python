import functools
import http.server
import shutil
import threading
from pathlib import Path

import pytest

from siteaudit.audit import audit_target

FIXTURES = Path(__file__).parent / "fixtures"

PAGE = """<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>A reasonable page title here</title>
<meta name="description" content="A description that is long enough to be useful for search results and shares on social media sites.">
%(head)s</head><body><main><h1>Hello</h1>%(body)s</main></body></html>"""


@pytest.fixture
def good_site():
    return FIXTURES / "good_site"


@pytest.fixture
def bad_site():
    return FIXTURES / "bad_site"


@pytest.fixture
def sample_site():
    return Path(__file__).parent.parent / "examples" / "sample-portfolio"


@pytest.fixture
def make_site(tmp_path):
    """Write files into a temp folder and return its path."""
    def _make(files):
        for name, content in files.items():
            p = tmp_path / name
            p.parent.mkdir(parents=True, exist_ok=True)
            if isinstance(content, bytes):
                p.write_bytes(content)
            else:
                p.write_text(content, "utf-8")
        return tmp_path
    return _make


@pytest.fixture
def rules_for(make_site):
    """audit a single page built from head/body snippets and return the set of rule ids."""
    def _run(body="", head="", css=None, full=None, files=None):
        html = full if full is not None else PAGE % {"head": head, "body": body}
        site = make_site({"index.html": html, **({"style.css": css} if css else {}), **(files or {})})
        rep = audit_target(str(site / "index.html" if not files and not css else site))
        return {f.rule_id for p in rep.pages for f in p.findings if p.url == "index.html"}
    return _run


@pytest.fixture
def served():
    """Serve a folder over HTTP on localhost and yield its base URL."""
    servers = []

    def _serve(folder):
        handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory=str(folder))
        handler.log_message = lambda *a, **k: None
        srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        servers.append(srv)
        return f"http://127.0.0.1:{srv.server_address[1]}/"
    yield _serve
    for s in servers:
        s.shutdown()
        s.server_close()
