"""Orchestrates loading, checking and scoring."""
from __future__ import annotations

import datetime as dt
import posixpath
from collections import defaultdict

from . import render as _render
from .checks import Context, run_page_checks
from .css import detect_features
from .htmltree import parse_html
from .loader import PageSource, is_external_ref, open_site
from .models import Finding, PageResult, Report
from .rules import RULES
from .scoring import WEIGHTS, category_scores, grade, weighted


def collect_css(site, page: PageSource, doc):
    css = []
    for i, st in enumerate(doc.find_all("style"), 1):
        css.append((f"<style> #{i} in {page.key}", st.own_text()))
    for ln in doc.find_all("link"):
        if "stylesheet" in ln.get("rel", "").lower() and ln.get("href"):
            href = ln.get("href")
            if is_external_ref(href):
                continue
            key = site.resolve(page.key, href)
            if key is None:
                continue
            if site.mode == "url" and not site._same_origin(key):
                continue
            text = site.read_text(key)
            if text is not None:
                css.append((key, text))
    return css


def _site_findings(site, results, docs):
    out = []

    def add(rule_id, message, page=""):
        r = RULES[rule_id]
        out.append(Finding(rule_id, r.category, r.severity, message, page, None, r.hint))

    titles = defaultdict(list)
    for key, doc in docs.items():
        t = doc.first("title")
        if t and t.text():
            titles[t.text().strip().lower()].append(key)
    for t, keys in titles.items():
        if len(keys) > 1:
            add("S11", f"{len(keys)} pages share the title \"{t}\": {', '.join(keys[:4])}.", keys[0])
    first = next(iter(docs), None)
    if first is not None:
        if site.mode == "folder":
            has = site.exists("robots.txt") or site.exists("sitemap.xml")
            both = site.exists("robots.txt") and site.exists("sitemap.xml")
        else:
            base = site.target
            from urllib.parse import urljoin
            both = site.exists(urljoin(base, "/robots.txt")) and site.exists(urljoin(base, "/sitemap.xml"))
        if not both:
            add("S12", "robots.txt and/or sitemap.xml not found at the site root.", first)
    return out


def audit_target(target: str, max_pages: int = 25, render: bool = False, now=None) -> Report:
    site = open_site(target, max_pages)
    pages = site.pages()
    if not pages:
        raise RuntimeError("No HTML pages found to audit.")
    notes, rendered = [], False
    results, docs = [], {}
    feature_union = defaultdict(bool)
    for page in pages:
        html = page.html
        if render:
            got, why = _render.render_html(_render.to_url(site, page.key))
            if got:
                html, rendered = got, True
            else:
                notes.append(f"{page.key}: {why}. Used static parsing instead.")
        doc = parse_html(html)
        docs[page.key] = doc
        css = collect_css(site, page, doc)
        ctx = Context(site, page, doc, css)
        findings = run_page_checks(ctx)
        for k, v in detect_features("\n".join(t for _, t in css)).items():
            feature_union[k] = feature_union[k] or v
        title = doc.first("title")
        scores = category_scores(findings)
        results.append(PageResult(page.key, title.text() if title else "", page.size, scores, weighted(scores), findings))
        _html_features(doc, feature_union)
    site_findings = _site_findings(site, results, docs)
    site_pen = category_scores(site_findings)
    cats = {}
    for c in WEIGHTS:
        avg = sum(p.scores[c] for p in results) / len(results)
        cats[c] = max(0, round(avg - (100 - site_pen[c])))
    overall = weighted(cats)
    now = now or dt.datetime.now(dt.timezone.utc)
    return Report(target=site.target, mode=site.mode, generated_at=now.strftime("%Y-%m-%dT%H:%M:%SZ"),
                  overall=overall, grade=grade(overall), category_scores=cats, pages=results,
                  site_findings=site_findings, features=dict(feature_union), rendered=rendered, notes=notes)


def _html_features(doc, feats):
    feats["semantic HTML"] = feats["semantic HTML"] or any(
        n.tag in ("header", "nav", "main", "footer", "section", "article") for n in doc.nodes)
    feats["responsive images (srcset/picture)"] = feats["responsive images (srcset/picture)"] or any(
        n.tag == "picture" or n.has("srcset") for n in doc.nodes)
    feats["lazy loading"] = feats["lazy loading"] or any(n.get("loading") == "lazy" for n in doc.nodes)
