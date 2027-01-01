"""Lesson Library catalog (phase 1): the filmed "What is Money" lesson packs open to learners and families.

Six lessons today (What is Money 1–6). Each has a markdown pack and a video.
This module only reads files. It never edits a lesson pack.

What a learner or the tutor may see is a deliberate subset of the pack:
  shown / tutor context : the kid layer, the adult layer, the reflection question, the family activity,
                          the learning goals, the common mistakes, and the check questions (questions only)
  never shown, never given to the tutor : the status header, XP lines, practice-problem answer keys,
                          social-post drafts, studio hand-off notes, sources and review-note lists, weekly routine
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
    ("what-is-money-03", 3, "lessons/what-is-money/lesson-03-history-of-money.md",
     "videos/lesson-03-history-of-money/lesson-03-final-1080x1920.mp4",
     "videos/lesson-03-history-of-money/script.md"),
    ("what-is-money-04", 4, "lessons/what-is-money/lesson-04-sound-vs-unsound-money.md",
     "videos/lesson-04-sound-vs-unsound-money/lesson-04-final.mp4", "videos/lesson-04-sound-vs-unsound-money/script.md"),
    ("what-is-money-05", 5, "lessons/what-is-money/lesson-05-why-bitcoin-is-interesting.md",
     "videos/lesson-05-why-bitcoin-is-interesting/lesson-05-final-1080x1920.mp4",
     "videos/lesson-05-why-bitcoin-is-interesting/script.md"),
    ("what-is-money-06", 6, "lessons/what-is-money/lesson-06-practical-family-money.md",
     "videos/lesson-06-practical-family-money/lesson-06-final-1080x1920.mp4",
     "videos/lesson-06-practical-family-money/script.md"),
)


# Math Hall lessons (posted Dec 4, 2026). Same pack format as "What is Money"; each has a video in videos/.
# (id, number, markdown, video, title, younger-learners label). The titles match videos/lessons.json.
MATH_SERIES = "Math Hall"
_MATH = (
    ("math-hall-1", 1, "lessons/math-hall/lesson-01-groups-of-ten.md",
     "videos/math-hall-1-groups-of-ten/math-hall-1-groups-of-ten-final-1080x1920.mp4",
     "Groups of Ten", "Younger learners (about ages 5 to 8)"),
    ("math-hall-2", 2, "lessons/math-hall/lesson-02-number-line.md",
     "videos/math-hall-2-number-line/math-hall-2-number-line-final-1080x1920.mp4",
     "Adding and Taking Away on a Number Line", "Younger learners (about ages 5 to 8)"),
    ("math-hall-3", 3, "lessons/math-hall/lesson-03-fair-shares.md",
     "videos/math-hall-3-fair-shares/math-hall-3-fair-shares-final-1080x1920.mp4",
     "Fair Shares", "Younger learners (about ages 6 to 9)"),
    ("math-hall-4", 4, "lessons/math-hall/lesson-04-subtraction-everyday-objects.md",
     "videos/math-hall-4-subtraction-everyday-objects/math-hall-4-subtraction-everyday-objects-final-1080x1920.mp4",
     "Subtraction with Everyday Objects", "Younger learners (about ages 6 to 9)"),
)
MATH_OLDER = "Older stretch notes"


# Coding lessons (phase 2). Same pack format; no video yet, so the page shows the reading and the practice.
CODING_SERIES = "Intro to Python"
_CODING = (
    ("intro-python-01", 1, "lessons/intro-python/lesson-01-first-python-program.md"),
)


# Digital Safety lessons. A different pack layout (see _safety_sections); no video, no age numbers in the header.
SAFETY_SERIES = "Digital Safety"
_SAFETY = (
    ("digital-safety-meta-apps", 1, "lessons/digital-safety/lesson-meta-apps-safety-and-privacy.md",
     "Using Facebook, Instagram, WhatsApp, and Messenger safely"),
    ("digital-safety-passwords-and-passkeys", 2, "lessons/digital-safety/lesson-passwords-and-passkeys.md",
     "Passwords, passkeys, and 2-step checks"),
    ("digital-safety-spotting-scams", 3, "lessons/digital-safety/lesson-spotting-scams-and-fake-messages.md",
     "Spotting scams and fake messages"),
    ("digital-safety-what-to-share", 4, "lessons/digital-safety/lesson-what-to-share-and-what-to-keep.md",
     "What to share and what to keep"),
)


# Open-Source Learning daily lessons (promoted Dec 1 to Dec 10, 2026). Same layout as the Digital Safety
# follow-on lessons (1 overview, 2 worked example, 3 adult coach, 4 activity, 5 reflection, 6 check questions);
# markdown pack only, no video.
OPEN_SERIES = "Open-Source Learning"
_OPEN = (
    ("open-learning-choosing-a-tool", 1, "lessons/open-source-learning/lesson-choosing-a-learning-tool.md",
     "Choosing a learning tool together"),
    ("open-learning-analytical-thinking", 2, "lessons/open-source-learning/lesson-analytical-thinking.md",
     "Analytical thinking at home"),
    ("open-learning-technological-literacy", 3, "lessons/open-source-learning/lesson-technological-literacy.md",
     "Everyday tech literacy"),
    ("open-learning-systems-thinking", 4, "lessons/open-source-learning/lesson-systems-thinking.md",
     "Systems thinking in everyday life"),
    ("open-learning-emotional-intelligence", 5, "lessons/open-source-learning/lesson-emotional-intelligence.md",
     "Emotional intelligence at home: listening well and asking better questions"),
)
# How We Learn daily lessons (approved Dec 13, 2026). Same layout as the Open-Source Learning lessons
# (1 overview, 2 worked example, 3 adult coach, 4 activity, 5 reflection, 6 check questions); markdown pack only, no video.
HOW_SERIES = "How We Learn"
_HOW = (
    ("how-we-learn-reading-feedback", 1, "lessons/how-we-learn/lesson-reading-through-feedback.md",
     "Reading Through Feedback"),
    ("how-we-learn-prompt-build-test", 2, "lessons/how-we-learn/lesson-prompt-engineering-build-and-test.md",
     "AI Prompt Engineering: Build and Test"),
    ("how-we-learn-missing-step", 3, "lessons/how-we-learn/lesson-stuck-find-the-missing-step.md",
     "Stuck? Find the Missing Step"),
    ("how-we-learn-reading-comprehension", 4, "lessons/how-we-learn/lesson-reading-comprehension-read-mark-say-it-short.md",
     "Reading Comprehension: Read, Mark, Say It Short"),
)
# Wonder daily lesson (Dec 21, 2026). Same layout as the How We Learn lessons
# (1 overview, 2 worked example, 3 adult coach, 4 activity, 5 reflection, 6 check questions), with its reel.
WONDER_SERIES = "Wonder"
_WONDER = (
    ("wonder-the-wonders-of-nature", 1, "lessons/wonder/lesson-the-wonders-of-nature.md",
     "videos/wonder-the-wonders-of-nature/wonder-the-wonders-of-nature-final-1080x1920.mp4",
     "The Wonders of Nature"),
)
# Family reel (Dec 22, 2026). Family Co-Learning Flow layout: 1 learner explanation with the worked example,
# 2 parent / caregiver note, 3 reflection question, 4 family activity, with its reel.
FAMILY_REEL_SERIES = "Family reels"
_FAMILY_REELS = (
    ("always-keep-a-backup-plan", 1, "lessons/family-reels/lesson-always-keep-a-backup-plan.md",
     "videos/always-keep-a-backup-plan/always-keep-a-backup-plan-final-1080x1920.mp4",
     "Always Keep a Backup Plan"),
)
# Family reel (Dec 28, 2026). Same Family Co-Learning Flow layout, with its reel. Ages 7 to 12.
_FAMILY_REELS_SAFE = (
    ("stick-to-the-safe-answer", 2, "lessons/family-reels/lesson-stick-to-the-safe-answer.md",
     "videos/stick-to-the-safe-answer/stick-to-the-safe-answer-final-1080x1920.mp4",
     "Stick to the Safe Answer"),
)
# Money Basics lesson (Dec 23, 2026). Family Co-Learning Flow layout: goal, plain explanation, worked pretend
# example, try-it activity, check questions, guide note for the adult, reflection question, with its reel.
MONEY_BASICS_SERIES = "Money Basics"
_MONEY_BASICS = (
    ("money-basics-tax-basics", 1, "lessons/money-basics/lesson-tax-basics-pay-stub.md",
     "videos/money-basics-tax-basics/money-basics-tax-basics-final-1080x1920.mp4",
     "Tax Basics: Understand Your Pay Stub"),
)
# Core Reading and Writing lesson (Dec 26, 2026). Family Co-Learning Flow layout, the same as Money Basics:
# goal, plain explanation, worked example, try-it activity, check questions, guide note for the adult,
# reflection question, with its reel.
CORE_RW_SERIES = "Core Reading and Writing"
_CORE_RW = (
    ("core-reading-writing-1", 1, "lessons/core-reading-writing/lesson-01-preview-predict-ponder.md",
     "videos/core-reading-writing-1-preview-predict-ponder/core-reading-writing-1-preview-predict-ponder-final-1080x1920.mp4",
     "Preview, Predict, Ponder: Reading and Writing Habits"),
)
# Quest Planning lesson (Dec 27, 2026). Family Co-Learning Flow layout, the same as Money Basics:
# goal, plain explanation, worked example, try-it activity, check questions, guide note for the adult,
# reflection question, with its reel.
QUEST_PLANNING_SERIES = "Quest Planning"
_QUEST_PLANNING = (
    ("quest-planning-1", 1, "lessons/quest-planning/lesson-01-plan-your-project.md",
     "videos/quest-planning-1-plan-your-project/quest-planning-1-plan-your-project-final-1080x1920.mp4",
     "Plan Your Project: From Idea to Reality"),
)
# Stoic Practice lesson (Dec 31, 2026). Family Co-Learning Flow layout, the same as Quest Planning:
# goal, plain explanation, worked example, try-it activity, check questions, guide note for the adult,
# reflection question, with its reel.
STOIC_PRACTICE_SERIES = "Stoic Practice"
_STOIC_PRACTICE = (
    ("stoic-practice-1", 1, "lessons/stoic-practice/lesson-01-what-you-can-control.md",
     "videos/stoic-practice-1-what-you-can-control/stoic-practice-1-what-you-can-control-final-1080x1920.mp4",
     "What You Can Control"),
)
# Socratic Discussion lesson (Jan 1, 2027). Family Co-Learning Flow layout, the same as Stoic Practice:
# goal, plain explanation, worked example, try-it activity, check questions, guide note for the adult,
# reflection question, with its reel.
SOCRATIC_DISCUSSION_SERIES = "Socratic Discussion"
_SOCRATIC_DISCUSSION = (
    ("socratic-discussion-1", 1, "lessons/socratic-discussion/lesson-01-give-the-other-side.md",
     "videos/socratic-discussion-1-give-the-other-side/socratic-discussion-1-give-the-other-side-final-1080x1920.mp4",
     "Give the Other Side Its Best Chance"),
)
SAFETY_YOUNGER = "Younger learners with an adult guide"
TUTOR_CONTEXT_MAX = 24000      # characters; about 6k tokens, inside the tutor's 8192-token window with the rules
SAFETY_OLDER = "Teens and adults"

# Public site base, the same one CNAME, the page canonical links and the portal footer use.
PUBLIC_BASE_URL = "https://aubieeternal-institute.org/"

# Printable one-page sheets. Side data only: not a field on Lesson and not a new catalog row.
FAMILY_NIGHT = {
    "what-is-money-01": "family-night/what-is-money-01.html",
    "what-is-money-02": "family-night/what-is-money-02.html",
    "what-is-money-03": "family-night/what-is-money-03.html",
    "what-is-money-04": "family-night/what-is-money-04.html",
    "what-is-money-05": "family-night/what-is-money-05.html",
    "what-is-money-06": "family-night/what-is-money-06.html",
    "digital-safety-meta-apps": "family-night/digital-safety-meta-apps.html",
    "digital-safety-passwords-and-passkeys": "family-night/digital-safety-passwords-and-passkeys.html",
}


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
    guides: str = ""     # Digital Safety only: the app-by-app guides
    kid_title: str = "Read: for younger learners"

    @property
    def reading(self) -> str:
        """What the page shows: the same learner-safe text, in lesson order."""
        return "\n\n".join(part for part in (self.kid, self.guides, self.adult, self.reflection, self.activity) if part)

    @property
    def tutor_context(self) -> str:
        """The ONLY lesson text the tutor is ever given. The long app-by-app guides are left out so the lesson, the
        rules and the question always fit in the local model's context window (TUTOR_CONTEXT_MAX)."""
        core = (self.kid, self.adult, self.reflection, self.activity, self.extra)
        return "\n\n".join(part for part in core if part)


