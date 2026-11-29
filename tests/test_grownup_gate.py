"""Grown-up gate: the family-to-family messaging pages (Nostr) are not reachable from the kid/family view."""
import ast
import re
from pathlib import Path

import portal_nav

ROOT = Path(__file__).resolve().parents[1]
APP = (ROOT / "app.py").read_text(encoding="utf-8")
GATED = ("💬 Family Messaging", "👥 Family Groups")


def _nav(name):
    for node in ast.walk(ast.parse(APP)):
        if isinstance(node, ast.Assign) and len(node.targets) == 1 and getattr(node.targets[0], "id", "") == name:
            return {k.value: [c.value for c in ast.walk(v) if isinstance(c, ast.Constant) and isinstance(c.value, str)]
                    for k, v in zip(node.value.keys, node.value.values)}
    raise AssertionError(name)


FAMILY, BEHIND = _nav("_NAV_FAMILY"), _nav("_NAV_BEHIND")
flat = lambda d: [t for v in d.values() for t in v]  # noqa: E731


def test_old_nav_kid_view_has_no_messaging_and_admin_view_does():
    assert not set(GATED) & set(flat(FAMILY))
    assert set(GATED) <= set(flat(BEHIND))


def test_grouped_nav_kid_view_has_no_messaging_and_admin_view_does():
    kid = flat(portal_nav.grouped_categories(FAMILY, None))
    assert not set(GATED) & set(kid)
    assert set(GATED) <= set(flat(portal_nav.grouped_categories(FAMILY, BEHIND)))
    assert not set(GATED) & set(flat(portal_nav.GROUPS))


def test_grouped_nav_drops_messaging_even_if_an_old_family_dict_lists_it():
    old = {**FAMILY, "👨‍👩‍👧 Family": FAMILY["👨‍👩‍👧 Family"] + list(GATED)}
    assert not set(GATED) & set(flat(portal_nav.grouped_categories(old, None)))


def test_route_guard_matches_messaging_pages_only():
    for r in ("Family Messaging", "Family Groups", "Family Messages", "💬 Family Messaging"):
        assert portal_nav.grownup_only(r)
    for r in ("Family Games", "Family Lattice", "Family Co-Learning", "Lesson Library", "Oracle", "", None):
        assert not portal_nav.grownup_only(r)


def test_app_blocks_messaging_routes_and_deep_links_without_admin_view():
    guard = 'if _pnav_gate.grownup_only(active) and not st.session_state.get("admin_view"):'
    assert guard in APP and "active = _pnav_gate.BLOCKED_ROUTE" in APP
    first_route = APP.index('if "Lesson Library" in active:')
    assert APP.index("active = st.session_state.active_tab") < APP.index(guard) < first_route
    for r in portal_nav.GROWNUP_ONLY_ROUTES:                       # every messaging route renders after the guard
        assert APP.index(f'if "{r}" in active:') > APP.index(guard)
    keys = set(re.findall(r'"([^"]+)" in active', APP)) | set(re.findall(r'active == "([^"]+)"', APP))
    assert not any(k in portal_nav.BLOCKED_ROUTE for k in keys), "the blocked placeholder must open no page"
