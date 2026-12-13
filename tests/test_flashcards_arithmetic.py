"""Generated arithmetic cards need real operator signs, and every card's answer must be right."""
from flashcards.engine import generate_arithmetic, generate_basic_math

_OPS = {
    "+": lambda a, b: a + b,
    "-": lambda a, b: a - b,
    "\u00d7": lambda a, b: a * b,
    "\u00f7": lambda a, b: a // b,
}


def _check(cards):
    seen = set()
    for c in cards:
        a, op, b = c["front"].split(" ")
        assert op in _OPS, c["front"]
        assert str(_OPS[op](int(a), int(b))) == c["back"], c
        seen.add(op)
    return seen


def test_arithmetic_uses_all_four_signs_and_correct_answers():
    assert _check(generate_arithmetic(300, seed=1)) == set(_OPS)


def test_basic_math_uses_real_signs_and_correct_answers():
    assert _check(generate_basic_math(100, seed=1)) == {"+", "-"}