_AGES = re.compile(r"about ages (\d+)\s*[–—-]\s*(\d+)")


def _age_labels(text: str) -> tuple[str, str]:
    line = next((ln for ln in text.splitlines() if ln.startswith("**Who it's for:**")), "")
    younger = older = ""
    m = (
        re.search(r"younger learners \(about ages (\d+)\s*[–—-]\s*(\d+)\)", line)
        or re.search(r"younger learners \(about K[–—-]\d+, ages (\d+)\s*[–—-]\s*(\d+)\)", line)
        or re.search(r"younger learners ages\s*~?(\d+)\s*[–—-]\s*(\d+)", line)
    )
    if m:
        younger = f"Younger learners (about ages {m.group(1)}–{m.group(2)})"
    m = (
        re.search(r"older kids \(about ages (\d+)\s*[–—-]\s*(\d+)\)", line)
        or re.search(r"older learners \(about ages (\d+)\s*[–—-]\s*(\d+)\)", line)
    )
    if m:
        older = f"Older stretch notes (about ages {m.group(1)}–{m.group(2)})"
    elif re.search(r"\bteens\b", line, re.I) and re.search(r"\badults\b", line, re.I) and not older:
        older = "Older stretch notes (teens and adults)"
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


def math_catalog(root: Path | None = None) -> list[Lesson]:
    """The Math Hall lessons: markdown pack plus the posted reel. Raises LessonLibraryError if either is missing."""
    base = Path(root) if root else ROOT
    lessons = []
    for lid, number, md, video, title, younger in _MATH:
        md_path, video_path = base / md, base / video
        for needed in (md_path, video_path):
            if not needed.is_file():
                raise LessonLibraryError(f"{lid}: missing {needed.relative_to(base)}")
        _read(md_path)
        lessons.append(Lesson(lid, MATH_SERIES, number, title, md_path, video_path, None, younger, MATH_OLDER))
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


