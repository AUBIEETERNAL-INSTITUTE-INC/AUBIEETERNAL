"""Campus prototype: grouped portal nav (flag off by default), the walkable campus page, and their safety rules."""
import ast
import json
import re
from pathlib import Path

import campus_ui
import portal_nav

ROOT = Path(__file__).resolve().parents[1]
APP = (ROOT / "app.py").read_text(encoding="utf-8")
HTML = (ROOT / "campus" / "index.html").read_text(encoding="utf-8")
NEW_PY = [ROOT / "portal_nav.py", ROOT / "campus_ui.py"]
NEW_FILES = NEW_PY + [ROOT / "campus" / "index.html"]
BANNED_WORDS = re.compile(r"(?i)\b(school|class(es|room)?|teachers?|degrees?|grades?|students?|colleges?|universit(y|ies))\b")


def _app_nav() -> dict[str, dict[str, list[str]]]:
    """_NAV_FAMILY and _NAV_BEHIND exactly as app.py defines them (string entries, including the crypto pair)."""
    out = {}
    for node in ast.walk(ast.parse(APP)):
        if isinstance(node, ast.Assign) and len(node.targets) == 1 and getattr(node.targets[0], "id", "") in ("_NAV_FAMILY", "_NAV_BEHIND"):
            out[node.targets[0].id] = {
                k.value: [c.value for c in ast.walk(v) if isinstance(c, ast.Constant) and isinstance(c.value, str)]
                for k, v in zip(node.value.keys, node.value.values)
            }
    return out


NAV = _app_nav()
FAMILY, BEHIND = NAV["_NAV_FAMILY"], NAV["_NAV_BEHIND"]
FAMILY_ENTRIES = {t for v in FAMILY.values() for t in v}
BEHIND_ENTRIES = {t for v in BEHIND.values() for t in v}
ROUTE_KEYS = set(re.findall(r'"([^"]+)" in active', APP)) | set(re.findall(r'active == "([^"]+)"', APP))


def _flat(cats):
    return [t for v in cats.values() for t in v]


# ---- today's nav, measured (so the plan's numbers stay honest) ----
def test_current_nav_counts_match_the_plan():
    # Plan counted 32 family buttons (30 pages) + 39 behind. The grown-up gate moved Family Messaging and
    # Family Groups from the family view into Behind the scenes: 30 buttons (28 pages) + 41 behind, same 69 pages. Lemonade Stand (Dec 1, 2026) adds one: 31 buttons (29 pages), 70 total.
    assert len(FAMILY) == 7 and len(_flat(FAMILY)) == 31 and len(FAMILY_ENTRIES) == 29
    assert len(_flat(BEHIND)) == 41 and len(FAMILY_ENTRIES | BEHIND_ENTRIES) == 70


# ---- grouped nav covers every existing tab ----
def test_family_view_keeps_every_family_tab_once():
    cats = portal_nav.grouped_categories(FAMILY, None)
    flat = _flat(cats)
    assert FAMILY_ENTRIES <= set(flat)
    assert len(flat) == len(set(flat)), "no duplicate buttons in the grouped nav"
    assert set(flat) - FAMILY_ENTRIES == {portal_nav.CAMPUS_TAB}
    assert portal_nav.MORE_GROUP not in cats, "every family tab is placed on purpose, nothing falls into More"


def test_admin_view_keeps_every_tab_and_behind_the_scenes_is_unchanged():
    cats = portal_nav.grouped_categories(FAMILY, BEHIND)
    assert (FAMILY_ENTRIES | BEHIND_ENTRIES) <= set(_flat(cats))
    for group, tabs in BEHIND.items():
        assert cats[group] == tabs


def test_grouped_family_view_is_small_and_friendly():
    cats = portal_nav.grouped_categories(FAMILY, None)
    assert len(cats) <= 7
    assert all(len(t) <= 10 for t in cats.values())
    assert list(cats)[0] == "🏠 Home" and len(cats["🏠 Home"]) <= 5


def test_unknown_new_tab_lands_in_more_instead_of_vanishing():
    cats = portal_nav.grouped_categories({**FAMILY, "🆕 New": ["🆕 Brand New Page"]}, None)
    assert cats[portal_nav.MORE_GROUP] == ["🆕 Brand New Page"]


def test_every_grouped_entry_and_campus_target_is_a_real_route():
    names = {portal_nav.route_name(t) for t in FAMILY_ENTRIES | BEHIND_ENTRIES}
    for entry in _flat(portal_nav.GROUPS):
        assert entry == portal_nav.CAMPUS_TAB or entry in FAMILY_ENTRIES, entry
    assert "Campus Map" in ROUTE_KEYS
    for b in campus_ui.load_buildings(HTML):
        assert b["tab"] in names, b
        assert any(k in b["tab"] for k in ROUTE_KEYS), b


def test_deep_link_only_routes_are_known():
    names = {portal_nav.route_name(t) for t in FAMILY_ENTRIES | BEHIND_ENTRIES}
    orphans = {k for k in ROUTE_KEYS if k not in FAMILY_ENTRIES and not any(k in n for n in names | {"Campus Map"})}
    assert orphans == set(portal_nav.DEEP_LINK_ONLY)


def test_labels_only_rename_known_entries():
    assert set(portal_nav.LABELS) <= FAMILY_ENTRIES


