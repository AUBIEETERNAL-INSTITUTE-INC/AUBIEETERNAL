#!/usr/bin/env python3
"""Build one-page Family Money Night sheets from the learner-safe lesson subset.

Run from the repository root:

    python3 scripts/build_family_money_night.py

Sheets are attachments for lessons that already exist. This script does not add
a lesson, does not call a model, and does not read answer keys or private scripts.
Reviewed wording lives in lessons/family-night/overrides.json. A lesson with no
override still has to pass the same checks. Missing kid text or a missing family
activity skips that lesson and does not leave a half page.
"""

from __future__ import annotations

import json
import re
import sys
from html import escape
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import lesson_library as ll

# (library id, next sheet title or ""). Next stays inside the same series.
SPECS: tuple[tuple[str, str], ...] = (
    ("what-is-money-01", "Money in and money out"),
    ("what-is-money-02", "How money has changed"),
    ("what-is-money-03", "Money people can trust"),
    ("what-is-money-04", "The shared notebook game"),
    ("what-is-money-05", "Spend, save, and share"),
    ("what-is-money-06", ""),
    ("digital-safety-meta-apps", "A secret and a second check"),
    ("digital-safety-passwords-and-passkeys", ""),
)

OVERRIDES_PATH = ROOT / "lessons" / "family-night" / "overrides.json"
OUT_DIR = ROOT / "family-night"

_WORD = re.compile(r"[A-Za-z0-9]+(?:'[A-Za-z0-9]+)?")
_SENT = re.compile(r"(?<=[.!?])\s+")
_BANNED = re.compile(
    r"\b(hash|json|api|tokens?|regex|models?|datasets?|bitcoin|sats|blockchain|"
    r"facebook|instagram|whatsapp|messenger|cisa|fido|google|apple|nakamoto|meta)\b",
    re.I,
)
_BUY = re.compile(r"\bbuy\b", re.I)
_EMAIL = re.compile(r"[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}")
_PHONE = re.compile(r"(?:\+?\d[\d\s().\-]{8,}\d)|\b\d{8,}\b")
_PRIVATE = re.compile(r"(\[verify|suggested xp|\bxp\s*:|draft only|gate 2|\bA\d+\.)", re.I)
_DEVICE = re.compile(
    r"\b(account|accounts|app|apps|phone|download|settings|install|device|password|passwords)\b",
    re.I,
)
_MD = re.compile(r"[*_`#>\[\]]+")

PAPER_ACTIVITY = (
    "About 10 minutes. Use paper and a pencil only. Draw paper coins. "
    "Trade two household items, then give them back. No phone. No account. Nothing to get."
)

_WHO = {"child": "For a child:", "adult": "For a grown-up:"}


class Sheet:
    def __init__(self, title: str, big_idea: str, questions: list[tuple[str, str]], activity: str,
                 safety_tip: str, next_title: str, shortened: bool) -> None:
        self.title = title
        self.big_idea = big_idea
        self.questions = questions
        self.activity = activity
        self.safety_tip = safety_tip
        self.next_title = next_title
        self.shortened = shortened

    def body_text(self) -> str:
        parts = [self.big_idea, self.activity, self.safety_tip]
        if self.next_title:
            parts.append(f"Next time: {self.next_title}")
        return " ".join(parts)


def body_word_count(sheet: Sheet) -> int:
    """Words in the big idea, the activity, the safety tip, and the next line."""
    return len(_WORD.findall(sheet.body_text()))


def visible_text(html: str) -> str:
    """Main view: drop the review block, the style block, and the tags."""
    main = html.split("Show details", 1)[0]
    main = re.sub(r"<style[\s\S]*?</style>", " ", main, flags=re.I)
    main = re.sub(r"<[^>]+>", " ", main)
    return main


def _plain(text: str) -> str:
    kept = []
    for line in text.splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith("##"):
            continue
        if re.match(r"^A\d+\.", stripped):
            continue
        if stripped.lower().startswith("**answers"):
            continue
        stripped = _MD.sub(" ", stripped)
        stripped = re.sub(r"^\s*[-*]\s+", "", stripped)
        stripped = re.sub(r"\s+", " ", stripped).strip()
        if stripped:
            kept.append(stripped)
    return " ".join(kept)


def _sentences(text: str) -> list[str]:
    plain = _plain(text)
    if not plain:
        return []
    return [part.strip() for part in _SENT.split(plain) if part.strip()]


