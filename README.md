# Website Audit Tool (Python)

[![CI](https://github.com/GetProjectsIdea/Website-Audit-Tool-Python/actions/workflows/ci.yml/badge.svg)](https://github.com/GetProjectsIdea/Website-Audit-Tool-Python/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)

A small **website audit tool** for student portfolios and static HTML/CSS projects. Point it at a folder, an `.html` file or a URL and it crawls the pages, checks **52 rules** across four areas and writes a self-contained **HTML report** plus a **JSON report**:

| Area | Weight | Examples |
|---|---|---|
| Accessibility (16 rules) | 35% | alt text, form labels, heading order, `lang`, zoom, colour contrast (WCAG 2.2 AA 4.5:1) |
| SEO (13 rules) | 25% | title and description length, canonical, Open Graph, viewport, broken internal links, duplicate titles |
| Performance hints (10 rules) | 20% | image size and format, missing width/height, render-blocking scripts, `@import`, `font-display` |
| Modern HTML/CSS (13 rules) | 20% | doctype, deprecated tags, semantic elements, responsive CSS, floats vs flexbox/grid, `prefers-reduced-motion` |

Zero runtime dependencies (standard library only). **Playwright is optional**: with `--render` the tool audits the DOM after JavaScript runs, and when Playwright or a browser is missing it prints a note and falls back to static parsing, so tests and CI run fully offline.

![Report](docs/screenshots/report.webp)

## Install

```bash
git clone https://github.com/GetProjectsIdea/Website-Audit-Tool-Python.git
cd Website-Audit-Tool-Python
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -e ".[dev]"
# optional: audit JavaScript-rendered pages
pip install -e ".[render]" && playwright install chromium
```

Python 3.10 to 3.13 is supported.

## Use it

```bash
siteaudit audit examples/sample-portfolio              # folder
siteaudit audit my-portfolio/index.html                # single file
siteaudit audit https://example.com --max-pages 10     # URL (same-origin crawl)
siteaudit audit ./site --render                        # use Playwright when available
siteaudit audit ./site --fail-under 80                 # exit code 1 if overall score < 80 (handy in CI)
siteaudit audit ./site --format json --out reports     # JSON only
siteaudit rules --category seo                         # list the rules
```

Reports are written to `siteaudit-report/report.html` and `report.json` by default. Exit codes: `0` ok, `1` score below `--fail-under`, `2` could not load the target.

![CLI](docs/screenshots/cli.webp)

## How scoring works

* Each finding costs points in its category: error 10, warning 5, tip 1 (a rule counts at most 3 times per page, so one repeated mistake cannot zero a category).
* Category score = 100 minus penalties, averaged over pages, minus site-wide findings.
* Overall = weighted average of the four categories (weights above). Grades: A 90+, B 80+, C 70+, D 60+, F below.

The scores are hints, not a certification. Use a full tool such as Lighthouse or axe for a formal audit.

## Project layout

```
src/siteaudit/
  loader.py      LocalSite / RemoteSite: crawl pages, resolve links, read CSS and file sizes
  htmltree.py    tolerant HTML tree with line numbers (standard library parser)
  css.py         CSS rule parsing, colour contrast maths, modern-feature detection
  checks/        accessibility.py, seo.py, performance.py, modern.py
  rules.py       registry of all 52 rules with severity and a fix hint
  scoring.py     findings -> scores and grade
  render.py      optional Playwright rendering with graceful fallback
  report.py      HTML and JSON writers
  cli.py         the siteaudit command
tests/           pytest suite with fixture sites (good_site, bad_site) and a local HTTP server
examples/sample-portfolio/   a deliberately imperfect student portfolio
```

![Architecture](docs/screenshots/architecture.webp)

## Tests

```bash
python -m pytest
```

237 tests run offline: parser edge cases, colour maths, every rule (one test that triggers it and one that does not), scoring, folder and URL crawling against a local `http.server`, report output (including HTML escaping), the CLI and the Playwright fallback. One extra test uses a real browser when Playwright and Chrome are installed (set `SITEAUDIT_CHROME` to point at a binary) and is skipped otherwise.

![pytest](docs/screenshots/pytest.webp)

## Add your own rule

1. Add a line to `src/siteaudit/rules.py` with an id, category, severity, title and hint.
2. Call `ctx.add("X99", "message", line)` from a function in `src/siteaudit/checks/`.
3. Add a firing and a quiet case to `tests/test_checks.py`. `tests/test_rules.py` fails if a rule is registered but never implemented.

## Ideas for next steps

* Expose the audit as an MCP tool so an AI assistant can run it on your project folder.
* Add a `--baseline` option that fails CI only when the score drops.
* Check `<link rel=preload>`, `srcset` sizes and Core Web Vitals through Playwright tracing.

## References

* [WCAG 2.2](https://www.w3.org/TR/WCAG22/) (W3C)
* [Google Search Central SEO Starter Guide](https://developers.google.com/search/docs/fundamentals/seo-starter-guide)
* [web.dev Core Web Vitals](https://web.dev/articles/vitals)
* [GoogleChrome/modern-web-guidance-src](https://github.com/GoogleChrome/modern-web-guidance-src)
* [ChromeDevTools/chrome-devtools-mcp](https://github.com/ChromeDevTools/chrome-devtools-mcp)
* [Playwright for Python](https://playwright.dev/python/docs/intro)

Related article with the full walkthrough: <https://getprojects.org/website-audit-tool-python/>

## License

MIT. See [LICENSE](LICENSE).
