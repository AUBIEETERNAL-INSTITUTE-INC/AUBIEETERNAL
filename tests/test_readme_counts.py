"""The public README numbers and learning-path list must match the code, and must not claim live Bitcoin anchoring."""
import re
from pathlib import Path

import curriculum
import degrees
import family_hud

README = (Path(__file__).resolve().parents[1] / "README.md").read_text(encoding="utf-8")
TOP = README.split("## What's new")[0]
BODY = README.split("## Who This Is For", 1)[1]


def test_badges_match_the_code():
    assert f"Family%20HUD%20lessons-{len(family_hud.LESSONS)}-" in TOP
    assert f"Curriculum%20Map%20tracks-{len(curriculum.track_names())}-" in TOP
    assert f"Learning%20Paths-{len(degrees.DEGREES)}-" in TOP


def test_curriculum_counts_in_body_match_the_code():
    m = re.search(r"\*\*(\d+)\*\* lesson entries in the Family HUD catalog", BODY)
    assert m and int(m.group(1)) == len(family_hud.LESSONS)
    m = re.search(r"\*\*(\d+)\*\* tracks and \*\*(\d+)\*\* lessons on the Curriculum Map", BODY)
    assert m and (int(m.group(1)), int(m.group(2))) == (len(curriculum.track_names()), curriculum.total_lessons())
    assert f"*{len(family_hud.LESSONS)} lesson entries · {len(degrees.DEGREES)} learning paths · {len(curriculum.track_names())} Curriculum Map tracks" in BODY


def test_every_learning_path_is_listed_with_its_credits_and_coherence():
    table = BODY.split("## 🎓 Six Learning Paths")[1].split("### How completion records work today")[0]
    rows = [r for r in table.splitlines() if r.startswith("| ") and not r.startswith("| Learning Path")]
    assert len(rows) == len(degrees.DEGREES) == 6
    assert "startos_operator" not in {d["id"] for d in degrees.DEGREES}
    assert "startos" not in table.lower(), "the dropped StartOS path must not be in the learning-path table"
    for d, row in zip(degrees.DEGREES, rows):
        assert d["name"] in row and f"| {d['credits']} | {d['coherence']:.2f} |" in row, d["id"]


def test_no_stale_counts_and_no_live_bitcoin_claim():
    live = TOP + BODY
    for stale in ("265 lessons", "265%20Lessons", "Tracks-51", "51 tracks", "Four Learning Paths", "Learning%20Paths-4"):
        assert stale not in live, stale
    assert not re.search(r"(?i)bitcoin-anchored(?! is not| anchoring)", live.replace("Bitcoin-anchored degrees", "")), "no 'Bitcoin-anchored' claim"
    assert "sealed on Bitcoin" not in live
    assert "not on the Bitcoin network today" in BODY
    assert "Putting that hash on the Bitcoin network is not live yet" in TOP
