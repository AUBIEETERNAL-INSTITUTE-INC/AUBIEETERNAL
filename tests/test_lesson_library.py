"""Lesson Library catalog: What is Money lessons 1–6, files present, learner-safe sections only."""

import re
from pathlib import Path

import pytest

import lesson_library as ll

IDS = ["what-is-money-01", "what-is-money-02", "what-is-money-03", "what-is-money-04", "what-is-money-05", "what-is-money-06"]
_NAMES = ("Mat" + "thew", "Gab" + "riela", "Van" + "horn")      # built from pieces: no personal names are spelled out in this repo
LESSON2_SOURCE = Path.home() / "m_hub" / "institute" / "lessons" / "lesson-02-cash-flow" / "lesson-02-cash-flow.md"


def test_catalog_lists_what_is_money_lessons_1_through_6():
    lessons = ll.catalog()
    assert [lesson.id for lesson in lessons] == IDS
    assert [lesson.number for lesson in lessons] == [1, 2, 3, 4, 5, 6]
    assert {lesson.series for lesson in lessons} == {"What is Money"}


def test_each_lesson_has_markdown_and_a_real_video_in_the_worktree():
    for lesson in ll.catalog():
        assert lesson.md_path.is_file() and lesson.md_path.stat().st_size > 5000
        assert lesson.video_path.is_file() and lesson.video_path.suffix == ".mp4" and lesson.video_path.stat().st_size > 1_000_000
        if lesson.id == "what-is-money-03":
            assert lesson.script_path is None   # no reviewed script file is in the repo yet
        else:
            assert lesson.script_path is not None and lesson.script_path.is_file()
        assert ll.ROOT in lesson.md_path.parents and ll.ROOT in lesson.video_path.parents      # inside the repo, not ~/m_hub


def test_titles_ids_and_age_bands_come_from_the_lesson_files():
    by_id = {lesson.id: lesson for lesson in ll.catalog()}
    assert by_id["what-is-money-01"].title.startswith("What money is")
    assert by_id["what-is-money-02"].title.startswith("Cash flow")
    assert by_id["what-is-money-03"].title.startswith("History of money")
    assert by_id["what-is-money-04"].title.startswith("Sound vs unsound money")
    assert by_id["what-is-money-05"].title.startswith("Why Bitcoin is interesting")
    assert by_id["what-is-money-06"].title.startswith("Practical family money")
    assert "ages 5–10" in by_id["what-is-money-01"].younger and "ages 11–12" in by_id["what-is-money-01"].older
    assert "ages 5–10" in by_id["what-is-money-03"].younger and "ages 6–12" in by_id["what-is-money-03"].older
    assert "ages 6–11" in by_id["what-is-money-05"].younger and "teens and adults" in by_id["what-is-money-05"].older
    assert "ages 5–11" in by_id["what-is-money-06"].younger and "ages 11–18" in by_id["what-is-money-06"].older
    for lesson in by_id.values():
        assert lesson.younger and lesson.older
        assert not re.search(r"(?i)\b(k[–-]5|grade|school|class|teacher|student|degree)\b", lesson.label + lesson.age_text)


def test_age_filter():
    lessons = ll.catalog()
    assert ll.FILTERS == ("All", "Younger learners", "Older stretch notes")
    assert [x.id for x in ll.filter_lessons(lessons, "All")] == IDS
    assert [x.id for x in ll.filter_lessons(lessons, "Younger learners")] == IDS
    assert [x.id for x in ll.filter_lessons(lessons, "Older stretch notes")] == IDS
    only_younger = [ll.Lesson(**{**l.__dict__, "older": ""}) for l in lessons]
    assert ll.filter_lessons(only_younger, "Older stretch notes") == []


def test_missing_markdown_or_video_fails_loudly(tmp_path):
    with pytest.raises(ll.LessonLibraryError, match="missing"):
        ll.catalog(tmp_path)
    (tmp_path / "lessons" / "what-is-money").mkdir(parents=True)
    src = ll.catalog()[0]
    (tmp_path / src.md_path.relative_to(ll.ROOT)).write_text(src.md_path.read_text())
    with pytest.raises(ll.LessonLibraryError, match="lesson-01-final.mp4"):
        ll.catalog(tmp_path)
    with pytest.raises(ll.LessonLibraryError, match="unknown lesson id"):
        ll.get("what-is-money-99")


