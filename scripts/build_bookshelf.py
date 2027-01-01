#!/usr/bin/env python3
"""Build the Bookshelf data file from the public lesson list.

Run from the repository root:

    python3 scripts/build_bookshelf.py

Reads videos/lessons.json (the public lesson videos list) and the age bands
from the portal Lesson Library (lesson_library.py), then writes
bookshelf/shelf.json for bookshelf.html. Public ids and Lesson Library ids
differ for some lessons, so an explicit id map joins them. Age bands and
summaries are copied with long dashes rewritten as plain words, so the
Bookshelf text never shows a long dash.
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

LESSONS_JSON = ROOT / "videos" / "lessons.json"
OUT_PATH = ROOT / "bookshelf" / "shelf.json"

# Public lesson id -> Lesson Library id, only where the two differ.
ID_MAP = {
    "lesson-01": "what-is-money-01",
    "lesson-02": "what-is-money-02",
    "lesson-03": "what-is-money-03",
    "lesson-04": "what-is-money-04",
    "lesson-05": "what-is-money-05",
    "lesson-06": "what-is-money-06",
    "digital-safety-pause": "digital-safety-meta-apps",
    "digital-safety-passwords": "digital-safety-passwords-and-passkeys",
}

FAMILY_REELS = "Family Reels"
DEFAULT_AGE = "Families, with a grown-up nearby"

# One spine color per track, all from the navy and gold family of the lessons page.
TRACK_COLORS = {
    "What is Money": "#d4a73a",
    "Math Hall": "#c98b3a",
    "Digital Safety": "#7fa7c9",
    "Open-Source Learning": "#9fbf8f",
    "How We Learn": "#c9a0b8",
    "Wonder": "#e0c36a",
    "Money Basics": "#b8a06a",
    "Core Reading and Writing": "#8fb8b0",
    "Quest Planning": "#d49a6a",
    "Stoic Practice": "#8fa3c4",
    "Socratic Discussion": "#b39bb8",
    FAMILY_REELS: "#a9b4c4",
}


def plain_text(text: str) -> str:
    """Rewrite long dashes as plain words or commas."""
    text = text or ""
    text = re.sub(r"(\d)\s*[\u2013\u2014]\s*(\d)", r"\1 to \2", text)
    text = re.sub(r"\s*[\u2013\u2014]\s*", ", ", text)
    return re.sub(r"\s+", " ", text).strip()


def age_band(label: str) -> str:
    label = plain_text(label).replace(" | ", ". ")
    if not label:
        return DEFAULT_AGE + "."
    return label if label.endswith(".") else label + "."


def track_of(item: dict, is_reel: bool) -> str:
    if is_reel:
        return FAMILY_REELS
    return plain_text(str(item.get("tag") or "")).split(" \u00b7 ")[0].strip()


def number_of(item: dict, fallback: int) -> int:
    m = re.search(r"Lesson (\d+)", str(item.get("tag") or ""))
    return int(m.group(1)) if m else fallback


def build(data: dict, library_ages: dict[str, str]) -> dict:
    tracks: list[dict] = []
    books: list[dict] = []
    counters: dict[str, int] = {}

    def add(item: dict, is_reel: bool) -> None:
        for key in ("id", "title", "summary", "try_it"):
            if not item.get(key):
                raise SystemExit(f"lesson {item.get('id')!r} is missing {key}")
        track = track_of(item, is_reel)
        if track not in TRACK_COLORS:
            raise SystemExit(f"no spine color for track {track!r}")
        if track not in [t["name"] for t in tracks]:
            tracks.append({"name": track, "color": TRACK_COLORS[track]})
        counters[track] = counters.get(track, 0) + 1
        lib_id = ID_MAP.get(item["id"], item["id"])
        books.append({
            "id": item["id"],
            "library_id": lib_id if lib_id in library_ages else "",
            "track": track,
            "number": number_of(item, counters[track]),
            "title": plain_text(item["title"]),
            "summary": plain_text(item["summary"]),
            "try_it": plain_text(item["try_it"]),
            "age": age_band(library_ages.get(lib_id, "")),
            "href": f"aubie_ai_video.html#{item['id']}",
            "sheet": item.get("family_night") or "",
            "kind": "reel" if is_reel else "lesson",
        })

    for item in data.get("lessons") or []:
        add(item, False)
    for item in data.get("more_reels") or []:
        add(item, True)
    # Within each track, books stand in ascending lesson number. The public list
    # order breaks ties, and tracks keep the order in which they first appear.
    track_pos = {t["name"]: i for i, t in enumerate(tracks)}
    books = [b for _, b in sorted(enumerate(books),
                                  key=lambda pair: (track_pos[pair[1]["track"]], pair[1]["number"], pair[0]))]
    return {
        "title": "AUBIEETERNAL Institute Bookshelf",
        "tracks": tracks,
        "books": books,
    }


def library_ages() -> dict[str, str]:
    import lesson_library
    return {lesson.id: lesson.age_text for lesson in lesson_library.library(ROOT)}


def main() -> int:
    data = json.loads(LESSONS_JSON.read_text(encoding="utf-8"))
    shelf = build(data, library_ages())
    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    OUT_PATH.write_text(json.dumps(shelf, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"wrote {OUT_PATH.relative_to(ROOT)}: {len(shelf['books'])} books, {len(shelf['tracks'])} tracks")
    return 0


if __name__ == "__main__":
    sys.exit(main())
