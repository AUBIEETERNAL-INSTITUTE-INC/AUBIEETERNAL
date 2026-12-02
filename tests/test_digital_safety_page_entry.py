"""Digital Safety reel: public lessons page entry, portal Library row, and a live (not DRAFT) lesson header."""

import json
from pathlib import Path

import lesson_library as ll

ROOT = Path(__file__).resolve().parent.parent


def test_public_page_entry_matches_files_and_built_html():
    data = json.loads((ROOT / "videos" / "lessons.json").read_text(encoding="utf-8"))
    entry = next(e for e in data["lessons"] if e["id"] == "digital-safety-pause")
    assert (ROOT / entry["video"]).is_file() and (ROOT / entry["poster"]).is_file()
    html = (ROOT / "aubie_ai_video.html").read_text(encoding="utf-8")
    assert entry["video"] in html and entry["title"].split(":")[0] in html


def test_portal_library_lists_the_digital_safety_lesson():
    lesson = ll.get("digital-safety-meta-apps")
    assert lesson.series == "Digital Safety" and lesson.number == 1
    assert lesson.id in [x.id for x in ll.library()]


def test_lesson_header_is_no_longer_draft_only():
    head = (ROOT / "lessons" / "digital-safety" / "lesson-meta-apps-safety-and-privacy.md").read_text(encoding="utf-8")[:600]
    assert "DRAFT ONLY" not in head and "not yet placed" not in head


def test_digital_safety_production_scripts_are_not_published():
    for folder in ("digital-safety-pause", "digital-safety-passwords"):
        assert not (ROOT / "videos" / folder / "script.md").exists()
    ignore = (ROOT / ".gitignore").read_text(encoding="utf-8")
    assert "/videos/digital-safety-pause/script.md" in ignore and "/videos/digital-safety-passwords/script.md" in ignore
