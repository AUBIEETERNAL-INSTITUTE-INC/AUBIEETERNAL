"""The Institute library layout (flag AUBIE_PORTAL_LIBRARY_LAYOUT, default on)."""

from __future__ import annotations

import ast
import os
import re
from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

import lesson_library as ll
import lesson_tutor as lt
import portal_layout as pl

REPO = Path(__file__).resolve().parents[1]
APP = (REPO / "app.py").read_text(encoding="utf-8")
LAYOUT = (REPO / "portal_layout.py").read_text(encoding="utf-8")
LIBRARY_UI = (REPO / "lesson_library_ui.py").read_text(encoding="utf-8")

BANNED_WORDS = re.compile(
    r"(?i)\b(school|class(es|room)?|teachers?|degrees?|grades?|students?|colleges?|universit(y|ies))\b"
)
BANNED_BRAND = re.compile(
    r"(?i)grok university|\bollie\b|vanhorn|\bts\.net\b|tailscale|spacexsi"
)
PRIVATE_PATH = re.compile(r"(?i)/home/|/mnt/|/srv/")
EMAILISH = re.compile(r"@[a-z0-9-]+\.(com|org|me)")
IPISH = re.compile(r"\b\d{1,3}(\.\d{1,3}){3}\b")


@pytest.fixture(autouse=True)
def tripwire_and_private_paths(monkeypatch, tmp_path):
    def boom(*a, **k):
        raise AssertionError("the model was called from a UI test")
    monkeypatch.setattr(lt, "ollama_chat", boom)
    monkeypatch.setattr(lt, "LOG_FILE", tmp_path / "q.jsonl")
    monkeypatch.setattr(lt, "HOT_FILE", tmp_path / "nohot")


def _text(at):
    parts = (
        [e.value for e in at.markdown]
        + [e.value for e in at.caption]
        + [e.value for e in at.subheader]
        + [e.value for e in at.header]
        + [e.value for e in at.info]
    )
    return "\n".join(parts)


def _home():
    import portal_layout as layout
    layout.inject_chrome_css()
    layout.render_chrome()
    layout.inject_page_css()
    layout.render_home()


def _library():
    import lesson_library_ui
    lesson_library_ui.render("Lesson Library")


def test_flag_is_on_by_default_and_env_can_turn_it_off():
    assert pl.DEFAULT_ON is True
    assert pl.enabled({}) is True
    assert pl.enabled({pl.FLAG_ENV: "  "}) is True
    assert pl.FLAG_ENV == "AUBIE_PORTAL_LIBRARY_LAYOUT"
    for on in ("1", "true", "on", "yes", "TRUE"):
        assert pl.enabled({pl.FLAG_ENV: on}) is True
    for off in ("0", "false", "off", "no", "OFF"):
        assert pl.enabled({pl.FLAG_ENV: off}) is False


def test_app_hooks_are_behind_the_flag_and_the_old_welcome_is_untouched():
    assert "import portal_layout as _playout" in APP
    assert "if _playout.enabled():" in APP
    assert "_playout.render_chrome()" in APP
    assert 'if "Welcome" in active and _playout.enabled():' in APP
    assert "_playout.render_home()" in APP
    assert 'if "Welcome" in active and not _playout.enabled():' in APP
    assert "Powered by Local SI" in APP
    assert "🦅 Welcome to AUBIEETERNAL" in APP
    assert 'lesson_library_ui.render(active)' in APP


def test_grownup_gate_is_unchanged():
    guard = 'if _pnav_gate.grownup_only(active) and not st.session_state.get("admin_view"):'
    assert guard in APP and "active = _pnav_gate.BLOCKED_ROUTE" in APP
    import portal_nav
    assert "Family Messaging" in portal_nav.GROWNUP_ONLY_ROUTES
    assert "Family Groups" in portal_nav.GROWNUP_ONLY_ROUTES
    assert portal_nav.GROWNUP_ONLY == ("💬 Family Messaging", "👥 Family Groups")


def test_brand_is_institute_only_and_logo_file_is_ours():
    assert pl.SITE_NAME == "AUBIEETERNAL Institute"
    assert pl.SITE_URL == "https://aubieeternal-institute.org"
    assert "aubieeternal-institute.org" in pl.FOOTER
    assert pl.LOGO_PATH == REPO / "assets" / "icon" / "icon-master.png"
    assert pl.LOGO_PATH.is_file()
    assert pl.LOGO_PATH.stat().st_size > 1000