def safety_catalog(root: Path | None = None) -> list[Lesson]:
    """The Digital Safety lessons: markdown pack only, no video. Their header names audiences, not ages."""
    base = Path(root) if root else ROOT
    lessons = []
    for lid, number, md, title in _SAFETY:
        md_path = base / md
        if not md_path.is_file():
            raise LessonLibraryError(f"{lid}: missing {md_path.relative_to(base)}")
        _read(md_path)
        lessons.append(Lesson(lid, SAFETY_SERIES, number, title, md_path, None, None, SAFETY_YOUNGER, SAFETY_OLDER))
    return lessons


def open_catalog(root: Path | None = None) -> list[Lesson]:
    """The Open-Source Learning lessons: markdown pack only, no video. Their header names audiences, not ages."""
    base = Path(root) if root else ROOT
    lessons = []
    for lid, number, md, title in _OPEN:
        md_path = base / md
        if not md_path.is_file():
            raise LessonLibraryError(f"{lid}: missing {md_path.relative_to(base)}")
        _read(md_path)
        lessons.append(Lesson(lid, OPEN_SERIES, number, title, md_path, None, None, SAFETY_YOUNGER, SAFETY_OLDER))
    return lessons


def how_catalog(root: Path | None = None) -> list[Lesson]:
    """The How We Learn lessons: markdown pack only, no video. Their header names audiences, not ages."""
    base = Path(root) if root else ROOT
    lessons = []
    for lid, number, md, title in _HOW:
        md_path = base / md
        if not md_path.is_file():
            raise LessonLibraryError(f"{lid}: missing {md_path.relative_to(base)}")
        _read(md_path)
        lessons.append(Lesson(lid, HOW_SERIES, number, title, md_path, None, None, SAFETY_YOUNGER, SAFETY_OLDER))
    return lessons


