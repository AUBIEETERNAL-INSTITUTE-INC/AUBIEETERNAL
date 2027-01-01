"""Family Money Night sheets: one page each, learner-safe, deterministic."""

import hashlib
import importlib.util
import json
import re
from pathlib import Path

import pytest

import lesson_library as ll

ROOT = Path(__file__).resolve().parents[1]
_WORD = re.compile(r"[A-Za-z0-9]+(?:'[A-Za-z0-9]+)?")
_BANNED = re.compile(
    r"\b(hash|json|api|tokens?|regex|models?|datasets?|bitcoin|sats|blockchain|"
    r"facebook|instagram|whatsapp|messenger|cisa|fido|google|apple|nakamoto|meta)\b",
    re.I,
)


def _load():
    path = ROOT / "scripts" / "build_family_money_night.py"
    spec = importlib.util.spec_from_file_location("build_family_money_night", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


bfm = _load()


@pytest.fixture(scope="module", autouse=True)
def _sheets_built():
    assert bfm.main() == 0


def _visible(html: str) -> str:
    return bfm.visible_text(html)


def _lesson(path: Path, lesson_id: str = "fake-toy-box") -> ll.Lesson:
    return ll.Lesson(
        id=lesson_id,
        series=ll.SERIES,
        number=99,
        title="Toy box coins",
        md_path=path,
        video_path=None,
        script_path=None,
        younger="",
        older="",
    )


def _pack(path: Path, activity: str, reflection: str, extra_check: str = "Q1. What is money in one sentence?") -> None:
    path.write_text(
        "\n".join([
            "# Lesson 99 — Toy box coins",
            "",
            "## Family Co-Learning Flow",
            "",
            "### 1. Kid-friendly layer",
            "",
            "Money is a tool for a toy box trade. You can swap a drawing for a crayon without getting stuck.",
            "",
            "### 2. Parent coach layer",
            "",
            "A grown-up can ask what the paper coins are for. Keep this a game. [VERIFY: hidden note]",
            "",
            "### 3. Reflection question",
            "",
            reflection,
            "",
            "### 4. Family activity",
            "",
            activity,
            "",
            "### 5. Mark complete",
            "",
            "Suggested XP: 30",
            "",
            "## Appendix",
            "",
            "### Learning goals",
            "",
            "- Say what the paper coins are for.",
            "",
            "### Three common mistakes",
            "",
            "- A favorite toy can matter and still not be money.",
            "",
            "### Check for understanding",
            "",
            extra_check,
            "",
            "**Answers**",
            "",
            "A1. A secret answer that must not appear.",
            "",
            "## Institute version",
            "",
            "not shown",
            "",
        ]),
        encoding="utf-8",
    )


def test_sheets_have_five_parts_three_questions_and_a_word_cap():
    assert bfm.main() == 0
    sheets = [ROOT / rel for rel in ll.FAMILY_NIGHT.values()]
    assert len(sheets) == 8
    for path in sheets:
        html = path.read_text(encoding="utf-8")
        for part in ("id=\"big-idea\"", "id=\"talk\"", "id=\"try\"", "id=\"safety\"", "<footer>"):
            assert part in html
        assert html.count("<li>") == 3
        assert "For a child:" in html and "For a grown-up:" in html
        assert "AUBIEETERNAL Institute. Free from the AUBIEETERNAL Institute." in html
        assert "<script" not in html.lower()
        assert "http:" not in html.lower() and "https:" not in html.lower()
        body_bits = []
        for match in re.finditer(r'id="(?:big-idea|try|safety|next)"[\s\S]*?<p>(.*?)</p>', html):
            body_bits.append(re.sub(r"<[^>]+>", " ", match.group(1)))
        assert len(_WORD.findall(" ".join(body_bits))) <= 180
        assert not _BANNED.search(_visible(html))
        assert "Shortened for one page: yes." in html.split("Show details", 1)[-1]


def test_sheets_leave_out_private_lesson_text():
    for rel in ll.FAMILY_NIGHT.values():
        html = (ROOT / rel).read_text(encoding="utf-8").lower()
        for hidden in ("[verify]", "suggested xp", "a secret answer that must not appear", "draft only", "script.md"):
            assert hidden not in html


def test_next_lesson_stays_inside_the_series():
    first = (ROOT / "family-night/what-is-money-01.html").read_text(encoding="utf-8")
    last_money = (ROOT / "family-night/what-is-money-06.html").read_text(encoding="utf-8")
    pause = (ROOT / "family-night/digital-safety-meta-apps.html").read_text(encoding="utf-8")
    passwords = (ROOT / "family-night/digital-safety-passwords-and-passkeys.html").read_text(encoding="utf-8")
    assert "Next time: Money in and money out." in first
    assert 'id="next"' not in last_money
    assert "Pause before you tap" not in last_money
    assert "Next time: A secret and a second check." in pause
    assert 'id="next"' not in passwords


def test_two_runs_have_the_same_hash():
    first = bfm.main()
    hashes = {
        path.name: hashlib.sha256(path.read_bytes()).hexdigest()
        for path in sorted((ROOT / "family-night").glob("*.html"))
    }
    second = bfm.main()
    again = {
        path.name: hashlib.sha256(path.read_bytes()).hexdigest()
        for path in sorted((ROOT / "family-night").glob("*.html"))
    }
    assert first == 0 and second == 0
    assert hashes == again
    assert "index.html" in hashes and len(hashes) == 9


def test_missing_section_skips_and_removes_a_half_sheet(tmp_path):
    md = tmp_path / "lesson.md"
    _pack(md, activity="", reflection="For kids: What trade got stuck?\n\nFor adults: Which job did you see?")
    text = md.read_text(encoding="utf-8").replace("### 4. Family activity\n\n\n", "")
    md.write_text(text, encoding="utf-8")
    dest = tmp_path / "half.html"
    dest.write_text("half sheet", encoding="utf-8")
    msg = bfm.build_one(_lesson(md), {"title": "Should not be used"}, "", dest)
    assert msg == "skipped fake-toy-box: missing the kid layer or the family activity"
    assert not dest.exists()


def test_missing_questions_skip_and_a_device_activity_is_rewritten(tmp_path):
    md = tmp_path / "lesson.md"
    _pack(md, activity="Draw paper coins. Trade two household items. Give them back.", reflection="Just talk.")
    md.write_text(md.read_text(encoding="utf-8").replace("Q1. What is money in one sentence?", ""), encoding="utf-8")
    msg = bfm.build_one(_lesson(md), None, "", None)
    assert msg == "skipped fake-toy-box: need three talking questions"

    device = tmp_path / "device.md"
    _pack(
        device,
        activity="Open the security settings on one grown-up account.",
        reflection="For kids: What trade got stuck?\n\nFor adults: Which job of money did you see?",
    )
    script = tmp_path / "script.md"
    script.write_text("PRIVATE SCRIPT MARKER\n", encoding="utf-8")
    lesson = _lesson(device)
    lesson = ll.Lesson(
        lesson.id, lesson.series, lesson.number, lesson.title, lesson.md_path,
        None, script, lesson.younger, lesson.older,
    )
    dest = tmp_path / "sheet.html"
    wrote = bfm.build_one(lesson, None, "Money in and money out", dest)
    html = dest.read_text(encoding="utf-8")
    assert wrote == "wrote sheet.html"
    assert "security settings" not in html
    assert "A secret answer that must not appear" not in html
    assert "Suggested XP" not in html
    assert '[VER' + 'IFY]' not in html and "PRIVATE SCRIPT MARKER" not in html
    assert html.count("<li>") == 3
    assert "About 10 minutes." in html
    assert "Next time: Money in and money out." in html


def test_lessons_page_shows_the_link_only_when_the_field_is_set():
    page_path = ROOT / "scripts" / "build_lesson_videos_page.py"
    spec = importlib.util.spec_from_file_location("build_lesson_videos_page", page_path)
    page = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(page)
    base = {
        "id": "example-lesson",
        "tag": "Example",
        "title": "Example lesson",
        "video": "videos/example.mp4",
        "summary": "A short example.",
        "try_it": "Use paper only.",
    }
    plain = page.card(base)
    linked = page.card({**base, "family_night": "family-night/what-is-money-01.html"})
    assert "Print the Family Money Night sheet" not in plain
    assert "Print the Family Money Night sheet" in linked
    assert 'href="family-night/what-is-money-01.html"' in linked
    html = (ROOT / "aubie_ai_video.html").read_text(encoding="utf-8")
    assert html.count("Print the Family Money Night sheet") == 8
    data = json.loads((ROOT / "videos" / "lessons.json").read_text(encoding="utf-8"))
    reel = next(item for item in data["more_reels"] if item["id"] == "one-job-one-yes")
    assert "family_night" not in reel


def test_library_still_loads_and_paths_match_the_builder():
    lessons = ll.library()
    assert len(lessons) == len(ll.catalog()) + len(ll.math_catalog()) + len(ll.coding_catalog()) + len(ll.safety_catalog()) + len(ll.open_catalog()) + len(ll.how_catalog()) + len(ll.wonder_catalog()) + len(ll.family_reel_catalog()) + len(ll.money_basics_catalog()) + len(ll.core_reading_writing_catalog()) + len(ll.quest_planning_catalog()) + len(ll.stoic_practice_catalog()) + len(ll.socratic_discussion_catalog())
    ids = [lesson_id for lesson_id, _next in bfm.SPECS]
    assert ids == list(ll.FAMILY_NIGHT)
    for lesson_id, rel in ll.FAMILY_NIGHT.items():
        assert ll.get(lesson_id).id == lesson_id
        assert (ROOT / rel).is_file()
        assert ll.family_night_path(lesson_id) == rel
        assert ll.family_night_url(lesson_id) == "https://aubieeternal-institute.org/" + rel
    assert ll.family_night_path("intro-python-01") == ""
    assert ll.family_night_url("intro-python-01") == ""
    index = (ROOT / "family-night" / "index.html").read_text(encoding="utf-8")
    assert "✓ Ready" in index
    assert not _BANNED.search(_visible(index))
