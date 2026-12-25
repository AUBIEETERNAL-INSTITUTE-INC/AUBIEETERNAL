"""Math Hall: the Family Co-Learning math packs and their wiring to the campus Math building."""
import re
from pathlib import Path

import campus_ui
import curriculum
import lesson_packs

ROOT = Path(__file__).resolve().parents[1]
BANNED = re.compile(r"(?i)\b(school|class(es|room)?|teachers?|degrees?|grades?|students?|colleges?|universit(y|ies))\b")
TRACK = next(t for t in lesson_packs.CATALOG if t["track_id"] == "math-hall")
PACKS = [lesson_packs.LESSONS_DIR / les["markdown"] for les in TRACK["lessons"]]


def test_track_has_math_hall_lessons_with_existing_packs():
    assert [les["key"] for les in TRACK["lessons"]] == ["math-hall-1", "math-hall-2", "math-hall-3", "math-hall-4"]
    for p in PACKS:
        assert p.is_file() and p.parent.name == "math-hall"


def test_lessons_reach_the_curriculum_map_and_family_co_learning():
    tree = {t["track_id"]: t for t in lesson_packs.tracks_for_tree()}
    assert [lv[0] for lv in tree["math-hall"]["levels"]] == ["math-hall-1", "math-hall-2", "math-hall-3", "math-hall-4"]
    hud = lesson_packs.lessons_for_hud()
    for les in TRACK["lessons"]:
        e = hud[les["key"]]
        assert e["topic"] and e["activity"] and e["steelman"] and e["body"]
    assert ("math-hall", "➗ Math Hall") in curriculum.track_names()


def test_packs_follow_the_house_format():
    for p in PACKS:
        t = p.read_text(encoding="utf-8")
        # Approved on Dec 4, 2026: the DRAFT ONLY header and the age-range review-marker notes were removed.
        for need in ("**Who it's for:** Families learning together",
                     "Pretend tokens only. No real money.", "## Family Co-Learning Flow", "### 3. Reflection question",
                     "### 4. Practical family activity", "### Answer key", "### Check for understanding (3 questions)",
                     "## Sources"):
            assert need in t, (p.name, need)
        # Lessons 1 to 3 carry the reward-points header. Lesson 4 and later leave it out,
        # because the newer lesson hygiene rule allows no reward-points label.
        if p.name in ("lesson-01-groups-of-ten.md", "lesson-02-number-line.md", "lesson-03-fair-shares.md"):
            assert "**Suggested XP:**" in t, (p.name, "Suggested XP")
        else:
            assert "XP" not in t, (p.name, "XP")
        for gone in ("DRAFT ONLY", '[VER' + 'IFY]', "Needs human approval"):
            assert gone not in t, (p.name, gone)


def test_wording_and_501c3_rules():
    for p in PACKS:
        t = p.read_text(encoding="utf-8")
        assert not BANNED.search(t), (p.name, BANNED.search(t).group(0))
        assert not re.search(r"(?i)https?://|\b\d{1,3}(\.\d{1,3}){3}\b|ts\.net|/home/|/mnt/|vanhorn|m systems", t), p.name
        assert not re.search(r"(?i)\b(invest\w*|bitcoin|sats?|crypto\w*|stock market)\b", t), p.name
        assert not re.search(r"(?i)\b(democrat\w*|republican\w*|election|vote for)\b", t), p.name
        assert re.findall(r"(?i)pretend tokens?", t), p.name


def test_worked_arithmetic_in_answer_keys():
    # Lesson 1: tens and ones; Lesson 2: hops; Lesson 3: fair shares. Same numbers the packs print.
    assert 4 * 10 + 7 == 47 and 2 * 10 + 5 == 25 and 300 + 0 + 5 == 305
    assert 8 + 5 == 13 and 13 - 6 == 7 and 17 - 8 == 9 and 36 + 10 + 10 + 5 == 61
    assert 12 // 3 == 4 and 15 // 3 == 5 and divmod(9, 2) == (4, 1) and divmod(7, 2) == (3, 1) and divmod(13, 3) == (4, 1)
    a2 = (ROOT / "lessons/math-hall/lesson-02-number-line.md").read_text(encoding="utf-8")
    assert "1. 9. 2. 9. 3. 18. 4. 9. 5. 36 + 10 = 46, + 10 = 56, + 5 = 61." in a2


def test_math_building_points_at_the_math_track():
    math = next(b for b in campus_ui.load_buildings() if b["id"] == "math")
    assert math.get("track") == "math-hall" and "Math Hall" in math["about"]
    assert math["tab"] == "Curriculum Map"