def wonder_catalog(root: Path | None = None) -> list[Lesson]:
    """The Wonder lessons: same layout as How We Learn, with the lesson reel. The header names audiences, not ages."""
    base = Path(root) if root else ROOT
    lessons = []
    for lid, number, md, video, title in _WONDER:
        md_path, video_path = base / md, base / video
        for needed in (md_path, video_path):
            if not needed.is_file():
                raise LessonLibraryError(f"{lid}: missing {needed.relative_to(base)}")
        _read(md_path)
        lessons.append(Lesson(lid, WONDER_SERIES, number, title, md_path, video_path, None, SAFETY_YOUNGER, SAFETY_OLDER))
    return lessons


def family_reel_catalog(root: Path | None = None) -> list[Lesson]:
    """The family reels: Family Co-Learning Flow layout, with the reel. The header names audiences, not ages."""
    base = Path(root) if root else ROOT
    lessons = []
    for lid, number, md, video, title in _FAMILY_REELS:
        md_path, video_path = base / md, base / video
        for needed in (md_path, video_path):
            if not needed.is_file():
                raise LessonLibraryError(f"{lid}: missing {needed.relative_to(base)}")
        _read(md_path)
        lessons.append(Lesson(lid, FAMILY_REEL_SERIES, number, title, md_path, video_path, None, SAFETY_YOUNGER, SAFETY_OLDER))
    for lid, number, md, video, title in _FAMILY_REELS_SAFE:
        md_path, video_path = base / md, base / video
        for needed in (md_path, video_path):
            if not needed.is_file():
                raise LessonLibraryError(f"{lid}: missing {needed.relative_to(base)}")
        _read(md_path)
        lessons.append(Lesson(lid, FAMILY_REEL_SERIES, number, title, md_path, video_path, None, "ages 7 to 12", ""))
    return lessons

