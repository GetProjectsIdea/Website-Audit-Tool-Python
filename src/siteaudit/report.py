"""Write the JSON and HTML reports."""
from __future__ import annotations

import html
import json
from pathlib import Path

from .models import Report, count_by_severity

BADGE = {"error": "#b91c1c", "warning": "#b45309", "info": "#1d4ed8"}


def write_json(report: Report, path) -> Path:
    path = Path(path)
    path.write_text(json.dumps(report.to_dict(), indent=2, ensure_ascii=False), "utf-8")
    return path


def _bar(label, score):
    colour = "#15803d" if score >= 80 else "#b45309" if score >= 60 else "#b91c1c"
    return (f'<div class="row"><span>{html.escape(label.title())}</span>'
            f'<div class="bar"><i style="width:{score}%;background:{colour}"></i></div><b>{score}</b></div>')


def render_html(report: Report) -> str:
    e = html.escape
    tot = count_by_severity(report.all_findings())
    parts = [f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Website audit report: {e(report.target)}</title>
<style>
:root{{--bg:#f8fafc;--fg:#0f172a;--card:#fff;--line:#e2e8f0;--muted:#475569}}
body{{font:16px/1.55 system-ui,-apple-system,"Segoe UI",sans-serif;background:var(--bg);color:var(--fg);margin:0}}
main{{max-width:960px;margin:0 auto;padding:24px 16px 64px}}
h1{{margin:.2em 0}} h2{{margin-top:1.8em;border-bottom:2px solid var(--line);padding-bottom:.2em}}
.card{{background:var(--card);border:1px solid var(--line);border-radius:12px;padding:16px;margin:12px 0}}
.hero{{display:flex;gap:24px;align-items:center;flex-wrap:wrap}}
.grade{{font-size:64px;font-weight:800;line-height:1;width:110px;height:110px;border-radius:50%;display:grid;place-items:center;background:#0f172a;color:#fff}}
.row{{display:grid;grid-template-columns:130px 1fr 40px;gap:10px;align-items:center;margin:6px 0}}
.bar{{background:var(--line);border-radius:99px;height:12px;overflow:hidden}} .bar i{{display:block;height:100%}}
.tag{{display:inline-block;color:#fff;border-radius:6px;padding:0 8px;font-size:12px;font-weight:700;text-transform:uppercase}}
table{{border-collapse:collapse;width:100%}} td,th{{border-bottom:1px solid var(--line);padding:6px 8px;text-align:left;vertical-align:top}}
.hint{{color:var(--muted);font-size:14px}} code{{background:#f1f5f9;padding:0 4px;border-radius:4px}}
.yes{{color:#15803d}} .no{{color:#94a3b8}}
@media (prefers-color-scheme:dark){{:root{{--bg:#0b1020;--fg:#e2e8f0;--card:#111a2e;--line:#243049;--muted:#94a3b8}}code{{background:#1e293b}}}}
@media (max-width:600px){{.row{{grid-template-columns:100px 1fr 34px}}}}
</style></head><body><main>
<h1>Website audit report</h1>
<p class="hint">Target: <code>{e(report.target)}</code> · {e(report.mode)} mode · {len(report.pages)} page(s) · generated {e(report.generated_at)}{' · rendered with Playwright' if report.rendered else ' · static parsing'}</p>
<div class="card hero"><div class="grade" aria-label="Grade {e(report.grade)}">{e(report.grade)}</div>
<div style="flex:1;min-width:260px"><h2 style="margin:0;border:0">Overall score: {report.overall}/100</h2>
{''.join(_bar(c, s) for c, s in report.category_scores.items())}
<p class="hint">{tot['error']} error(s) · {tot['warning']} warning(s) · {tot['info']} tip(s)</p></div></div>"""]
    for n in report.notes:
        parts.append(f'<div class="card hint">Note: {e(n)}</div>')
    parts.append("<h2>Modern features detected</h2><div class=\"card\"><ul style=\"columns:2;margin:0\">")
    for k, v in sorted(report.features.items()):
        parts.append(f'<li class="{"yes" if v else "no"}">{"✔" if v else "–"} {e(k)}</li>')
    parts.append("</ul></div>")
    if report.site_findings:
        parts.append("<h2>Site-wide findings</h2>")
        parts.append(_table(report.site_findings, e))
    parts.append("<h2>Pages</h2>")
    for p in sorted(report.pages, key=lambda p: p.score):
        parts.append(f'<details class="card" {"open" if p.findings and len(report.pages) <= 3 else ""}><summary><b>{e(p.url)}</b> · score {p.score} · '
                     f'{len(p.findings)} finding(s) <span class="hint">{e(p.title)}</span></summary>')
        parts.append(_table(p.findings, e) if p.findings else "<p>No issues found.</p>")
        parts.append("</details>")
    parts.append('<p class="hint">Scores follow WCAG 2.2 AA basics, Google Search guidance and web.dev performance advice. '
                 "They are hints, not a certification.</p></main></body></html>")
    return "".join(parts)


def _table(findings, e):
    order = {"error": 0, "warning": 1, "info": 2}
    rows = []
    for f in sorted(findings, key=lambda f: (order[f.severity], f.rule_id)):
        loc = f" (line {f.line})" if f.line else ""
        rows.append(f'<tr><td><span class="tag" style="background:{BADGE[f.severity]}">{e(f.severity)}</span></td>'
                    f'<td><code>{e(f.rule_id)}</code></td><td>{e(f.message)}{e(loc)}<div class="hint">{e(f.hint)}</div></td></tr>')
    return "<table><thead><tr><th>Level</th><th>Rule</th><th>What and how to fix</th></tr></thead><tbody>" + "".join(rows) + "</tbody></table>"


def write_html(report: Report, path) -> Path:
    path = Path(path)
    path.write_text(render_html(report), "utf-8")
    return path