def _debrand(text: str) -> str:
    text = re.sub(r"\btokens\b", "paper coins", text, flags=re.I)
    text = re.sub(r"\btoken\b", "paper coin", text, flags=re.I)
    text = re.sub(r"\bsats\b", "paper coins", text, flags=re.I)
    text = re.sub(r"\bbitcoin\b", "a shared notebook", text, flags=re.I)
    text = re.sub(r"\bblockchain\b", "a shared notebook", text, flags=re.I)
    for brand in ("facebook", "instagram", "whatsapp", "messenger", "cisa", "fido", "google", "apple", "nakamoto"):
        text = re.sub(rf"\b{brand}\b", "a chat", text, flags=re.I)
    text = re.sub(r"\bmeta\b", "a chat", text, flags=re.I)
    return re.sub(r"\s+", " ", text).strip()


def _questions_from(parts: ll.Sections) -> list[tuple[str, str]]:
    found: list[tuple[str, str]] = []
    for line in parts.reflection.splitlines():
        low = line.strip().lower()
        if low.startswith("for kids") or low.startswith("for a child") or low.startswith("for children"):
            found.append(("child", _debrand(_plain(line.split(":", 1)[-1]))))
        elif low.startswith("for adults") or low.startswith("for a grown-up") or low.startswith("for the grown-up"):
            found.append(("adult", _debrand(_plain(line.split(":", 1)[-1]))))
    checks: list[str] = []
    in_check = False
    for line in parts.extra.splitlines():
        low = line.strip().lower()
        if "check for understanding" in low:
            in_check = True
            continue
        if in_check and line.startswith("##"):
            break
        if not in_check:
            continue
        match = re.match(r"^(?:Q\s*)?\d+[\.\)]\s+(.+)$", line.strip())
        if match:
            checks.append(_debrand(_plain(match.group(1))))
    picked: list[tuple[str, str]] = []
    for who in ("child", "adult"):
        text = next((item for role, item in found if role == who and item), "")
        if text:
            picked.append((who, text))
    for item in checks:
        if len(picked) >= 3:
            break
        if item:
            picked.append(("child", item))
    if len(picked) < 3:
        return []
    roles = {role for role, _ in picked}
    if "child" not in roles or "adult" not in roles:
        return []
    return picked[:3]


def _sheet_from_rules(parts: ll.Sections, next_title: str) -> Sheet | None:
    sentences = [_debrand(item) for item in _sentences(parts.kid)]
    if not sentences:
        return None
    big = " ".join(sentences[:2])
    shortened = False
    big_words = _WORD.findall(big)
    if len(big_words) > 40:
        big = " ".join(big_words[:40]).rstrip(".,;:") + "."
        shortened = True
    questions = _questions_from(parts)
    if len(questions) != 3:
        return None
    activity_plain = _debrand(_plain(parts.activity))
    if not activity_plain or _DEVICE.search(activity_plain) or _BUY.search(activity_plain):
        activity = PAPER_ACTIVITY
        shortened = True
    else:
        activity_words = _WORD.findall(activity_plain)
        if len(activity_words) > 70:
            activity_plain = " ".join(activity_words[:70]).rstrip(".,;:") + "."
            shortened = True
        if not activity_plain.lower().startswith("about 10"):
            activity = "About 10 minutes. " + activity_plain
            shortened = True
        else:
            activity = activity_plain
    mistakes = ""
    in_mistakes = False
    for line in parts.extra.splitlines():
        low = line.strip().lower()
        if "common mistakes" in low:
            in_mistakes = True
            continue
        if in_mistakes and line.startswith("##"):
            break
        if in_mistakes and line.strip():
            mistakes = _debrand(_plain(line))
            break
    tip_source = mistakes or _debrand(_plain(parts.adult))
    tip_parts = _sentences(tip_source) if tip_source else []
    tip = tip_parts[0] if tip_parts else ""
    if not tip:
        return None
    return Sheet(big_idea=big, title="", questions=questions, activity=activity,
                 safety_tip=tip, next_title=next_title, shortened=shortened)