def money_basics_catalog(root: Path | None = None) -> list[Lesson]:
    """The Money Basics lessons: Family Co-Learning Flow layout, with the reel. The header names audiences, not ages."""
    base = Path(root) if root else ROOT
    lessons = []
    for lid, number, md, video, title in _MONEY_BASICS:
        md_path, video_path = base / md, base / video
        for needed in (md_path, video_path):
            if not needed.is_file():
                raise LessonLibraryError(f"{lid}: missing {needed.relative_to(base)}")
        _read(md_path)
        lessons.append(Lesson(lid, MONEY_BASICS_SERIES, number, title, md_path, video_path, None, SAFETY_YOUNGER, SAFETY_OLDER))
    return lessons


def core_reading_writing_catalog(root: Path | None = None) -> list[Lesson]:
    """The Core Reading and Writing lessons: Family Co-Learning Flow layout, with the reel."""
    base = Path(root) if root else ROOT
    lessons = []
    for lid, number, md, video, title in _CORE_RW:
        md_path, video_path = base / md, base / video
        for needed in (md_path, video_path):
            if not needed.is_file():
                raise LessonLibraryError(f"{lid}: missing {needed.relative_to(base)}")
        _read(md_path)
        lessons.append(Lesson(lid, CORE_RW_SERIES, number, title, md_path, video_path, None, SAFETY_YOUNGER, SAFETY_OLDER))
    return lessons


def quest_planning_catalog(root: Path | None = None) -> list[Lesson]:
    """The Quest Planning lessons: Family Co-Learning Flow layout, with the reel."""
    base = Path(root) if root else ROOT
    lessons = []
    for lid, number, md, video, title in _QUEST_PLANNING:
        md_path, video_path = base / md, base / video
        for needed in (md_path, video_path):
            if not needed.is_file():
                raise LessonLibraryError(f"{lid}: missing {needed.relative_to(base)}")
        _read(md_path)
        lessons.append(Lesson(lid, QUEST_PLANNING_SERIES, number, title, md_path, video_path, None, SAFETY_YOUNGER, SAFETY_OLDER))
    return lessons


