"""Interactive lesson steps (phase 2): check-in quizzes, match, sort, and mini coding challenges.

Content lives in small JSON sidecars, ``lessons/interactive/<lesson-id>.json``. Every step names one or more short
quotes copied word-for-word from its lesson markdown (``source``); the tests fail if a quote is missing, so a step can
never be written from outside the lesson. Answers stay on the server: the page only gets ``client_view(step)``, and
checking happens here in plain Python. This module only reads files and never runs learner code.

Feature flag: AUBIE_LESSON_INTERACTIVE ("0"/"false"/"off" turns it off). DEFAULT_ON is the one-line switch.
"""

from __future__ import annotations

import hashlib
import json
import os
import random
import re
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DIR = ROOT / "lessons" / "interactive"
FLAG_ENV = "AUBIE_LESSON_INTERACTIVE"
DEFAULT_ON = True
KINDS = ("quiz", "match", "sort", "challenge")
ID_RE = re.compile(r"^[a-z0-9][a-z0-9-]{0,39}$")
MAX_STEPS = 12
MAX_TEXT = 400
XP_RANGE = (1, 50)
ANSWER_KEYS = ("answer", "why", "pairs", "order", "never_say", "exercise", "source", "hint")


def enabled() -> bool:
    raw = os.environ.get(FLAG_ENV)
    if raw is None or not raw.strip():
        return DEFAULT_ON
    return raw.strip().lower() not in {"0", "false", "off", "no"}


class InteractiveError(Exception):
    """A sidecar file is malformed. Fails loudly at load time instead of showing a broken step."""


@dataclass(frozen=True)
class Pack:
    lesson_id: str
    lesson_md: str
    steps: tuple

    def step(self, step_id: str) -> dict:
        for s in self.steps:
            if s["id"] == step_id:
                return s
        raise InteractiveError(f"unknown step {step_id!r}")


@dataclass(frozen=True)
class Feedback:
    correct: bool
    text: str
    items: tuple = ()          # per-item (label, ok) for match/sort


def _need(cond: bool, msg: str) -> None:
    if not cond:
        raise InteractiveError(msg)


def _text(value, name: str, limit: int = MAX_TEXT) -> None:
    _need(isinstance(value, str) and value.strip() and len(value) <= limit, f"{name}: needs short text")


def _texts(values, name: str, lo: int, hi: int) -> None:
    _need(isinstance(values, list) and lo <= len(values) <= hi, f"{name}: needs {lo}-{hi} items")
    for v in values:
        _text(v, name, 200)
    _need(len({v.strip().lower() for v in values}) == len(values), f"{name}: items must differ")


def validate(data: dict) -> Pack:
    _need(isinstance(data, dict), "sidecar must be an object")
    lid = str(data.get("lesson_id", ""))
    _need(ID_RE.fullmatch(lid) is not None, "bad lesson_id")
    md = data.get("lesson_md")
    _need(isinstance(md, str) and md.startswith("lessons/") and md.endswith(".md") and ".." not in md, "bad lesson_md")
    steps = data.get("steps")
    _need(isinstance(steps, list) and 1 <= len(steps) <= MAX_STEPS, f"needs 1-{MAX_STEPS} steps")
    seen = set()
    for s in steps:
        _need(isinstance(s, dict), "step must be an object")
        sid = str(s.get("id", ""))
        _need(ID_RE.fullmatch(sid) is not None, f"bad step id {sid!r}")
        _need(sid not in seen, f"duplicate step id {sid}")
        seen.add(sid)
        kind = s.get("kind")
        _need(kind in KINDS, f"{sid}: unknown kind {kind!r}")
        _text(s.get("prompt"), f"{sid}.prompt")
        _text(s.get("hint"), f"{sid}.hint")
        xp = s.get("xp")
        _need(isinstance(xp, int) and not isinstance(xp, bool) and XP_RANGE[0] <= xp <= XP_RANGE[1], f"{sid}: bad xp")
        _texts(s.get("source"), f"{sid}.source", 1, 4)
        if "never_say" in s:
            _texts(s["never_say"], f"{sid}.never_say", 1, 6)
        if kind == "quiz":
            _texts(s.get("choices"), f"{sid}.choices", 2, 4)
            ans = s.get("answer")
            _need(isinstance(ans, int) and not isinstance(ans, bool) and 0 <= ans < len(s["choices"]), f"{sid}: bad answer")
            _text(s.get("why"), f"{sid}.why")
        elif kind == "match":
            pairs = s.get("pairs")
            _need(isinstance(pairs, list) and 2 <= len(pairs) <= 6, f"{sid}: needs 2-6 pairs")
            _need(all(isinstance(p, list) and len(p) == 2 for p in pairs), f"{sid}: a pair is [left, right]")
            _texts([p[0] for p in pairs], f"{sid}.left", 2, 6)
            _texts([p[1] for p in pairs], f"{sid}.right", 2, 6)
        elif kind == "sort":
            _texts(s.get("order"), f"{sid}.order", 3, 6)
        elif kind == "challenge":
            from coding_editor import exercises as ex          # same strict validation as Python practice
            exercise = s.get("exercise")
            try:
                ex.validate({"lesson_id": lid, "exercises": [exercise]})
            except ex.ExerciseError as exc:
                raise InteractiveError(f"{sid}: {exc}") from exc
    return Pack(lid, md, tuple(steps))