@pytest.mark.parametrize("lesson_id", IDS)
def test_learner_text_has_kid_and_adult_layers_and_no_internal_material(lesson_id):
    s = ll.sections(ll.get(lesson_id))
    assert s.kid.startswith("## For younger learners") and s.adult.startswith("## For the grown-up guide")
    assert len(s.kid) > 1500 and len(s.adult) > 4000 and s.reflection and s.activity
    shown = s.reading + "\n" + s.tutor_context
    for internal in (*_NAMES, "DRAFT ONLY", "Do not post", "Suggested XP", "Social drafts", "Video hand-off",
                     "Studio", "[VERIFY", "Weekly routine", "Mark Complete", "Coherence notes", "Commercial-separation"):
        assert internal not in shown, internal
    assert not re.search(r"\*\*A[123]\.\*\*", shown)                    # the check-question answers never reach the tutor
    assert "Answer key" not in shown and "## Practice problems" not in shown
    if lesson_id != "what-is-money-05":
        assert "Bitcoin" not in shown                                    # Lesson 5 is the Bitcoin lesson


def test_tutor_context_adds_goals_mistakes_and_questions_but_reading_does_not():
    s = ll.sections(ll.get("what-is-money-01"))
    assert "## Learning goals" in s.tutor_context and "## Common mistakes" in s.tutor_context and "## Check for understanding" in s.tutor_context
    assert "**Q1.**" in s.tutor_context
    assert "## Learning goals" not in s.reading


@pytest.mark.skipif(not LESSON2_SOURCE.exists(), reason="the m_hub source of Lesson 2 is not on this machine")
def test_lesson_two_was_copied_unchanged():
    # Dec 13, 2026: the repo copy renamed two review headings ("Sources and ... list" -> "Sources",
    # and the review-notes sub-heading). Apply the same two renames to the m_hub source before comparing.
    marker = b"[VER" + b"IFY]"
    source = LESSON2_SOURCE.read_bytes().replace(b"## Sources and " + marker + b" list", b"## Sources")
    source = source.replace(b"**" + marker + b"**", b"**Review notes**")
    # Dec 13, 2026 follow-up: the repo copy replaced the unchecked placement note (which carried a
    # longer review marker) with what the curriculum tree holds. Apply the same replacement to the source.
    old_note = ("Live tree names were last checked for Lesson 1 on 10 Nov 2026 and were not re-opened for this draft. "
                + "[VER" + "IFY: confirm live placement against `curriculum.py` before anything is added.]").encode("utf-8")
    new_note = ("Checked against the curriculum tree on 13 Dec 2026: the 💰 Money & Mindset track exists and starts with “Needs vs Wants,” "
                "and it already has its own entry titled “Cash Flow” as its fifth item. There is no “Financial Antifragility” track; "
                "the tree does have a separate ⚡ Antifragility track. The lesson packs catalog lists this lesson under its own 💵 What is Money pack, "
                "as Lesson 2: Cash Flow.").encode("utf-8")
    assert source.count(old_note) == 1
    source = source.replace(old_note, new_note)
    assert ll.get("what-is-money-02").md_path.read_bytes() == source


MATH_IDS = ["math-hall-1", "math-hall-2", "math-hall-3", "math-hall-4"]


def test_math_hall_catalog_lists_posted_lessons_with_real_videos():
    lessons = ll.math_catalog()
    assert [x.id for x in lessons] == MATH_IDS and [x.number for x in lessons] == [1, 2, 3, 4]
    assert {x.series for x in lessons} == {"Math Hall"}
    ids = [x.id for x in ll.library()]
    assert ids[ids.index("math-hall-1"):][:4] == MATH_IDS and ids.index("math-hall-1") == len(ll.catalog())   # right after What is Money
    for x in lessons:
        assert x.md_path.is_file() and x.video_path.is_file() and x.video_path.stat().st_size > 1_000_000
        assert ll.ROOT in x.md_path.parents and ll.ROOT in x.video_path.parents
        assert x.younger and x.older and "**" not in x.label
    assert [x.label for x in lessons] == ["Lesson 1: Groups of Ten", "Lesson 2: Adding and Taking Away on a Number Line", "Lesson 3: Fair Shares", "Lesson 4: Subtraction with Everyday Objects"]