def stoic_practice_catalog(root: Path | None = None) -> list[Lesson]:
    """The Stoic Practice lessons: Family Co-Learning Flow layout, with the reel."""
    base = Path(root) if root else ROOT
    lessons = []
    for lid, number, md, video, title in _STOIC_PRACTICE:
        md_path, video_path = base / md, base / video
        for needed in (md_path, video_path):
            if not needed.is_file():
                raise LessonLibraryError(f"{lid}: missing {needed.relative_to(base)}")
        _read(md_path)
        lessons.append(Lesson(lid, STOIC_PRACTICE_SERIES, number, title, md_path, video_path, None, SAFETY_YOUNGER, SAFETY_OLDER))
    return lessons


def socratic_discussion_catalog(root: Path | None = None) -> list[Lesson]:
    """The Socratic Discussion lessons: Family Co-Learning Flow layout, with the reel."""
    base = Path(root) if root else ROOT
    lessons = []
    for lid, number, md, video, title in _SOCRATIC_DISCUSSION:
        md_path, video_path = base / md, base / video
        for needed in (md_path, video_path):
            if not needed.is_file():
                raise LessonLibraryError(f"{lid}: missing {needed.relative_to(base)}")
        _read(md_path)
        lessons.append(Lesson(lid, SOCRATIC_DISCUSSION_SERIES, number, title, md_path, video_path, None, SAFETY_YOUNGER, SAFETY_OLDER))
    return lessons


def library(root: Path | None = None) -> list[Lesson]:
    """Everything the Lesson Library page lists: the phase-1 lessons, Math Hall, the coding lessons, Digital Safety,
    then Open-Source Learning, then How We Learn,
    then Wonder,
    then Family reels,
    then Money Basics,
    then Core Reading and Writing,
    then Quest Planning,
    then Stoic Practice,
    then Socratic Discussion."""
    return (catalog(root) + math_catalog(root) + coding_catalog(root) + safety_catalog(root) + open_catalog(root)
            + how_catalog(root) + wonder_catalog(root) + family_reel_catalog(root) + money_basics_catalog(root)
            + core_reading_writing_catalog(root)
            + quest_planning_catalog(root)
            + stoic_practice_catalog(root)
            + socratic_discussion_catalog(root))


def get(lesson_id: str, root: Path | None = None) -> Lesson:
    for lesson in library(root):
        if lesson.id == lesson_id:
            return lesson
    raise LessonLibraryError(f"unknown lesson id: {lesson_id!r}")


def family_night_path(lesson_id: str) -> str:
    """Relative path of the printable sheet, or empty when this lesson has none."""
    return FAMILY_NIGHT.get(lesson_id, "")


def family_night_url(lesson_id: str) -> str:
    """Absolute public URL of the sheet for the portal, which serves no static files. Empty when none."""
    rel = FAMILY_NIGHT.get(lesson_id, "")
    return PUBLIC_BASE_URL + rel if rel else ""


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


def _safety_sections(lesson: Lesson, text: str) -> Sections:
    """Digital Safety layout: 1 overview, 2 app guides, 3 adult coach, 4 activity, 5 reflection + mistakes + check
    questions, 6 sources. Section 6 and the check-question answers are never shown and never given to the tutor."""
    flow = _between(text, "\n## Family Co-Learning Flow", None)
    parts, five_head = {}, ""
    for head, body in _split(flow, 3):
        low = head.lower()
        if low.startswith("1."):
            parts["kid"] = f"## For the whole family\n\n{body}"
        elif low.startswith("2."):
            parts["guides"] = ("## Worked example" if "worked example" in low else "## App-by-app guides") + f"\n\n{body}"
        elif low.startswith("3."):
            parts["adult"] = f"## For the grown-up guide\n\n{body}"
        elif low.startswith("4."):
            parts["activity"] = f"## Family activity\n\n{body}"
        elif low.startswith("5."):
            parts["five"] = body
            five_head = low
        elif low.startswith("6.") and "check for understanding" in low:
            parts["check"] = f"## Check for understanding\n\n{body.split('**Answers**')[0].strip()}"
        # 6. Verified Sources is intentionally dropped
    extra = []
    for head, body in _split(parts.get("five", ""), 4):
        low = head.lower()
        if low.startswith("reflection"):
            parts["reflection"] = f"## Reflection questions\n\n{body}"
        elif low.startswith("three common mistakes"):
            extra.append(f"## Common mistakes\n\n{body}")
        elif low.startswith("check for understanding"):
            extra.append(f"## Check for understanding\n\n{body.split('**Answers**')[0].strip()}")
    if parts.get("check"):
        extra.append(parts["check"])
    if "reflection" not in parts and "reflection" in five_head and parts.get("five"):
        parts["reflection"] = f"## Reflection questions\n\n{parts['five']}"      # one plain question, no sub-headings
    if not parts.get("kid") or not parts.get("adult"):
        raise LessonLibraryError(f"{lesson.id}: Digital Safety sections not found")
    clean = {k: _clean(parts.get(k, "").replace("\n---", "\n")) for k in ("kid", "guides", "adult", "reflection", "activity")}
    return Sections(kid=clean["kid"], adult=clean["adult"], reflection=clean["reflection"], activity=clean["activity"],
                    extra=_clean("\n\n".join(extra)), guides=clean["guides"], kid_title="Read: for the whole family")


