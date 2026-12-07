import re
from pathlib import Path

import pytest

from siteaudit.rules import RULES

SRC = Path(__file__).parent.parent / "src" / "siteaudit"


def test_rule_ids_unique_and_well_formed():
    for rid, r in RULES.items():
        assert re.fullmatch(r"[ASPM]\d\d", rid) and r.id == rid


@pytest.mark.parametrize("rid", sorted(RULES))
def test_rule_has_hint_and_valid_fields(rid):
    r = RULES[rid]
    assert r.hint.endswith((".", "!")) and len(r.title) > 5
    assert r.category in ("accessibility", "seo", "performance", "modern")
    assert r.severity in ("error", "warning", "info")
    assert rid[0] == {"accessibility": "A", "seo": "S", "performance": "P", "modern": "M"}[r.category]


def test_code_only_uses_registered_rules():
    used = set()
    for f in SRC.rglob("*.py"):
        used |= set(re.findall(r'add\("([ASPM]\d\d)"', f.read_text()))
    assert used and used <= set(RULES)


def test_every_rule_is_implemented():
    used = set()
    for f in SRC.rglob("*.py"):
        used |= set(re.findall(r'add\("([ASPM]\d\d)"', f.read_text()))
    assert set(RULES) <= used, set(RULES) - used
