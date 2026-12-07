"""Optional Playwright rendering. Falls back cleanly when Playwright or a browser is missing."""
from __future__ import annotations

import os
from pathlib import Path


def playwright_available() -> bool:
    try:
        import playwright.sync_api  # noqa: F401
        return True
    except Exception:
        return False


def render_html(url: str):
    """Return (html, None) after JavaScript runs, or (None, reason) if rendering is not possible."""
    try:
        from playwright.sync_api import sync_playwright
    except Exception:
        return None, "Playwright is not installed (pip install 'website-audit-tool[render]' && playwright install chromium)"
    try:
        with sync_playwright() as p:
            exe = os.environ.get("SITEAUDIT_CHROME")
            browser = p.chromium.launch(executable_path=exe, args=["--no-sandbox"]) if exe else p.chromium.launch(args=["--no-sandbox"])
            try:
                page = browser.new_page()
                page.goto(url, wait_until="load", timeout=30000)
                return page.content(), None
            finally:
                browser.close()
    except Exception as e:  # browser missing, navigation failure, ...
        return None, f"Rendering failed ({type(e).__name__}: {str(e).splitlines()[0][:120]})"


def to_url(site, key: str) -> str:
    if site.mode == "url":
        return key
    return (Path(site.root) / key).resolve().as_uri()