def _sheet_from_override(data: dict, next_title: str) -> Sheet:
    questions = []
    for item in data["questions"]:
        who = item["who"]
        if who not in _WHO:
            raise ValueError("who")
        text = str(item["text"]).strip()
        if not text:
            raise ValueError("text")
        questions.append((who, text))
    title = str(data["title"]).strip()
    big = str(data["big_idea"]).strip()
    activity = str(data["activity"]).strip()
    tip = str(data["safety_tip"]).strip()
    if not title or not big or not activity or not tip:
        raise ValueError("empty")
    return Sheet(
        title=title,
        big_idea=big,
        questions=questions,
        activity=activity,
        safety_tip=tip,
        next_title=next_title,
        shortened=bool(data.get("shortened", False)),
    )


def audit(sheet: Sheet) -> str:
    """Return a check name when the sheet must not be written. Empty means pass."""
    if len(sheet.questions) != 3:
        return "questions"
    roles = {role for role, _ in sheet.questions}
    if "child" not in roles or "adult" not in roles:
        return "questions"
    if not sheet.title or not sheet.big_idea or not sheet.activity or not sheet.safety_tip:
        return "sections"
    blob = " ".join([
        sheet.title, sheet.big_idea, sheet.activity, sheet.safety_tip, sheet.next_title,
        *[text for _, text in sheet.questions],
    ])
    if _BANNED.search(blob):
        return "banned-word"
    if _BUY.search(blob):
        return "buy-word"
    if _EMAIL.search(blob) or _PHONE.search(blob):
        return "contact"
    if _PRIVATE.search(blob):
        return "private-text"
    if body_word_count(sheet) > 180:
        return "word-cap"
    return ""


