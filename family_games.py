"""Family Games: ten party-style game ideas turned into lesson games for learners and families.

Four are built (Own-Pace Quiz, Describe It, Act It Out, Word Rescue); six are planned and shown as "coming soon".
Words and clues come from ``lessons/interactive/words.json``; each one carries a quote from its lesson that the
tests check. Pure logic only: game state is a small dict kept in the browser session, nothing is written to disk
except a finished quiz step (through lesson_badges, the same PII-free progress file the lessons use).
Pretend stars and tokens only. No names, no scoreboards with names, no typed text.
"""

from __future__ import annotations

import json
import random
import re
import string
from dataclasses import dataclass
from pathlib import Path

import lesson_interactive as li

WORDS_FILE = li.DIR / "words.json"
WORD_RE = re.compile(r"^[a-z]{3,14}$")
MAX_MISSES = 6
CARDS_PER_ROUND = 8


class GameError(Exception):
    """The word deck is malformed."""


@dataclass(frozen=True)
class Game:
    id: str
    name: str
    what: str            # what the family does
    lessons: str         # which lesson(s) it supports
    effort: str          # S / M / L
    built: bool


GAMES = (
    Game("quiz-race", "🏁 Quiz Race", "Take turns on lesson check-in questions. A one-round scoreboard uses Player 1, Player 2, and so on, never names.",
         "Every lesson with check-in questions", "M", False),
    Game("own-pace-quiz", "🐢 Own-Pace Quiz", "Go through the lesson check-in questions at your own pace, with instant feedback after each one.",
         "Every lesson with check-in questions", "S", True),
    Game("vault-escape", "🔐 Token Vault Escape", "Solve four lesson puzzles to open a pretend token vault.",
         "What is Money lessons 1, 2 and 4", "M", False),
    Game("describe-it", "🗣️ Describe It", "One person sees a lesson word and describes it without saying it. Everyone else guesses.",
         "All lessons in the word deck", "S", True),
    Game("draw-it", "✏️ Draw It", "One person draws a lesson word on paper while the family guesses.",
         "All lessons in the word deck", "S", False),
    Game("word-rescue", "🫙 Word Rescue", "Guess the letters of a lesson word. Each miss drips one pretend token out of the jar.",
         "All lessons in the word deck", "S", True),
    Game("act-it-out", "🎭 Act It Out", "One person acts out a lesson word without speaking. Everyone else guesses.",
         "All lessons in the word deck", "S", True),
    Game("word-builder", "🔤 Word Builder", "Build lesson words from a set of letter tiles. Longer words earn more pretend stars.",
         "All lessons in the word deck", "M", False),
    Game("lesson-board", "🧱 Lesson Board", "Pick a square from a board of lesson topics and pretend point values, then answer it together.",
         "Every lesson with check-in questions", "M", False),
    Game("question-wheel", "🎡 Question Wheel", "Spin for a lesson topic and answer a question card. Families can add their own cards for this visit only.",
         "Every lesson with check-in questions", "L", False),
)


def get_game(game_id: str) -> Game:
    for g in GAMES:
        if g.id == game_id:
            return g
    raise GameError(f"unknown game {game_id!r}")


