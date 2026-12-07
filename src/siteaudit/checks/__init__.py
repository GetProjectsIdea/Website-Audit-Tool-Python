from . import accessibility, seo, performance, modern
from .base import Context

ALL = (accessibility, seo, performance, modern)


def run_page_checks(ctx: Context):
    for mod in ALL:
        mod.check(ctx)
    return ctx.findings