def render_html(sheet: Sheet) -> str:
    items = []
    for who, text in sheet.questions:
        items.append(f"    <li>{escape(_WHO[who])} {escape(text)}</li>")
    next_html = f'\n  <p id="next">Next time: {escape(sheet.next_title)}.</p>' if sheet.next_title else ""
    flag = "yes" if sheet.shortened else "no"
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>{escape(sheet.title)}</title>
<style>
@page {{ size: letter; margin: 0.6in; }}
html, body {{ background: #fff; color: #000; }}
body {{ font-family: "Times New Roman", Times, serif; font-size: 14pt; line-height: 1.4;
       max-width: 7.5in; margin: 0.5in auto; }}
h1 {{ font-size: 22pt; line-height: 1.2; margin: 0 0 0.45em; }}
h2 {{ font-size: 16pt; line-height: 1.25; margin: 0.7em 0 0.25em; }}
p, li {{ font-size: 14pt; }}
ol {{ margin: 0.2em 0 0.4em; padding-left: 1.3em; }}
footer {{ margin-top: 1.1em; font-size: 14pt; }}
@media print {{
  .review {{ display: none; }}
  body {{ margin: 0; }}
}}
</style>
</head>
<body>
  <h1>{escape(sheet.title)}</h1>
  <section id="big-idea">
    <h2>The big idea</h2>
    <p>{escape(sheet.big_idea)}</p>
  </section>
  <section id="talk">
    <h2>Talk about it</h2>
    <ol>
{chr(10).join(items)}
    </ol>
  </section>
  <section id="try">
    <h2>Try it together</h2>
    <p>{escape(sheet.activity)}</p>
  </section>
  <section id="safety">
    <h2>One safety tip</h2>
    <p>{escape(sheet.safety_tip)}</p>
  </section>{next_html}
  <footer>AUBIEETERNAL Institute. Free from the AUBIEETERNAL Institute.</footer>
  <details class="review">
    <summary>Show details</summary>
    <p>Shortened for one page: {flag}.</p>
  </details>
</body>
</html>
"""


def render_index(rows: list[tuple[str, str]]) -> str:
    links = "\n".join(
        f'    <li><a href="{escape(name, quote=True)}">{escape(title)}</a></li>'
        for name, title in rows
    )
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>Family Money Night</title>
<style>
@page {{ size: letter; margin: 0.6in; }}
html, body {{ background: #fff; color: #000; }}
body {{ font-family: "Times New Roman", Times, serif; font-size: 16pt; line-height: 1.45;
       max-width: 7.5in; margin: 0.6in auto; }}
h1 {{ font-size: 28pt; margin: 0 0 0.4em; }}
p, li, a {{ font-size: 16pt; color: #000; }}
ul {{ padding-left: 1.2em; }}
a {{ text-decoration: underline; }}
</style>
</head>
<body>
  <h1>Family Money Night</h1>
  <p>✓ Ready</p>
  <p>These pages are ready to print. Open one lesson and use your browser print menu.</p>
  <ul>
    <li>Each page is one lesson.</li>
    <li>Read the big idea, ask the three questions, then try the activity.</li>
    <li>No device is needed.</li>
  </ul>
  <ul>
{links}
  </ul>
  <footer>AUBIEETERNAL Institute. Free from the AUBIEETERNAL Institute.</footer>
</body>
</html>
"""


def load_overrides(root: Path | None = None) -> dict:
    path = (root or ROOT) / "lessons" / "family-night" / "overrides.json"
    if not path.is_file():
        return {}
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise SystemExit("refused overrides: override")
    return data


def _section_text(value: str) -> str:
    return _plain(value)


def prepare(lesson: ll.Lesson, override: dict | None, next_title: str) -> tuple[Sheet | None, str]:
    """Build one sheet, or a skip / refuse line. Refuse lines name the check, not the text."""
    try:
        parts = ll.sections(lesson)
    except ll.LessonLibraryError:
        return None, f"skipped {lesson.id}: missing the kid layer or the family activity"
    if not _section_text(parts.kid) or not _section_text(parts.activity):
        return None, f"skipped {lesson.id}: missing the kid layer or the family activity"
    if override is not None:
        try:
            sheet = _sheet_from_override(override, next_title)
        except (KeyError, TypeError, ValueError):
            return None, f"refused {lesson.id}: override"
    else:
        sheet = _sheet_from_rules(parts, next_title)
        if sheet is None:
            return None, f"skipped {lesson.id}: need three talking questions"
        if not sheet.title:
            sheet.title = _plain(lesson.title) or "Family Money Night"
            sheet.title = _debrand(sheet.title)
    roles = {role for role, text in sheet.questions}
    if len(sheet.questions) != 3 or "child" not in roles or "adult" not in roles:
        return None, f"skipped {lesson.id}: need three talking questions"
    problem = audit(sheet)
    if problem:
        return None, f"refused {lesson.id}: {problem}"
    page = render_html(sheet)
    if _BANNED.search(visible_text(page)):
        return None, f"refused {lesson.id}: banned-word"
    if "<script" in page.lower() or re.search(r"https?:", page, re.I):
        return None, f"refused {lesson.id}: external"
    return sheet, ""


def build_one(lesson: ll.Lesson, override: dict | None, next_title: str, dest: Path | None) -> str:
    """Write one sheet, or delete a stale file and return the skip or refuse line."""
    sheet, msg = prepare(lesson, override, next_title)
    if sheet is None:
        if dest is not None and dest.is_file():
            dest.unlink()
        return msg
    if dest is not None:
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_text(render_html(sheet), encoding="utf-8")
        return f"wrote {dest.name}"
    return "ok"


def main(root: Path | None = None) -> int:
    base = root or ROOT
    overrides = load_overrides(base)
    written = 0
    refused = 0
    rows: list[tuple[str, str]] = []
    out_dir = base / "family-night"
    out_dir.mkdir(parents=True, exist_ok=True)
    for lesson_id, next_title in SPECS:
        rel = ll.family_night_path(lesson_id)
        dest = base / rel if rel else None
        try:
            lesson = ll.get(lesson_id, base)
        except ll.LessonLibraryError:
            print(f"skipped {lesson_id}: missing the kid layer or the family activity")
            if dest is not None and dest.is_file():
                dest.unlink()
            continue
        if not rel:
            print(f"skipped {lesson_id}: missing the kid layer or the family activity")
            continue
        override = overrides.get(lesson_id)
        if lesson_id in overrides and not isinstance(override, dict):
            print(f"refused {lesson_id}: override")
            refused += 1
            if dest.is_file():
                dest.unlink()
            continue
        sheet, msg = prepare(lesson, override if isinstance(override, dict) else None, next_title)
        if sheet is None:
            print(msg)
            if msg.startswith("refused"):
                refused += 1
            if dest.is_file():
                dest.unlink()
            continue
        dest.write_text(render_html(sheet), encoding="utf-8")
        written += 1
        rows.append((dest.name, sheet.title))
    index = render_index(rows)
    if _BANNED.search(visible_text(index)):
        print("refused index: banned-word")
        return 1
    (out_dir / "index.html").write_text(index, encoding="utf-8")
    print(f"wrote {written} sheets")
    return 1 if refused else 0


if __name__ == "__main__":
    raise SystemExit(main())