def test_tracks_match_the_plan_and_are_in_the_library_or_marked_for_the_map():
    series = pl.track_series()
    assert series == ["What is Money", "Digital Safety", "Open-Source Learning", "Intro to Python"]
    opens = {row["series"]: row["open"] for row in pl.TRACKS}
    assert opens["Open-Source Learning"] == "map"
    assert opens["What is Money"] == opens["Digital Safety"] == opens["Intro to Python"] == "library"


def test_search_track_filter_and_neighbors_are_pure():
    lessons = ll.library()
    money = [item for item in lessons if item.series == "What is Money"]
    assert len(money) == 6
    assert pl.filter_track(lessons, "All") == lessons
    assert pl.filter_track(lessons, "Intro to Python")[0].series == "Intro to Python"
    assert [item.id for item in pl.search_lessons(lessons, "Python")] == ["intro-python-01"]
    assert pl.search_lessons(lessons, "   ") == lessons
    first, second, last = money[0], money[1], money[-1]
    assert pl.neighbors(lessons, first) == (None, second)
    assert pl.neighbors(lessons, second) == (first, money[2])
    assert pl.neighbors(lessons, last) == (money[-2], None)


def test_visible_copy_avoids_banned_words_and_outside_brands():
    files = {"portal_layout.py": LAYOUT, "lesson_library_ui.py": LIBRARY_UI}
    hits = []
    for name, source in files.items():
        tree = ast.parse(source)
        doc_nodes = {
            id(n.body[0].value)
            for n in ast.walk(tree)
            if isinstance(n, (ast.Module, ast.FunctionDef, ast.ClassDef))
            and n.body
            and isinstance(n.body[0], ast.Expr)
        }
        for node in ast.walk(tree):
            if isinstance(node, ast.Constant) and isinstance(node.value, str) and id(node) not in doc_nodes:
                visible = re.sub(r"<[^>]+>", " ", node.value)
                visible = re.sub(r"<style\\b.*?</style>", " ", visible, flags=re.S)
                if BANNED_WORDS.search(visible) or BANNED_BRAND.search(visible):
                    hits.append((name, node.value))
    assert not hits, hits


def test_new_files_have_no_private_hosts_ips_or_foreign_urls():
    for name, source in (("portal_layout.py", LAYOUT), ("lesson_library_ui.py", LIBRARY_UI)):
        assert not PRIVATE_PATH.search(source), name
        assert not EMAILISH.search(source), name
        urls = [u.rstrip(".,)'\"") for u in re.findall("https?://\\S+", source)]
        extra = [u for u in urls if u != "https://aubieeternal-institute.org"]
        assert extra == [], (name, extra)
        assert "Grok University" not in source
        assert "Ollie" not in source
        assert "Vanhorn" not in source
    hook_at = APP.find("import portal_layout as _playout")
    assert hook_at >= 0
    hook = APP[hook_at:hook_at + 2500]
    assert "Grok University" not in hook and "Ollie" not in hook and "Vanhorn" not in hook


def test_layout_list_keeps_existing_buttons_and_adds_chips_and_search(monkeypatch):
    monkeypatch.setenv(pl.FLAG_ENV, "1")
    at = AppTest.from_function(_library, default_timeout=30).run()
    assert not at.exception, at.exception
    text = _text(at)
    assert "Lesson Library" in text and "What is Money" in text
    assert "education, not financial advice" in text
    assert "aubieeternal-institute.org" in text
    assert "Find a lesson" in [e.label for e in at.text_input]
    radios = {r.label: list(r.options) for r in at.radio}
    assert radios["Tracks"][0] == "All"
    assert "What is Money" in radios["Tracks"] and "Digital Safety" in radios["Tracks"] and "Intro to Python" in radios["Tracks"]
    assert radios["Show lessons for"] == ["All", "Younger learners", "Older stretch notes"]
    assert "Family progress" in [b.label for b in at.button]
    assert [b.label for b in at.button if b.label == "Open lesson"] == ["Open lesson"] * len(ll.library())


