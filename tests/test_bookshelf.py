"""The Bookshelf page, its data file, and the links to it."""
import importlib.util
import json
import re
import subprocess
import sys
from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SHELF = ROOT / "bookshelf" / "shelf.json"
PAGE = ROOT / "bookshelf.html"

# Banned learner words, built from pieces so this test file does not spell them out.
_PIECES = (("sch", "ool"), ("cla", "ss"), ("class", "room"), ("teach", "er"), ("stud", "ent"),
           ("gra", "de"), ("deg", "ree"), ("bache", "lor"), ("mas", "ter"), ("univer", "sity"), ("dip", "loma"))
BANNED = tuple(a + b for a, b in _PIECES)
TRACKS = ["What is Money", "Math Hall", "Digital Safety", "Open-Source Learning", "How We Learn",
          "Wonder", "Money Basics", "Core Reading and Writing", "Quest Planning", "Stoic Practice", "Socratic Discussion", "Family Reels"]


def _load_builder():
    spec = importlib.util.spec_from_file_location("build_bookshelf", ROOT / "scripts" / "build_bookshelf.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _shelf():
    return json.loads(SHELF.read_text(encoding="utf-8"))


class _Text(HTMLParser):
    """Visible text and attribute values that learners hear, without tags or attributes like class."""

    def __init__(self):
        super().__init__()
        self.parts = []
        self.skip = 0

    def handle_starttag(self, tag, attrs):
        if tag in ("style", "script"):
            self.skip += 1
        for name, value in attrs:
            if name in ("aria-label", "alt", "title", "placeholder") and value:
                self.parts.append(value)

    def handle_endtag(self, tag):
        if tag in ("style", "script") and self.skip:
            self.skip -= 1

    def handle_data(self, data):
        if not self.skip:
            self.parts.append(data)


def _visible(html: str) -> str:
    p = _Text()
    p.feed(html)
    return " ".join(p.parts)


def _strings(obj):
    if isinstance(obj, str):
        yield obj
    elif isinstance(obj, dict):
        for v in obj.values():
            yield from _strings(v)
    elif isinstance(obj, list):
        for v in obj:
            yield from _strings(v)


def test_builder_output_matches_committed_shelf():
    mod = _load_builder()
    data = json.loads((ROOT / "videos" / "lessons.json").read_text(encoding="utf-8"))
    assert mod.build(data, mod.library_ages()) == _shelf()


def test_shelf_counts_tracks_and_ids():
    shelf = _shelf()
    books = shelf["books"]
    lessons = [b for b in books if b["kind"] == "lesson"]
    reels = [b for b in books if b["kind"] == "reel"]
    assert len(lessons) == 29
    assert len(reels) == 3
    assert [t["name"] for t in shelf["tracks"]] == TRACKS
    assert len({b["track"] for b in lessons}) == 11
    ids = [b["id"] for b in books]
    assert len(ids) == len(set(ids))
    page = (ROOT / "aubie_ai_video.html").read_text(encoding="utf-8")
    for b in books:
        assert b["href"] == f"aubie_ai_video.html#{b['id']}"
        assert f'id="{b["id"]}"' in page, b["id"]
        assert b["track"] in TRACKS
        assert b["title"] and b["summary"] and b["try_it"] and b["age"]


def test_id_map_joins_library_age_bands():
    shelf = _shelf()
    by_id = {b["id"]: b for b in shelf["books"]}
    for n in range(1, 7):
        assert by_id[f"lesson-0{n}"]["library_id"] == f"what-is-money-0{n}"
    assert by_id["digital-safety-pause"]["library_id"] == "digital-safety-meta-apps"
    assert by_id["digital-safety-passwords"]["library_id"] == "digital-safety-passwords-and-passkeys"
    assert "ages 5 to 10" in by_id["lesson-01"]["age"]
    # The one family reel that is not in the Lesson Library gets the plain fallback.
    assert by_id["one-job-one-yes"]["library_id"] == ""
    assert by_id["one-job-one-yes"]["age"] == "Families, with a grown-up nearby."


def test_age_bands_and_text_have_no_long_dashes():
    mod = _load_builder()
    assert mod.plain_text("ages 5\u201310") == "ages 5 to 10"
    assert mod.plain_text("week \u2014 when") == "week, when"
    for s in _strings(_shelf()):
        assert "\u2013" not in s and "\u2014" not in s, s


def test_page_structure():
    html = PAGE.read_text(encoding="utf-8")
    for token in ("--navy:#0b1a33", "--gold:#d4a73a", "--ink:#f4f1e8", "--muted:#b9c2d3"):
        assert token in html
    assert "system-ui" in html
    assert not re.search(r"<script[^>]+src=", html)
    assert not re.search(r"<link[^>]+stylesheet", html)
    assert 'fetch("bookshelf/shelf.json"' in html
    for needle in ('id="filters"', 'id="shelf"', 'id="scroll-left"', 'id="scroll-right"', 'id="detail"',
                   'id="detail-add"', 'id="add-track"', 'id="plan-list"', 'id="download-md"',
                   'id="download-json"', 'id="clear-plan"', 'id="list-body"', 'id="load-error"',
                   "localStorage", "Add to My Plan", "In My Plan", "Move up", "Move down", "Remove",
                   "scroll-snap-type", "pointerdown", 'aria-current="page"'):
        assert needle in html, needle
    assert 'b.type = "button"' in html and 'b.className = "spine"' in html
    assert 'href="./"' in html and 'href="aubie_ai_video.html"' in html


def test_page_script_parses():
    html = PAGE.read_text(encoding="utf-8")
    script = re.search(r"<script>(.*?)</script>", html, re.S).group(1)
    node = subprocess.run(["node", "--check", "-"], input=script, text=True, capture_output=True)
    if node.returncode == 127 or "No such file" in node.stderr:
        return
    assert node.returncode == 0, node.stderr


def test_nav_links():
    index = (ROOT / "index.html").read_text(encoding="utf-8")
    videos = (ROOT / "aubie_ai_video.html").read_text(encoding="utf-8")
    builder = (ROOT / "scripts" / "build_lesson_videos_page.py").read_text(encoding="utf-8")
    assert '<a class="nav-link" href="bookshelf.html">Bookshelf</a>' in index
    assert '<a href="bookshelf.html">Bookshelf</a>' in videos
    assert '<a href="bookshelf.html">Bookshelf</a>' in builder


def test_videos_page_rebuild_keeps_bookshelf_link(tmp_path):
    spec = importlib.util.spec_from_file_location("blvp", ROOT / "scripts" / "build_lesson_videos_page.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    data = json.loads((ROOT / "videos" / "lessons.json").read_text(encoding="utf-8"))
    assert mod.build(data) == (ROOT / "aubie_ai_video.html").read_text(encoding="utf-8")


def test_learner_copy_has_no_banned_words_or_markers():
    texts = [_visible(PAGE.read_text(encoding="utf-8"))]
    texts += list(_strings(_shelf()))
    for text in texts:
        low = text.lower()
        for word in BANNED:
            assert word not in low, (word, text[:120])
        assert "\u2013" not in text and "\u2014" not in text
        assert not re.search(r"\b" + "x" + "p" + r"\b", low)
        assert ("[ver" + "ify]") not in low
        markers = (("nvi", "dia"), ("incep", "tion"), ("van", "horn"), ("proposal ", "only"), ("not ", "confirmed"), ("dra", "ft"), ("to", "do"), ("inter", "nal"))
        for marker in (a + b for a, b in markers):
            assert marker not in low, (marker, text[:120])
        assert not re.search(r"[\w.+-]+@[\w-]+\.[\w.]+", text)
        assert "/home/" not in text and "~/" not in text


def test_plan_download_notes_present():
    html = PAGE.read_text(encoding="utf-8")
    assert "Note for a family helper" in html
    assert "Note for an AI helper such as Aubie" in html
    assert "my-learning-plan.md" in html and "my-learning-plan.json" in html


def test_fallback_link_uses_page_colors():
    """Regression: the fallback message link was browser-default blue on the navy page (fuzz worker 4 screenshot)."""
    html = PAGE.read_text(encoding="utf-8")
    assert ".error a { color:var(--gold); }" in html


def test_every_track_is_in_ascending_lesson_order():
    """Regression: Digital Safety showed 1, 2, 4, 3 because the public list order was kept."""
    shelf = _shelf()
    for track in [t["name"] for t in shelf["tracks"]]:
        numbers = [b["number"] for b in shelf["books"] if b["track"] == track]
        assert numbers == sorted(numbers), (track, numbers)
        assert all(a < b for a, b in zip(numbers, numbers[1:])), (track, numbers)
    safety = [b["number"] for b in shelf["books"] if b["track"] == "Digital Safety"]
    assert safety == [1, 2, 3, 4]
    safety_ids = [b["id"] for b in shelf["books"] if b["track"] == "Digital Safety"]
    assert safety_ids == ["digital-safety-pause", "digital-safety-passwords",
                          "digital-safety-spotting-scams", "digital-safety-what-to-share"]


def test_tracks_stay_grouped_in_track_order():
    shelf = _shelf()
    order = [t["name"] for t in shelf["tracks"]]
    seen = []
    for b in shelf["books"]:
        if not seen or seen[-1] != b["track"]:
            seen.append(b["track"])
    assert seen == order
