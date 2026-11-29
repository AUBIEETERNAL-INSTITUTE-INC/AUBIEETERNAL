"""A hint for one interactive step: a small nudge from the local tutor, never the answer.

The request goes through ``lesson_tutor.ask`` so every existing safety gate still applies (crisis, injection, advice,
grounding, privacy scrub, rate limit, cool-down, reply sanitising, tutor_guard's math check). The question is a fixed
template built from the step prompt; no learner text is ever included. Model and address come from lesson_tutor
(qwen2.5:14b on 127.0.0.1:11434); this module never names a model or a URL of its own.

On top of the tutor's rules, a reply that would give the answer away is replaced by the hint written in the lesson
pack. Any refusal, timeout, error, cool-down or rate limit also falls back to that authored hint, so the button
always works, even with the model off.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Callable

import lesson_tutor as lt

HINT_TIMEOUT_S = 25
NOTE_AUTHORED = "Here is a hint from the lesson:"
NOTE_TUTOR = "A hint from the tutor:"
QUESTION = "Can I have a hint for this lesson step, just the first small step and not the answer? The step says: {prompt}"


@dataclass(frozen=True)
class Hint:
    text: str
    source: str            # "tutor" | "lesson"
    reason: str            # the tutor's reason code, or "leak"


def _norm(text: str) -> str:
    return re.sub(r"\s+", " ", lt.normalize(text)).strip(" .!?")


def _has(haystack: str, needle: str) -> bool:
    n = _norm(needle)
    if not n:
        return False
    return re.search(r"(?<![a-z0-9])" + re.escape(n) + r"(?![a-z0-9])", haystack) is not None


def gives_answer_away(step: dict, reply: str) -> bool:
    """True if the reply states the step's answer (in any of the ways we can check without a model)."""
    text = _norm(reply)
    if any(_has(text, phrase) for phrase in step.get("never_say", [])):
        return True
    kind = step["kind"]
    if kind == "quiz":
        right = step["choices"][step["answer"]]
        wrong = [c for i, c in enumerate(step["choices"]) if i != step["answer"]]
        return _has(text, right) and not any(_has(text, w) for w in wrong)     # listing every choice is not a giveaway
    if kind == "match":
        for sentence in re.split(r"(?<=[.!?;])\s+", lt.normalize(reply)):
            s = _norm(sentence)
            if any(_has(s, left) and _has(s, right) for left, right in step["pairs"]):
                return True
        return False
    if kind == "sort":
        spots = [text.find(_norm(item)) for item in step["order"]]
        return all(p >= 0 for p in spots) and spots == sorted(spots)
    if kind == "challenge":
        solution = step["exercise"]["solution"]
        lines = [ln.strip() for ln in solution.splitlines() if ln.strip() and not ln.strip().startswith("#")]
        return any(len(ln) >= 8 and ln.lower() in lt.normalize(reply) for ln in lines)
    return False


def _default_model(messages: list[dict]) -> str:
    return lt.ollama_chat(messages, timeout=HINT_TIMEOUT_S)        # looked up at call time, so tests can mock it


def hint(lesson, step: dict, *, limiter: lt.RateLimiter | None = None,
         model_call: Callable[[list[dict]], str] | None = None, **ask_kwargs) -> Hint:
    authored = Hint(step["hint"], "lesson", "")
    question = QUESTION.format(prompt=step["prompt"])
    reply = lt.ask(lesson, question, limiter=limiter, model_call=model_call or _default_model, **ask_kwargs)
    if reply.refused or reply.reason != "ok" or reply.text in (lt.MATH_FALLBACK, lt.MSG_BLOCKED_REPLY):
        return Hint(authored.text, "lesson", reply.reason)
    if gives_answer_away(step, reply.text):
        return Hint(authored.text, "lesson", "leak")
    return Hint(reply.text, "tutor", "ok")