def test_layout_lesson_page_has_modes_tutor_notes_neighbors_and_video(monkeypatch):
    monkeypatch.setenv(pl.FLAG_ENV, "1")
    at = AppTest.from_function(_library, default_timeout=30).run()
    at.button(key="ll_open_what-is-money-01").click().run()
    assert not at.exception, at.exception
    text = _text(at)
    assert "Ask the tutor" in text and "This tutor can only help with this lesson." in text
    assert "education, not financial advice" in text and "not a person" in text and "not for emergencies" in text
    assert "don't type names" in text
    modes = next(r for r in at.radio if r.label == "Show this part")
    assert list(modes.options) == ["Read", "Practice", "Ask the tutor"]
    labels = [e.label for e in at.expander]
    assert "Read: for younger learners" in labels and "Read: for the grown-up guide" in labels
    assert at.text_area(key="ll_q_what-is-money-01").max_chars == lt.MAX_CHARS
    assert any(b.label == "Ask" for b in at.button)
    assert any(b.label.endswith("All lessons") for b in at.button)
    assert any(b.label == "Next →" for b in at.button)
    assert "Next: Lesson 2:" in text
    assert len(at.get("video")) == 1


def test_layout_back_button_returns_to_the_list(monkeypatch):
    monkeypatch.setenv(pl.FLAG_ENV, "1")
    at = AppTest.from_function(_library, default_timeout=30).run()
    at.button(key="ll_open_what-is-money-04").click().run()
    at.button(key="ll_back").click().run()
    assert not at.exception, at.exception
    assert [b.label for b in at.button if b.label == "Open lesson"] == ["Open lesson"] * len(ll.library())


def test_home_shows_institute_hero_tracks_and_shortcuts(monkeypatch):
    monkeypatch.setenv(pl.FLAG_ENV, "1")
    at = AppTest.from_function(_home, default_timeout=30).run()
    assert not at.exception, at.exception
    text = _text(at)
    assert "AUBIEETERNAL Institute" in text
    assert "A free learning program for families." in text
    assert "aubieeternal-institute.org" in text
    assert "What is Money" in text and "Digital Safety" in text
    assert "Open-Source Learning" in text and "Intro to Python" in text
    assert "Ask the tutor is in every lesson" in text
    labels = [b.label for b in at.button]
    assert "Open the Lesson Library" in labels
    assert "Family Games" in labels and "Family progress" in labels
    assert "Open the Learning Map" in labels
    assert all("Grok" not in t and "Ollie" not in t and "University" not in t for t in labels)


def test_flag_off_library_is_the_original_list(monkeypatch):
    monkeypatch.setenv(pl.FLAG_ENV, "0")
    at = AppTest.from_function(_library, default_timeout=30).run()
    assert not at.exception, at.exception
    text = _text(at)
    assert "Lesson Library" in text
    assert [b.label for b in at.button] == ["Family progress"] + ["Open lesson"] * len(ll.library())
    assert list(at.radio[0].options) == ["All", "Younger learners", "Older stretch notes"]
    assert "Find a lesson" not in [e.label for e in at.text_input]


def test_continue_lesson_uses_session_then_progress():
    lessons = ll.library()
    assert pl.continue_lesson(lessons, {}) is None
    chosen = lessons[2]
    assert pl.continue_lesson(lessons, {"ll_open": chosen.id}) is chosen
    assert pl.continue_lesson(lessons, {pl.STATE_CONTINUE: chosen.id}) is chosen


def test_live_portal_reloads_stale_layout_modules():
    """The long-running portal keeps imported modules; app.py must reload stale layout copies."""
    assert 'if _ll_live is not None and not hasattr(_ll_live, "_render_list_layout"):' in APP
    assert "_il_mods.reload(_ll_live)" in APP
    assert 'getattr(_pl_live, "_aubie_disk_mtime", None) != _pl_disk' in APP
    assert "_il_mods.reload(_pl_live)" in APP
    unlock = "from portal_nav import try_unlock_admin as _pnav_gate_unlock"
    assert APP.index(unlock) < APP.index("_il_mods.reload(_ll_live)")


def test_lesson_library_path_insert_is_guarded():
    assert "if str(_ll_dir) not in _ll_sys.path:" in APP
    assert "            _ll_sys.path.insert(0, str(_ll_dir))" in APP