def load(lesson_id: str, directory: Path | None = None) -> Pack | None:
    """The validated pack for a lesson, or None when it has none."""
    if ID_RE.fullmatch(lesson_id or "") is None:
        return None
    path = (Path(directory) if directory else DIR) / f"{lesson_id}.json"
    if not path.is_file():
        return None
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise InteractiveError(f"cannot read interactive pack for {lesson_id}") from exc
    pack = validate(data)
    _need(pack.lesson_id == lesson_id, "lesson_id does not match the file name")
    return pack


def all_packs(directory: Path | None = None) -> list[Pack]:
    base = Path(directory) if directory else DIR
    packs = []
    for path in sorted(base.glob("*.json")):
        if path.stem == "words":
            continue
        pack = load(path.stem, base)
        if pack is not None:
            packs.append(pack)
    return packs


# ---- what the page may see -----------------------------------------------------------------------
def shuffled(items: list, seed: str) -> list:
    """A stable shuffle (same order on every rerun) that is never the original order when that is avoidable."""
    out = list(items)
    rng = random.Random(int(hashlib.sha256(seed.encode("utf-8")).hexdigest()[:12], 16))
    for _ in range(8):
        rng.shuffle(out)
        if out != list(items) or len(out) < 2:
            break
    if out == list(items) and len(out) >= 2:
        out = out[1:] + out[:1]
    return out


def client_view(step: dict) -> dict:
    """The step without answers, reasons, hints, or the reference solution."""
    view = {k: v for k, v in step.items() if k not in ANSWER_KEYS}
    if step["kind"] == "match":
        view["left"] = [p[0] for p in step["pairs"]]
        view["right"] = shuffled([p[1] for p in step["pairs"]], step["id"] + ":right")
        view.pop("pairs", None)
    elif step["kind"] == "sort":
        view["items"] = shuffled(step["order"], step["id"] + ":items")
    elif step["kind"] == "challenge":
        from coding_editor import exercises as ex
        view["exercise"] = ex.client_payload([step["exercise"]])[0]
    return view


# ---- checking (server side) ----------------------------------------------------------------------
def check_quiz(step: dict, choice) -> Feedback:
    if not isinstance(choice, int) or isinstance(choice, bool) or not 0 <= choice < len(step["choices"]):
        return Feedback(False, "Pick one answer first.")
    if choice == step["answer"]:
        return Feedback(True, f"That matches the lesson. {step['why']}")
    return Feedback(False, f"Not quite yet. {step['why']}")


def check_match(step: dict, chosen: dict) -> Feedback:
    chosen = chosen if isinstance(chosen, dict) else {}
    items = tuple((left, chosen.get(left) == right) for left, right in step["pairs"])
    right_count = sum(ok for _, ok in items)
    if right_count == len(items):
        return Feedback(True, "Every match fits the lesson.", items)
    return Feedback(False, f"{right_count} of {len(items)} matches fit. Look again at the ones without a check mark.", items)


def check_sort(step: dict, order) -> Feedback:
    order = list(order) if isinstance(order, (list, tuple)) else []
    want = step["order"]
    if len(order) < len(want):
        return Feedback(False, f"Tap all {len(want)} steps, in the order they happen.")
    items = tuple((item, i < len(order) and order[i] == item) for i, item in enumerate(want))
    right_count = sum(ok for _, ok in items)
    if right_count == len(want):
        return Feedback(True, "That is the order in the lesson.", items)
    return Feedback(False, f"{right_count} of {len(want)} are in the right place. Try again.",
                    tuple((order[i], order[i] == want[i]) for i in range(len(want))))


# ---- grounding helper (used by tests and by authors) ---------------------------------------------
def normalize_quote(text: str) -> str:
    t = str(text).replace("**", "").replace("*", "").replace("`", "")
    t = t.replace("’", "'").replace("‘", "'").replace("“", '"').replace("”", '"').replace("—", "-").replace("–", "-")
    return re.sub(r"\s+", " ", t).strip().lower()


def ungrounded_quotes(pack: Pack, root: Path | None = None) -> list[str]:
    md = normalize_quote(((Path(root) if root else ROOT) / pack.lesson_md).read_text(encoding="utf-8"))
    return [f"{s['id']}: {q}" for s in pack.steps for q in s["source"] if normalize_quote(q) not in md]
