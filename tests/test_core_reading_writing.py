"""Core Reading and Writing Lesson 1 on the public lessons page and the Curriculum Map."""
import json
from pathlib import Path

import lesson_packs

ROOT = Path(__file__).resolve().parents[1]
LESSON_ID = "core-reading-writing-1"


def test_lessons_page_lists_core_reading_writing_one_after_money_basics():
    data = json.loads((ROOT / "videos" / "lessons.json").read_text(encoding="utf-8"))
    ids = [x["id"] for x in data["lessons"]]
    assert LESSON_ID in ids and ids[ids.index(LESSON_ID) - 1] == "money-basics-tax-basics" and ids[ids.index(LESSON_ID) + 1] == "quest-planning-1"   # Quest Planning Lesson 1 follows it
    item = data["lessons"][ids.index(LESSON_ID)]
    assert item["tag"] == "Core Reading and Writing · Lesson 1"
    assert item["title"] == "Preview, Predict, Ponder: Reading and Writing Habits"
    assert item["orientation"] == "portrait"
    for key in ("video", "poster"):
        assert (ROOT / item[key]).is_file(), item[key]
    page = (ROOT / "aubie_ai_video.html").read_text(encoding="utf-8")
    assert f'id="{LESSON_ID}"' in page and item["video"] in page and item["poster"] in page
    assert page.index('id="money-basics-tax-basics"') < page.index(f'id="{LESSON_ID}"')


def test_curriculum_map_has_the_core_reading_writing_track():
    track = next(t for t in lesson_packs.CATALOG if t["track_id"] == "core-reading-writing")
    assert [les["key"] for les in track["lessons"]] == [LESSON_ID]
    md = lesson_packs.LESSONS_DIR / track["lessons"][0]["markdown"]
    assert md.is_file() and md.parent.name == "core-reading-writing"
    tree = {t["track_id"]: t for t in lesson_packs.tracks_for_tree()}
    assert [lv[0] for lv in tree["core-reading-writing"]["levels"]] == [LESSON_ID]
    assert LESSON_ID in lesson_packs.lessons_for_hud()
