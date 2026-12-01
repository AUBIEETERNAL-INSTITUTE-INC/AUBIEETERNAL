"""Family Games: ten party-style game ideas turned into lesson games for learners and families.

All ten are built. Every question comes from the lesson packs (lessons/interactive/), every word from the word deck.
Words and clues come from ``lessons/interactive/words.json``; each one carries a quote from its lesson that the
tests check. Pure logic only: game state is a small dict kept in the browser session, nothing is written to disk
except a finished quiz step (through lesson_badges, the same PII-free progress file the lessons use).
Pretend stars and tokens only. No names, no scoreboards with names. The only typed text is a family's own Question
Wheel card, which stays in the browser session, is never saved or sent, and has personal details stripped.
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
    Game("quiz-race", "🏁 Quiz Race", "Take turns on lesson check-in questions. The scoreboard uses Player 1, Player 2, and so on, never names.",
         "Every lesson with check-in questions", "M", True),
    Game("own-pace-quiz", "🐢 Own-Pace Quiz", "Go through the lesson check-in questions at your own pace, with instant feedback after each one.",
         "Every lesson with check-in questions", "S", True),
    Game("vault-escape", "🔐 Token Vault Escape", "Solve four lesson puzzles to open a pretend token vault.",
         "What is Money lessons 1, 2 and 4", "M", True),
    Game("describe-it", "🗣️ Describe It", "One person sees a lesson word and describes it without saying it. Everyone else guesses.",
         "All lessons in the word deck", "S", True),
    Game("draw-it", "✏️ Draw It", "One person draws a lesson word on paper before the timer runs out while the family guesses.",
         "All lessons in the word deck", "S", True),
    Game("word-rescue", "🫙 Word Rescue", "Guess the letters of a lesson word. Each miss drips one pretend token out of the jar.",
         "All lessons in the word deck", "S", True),
    Game("act-it-out", "🎭 Act It Out", "One person acts out a lesson word without speaking. Everyone else guesses.",
         "All lessons in the word deck", "S", True),
    Game("word-builder", "🔤 Word Builder", "Build lesson words from a set of letter tiles. Longer words earn more pretend stars.",
         "All lessons in the word deck", "M", True),
    Game("lesson-board", "🧱 Lesson Board", "Pick a square from a board of lesson topics and pretend point values, then answer it together.",
         "Every lesson with check-in questions", "M", True),
    Game("question-wheel", "🎡 Question Wheel", "Spin for a lesson topic and answer a question card. Families can add their own cards for this visit only.",
         "Every lesson with check-in questions", "L", True),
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


# ---- shared helpers ------------------------------------------------------------------------------
def _quiz_steps(packs: list, prefix: str = "") -> list[tuple[str, dict]]:
    return [(p.lesson_id, s) for p in packs if p.lesson_id.startswith(prefix) for s in p.steps if s["kind"] == "quiz"]


def lesson_label(lesson_id: str) -> str:
    names = {"what-is-money": "What is Money", "intro-python": "Intro to Python", "digital-safety": "Digital Safety"}
    for prefix, name in names.items():
        if lesson_id.startswith(prefix):
            rest = lesson_id[len(prefix):].strip("-")
            return f"{name} {int(rest)}" if rest.isdigit() else name
    return lesson_id


# ---- Draw It (paper drawing, a timer, a word from the deck) --------------------------------------
DRAW_SECONDS = 60


def draw_new(words: list[dict], seed, lesson: str | None = None) -> dict:
    pool = [w for w in words if lesson is None or w["lesson"] == lesson] or list(words)
    w = random.Random(seed).choice(pool)
    return {"word": w["word"], "lesson": w["lesson"], "started": None, "seconds": DRAW_SECONDS, "result": None}


def draw_start(state: dict, now: float) -> dict:
    return state if state["started"] is not None or state["result"] else {**state, "started": float(now)}


def draw_left(state: dict, now: float) -> int:
    if state["started"] is None:
        return state["seconds"]
    return max(0, int(state["seconds"] - (now - state["started"]) + 0.999))


def draw_finish(state: dict, now: float, guessed: bool) -> dict:
    if state["started"] is None or state["result"]:
        return state
    result = "guessed" if guessed and draw_left(state, now) > 0 else "time"
    return {**state, "result": result}


def draw_status(state: dict, now: float) -> str:
    if state["result"]:
        return state["result"]
    if state["started"] is None:
        return "ready"
    return "drawing" if draw_left(state, now) > 0 else "time"


# ---- Quiz Race (take turns; Player 1..N; no names) -----------------------------------------------
MAX_PLAYERS = 4
RACE_ROUNDS = 3


def race_new(packs: list, players: int, seed) -> dict:
    players = max(2, min(MAX_PLAYERS, int(players))) if isinstance(players, int) and not isinstance(players, bool) else 2
    items = [(lid, s["id"]) for lid, s in _quiz_steps(packs)]
    random.Random(seed).shuffle(items)
    need = players * RACE_ROUNDS
    items = (items * (need // max(1, len(items)) + 1))[:need]
    return {"players": players, "scores": [0] * players, "items": items, "pos": 0, "answered": False, "last": None}


def race_turn(state: dict) -> int:
    """0-based index of the player whose turn it is."""
    return state["pos"] % state["players"]


def race_current(state: dict, packs: list) -> tuple | None:
    if state["pos"] >= len(state["items"]):
        return None
    lid, sid = state["items"][state["pos"]]
    return lid, next(p for p in packs if p.lesson_id == lid).step(sid)


def race_answer(state: dict, packs: list, choice) -> tuple[dict, object]:
    cur = race_current(state, packs)
    if cur is None or state["answered"]:
        return state, None
    fb = li.check_quiz(cur[1], choice)
    if fb.text == "Pick one answer first.":
        return state, fb
    scores = list(state["scores"])
    scores[race_turn(state)] += 1 if fb.correct else 0
    return {**state, "scores": scores, "answered": True, "last": fb.correct}, fb


def race_next(state: dict) -> dict:
    return {**state, "pos": state["pos"] + 1, "answered": False, "last": None} if state["answered"] else state


def race_leaders(state: dict) -> list[int]:
    best = max(state["scores"])
    return [i for i, s in enumerate(state["scores"]) if s == best]


# ---- Lesson Board (a grid: one column per lesson, rows of pretend points) ------------------------
BOARD_POINTS = (100, 200, 300)


def board_new(packs: list) -> dict:
    """Columns are lessons with check-in questions; each cell is one quiz step. Nothing random: same board each time."""
    cols = []
    for p in packs:
        qs = [s["id"] for s in p.steps if s["kind"] == "quiz"][:len(BOARD_POINTS)]
        if qs:
            cols.append({"lesson": p.lesson_id, "cells": qs})
    return {"cols": cols, "done": {}, "score": 0, "open": None}


def board_value(row: int) -> int:
    return BOARD_POINTS[row]


def board_pick(state: dict, col: int, row: int) -> dict:
    if state["open"] is not None or not (0 <= col < len(state["cols"])) or not (0 <= row < len(state["cols"][col]["cells"])):
        return state
    if f"{col}-{row}" in state["done"]:
        return state
    return {**state, "open": [col, row]}


def board_answer(state: dict, packs: list, choice) -> tuple[dict, object]:
    if state["open"] is None:
        return state, None
    col, row = state["open"]
    lid = state["cols"][col]["lesson"]
    step = next(p for p in packs if p.lesson_id == lid).step(state["cols"][col]["cells"][row])
    fb = li.check_quiz(step, choice)
    if fb.text == "Pick one answer first.":
        return state, fb
    done = {**state["done"], f"{col}-{row}": bool(fb.correct)}
    return {**state, "done": done, "open": None, "score": state["score"] + (board_value(row) if fb.correct else 0)}, fb


def board_open_step(state: dict, packs: list) -> tuple | None:
    if state["open"] is None:
        return None
    col, row = state["open"]
    lid = state["cols"][col]["lesson"]
    return lid, next(p for p in packs if p.lesson_id == lid).step(state["cols"][col]["cells"][row]), board_value(row)


def board_finished(state: dict) -> bool:
    return len(state["done"]) == sum(len(c["cells"]) for c in state["cols"])


# ---- Token Vault Escape (four What is Money puzzles open four locks) -----------------------------
VAULT_TOKENS = 10
VAULT_PUZZLES = (("what-is-money-01", "q-three-jobs"), ("what-is-money-02", "m-bathtub"),
                 ("what-is-money-04", "q-later-jar"), ("what-is-money-04", "s-extra-notes"))


def vault_new(packs: list) -> dict:
    by_id = {p.lesson_id: p for p in packs}
    for lid, sid in VAULT_PUZZLES:                               # fails loudly if a pack changed under the game
        if lid not in by_id:
            raise GameError(f"vault puzzle lesson missing: {lid}")
        by_id[lid].step(sid)
    return {"pos": 0, "solved": [], "tries": 0}


def vault_current(state: dict, packs: list) -> tuple | None:
    if state["pos"] >= len(VAULT_PUZZLES):
        return None
    lid, sid = VAULT_PUZZLES[state["pos"]]
    return lid, next(p for p in packs if p.lesson_id == lid).step(sid)


def vault_try(state: dict, packs: list, answer) -> tuple[dict, object]:
    cur = vault_current(state, packs)
    if cur is None:
        return state, None
    lid, step = cur
    fb = {"quiz": li.check_quiz, "match": li.check_match, "sort": li.check_sort}[step["kind"]](step, answer)
    if fb.text == "Pick one answer first.":
        return state, fb
    if fb.correct:
        return {**state, "pos": state["pos"] + 1, "solved": state["solved"] + [f"{lid}/{step['id']}"], "tries": state["tries"] + 1}, fb
    return {**state, "tries": state["tries"] + 1}, fb


def vault_open(state: dict) -> bool:
    return len(state["solved"]) == len(VAULT_PUZZLES)


# ---- Word Builder (letter tiles from a lesson word plus two extras) ------------------------------
EXTRA_LETTERS = 2


def builder_new(words: list[dict], seed) -> dict:
    rng = random.Random(seed)
    target = rng.choice(words)
    tiles = list(target["word"]) + [rng.choice("aeinorst") for _ in range(EXTRA_LETTERS)]
    rng.shuffle(tiles)
    return {"tiles": tiles, "target": target["word"], "clue": target["clue"], "built": [], "found": [], "stars": 0}


def builder_tap(state: dict, index) -> dict:
    if not isinstance(index, int) or isinstance(index, bool) or not 0 <= index < len(state["tiles"]) or index in state["built"]:
        return state
    return {**state, "built": state["built"] + [index]}


def builder_undo(state: dict) -> dict:
    return {**state, "built": state["built"][:-1]}


def builder_word(state: dict) -> str:
    return "".join(state["tiles"][i] for i in state["built"])


def builder_check(state: dict, words: list[dict]) -> tuple[dict, str]:
    """A built word counts if it is any word in the lesson deck that has not been found yet. Stars = its length."""
    word = builder_word(state)
    deck = {w["word"] for w in words}
    if len(word) < 3:
        return state, "Build a word with at least 3 tiles."
    if word in state["found"]:
        return {**state, "built": []}, f"You already found {word.upper()}."
    if word not in deck:
        return {**state, "built": []}, f"{word.upper()} is not one of the lesson words. Try again."
    return ({**state, "built": [], "found": state["found"] + [word], "stars": state["stars"] + len(word)},
            f"{word.upper()} is a lesson word. +{len(word)} pretend stars.")


def builder_solved(state: dict) -> bool:
    return state["target"] in state["found"]


# ---- Question Wheel (spin a lesson; family cards stay in this browser visit only) ----------------
FAMILY = "family-cards"
MAX_CARD_CHARS = 120
MAX_FAMILY_CARDS = 10


def wheel_sections(packs: list, cards: list[dict]) -> list[str]:
    secs = [p.lesson_id for p in packs if any(s["kind"] == "quiz" for s in p.steps)]
    return secs + ([FAMILY] if cards else [])


def wheel_spin(packs: list, cards: list[dict], seed) -> dict:
    rng = random.Random(seed)
    sec = rng.choice(wheel_sections(packs, cards))
    if sec == FAMILY:
        return {"section": sec, "card": rng.randrange(len(cards)), "step": None, "answered": False}
    sid = rng.choice([s["id"] for s in next(p for p in packs if p.lesson_id == sec).steps if s["kind"] == "quiz"])
    return {"section": sec, "card": None, "step": sid, "answered": False}


def clean_card_text(text) -> str:
    """Trim, cap, and strip names, emails, phone numbers, addresses and ages (the tutor's own privacy scrub)."""
    import lesson_tutor as lt
    raw = re.sub(r"\s+", " ", str(text or "")).strip()[:MAX_CARD_CHARS]
    return lt.scrub_pii(lt.neutralize_tags(raw))[0] if raw else ""


def wheel_add_card(cards: list[dict], question, answer) -> tuple[list[dict], str]:
    q, a = clean_card_text(question), clean_card_text(answer)
    if not q or not a:
        return cards, "Write a question and its answer."
    if len(cards) >= MAX_FAMILY_CARDS:
        return cards, f"That is the most cards for one visit ({MAX_FAMILY_CARDS})."
    import lesson_tutor as lt
    if lt.is_crisis(q) or lt.is_crisis(a):
        return cards, lt.MSG_CRISIS
    return cards + [{"q": q, "a": a}], "Card added for this visit. It is not saved."
