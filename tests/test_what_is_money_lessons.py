"""What is Money: Family Co-Learning packs 1–6 are wired into the catalog."""
from pathlib import Path

import curriculum
import lesson_library
import lesson_packs

ROOT = Path(__file__).resolve().parents[1]
TRACK = next(t for t in lesson_packs.CATALOG if t["track_id"] == "what-is-money")
KEYS = [f"what-is-money-{n}" for n in range(1, 7)]
# Lesson 2 is a video-plus-inline-fields entry in this catalog (markdown is None).
PACK_KEYS = ["what-is-money-1", "what-is-money-3", "what-is-money-4", "what-is-money-5", "what-is-money-6"]


def test_track_lists_lessons_1_through_6_in_order():
    assert [les["key"] for les in TRACK["lessons"]] == KEYS
    by_key = {les["key"]: les for les in TRACK["lessons"]}
    for key in PACK_KEYS:
        path = lesson_packs.LESSONS_DIR / by_key[key]["markdown"]
        assert path.is_file() and path.parent.name == "what-is-money", key
    assert by_key["what-is-money-2"]["markdown"] is None
    assert by_key["what-is-money-2"]["videos"]


def test_lessons_reach_the_curriculum_map_family_hud_and_library():
    tree = {t["track_id"]: t for t in lesson_packs.tracks_for_tree()}
    assert [lv[0] for lv in tree["what-is-money"]["levels"]] == KEYS
    cur = next(t for t in curriculum.CURRICULUM_TREE if t.get("track_id") == "what-is-money")
    assert [lv[0] for lv in cur["levels"]] == KEYS

    hud = lesson_packs.lessons_for_hud()
    for key in KEYS:
        assert key in hud, key
    for key in ("what-is-money-3", "what-is-money-5", "what-is-money-6"):
        e = hud[key]
        assert e["topic"] and e["activity"] and e["steelman"] and e["body"], key
        assert e.get("video_rels"), key

    lib = lesson_library.catalog()
    assert [les.id for les in lib] == [f"what-is-money-0{n}" for n in range(1, 7)]
    for les in lib:
        if les.number in (3, 5, 6):
            assert les.md_path.is_file()
            assert les.video_path is not None and les.video_path.is_file()


def test_wired_packs_are_the_existing_english_files():
    """Do not invent new lesson text; the catalog points at the on-disk packs."""
    expected = {
        "what-is-money-3": ROOT / "lessons/what-is-money/lesson-03-history-of-money.md",
        "what-is-money-5": ROOT / "lessons/what-is-money/lesson-05-why-bitcoin-is-interesting.md",
        "what-is-money-6": ROOT / "lessons/what-is-money/lesson-06-practical-family-money.md",
    }
    by_key = {les["key"]: les for les in TRACK["lessons"]}
    for key, path in expected.items():
        assert (lesson_packs.LESSONS_DIR / by_key[key]["markdown"]) == path
        text = path.read_text(encoding="utf-8")
        assert text.startswith("# Lesson ")
        assert "**Suggested XP:** 30" in text
        assert "Pretend" in text and "No real money" in text
        assert "## Family Co-Learning Flow" in text
        assert "### Check for understanding (3 questions)" in text
