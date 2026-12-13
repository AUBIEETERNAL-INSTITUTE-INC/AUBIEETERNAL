"""Digital Safety lesson 2 (Passwords and passkeys): public page entry, portal Library row, no private script published."""

import hashlib
import json
from pathlib import Path

import lesson_library as ll

ROOT = Path(__file__).resolve().parent.parent
LID = "digital-safety-passwords-and-passkeys"
MP4_SHA256 = "a49bd2a983b20ab02b2fa3ebaaab381a055e497e479c108cf3acc9e52075aca1"


def test_public_page_entry_files_and_html():
    data = json.loads((ROOT / "videos" / "lessons.json").read_text(encoding="utf-8"))
    entry = next(e for e in data["lessons"] if e["id"] == "digital-safety-passwords")
    assert set(entry) == {"id", "tag", "title", "video", "poster", "orientation", "summary", "try_it", "family_night"}   # no _status draft note
    mp4, poster = ROOT / entry["video"], ROOT / entry["poster"]
    assert hashlib.sha256(mp4.read_bytes()).hexdigest() == MP4_SHA256 and poster.is_file()
    assert entry["video"] in (ROOT / "aubie_ai_video.html").read_text(encoding="utf-8")


def test_private_script_is_not_published_for_this_lesson():
    assert not (ROOT / "videos" / "digital-safety-passwords" / "script.md").exists()
    assert sorted(p.name for p in (ROOT / "videos" / "digital-safety-passwords").iterdir()) == ["digital-safety-passwords-final-1080x1920.mp4", "poster.png"]


def test_library_row_and_learner_sections():
    lesson = ll.get(LID)
    assert lesson.series == "Digital Safety" and lesson.number == 2 and lesson.video_path is None
    s = ll.sections(lesson)
    assert s.kid and s.adult and s.activity and s.reflection and "Check for understanding" in s.extra
    shown = "\n".join([s.kid, s.adult, s.activity, s.reflection, s.extra, s.guides])
    for hidden in ("DRAFT ONLY", "Gate 2", '[VER' + 'IFY]', "Mat" + "thew", "Gab" + "riela"):
        assert hidden not in shown


def test_header_is_not_draft_only():
    head = (ROOT / "lessons" / "digital-safety" / "lesson-passwords-and-passkeys.md").read_text(encoding="utf-8")[:500]
    assert "DRAFT ONLY" not in head
