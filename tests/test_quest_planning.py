"""Quest Planning Lesson 1 on the public lessons page, the Lesson Library and the Curriculum Map."""
import json
from pathlib import Path

import lesson_library as ll
import lesson_packs

ROOT = Path(__file__).resolve().parents[1]
LESSON_ID = "quest-planning-1"
VIDEO = "videos/quest-planning-1-plan-your-project/quest-planning-1-plan-your-project-final-1080x1920.mp4"
POSTER = "videos/quest-planning-1-plan-your-project/poster.png"
MD = ROOT / "lessons" / "quest-planning" / "lesson-01-plan-your-project.md"
_NAMES = ("Mat" + "thew", "Gab" + "riela", "Van" + "horn")


def test_lessons_page_lists_quest_planning_one_after_core_reading_writing():
    data = json.loads((ROOT / "videos" / "lessons.json").read_text(encoding="utf-8"))
    ids = [x["id"] for x in data["lessons"]]
    assert LESSON_ID in ids and ids[ids.index(LESSON_ID) - 1] == "core-reading-writing-1"
    item = data["lessons"][ids.index(LESSON_ID)]
    assert item["tag"] == "Quest Planning · Lesson 1"
    assert item["title"] == "Plan Your Project: From Idea to Reality"
    assert item["orientation"] == "portrait"
    assert item["video"] == VIDEO and item["poster"] == POSTER
    page = (ROOT / "aubie_ai_video.html").read_text(encoding="utf-8")
    assert f'id="{LESSON_ID}"' in page and VIDEO in page and POSTER in page
    assert page.index('id="core-reading-writing-1"') < page.index(f'id="{LESSON_ID}"')


def test_lesson_library_lists_quest_planning_in_its_own_group():
    row = next(r for r in ll._QUEST_PLANNING if r[0] == LESSON_ID)
    assert row[1] == 1 and row[2] == "lessons/quest-planning/lesson-01-plan-your-project.md"
    assert row[3] == VIDEO and row[4] == "Plan Your Project: From Idea to Reality"
    assert MD.is_file()
    lessons = ll.quest_planning_catalog()
    assert [x.id for x in lessons] == [LESSON_ID]
    assert {x.series for x in lessons} == {"Quest Planning"}
    assert [x.label for x in lessons] == ["Lesson 1: Plan Your Project: From Idea to Reality"]
    ids = [x.id for x in ll.library()]
    assert LESSON_ID in ids and ids[ids.index(LESSON_ID) - 1] == "core-reading-writing-1"
    assert len(ids) == len(set(ids))
    for x in lessons:
        assert x.video_path.is_file() and x.video_path.stat().st_size > 1_000_000
    assert (ROOT / POSTER).is_file()


def test_quest_planning_sections_parse_in_lesson_order_without_the_answer_key():
    lesson = ll.Lesson(LESSON_ID, ll.QUEST_PLANNING_SERIES, 1, "Plan Your Project: From Idea to Reality",
                       MD, ROOT / VIDEO, None, ll.SAFETY_YOUNGER, ll.SAFETY_OLDER)
    s = ll.sections(lesson)
    assert s.kid.startswith("## The lesson")
    order = ["### 1. Goal", "### 2. Plain explanation", "### 3. Worked example", "### 5. Check questions"]
    spots = [s.kid.find(h) for h in order]
    assert all(i >= 0 for i in spots) and spots == sorted(spots), spots
    assert "marble ramp" in s.kid.lower()
    assert s.activity.startswith("## Try-it activity") and "Picture the finish" in s.activity
    assert s.adult.startswith("## Guide note for the adult")
    assert s.reflection.startswith("## Reflection question") and "For adults:" in s.reflection
    assert "## Learning goals" in s.extra and "## Common mistakes" in s.extra
    shown = s.reading + chr(10) + s.tutor_context
    for gone in ("Answer key", "### Answer key", "Mark Complete", "## Appendix", "### Sources", "### Practice problems"):
        assert gone not in shown, gone
    assert "Draw the ramp, cut the cardboard, test the ramp." not in shown


def test_quest_planning_lesson_file_is_clean_for_learners():
    text = MD.read_text(encoding="utf-8")
    low = text.lower()
    for word in ("mas" + "ter", "deg" + "ree", "bach" + "elor", "univer" + "sity", "dip" + "loma",
                 "sch" + "ool", "tea" + "cher", "stu" + "dent", "cla" + "ss", "gra" + "de", "curric" + "ulum"):
        assert word not in low, word
    assert "XP" not in text and "Suggested" not in text
    assert chr(0x2014) not in text and chr(0x2013) not in text
    for internal in (*_NAMES, "DRAFT", "proposal", "placement", "[VER" + "IFY]", "Needs human approval", "Studio", "/ho" + "me/"):
        assert internal not in text, internal


def test_curriculum_map_has_the_quest_planning_track():
    track = next(t for t in lesson_packs.CATALOG if t["track_id"] == "quest-planning")
    assert [les["key"] for les in track["lessons"]] == [LESSON_ID]
    md = lesson_packs.LESSONS_DIR / track["lessons"][0]["markdown"]
    assert md.is_file() and md.parent.name == "quest-planning"
    tree = {t["track_id"]: t for t in lesson_packs.tracks_for_tree()}
    assert [lv[0] for lv in tree["quest-planning"]["levels"]] == [LESSON_ID]
    assert LESSON_ID in lesson_packs.lessons_for_hud()

