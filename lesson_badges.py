"""Local, PII-free lesson progress: which interactive steps are done, computed XP, and badges.

The file is exactly {"v": 1, "done": {"<lesson>/<step>": "YYYY-MM-DD"}, "badges": {"<badge>": "YYYY-MM-DD"}}.
No names, no accounts, no times, no wrong answers, no typed text. XP is computed from ``done``, never stored, so it
cannot drift or double count. ``mark_done`` and ``award`` are idempotent. Like the coding progress log, this is a
count for this installation, not for a person, and it is never sent anywhere.
"""

from __future__ import annotations

import json
import os
import re
from dataclasses import dataclass
from datetime import date
from pathlib import Path
from typing import Callable

ID_RE = re.compile(r"^[a-z0-9][a-z0-9-]{0,39}$")
DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
VERSION = 1


def progress_path() -> Path:
    override = os.environ.get("AUBIE_LESSON_PROGRESS_DIR")
    if override:
        return Path(override) / "progress.json"
    try:
        from utils.file_io import DATA_DIR
        base = Path(DATA_DIR)
    except Exception:  # noqa: BLE001 - fall back to the documented local default
        base = Path(os.path.expanduser("~/.aubieeternal/main"))
    return base / "lesson_interactive" / "progress.json"


def _key(lesson: str, step: str) -> str | None:
    if isinstance(lesson, str) and isinstance(step, str) and ID_RE.fullmatch(lesson) and ID_RE.fullmatch(step):
        return f"{lesson}/{step}"
    return None


def load(path: Path | None = None) -> dict:
    """The progress state; a missing or damaged file reads as empty. Unknown fields are dropped."""
    state = {"v": VERSION, "done": {}, "badges": {}}
    try:
        raw = json.loads(Path(path or progress_path()).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return state
    if not isinstance(raw, dict):
        return state
    for field in ("done", "badges"):
        items = raw.get(field)
        if isinstance(items, dict):
            for k, v in items.items():
                parts = k.split("/") if isinstance(k, str) else []
                ok_key = (len(parts) == 2 and _key(*parts)) if field == "done" else (isinstance(k, str) and ID_RE.fullmatch(k))
                if ok_key and isinstance(v, str) and DATE_RE.fullmatch(v):
                    state[field][k] = v
    return state


def _save(state: dict, path: Path | None = None) -> None:
    path = Path(path or progress_path())
    path.parent.mkdir(parents=True, exist_ok=True)
    try:
        os.chmod(path.parent, 0o700)
    except OSError:
        pass
    tmp = path.with_suffix(".tmp")
    fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w", encoding="utf-8") as fh:
        json.dump({"v": VERSION, "done": state["done"], "badges": state["badges"]}, fh, sort_keys=True, separators=(",", ":"))
    os.replace(tmp, path)


def mark_done(lesson: str, step: str, *, path: Path | None = None, today: date | None = None) -> bool:
    """Record a finished step. True only the FIRST time (so XP is added once); False if already done or invalid."""
    key = _key(lesson, step)
    if key is None:
        return False
    state = load(path)
    if key in state["done"]:
        return False
    state["done"][key] = (today or date.today()).isoformat()
    _save(state, path)
    return True


def is_done(state: dict, lesson: str, step: str) -> bool:
    return f"{lesson}/{step}" in state["done"]


def xp(state: dict, packs: list) -> int:
    """Computed: the xp of every known step that is done. Steps no longer in a pack simply stop counting."""
    return sum(s["xp"] for p in packs for s in p.steps if is_done(state, p.lesson_id, s["id"]))


# ---- badges --------------------------------------------------------------------------------------
@dataclass(frozen=True)
class Badge:
    id: str
    name: str
    how: str
    rule: Callable[[dict, list], bool]


def _all_done(state: dict, packs: list, prefix: str) -> bool:
    chosen = [p for p in packs if p.lesson_id.startswith(prefix)]
    return bool(chosen) and all(is_done(state, p.lesson_id, s["id"]) for p in chosen for s in p.steps)


def _any_lesson_done(state: dict, packs: list) -> bool:
    return any(all(is_done(state, p.lesson_id, s["id"]) for s in p.steps) for p in packs)


def _kind_done(state: dict, packs: list, kind: str) -> bool:
    return any(is_done(state, p.lesson_id, s["id"]) for p in packs for s in p.steps if s["kind"] == kind)


BADGES = (
    Badge("first-step", "🌱 First Check-in", "Finish any lesson step.", lambda st, pk: bool(st["done"])),
    Badge("matcher", "🧩 Match Maker", "Finish a match activity.", lambda st, pk: _kind_done(st, pk, "match")),
    Badge("in-order", "🔢 In Order", "Finish a sorting activity.", lambda st, pk: _kind_done(st, pk, "sort")),
    Badge("lesson-explorer", "🧭 Lesson Explorer", "Finish every step in one lesson.", _any_lesson_done),
    Badge("money-thinker", "🪙 Money Thinker", "Finish every step in the What is Money lessons.",
          lambda st, pk: _all_done(st, pk, "what-is-money-")),
    Badge("code-builder", "🐍 Code Builder", "Finish every step in the Intro to Python lessons.",
          lambda st, pk: _all_done(st, pk, "intro-python-")),
    Badge("safety-checker", "🛡️ Safety Checker", "Finish every step in the Digital Safety lessons.",
          lambda st, pk: _all_done(st, pk, "digital-safety-")),
    Badge("xp-50", "⭐ 50 Lesson XP", "Earn 50 lesson XP.", lambda st, pk: xp(st, pk) >= 50),
)


def award(packs: list, *, path: Path | None = None, today: date | None = None) -> list[Badge]:
    """Store any newly earned badges and return them. Calling it again returns []. Badges are never removed."""
    state = load(path)
    new = [b for b in BADGES if b.id not in state["badges"] and b.rule(state, packs)]
    if new:
        stamp = (today or date.today()).isoformat()
        for b in new:
            state["badges"][b.id] = stamp
        _save(state, path)
    return new


def earned(state: dict) -> list[Badge]:
    return [b for b in BADGES if b.id in state["badges"]]