# ---- the word deck -------------------------------------------------------------------------------
def load_words(path: Path | None = None) -> list[dict]:
    try:
        data = json.loads(Path(path or WORDS_FILE).read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise GameError("cannot read the word deck") from exc
    lessons = data.get("lessons") if isinstance(data, dict) else None
    words = data.get("words") if isinstance(data, dict) else None
    if not isinstance(lessons, dict) or not isinstance(words, list) or not words:
        raise GameError("word deck needs lessons and words")
    seen = set()
    for w in words:
        if not (isinstance(w, dict) and isinstance(w.get("word"), str) and WORD_RE.fullmatch(w["word"])):
            raise GameError(f"bad word {w!r}")
        if w["word"] in seen:
            raise GameError(f"duplicate word {w['word']}")
        seen.add(w["word"])
        if w.get("lesson") not in lessons:
            raise GameError(f"{w['word']}: unknown lesson")
        for key in ("clue", "source"):
            if not (isinstance(w.get(key), str) and w[key].strip() and len(w[key]) <= 200):
                raise GameError(f"{w['word']}: needs {key}")
        w["lesson_md"] = lessons[w["lesson"]]
    return words


# ---- Word Rescue (letter guessing; a jar of pretend tokens instead of a drawing) -----------------
def rescue_new(words: list[dict], seed) -> dict:
    w = random.Random(seed).choice(words)
    return {"word": w["word"], "clue": w["clue"], "lesson": w["lesson"], "guessed": [], "misses": 0}


def rescue_guess(state: dict, letter) -> dict:
    """A new state. Ignores anything that is not one new letter a-z, and any guess after the round ended."""
    if not isinstance(letter, str) or len(letter.strip()) != 1:
        return state
    letter = letter.strip().lower()
    if letter not in string.ascii_lowercase or letter in state["guessed"] or rescue_status(state) != "playing":
        return state
    misses = state["misses"] + (0 if letter in state["word"] else 1)
    return {**state, "guessed": state["guessed"] + [letter], "misses": misses}


def rescue_masked(state: dict) -> str:
    return " ".join(ch.upper() if ch in state["guessed"] else "_" for ch in state["word"])


def rescue_tokens_left(state: dict) -> int:
    return max(0, MAX_MISSES - state["misses"])


def rescue_status(state: dict) -> str:
    if all(ch in state["guessed"] for ch in state["word"]):
        return "won"
    if state["misses"] >= MAX_MISSES:
        return "lost"
    return "playing"


# ---- Describe It / Act It Out (one card engine, two ways to play) --------------------------------
def cards_new(words: list[dict], seed, lesson: str | None = None, size: int = CARDS_PER_ROUND) -> dict:
    pool = [w for w in words if lesson is None or w["lesson"] == lesson] or list(words)
    order = [w["word"] for w in pool]
    random.Random(seed).shuffle(order)
    return {"order": order[:size], "pos": 0, "got": 0, "passed": 0}


def cards_act(state: dict, action: str) -> dict:
    if cards_done(state) or action not in ("got", "pass"):
        return state
    return {**state, "pos": state["pos"] + 1, "got": state["got"] + (action == "got"), "passed": state["passed"] + (action == "pass")}


def cards_current(state: dict, words: list[dict]) -> dict | None:
    if cards_done(state):
        return None
    word = state["order"][state["pos"]]
    return next(w for w in words if w["word"] == word)


def cards_done(state: dict) -> bool:
    return state["pos"] >= len(state["order"])


# ---- Own-Pace Quiz (every quiz step in the lesson packs, checked by lesson_interactive) -----------
def quiz_items(packs: list, lesson: str | None = None) -> list[tuple[str, str]]:
    return [(p.lesson_id, s["id"]) for p in packs if lesson is None or p.lesson_id == lesson
            for s in p.steps if s["kind"] == "quiz"]


def quiz_new(packs: list, lesson: str | None = None) -> dict:
    return {"items": quiz_items(packs, lesson), "pos": 0, "right": 0, "answered": False, "last": None}


def quiz_current(state: dict, packs: list) -> tuple | None:
    if state["pos"] >= len(state["items"]):
        return None
    lesson_id, step_id = state["items"][state["pos"]]
    pack = next(p for p in packs if p.lesson_id == lesson_id)
    return lesson_id, pack.step(step_id)


def quiz_answer(state: dict, packs: list, choice) -> tuple[dict, li.Feedback | None]:
    cur = quiz_current(state, packs)
    if cur is None or state["answered"]:
        return state, None
    fb = li.check_quiz(cur[1], choice)
    if fb.text == "Pick one answer first.":
        return state, fb
    return {**state, "answered": True, "right": state["right"] + fb.correct, "last": fb.correct}, fb


def quiz_next(state: dict) -> dict:
    if not state["answered"]:
        return state
    return {**state, "pos": state["pos"] + 1, "answered": False, "last": None}
