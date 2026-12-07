"""Command-line interface: siteaudit audit <folder|url>."""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

from . import __version__
from .audit import audit_target
from .report import write_html, write_json
from .rules import RULES


def build_parser():
    p = argparse.ArgumentParser(prog="siteaudit", description="Website audit tool for student portfolios.")
    p.add_argument("--version", action="version", version=f"siteaudit {__version__}")
    sub = p.add_subparsers(dest="cmd", required=True)
    a = sub.add_parser("audit", help="audit a local folder, an .html file or a URL")
    a.add_argument("target")
    a.add_argument("--out", default="siteaudit-report", help="output folder (default: siteaudit-report)")
    a.add_argument("--format", default="html,json", help="comma list of html,json")
    a.add_argument("--max-pages", type=int, default=25)
    a.add_argument("--render", action="store_true", help="render pages with Playwright if available")
    a.add_argument("--fail-under", type=int, default=0, help="exit 1 if the overall score is lower")
    a.add_argument("--quiet", action="store_true")
    r = sub.add_parser("rules", help="list every rule")
    r.add_argument("--category")
    return p


def main(argv=None) -> int:
    args = build_parser().parse_args(argv)
    if args.cmd == "rules":
        for r in RULES.values():
            if not args.category or r.category == args.category:
                print(f"{r.id}  {r.severity:<7} {r.category:<13} {r.title}")
        return 0
    try:
        report = audit_target(args.target, args.max_pages, args.render)
    except (FileNotFoundError, ValueError, RuntimeError) as e:
        print(f"error: {e}", file=sys.stderr)
        return 2
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    fmts = {f.strip() for f in args.format.split(",")}
    written = []
    if "json" in fmts:
        written.append(write_json(report, out / "report.json"))
    if "html" in fmts:
        written.append(write_html(report, out / "report.html"))
    if not args.quiet:
        print(f"Audited {len(report.pages)} page(s) from {report.target}")
        for c, s in report.category_scores.items():
            print(f"  {c:<14}{s:>4}")
        print(f"Overall score: {report.overall}/100 (grade {report.grade})")
        for n in report.notes:
            print(f"note: {n}")
        for w in written:
            print(f"wrote {w}")
    return 1 if report.overall < args.fail_under else 0


if __name__ == "__main__":  # pragma: no cover
    sys.exit(main())