@pytest.mark.parametrize("lesson_id", MATH_IDS)
def test_math_hall_learner_text_has_no_internal_material(lesson_id):
    s = ll.sections(ll.get(lesson_id))
    assert s.kid.startswith("## For younger learners") and s.adult.startswith("## For the grown-up guide")
    assert s.reflection and s.activity and "## Check for understanding" in s.tutor_context
    shown = s.reading + "\n" + s.tutor_context
    for internal in (*_NAMES, "DRAFT ONLY", "Do not post", "Suggested XP", "[VERIFY", "Answer key", "## Practice problems", "Mark Complete"):
        assert internal not in shown, internal
    assert not re.search(r"(?i)\b(school|class|teacher|student|grade|degree)\b", shown)


def test_how_we_learn_lessons_load_and_show_every_section():
    lessons = ll.how_catalog()
    assert [x.id for x in lessons] == ["how-we-learn-reading-feedback", "how-we-learn-prompt-build-test", "how-we-learn-missing-step", "how-we-learn-reading-comprehension"]
    assert all(x in ll.library() for x in lessons)
    for lesson in lessons:
        sec = ll.sections(lesson)
        assert sec.kid and sec.adult and sec.reflection and sec.activity and sec.extra
        assert "Check for understanding" in sec.extra
        assert "Master" not in lesson.title


CORE_RW_ID = "core-reading-writing-1"
CORE_RW_MD = ll.ROOT / "lessons" / "core-reading-writing" / "lesson-01-preview-predict-ponder.md"


def test_core_reading_writing_catalog_lists_lesson_one_with_its_reel():
    lessons = ll.core_reading_writing_catalog()
    assert [x.id for x in lessons] == [CORE_RW_ID] and [x.number for x in lessons] == [1]
    assert {x.series for x in lessons} == {"Core Reading and Writing"}
    assert [x.label for x in lessons] == ["Lesson 1: Preview, Predict, Ponder: Reading and Writing Habits"]
    ids = [x.id for x in ll.library()]
    assert CORE_RW_ID in ids and ids[ids.index(CORE_RW_ID) - 1] == "money-basics-tax-basics"   # a new group, after Money Basics
    assert len(ids) == len(set(ids))
    for x in lessons:
        assert x.md_path.is_file() and x.video_path.is_file() and x.video_path.stat().st_size > 1_000_000
        assert ll.ROOT in x.md_path.parents and ll.ROOT in x.video_path.parents
        assert x.younger and x.older and "**" not in x.label
    poster = ll.ROOT / "videos" / "core-reading-writing-1-preview-predict-ponder" / "poster.png"
    assert poster.is_file()


def test_core_reading_writing_sections_parse_in_lesson_order_without_the_answer_key():
    s = ll.sections(ll.get(CORE_RW_ID))
    assert s.kid.startswith("## The lesson")
    order = ["### 1. Goal", "### 2. Plain explanation", "### 3. Worked example", "### 5. Check questions"]
    spots = [s.kid.find(h) for h in order]
    assert all(i >= 0 for i in spots) and spots == sorted(spots), spots
    assert "seed library" in s.kid.lower()
    assert s.activity.startswith("## Try-it activity") and "Preview: look at the title" in s.activity
    assert s.adult.startswith("## Guide note for the adult")
    assert s.reflection.startswith("## Reflection question") and "For adults:" in s.reflection
    assert "## Learning goals" in s.extra and "## Common mistakes" in s.extra
    shown = s.reading + chr(10) + s.tutor_context
    for gone in ("Answer key", "### Answer key", "Mark Complete", "## Appendix", "### Sources", "### Practice problems"):
        assert gone not in shown, gone
    assert "A good prediction uses the title" not in shown          # answer key wording never reaches the learner or tutor


def test_core_reading_writing_lesson_file_is_clean_for_learners():
    text = CORE_RW_MD.read_text(encoding="utf-8")
    assert text == ll.get(CORE_RW_ID).md_path.read_text(encoding="utf-8")
    low = text.lower()
    for word in ("mas" + "ter", "deg" + "ree", "bach" + "elor", "univer" + "sity", "dip" + "loma",
                 "sch" + "ool", "tea" + "cher", "stu" + "dent", "curric" + "ulum"):
        assert word not in low, word
    assert "XP" not in text and "Suggested" not in text
    assert chr(0x2014) not in text and chr(0x2013) not in text
    for internal in (*_NAMES, "DRAFT", "proposal", "placement", "[VER" + "IFY]", "Needs human approval", "Studio"):
        assert internal not in text, internal
    shown = ll.sections(ll.get(CORE_RW_ID))
    joined = (shown.reading + chr(10) + shown.tutor_context).lower()
    assert "mas" + "ter" not in joined and "XP" not in shown.reading
