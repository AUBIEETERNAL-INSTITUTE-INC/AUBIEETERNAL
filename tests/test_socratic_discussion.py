"""Socratic Discussion Lesson 1 on the public lessons page and the Lesson Library."""
import json
from pathlib import Path

import lesson_library as ll

ROOT = Path(__file__).resolve().parents[1]
LESSON_ID = "socratic-discussion-1"
VIDEO = "videos/socratic-discussion-1-give-the-other-side/socratic-discussion-1-give-the-other-side-final-1080x1920.mp4"
POSTER = "videos/socratic-discussion-1-give-the-other-side/poster.png"
MD = ROOT / "lessons" / "socratic-discussion" / "lesson-01-give-the-other-side.md"
_NAMES = ("Mat" + "thew", "Gab" + "riela", "Van" + "horn")


def test_lessons_page_lists_socratic_discussion_one_after_stoic_practice():
    data = json.loads((ROOT / "videos" / "lessons.json").read_text(encoding="utf-8"))
    ids = [x["id"] for x in data["lessons"]]
    assert LESSON_ID in ids and ids[ids.index(LESSON_ID) - 1] == "stoic-practice-1"
    item = data["lessons"][ids.index(LESSON_ID)]
    assert item["tag"] == "Socratic Discussion · Lesson 1"
    assert item["title"] == "Give the Other Side Its Best Chance"
    assert item["orientation"] == "portrait"
    assert item["video"] == VIDEO and item["poster"] == POSTER
    page = (ROOT / "aubie_ai_video.html").read_text(encoding="utf-8")
    assert f'id="{LESSON_ID}"' in page and VIDEO in page and POSTER in page
    assert page.index('id="stoic-practice-1"') < page.index(f'id="{LESSON_ID}"')


def test_lesson_library_lists_socratic_discussion_in_its_own_group():
    row = next(r for r in ll._SOCRATIC_DISCUSSION if r[0] == LESSON_ID)
    assert row[1] == 1 and row[2] == "lessons/socratic-discussion/lesson-01-give-the-other-side.md"
    assert row[3] == VIDEO and row[4] == "Give the Other Side Its Best Chance"
    assert MD.is_file()
    lessons = ll.socratic_discussion_catalog()
    assert [x.id for x in lessons] == [LESSON_ID]
    assert {x.series for x in lessons} == {"Socratic Discussion"}
    assert [x.label for x in lessons] == ["Lesson 1: Give the Other Side Its Best Chance"]
    ids = [x.id for x in ll.library()]
    assert LESSON_ID in ids and ids[ids.index(LESSON_ID) - 1] == "stoic-practice-1"
    assert len(ids) == len(set(ids))
    for x in lessons:
        assert x.video_path.is_file() and x.video_path.stat().st_size > 1_000_000
    assert (ROOT / POSTER).is_file()


def test_socratic_discussion_sections_parse_in_lesson_order_without_the_answer_key():
    lesson = ll.Lesson(LESSON_ID, ll.SOCRATIC_DISCUSSION_SERIES, 1, "Give the Other Side Its Best Chance",
                       MD, ROOT / VIDEO, None, ll.SAFETY_YOUNGER, ll.SAFETY_OLDER)
    s = ll.sections(lesson)
    assert s.kid.startswith("## The lesson")
    order = ["### 1. Goal", "### 2. Plain explanation", "### 3. Worked example", "### 5. Check questions"]
    spots = [s.kid.find(h) for h in order]
    assert all(i >= 0 for i in spots) and spots == sorted(spots), spots
    assert "nora" in s.kid.lower()
    assert s.activity.startswith("## Try-it activity") and "Switch sides" in s.activity
    assert s.adult.startswith("## Guide note for the adult")
    assert s.reflection.startswith("## Reflection question") and "For adults:" in s.reflection
    assert "## Learning goals" in s.extra and "## Common mistakes" in s.extra
    shown = s.reading + chr(10) + s.tutor_context
    for gone in ("Answer key", "### Answer key", "Mark Complete", "## Appendix", "### Sources", "### Practice problems"):
        assert gone not in shown, gone
    assert "Mira wants visitors to be able to play with the toys during their visit." not in shown


def test_socratic_discussion_lesson_file_is_clean_for_learners():
    text = MD.read_text(encoding="utf-8")
    low = text.lower()
    for word in ("mas" + "ter", "deg" + "ree", "bach" + "elor", "univer" + "sity", "dip" + "loma",
                 "sch" + "ool", "tea" + "cher", "stu" + "dent", "cla" + "ss", "gra" + "de", "curric" + "ulum"):
        assert word not in low, word
    assert "XP" not in text and "Suggested" not in text
    assert chr(0x2014) not in text and chr(0x2013) not in text
    for internal in (*_NAMES, "DRAFT", "proposal", "placement", "[VER" + "IFY]", "Needs human approval", "Studio", "/ho" + "me/"):
        assert internal not in text, internal


def test_socratic_discussion_lists_both_platforms_where_it_was_posted():
    data = json.loads((ROOT / "videos" / "lessons.json").read_text(encoding="utf-8"))
    item = next(x for x in data["lessons"] if x["id"] == LESSON_ID)
    assert item["platforms"] == "Facebook and Instagram"
    assert item["posted"] == "Jan 1, 2027"
