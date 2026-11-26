"""Coding exercises for lessons: loading, strict validation, and the learner-safe payload sent to the browser.

An exercise is { id, concept, prompt, starter, tests, solution }. The learner's Python runs ONLY in their own
browser (Pyodide, see component/). This module never runs learner code and never imports the runner. The author's
reference `solution` stays on the server and is stripped from what the browser receives.

The tests ARE sent to the browser (that is where they run), so they are "hidden" from the page, not secret.
"""

from __future__ import annotations

import json
import re
from pathlib import Path

DIR = Path(__file__).resolve().parent / "exercises"
KINDS = ("stdout", "stdout_lines", "call")
ID_RE = re.compile(r"^[a-z0-9][a-z0-9-]{0,39}$")
MAX_TESTS = 12


class ExerciseError(Exception):
    """An exercise file is malformed. Fails loudly at load time instead of showing a broken exercise."""


def _need(cond: bool, msg: str) -> None:
    if not cond:
        raise ExerciseError(msg)


def _json_able(value) -> bool:
    try:
        json.dumps(value)
        return True
    except (TypeError, ValueError):
        return False


def validate(data: dict) -> list[dict]:
    _need(isinstance(data, dict), "exercise file must be an object")
    _need(ID_RE.fullmatch(str(data.get("lesson_id", ""))) is not None, "bad lesson_id")
    items = data.get("exercises")
    _need(isinstance(items, list) and items, "no exercises")
    seen: set[str] = set()
    for ex in items:
        _need(isinstance(ex, dict), "exercise must be an object")
        eid = str(ex.get("id", ""))
        _need(ID_RE.fullmatch(eid) is not None, f"bad exercise id {eid!r}")
        _need(eid not in seen, f"duplicate exercise id {eid}")
        seen.add(eid)
        for key in ("concept", "prompt", "starter", "solution"):
            _need(isinstance(ex.get(key), str) and ex[key].strip(), f"{eid}: missing {key}")
        tests = ex.get("tests")
        _need(isinstance(tests, list) and 1 <= len(tests) <= MAX_TESTS, f"{eid}: needs 1-{MAX_TESTS} tests")
        tids: set[str] = set()
        for t in tests:
            _need(isinstance(t, dict) and ID_RE.fullmatch(str(t.get("id", ""))) is not None, f"{eid}: bad test id")
            _need(t["id"] not in tids, f"{eid}: duplicate test id")
            tids.add(t["id"])
            _need(t.get("kind") in KINDS, f"{eid}/{t['id']}: unknown kind")
            _need("expect" in t and _json_able(t["expect"]), f"{eid}/{t['id']}: expect must be JSON")
            _need(isinstance(t.get("feedback"), str) and t["feedback"].strip(), f"{eid}/{t['id']}: needs feedback")
            if t["kind"] == "call":
                _need(isinstance(t.get("call"), str) and t["call"].strip(), f"{eid}/{t['id']}: call needs an expression")
            if t["kind"] == "stdout_lines":
                _need(isinstance(t["expect"], int) and not isinstance(t["expect"], bool), f"{eid}/{t['id']}: expect must be a count")
    return items


def for_lesson(lesson_id: str, directory: Path | None = None) -> list[dict]:
    """The validated exercises for a lesson; [] when the lesson has none."""
    if ID_RE.fullmatch(lesson_id or "") is None:
        return []
    path = (Path(directory) if directory else DIR) / f"{lesson_id}.json"
    if not path.is_file():
        return []
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise ExerciseError(f"cannot read exercises for {lesson_id}") from exc
    _need(data.get("lesson_id") == lesson_id, "lesson_id does not match the file name")
    return validate(data)


def client_payload(exercises: list[dict]) -> list[dict]:
    """What the browser receives. The reference solution is never included."""
    return [{"id": ex["id"], "concept": ex["concept"], "title": ex.get("title", ex["concept"]),
             "prompt": ex["prompt"], "starter": ex["starter"],
             "tests": [{k: v for k, v in t.items()} for t in ex["tests"]]} for ex in exercises]