# ---- flag ----
def test_flag_is_on_by_default_and_env_can_turn_it_off():
    assert portal_nav.DEFAULT_ON is True
    assert portal_nav.grouped_nav_enabled({}) is True
    assert portal_nav.grouped_nav_enabled({"AUBIE_PORTAL_GROUPED_NAV": "  "}) is True
    assert portal_nav.grouped_nav_enabled({"AUBIE_PORTAL_GROUPED_NAV": "1"}) is True
    for off in ("0", "false", "off", "no", "OFF"):
        assert portal_nav.grouped_nav_enabled({"AUBIE_PORTAL_GROUPED_NAV": off}) is False


def test_app_hooks_are_behind_the_flag_and_old_nav_is_untouched():
    assert "if _pnav_on:\n        _NAV_CATEGORIES = _pnav.grouped_categories(" in APP
    assert "if _pnav_on:\n                    _label = _pnav.friendly_label(_tab)" in APP
    assert 'if active == "Campus Map" and _pnav.grouped_nav_enabled():' in APP
    assert '"🏫 School": [' in APP and '"🛠️ Behind the scenes": [' in APP


# ---- campus page ----
def test_campus_buildings_cover_matthews_list_and_fit_the_world():
    bs = campus_ui.load_buildings(HTML)
    ids = [b["id"] for b in bs]
    assert len(ids) == len(set(ids))
    assert {"admissions", "math", "science", "reading", "writing", "history", "sovereign", "games", "family"} <= set(ids)
    for b in bs:
        assert 0 < b["x"] and b["x"] + b["w"] < 1600 and 0 < b["y"] and b["y"] + b["h"] < 1000, b
        assert b["status"] in campus_ui.STATUS_TEXT
    for i, a in enumerate(bs):
        for c in bs[i + 1:]:
            apart = a["x"] + a["w"] < c["x"] or c["x"] + c["w"] < a["x"] or a["y"] + a["h"] < c["y"] or c["y"] + c["h"] < a["y"]
            assert apart, (a["id"], c["id"])


def test_embed_switch():
    assert "window.CAMPUS_EMBED = /*EMBED*/false;" in HTML
    assert "window.CAMPUS_EMBED = true;" in campus_ui.embedded_html(HTML)


# ---- safety rules ----
def _visible_copy() -> list[str]:
    text = re.sub(r"<script\b.*?</script>", " ", HTML, flags=re.S)
    text = re.sub(r"<style\b.*?</style>", " ", text, flags=re.S)
    copy = [re.sub(r"<[^>]+>", " ", text)]
    copy += [json.dumps(b) for b in campus_ui.load_buildings(HTML)]
    copy += re.findall(r'"([^"\n]{3,})"', HTML.split('id="campus-buildings"')[1])  # strings inside the page script
    copy += list(portal_nav.GROUPS) + list(portal_nav.LABELS.values()) + [portal_nav.CAMPUS_TAB, portal_nav.MORE_GROUP]
    for p in NEW_PY:
        for node in ast.walk(ast.parse(p.read_text(encoding="utf-8"))):
            if isinstance(node, ast.Call) and getattr(node.func, "attr", "") in {"markdown", "caption", "error", "button"}:
                copy += [a.value for a in ast.walk(node) if isinstance(a, ast.Constant) and isinstance(a.value, str)]
    return copy


def test_learner_facing_copy_avoids_the_banned_words():
    hits = [c for c in _visible_copy() if BANNED_WORDS.search(c)]
    assert not hits, hits


def test_no_outside_urls_cdns_ips_or_private_paths():
    for p in NEW_FILES:
        t = p.read_text(encoding="utf-8")
        assert not re.search(r"(?i)https?://|//cdn|\bcdn\.|\bsrc=\"//", t), p
        assert not re.search(r"\b\d{1,3}(\.\d{1,3}){3}\b", t), p
        assert not re.search(r"(?i)ts\.net|tailscale|/home/|/mnt/|/srv/|@[a-z0-9-]+\.(com|org|me)", t), p
    assert "<script src" not in HTML and "<link" not in HTML and "import(" not in HTML
    assert "fetch(" not in HTML and "XMLHttpRequest" not in HTML and "WebSocket" not in HTML
    assert "connect-src 'none'" in HTML


def test_no_exec_network_or_process_paths_in_new_python():
    banned_calls = {"exec", "eval", "compile", "__import__", "system", "popen", "Popen", "run", "call", "check_output", "spawn"}
    banned_mods = {"subprocess", "socket", "urllib", "requests", "httpx", "http", "ctypes", "pickle", "shutil"}
    for p in NEW_PY:
        for node in ast.walk(ast.parse(p.read_text(encoding="utf-8"))):
            if isinstance(node, (ast.Import, ast.ImportFrom)):
                mods = [a.name for a in node.names] if isinstance(node, ast.Import) else [node.module or ""]
                assert not any(m.split(".")[0] in banned_mods for m in mods), (p, mods)
            if isinstance(node, ast.Call):
                name = getattr(node.func, "id", None) or getattr(node.func, "attr", None)
                owner = getattr(getattr(node.func, "value", None), "id", None)
                if owner == "re" and name == "compile":
                    continue  # re.compile is a regex, not code
                assert name not in banned_calls, (p, name)
        assert "write_text" not in p.read_text(encoding="utf-8") and "open(" not in p.read_text(encoding="utf-8")


def test_portal_links_stay_on_this_site():
    assert 'if (!base.startsWith("/") || base.startsWith("//")) base = "/";' in HTML
