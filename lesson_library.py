"""Lesson Library catalog (phase 1): the filmed "What is Money" lesson packs open to learners and families.

Three lessons today (1, 2 and 4; Lesson 3 joins when its video exists). Each has a markdown pack and a video.
This module only reads files. It never edits a lesson pack.

What a learner or the tutor may see is a deliberate subset of the pack:
  shown / tutor context : the kid layer, the adult layer, the reflection question, the family activity,
                          the learning goals, the common mistakes, and the check questions (questions only)
  never shown, never given to the tutor : the status header, XP lines, practice-problem answer keys,
                          social-post drafts, studio hand-off notes, sources and [VERIFY] lists, weekly routine
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SERIES = "What is Money"
FILTERS = ("All", "Younger learners", "Older stretch notes")

# (id, number, markdown, video, script). Paths are relative to the repository root.
_PHASE1 = (
    ("what-is-money-01", 1, "lessons/what-is-money/lesson-01-what-money-is.md",
     "videos/lesson-01-what-is-money/lesson-01-final.mp4", "videos/lesson-01-what-is-money/script.md"),
    ("what-is-money-02", 2, "lessons/what-is-money/lesson-02-cash-flow.md",
     "videos/lesson-02-cash-flow/lesson-02-final.mp4", "videos/lesson-02-cash-flow/script.md"),
    ("what-is-money-04", 4, "lessons/what-is-money/lesson-04-sound-vs-unsound-money.md",
     "videos/lesson-04-sound-vs-unsound-money/lesson-04-final.mp4", "videos/lesson-04-sound-vs-unsound-money/script.md"),
)


# Coding lessons (phase 2). Same pack format; no video yet, so the page shows the reading and the practice.
CODING_SERIES = "Intro to Python"
_CODING = (
    ("intro-python-01", 1, "lessons/intro-python/lesson-01-first-python-program.md"),
)


class LessonLibraryError(Exception):
    """A listed lesson file is missing or unreadable. Fails loudly instead of showing a half page."""


@dataclass(frozen=True)
class Lesson:
    id: str
    series: str
    number: int
    title: str
    md_path: Path
    video_path: Path | None
    script_path: Path | None
    younger: str          # e.g. "Younger learners (about ages 5-10)"
    older: str            # e.g. "Older stretch notes (about ages 11-12)"

    @property
    def label(self) -> str:
        return f"Lesson {self.number}: {self.title}"

    @property
    def age_text(self) -> str:
        return " | ".join(part for part in (self.younger, self.older) if part)


@dataclass(frozen=True)
class Sections:
    kid: str
    adult: str
    reflection: str
    activity: str
    extra: str           # learning goals, common mistakes, check questions (no answers)

    @property
    def reading(self) -> str:
        """What the page shows: the same learner-safe text, in lesson order."""
        return "\n\n".join(part for part in (self.kid, self.adult, self.reflection, self.activity) if part)

    @property
    def tutor_context(self) -> str:
        """The ONLY lesson text the tutor is ever given."""
        return "\n\n".join(part for part in (self.reading, self.extra) if part)


_AGES = re.compile(r"about ages (\d+)\s*[–—-]\s*(\d+)")


def _age_labels(text: str) -> tuple[str, str]:
    line = next((ln for ln in text.splitlines() if ln.startswith("**Who it's for:**")), "")
    younger = older = ""
    m = re.search(r"younger learners \(about ages (\d+)\s*[–—-]\s*(\d+)\)", line)
    if m:
        younger = f"Younger learners (about ages {m.group(1)}–{m.group(2)})"
    m = re.search(r"older kids \(about ages (\d+)\s*[–—-]\s*(\d+)\)", line)
    if m:
        older = f"Older stretch notes (about ages {m.group(1)}–{m.group(2)})"
    return younger, older


def _title(text: str, number: int) -> str:
    for ln in text.splitlines():
        if ln.startswith("# "):
            head = ln[2:].strip()
            m = re.match(r"Lesson\s+\d+\s*[—–-]\s*(.+)$", head)
            return (m.group(1) if m else head).strip().rstrip(".")
    return f"Lesson {number}"


def _read(path: Path) -> str:
    try:
        return path.read_text(encoding="utf-8")
    except OSError as exc:
        raise LessonLibraryError(f"cannot read {path.name}: {exc.strerror or exc}") from exc


def catalog(root: Path | None = None) -> list[Lesson]:
    """The phase-1 lessons. Raises LessonLibraryError if any listed markdown or video is missing."""
    base = Path(root) if root else ROOT
    lessons = []
    for lid, number, md, video, script in _PHASE1:
        md_path, video_path, script_path = base / md, base / video, base / script
        for needed in (md_path, video_path):
            if not needed.is_file():
                raise LessonLibraryError(f"{lid}: missing {needed.relative_to(base)}")
        text = _read(md_path)
        younger, older = _age_labels(text)
        lessons.append(Lesson(lid, SERIES, number, _title(text, number), md_path, video_path,
                              script_path if script_path.is_file() else None, younger, older))
    return lessons


def coding_catalog(root: Path | None = None) -> list[Lesson]:
    """The coding lessons (phase 2): markdown pack only, no video."""
    base = Path(root) if root else ROOT
    lessons = []
    for lid, number, md in _CODING:
        md_path = base / md
        if not md_path.is_file():
            raise LessonLibraryError(f"{lid}: missing {md_path.relative_to(base)}")
        text = _read(md_path)
        younger, older = _age_labels(text)
        lessons.append(Lesson(lid, CODING_SERIES, number, _title(text, number), md_path, None, None, younger, older))
    return lessons


def library(root: Path | None = None) -> list[Lesson]:
    """Everything the Lesson Library page lists: the phase-1 lessons, then the coding lessons."""
    return catalog(root) + coding_catalog(root)


def get(lesson_id: str, root: Path | None = None) -> Lesson:
    for lesson in library(root):
        if lesson.id == lesson_id:
            return lesson
    raise LessonLibraryError(f"unknown lesson id: {lesson_id!r}")


def filter_lessons(lessons: list[Lesson], band: str) -> list[Lesson]:
    if band == "Younger learners":
        return [lesson for lesson in lessons if lesson.younger]
    if band == "Older stretch notes":
        return [lesson for lesson in lessons if lesson.older]
    return list(lessons)


# ---- section extraction ------------------------------------------------------------------------
_INTERNAL_LINE = re.compile(r"(?i)\b(draft only|do not post|auto-post|needs human approval|posts? to (facebook|instagram|whatsapp))\b")
_VERIFY = re.compile(r"\s*\[VERIFY[^\]]*\]")


def _clean(text: str) -> str:
    kept = [ln for ln in text.splitlines() if not _INTERNAL_LINE.search(ln)]
    return _VERIFY.sub("", "\n".join(kept)).strip()


def _split(text: str, level: int) -> list[tuple[str, str]]:
    """[(heading text, body)] for headings of exactly this level, in order."""
    marker = "#" * level + " "
    out, head, body = [], None, []
    for ln in text.splitlines():
        if ln.startswith(marker) and not ln.startswith(marker + "#"):
            if head is not None:
                out.append((head, "\n".join(body).strip()))
            head, body = ln[len(marker):].strip(), []
        elif head is not None:
            body.append(ln)
    if head is not None:
        out.append((head, "\n".join(body).strip()))
    return out


def _between(text: str, start_marker: str, end_marker: str | None) -> str:
    start = text.find(start_marker)
    if start < 0:
        return ""
    start += len(start_marker)
    end = text.find(end_marker, start) if end_marker else -1
    return text[start:end if end >= 0 else len(text)]


def sections(lesson: Lesson) -> Sections:
    text = _read(lesson.md_path)
    flow = _between(text, "\n## Family Co-Learning Flow", "\n## Appendix")
    if not flow.strip():
        raise LessonLibraryError(f"{lesson.id}: no Family Co-Learning Flow section")
    parts = {}
    for head, body in _split(flow, 3):
        low = head.lower()
        if "kid-friendly" in low or low.startswith("1."):
            parts["kid"] = f"## For younger learners\n\n{body}"
        elif "parent coach" in low or low.startswith("2."):
            parts["adult"] = f"## For the grown-up guide\n\n{body}"
        elif "reflection" in low or low.startswith("3."):
            parts["reflection"] = f"## Reflection question\n\n{body}"
        elif "activity" in low or low.startswith("4."):
            parts["activity"] = f"## Family activity\n\n{body}"
        # section 5 (mark complete / XP) is intentionally dropped
    appendix = _between(text, "\n## Appendix", "\n## Institute version")
    extra = []
    for head, body in _split(appendix, 3):
        low = head.lower()
        if low.startswith("learning goals"):
            extra.append(f"## Learning goals\n\n{body}")
        elif low.startswith("three common mistakes"):
            extra.append(f"## Common mistakes\n\n{body}")
        elif low.startswith("check for understanding"):
            questions = body.split("**Answers**")[0].strip()          # the answers are never included
            extra.append(f"## Check for understanding\n\n{questions}")
    return Sections(
        kid=_clean(parts.get("kid", "")), adult=_clean(parts.get("adult", "")),
        reflection=_clean(parts.get("reflection", "")), activity=_clean(parts.get("activity", "")),
        extra=_clean("\n\n".join(extra)),
    )