def _strip_rule(body: str) -> str:
    """Drop a trailing markdown horizontal rule."""
    lines = body.rstrip().splitlines()
    while lines and (not lines[-1].strip() or lines[-1].strip() == "---"):
        lines.pop()
    return "\n".join(lines).strip()


def _money_basics_sections(lesson: Lesson, text: str) -> Sections:
    """Money Basics layout: 1 goal, 2 plain explanation, 3 worked pretend example, 4 try-it activity,
    5 check questions, 6 guide note for the adult, 7 reflection question, 8 mark complete.
    The lesson part (goal, explanation, worked example, check questions) comes first, so the worked example
    appears before the try-it activity. Section 8 (mark complete) is dropped, and the answer key is never shown."""
    flow = _between(text, "\n## Family Co-Learning Flow", "\n## Appendix")
    parts: dict[str, str] = {}
    kid_blocks = []
    check = ""
    for head, body in _split(flow, 3):
        low = head.lower()
        body = _strip_rule(body)
        if low.startswith("1.") or low.startswith("2.") or low.startswith("3."):
            kid_blocks.append(f"### {head}\n\n{body}")
        elif low.startswith("4."):
            parts["activity"] = f"## Try-it activity\n\n{body}"
        elif low.startswith("5."):
            check = body.split("**Answers**")[0].strip()          # the answers are never included
        elif low.startswith("6."):
            parts["adult"] = f"## Guide note for the adult\n\n{body}"
        elif low.startswith("7.") or "reflection" in low:
            parts["reflection"] = f"## Reflection question\n\n{body}"
        # section 8 (mark complete) is intentionally dropped
    if check:
        kid_blocks.append(f"### 5. Check questions (explain in your own words)\n\n{check}")
    if kid_blocks:
        parts["kid"] = "## The lesson\n\n" + "\n\n".join(kid_blocks)
    if not parts.get("kid"):
        raise LessonLibraryError(f"{lesson.id}: Money Basics sections not found")
    appendix = _between(text, "\n## Appendix", "\n## Institute version")
    extra = []
    for head, body in _split(appendix, 3):
        low = head.lower()
        if low.startswith("learning goals"):
            extra.append(f"## Learning goals\n\n{_strip_rule(body)}")
        elif low.startswith(("three common mistakes", "common mistakes")):
            extra.append(f"## Common mistakes\n\n{_strip_rule(body)}")
        elif low.startswith("check for understanding"):
            questions = body.split("**Answers**")[0].strip()          # the answers are never included
            extra.append(f"## Check for understanding\n\n{questions}")
    return Sections(
        kid=_clean(parts.get("kid", "")), adult=_clean(parts.get("adult", "")),
        reflection=_clean(parts.get("reflection", "")), activity=_clean(parts.get("activity", "")),
        extra=_clean("\n\n".join(extra)), kid_title="Read: the lesson",
    )


def sections(lesson: Lesson) -> Sections:
    text = _read(lesson.md_path)
    if lesson.series in (MONEY_BASICS_SERIES, CORE_RW_SERIES, QUEST_PLANNING_SERIES, STOIC_PRACTICE_SERIES, SOCRATIC_DISCUSSION_SERIES):
        return _money_basics_sections(lesson, text)
    if lesson.series in (SAFETY_SERIES, OPEN_SERIES, HOW_SERIES, WONDER_SERIES):
        return _safety_sections(lesson, text)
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
