"""Family Games: the 10-game list, the word deck, the four built games, the page, and the app.py hook."""

import json
import re
from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

import family_games as fg
import lesson_badges as lb
import lesson_interactive as li

REPO = Path(__file__).resolve().parents[1]
APP = (REPO / "app.py").read_text(encoding="utf-8")


# ============================================================ the list
def test_ten_games_four_built_six_planned():
    assert len(fg.GAMES) == 10 and len({g.id for g in fg.GAMES}) == 10
    assert {g.id for g in fg.GAMES if g.built} == {"own-pace-quiz", "describe-it", "act-it-out", "word-rescue"}
    assert all(g.effort in {"S", "M", "L"} and g.what and g.lessons for g in fg.GAMES)
    assert all(g.effort == "S" for g in fg.GAMES if g.built)


# ============================================================ the word deck: valid and grounded
def test_every_word_and_its_clue_quote_are_in_the_lesson():
    words = fg.load_words()
    assert len(words) >= 15
    for w in words:
        md = li.normalize_quote((REPO / w["lesson_md"]).read_text())
        assert li.normalize_quote(w["source"]) in md, w["word"]
        assert w["word"] in md, w["word"]
    assert {w["lesson"] for w in words} == {"what-is-money-01", "what-is-money-02", "what-is-money-04", "intro-python-01", "digital-safety-meta-apps"}


@pytest.mark.parametrize("mutate", [
    lambda d: d["words"][0].update(word="Two Words"),
    lambda d: d["words"][1].update(word=d["words"][0]["word"]),
    lambda d: d["words"][0].update(lesson="nope"),
    lambda d: d["words"][0].pop("clue"),
    lambda d: d.update(words=[]),
])
def test_a_bad_word_deck_fails_loudly(tmp_path, mutate):
    data = json.loads(fg.WORDS_FILE.read_text())
    mutate(data)
    p = tmp_path / "words.json"
    p.write_text(json.dumps(data))
    with pytest.raises(fg.GameError):
        fg.load_words(p)


# ============================================================ Word Rescue
W = [{"word": "tap", "clue": "money in", "lesson": "what-is-money-02"}]


def test_word_rescue_win():
    s = fg.rescue_new(W, 1)
    assert fg.rescue_masked(s) == "_ _ _" and fg.rescue_status(s) == "playing" and fg.rescue_tokens_left(s) == fg.MAX_MISSES
    for c in "tap":
        s = fg.rescue_guess(s, c)
    assert fg.rescue_status(s) == "won" and fg.rescue_masked(s) == "T A P" and s["misses"] == 0


def test_word_rescue_misses_drip_tokens_and_lose():
    s = fg.rescue_new(W, 1)
    for c in "bcdefg":
        s = fg.rescue_guess(s, c)
    assert s["misses"] == 6 and fg.rescue_tokens_left(s) == 0 and fg.rescue_status(s) == "lost"
    assert fg.rescue_guess(s, "t") == s                                   # no guesses after the round ends


def test_word_rescue_ignores_repeats_and_junk():
    s = fg.rescue_new(W, 1)
    s = fg.rescue_guess(s, "z")
    for junk in ("z", "Z", "", "ab", "1", "!", None, 7):
        assert fg.rescue_guess(s, junk) == s
    assert fg.rescue_guess(s, "T")["guessed"] == ["z", "t"]


# ============================================================ Describe It / Act It Out
def test_cards_round_counts_and_ends():
    words = fg.load_words()
    s = fg.cards_new(words, 3)
    assert len(s["order"]) == fg.CARDS_PER_ROUND and len(set(s["order"])) == fg.CARDS_PER_ROUND
    for i in range(fg.CARDS_PER_ROUND):
        assert fg.cards_current(s, words)["word"] == s["order"][i]
        s = fg.cards_act(s, "got" if i % 2 else "pass")
    assert fg.cards_done(s) and fg.cards_current(s, words) is None and (s["got"], s["passed"]) == (4, 4)
    assert fg.cards_act(s, "got") == s and fg.cards_act(fg.cards_new(words, 3), "cheat")["pos"] == 0


def test_cards_can_stay_in_one_lesson():
    words = fg.load_words()
    s = fg.cards_new(words, 5, lesson="intro-python-01")
    assert {w["lesson"] for w in words if w["word"] in s["order"]} == {"intro-python-01"}


# ============================================================ Own-Pace Quiz
def test_own_pace_quiz_walks_every_quiz_step():
    packs = li.all_packs()
    s = fg.quiz_new(packs)
    total = sum(1 for p in packs for st in p.steps if st["kind"] == "quiz")
    assert len(s["items"]) == total >= 10
    right = 0
    while fg.quiz_current(s, packs):
        _, step = fg.quiz_current(s, packs)
        s2, fb = fg.quiz_answer(s, packs, None)
        assert s2 == s and fb.text == "Pick one answer first."
        s, fb = fg.quiz_answer(s, packs, step["answer"])
        assert fb.correct
        assert fg.quiz_answer(s, packs, 0) == (s, None)                    # one answer per question
        right += 1
        s = fg.quiz_next(s)
    assert s["right"] == right == total


# ============================================================ the page
def _page():
    import family_games_ui
    family_games_ui.render("Family Games")


@pytest.fixture
def private(monkeypatch, tmp_path):
    monkeypatch.setenv("AUBIE_LESSON_PROGRESS_DIR", str(tmp_path))
    monkeypatch.delenv(li.FLAG_ENV, raising=False)
    return tmp_path


def _text(at):
    return "\n".join(str(e.value) for g in (at.markdown, at.caption, at.subheader, at.header, at.info, at.success) for e in g)


def test_the_page_lists_all_ten_games(private):
    at = AppTest.from_function(_page, default_timeout=30).run()
    assert not at.exception, at.exception
    text = _text(at)
    assert all(g.name in text for g in fg.GAMES) and text.count("coming soon") == 6


def test_word_rescue_plays_on_the_page(private):
    at = AppTest.from_function(_page, default_timeout=30).run()
    at.button(key="fg_open_word-rescue").click().run()
    state = at.session_state["fg_rescue"]
    at.selectbox(key="fg_rescue_letter").set_value(state["word"][0]).run()
    at.button(key="fg_rescue_guess").click().run()
    assert not at.exception, at.exception
    assert at.session_state["fg_rescue"]["guessed"] == [state["word"][0]]
    assert "Tokens in the jar" in _text(at)


def test_describe_it_and_act_it_out_deal_cards(private):
    for gid in ("describe-it", "act-it-out"):
        at = AppTest.from_function(_page, default_timeout=30).run()
        at.button(key=f"fg_open_{gid}").click().run()
        assert "Card 1 of" in _text(at)
        at.button(key=f"fg_cards_{gid}_got").click().run()
        assert not at.exception, at.exception
        assert "Card 2 of" in _text(at)


def test_own_pace_quiz_on_the_page_records_a_finished_step(private):
    at = AppTest.from_function(_page, default_timeout=30).run()
    at.button(key="fg_open_own-pace-quiz").click().run()
    lesson_id, step = fg.quiz_current(at.session_state["fg_quiz"], li.all_packs())
    at.radio(key="fg_quiz_pick_0").set_value(step["choices"][step["answer"]]).run()
    at.button(key="fg_quiz_check").click().run()
    assert not at.exception, at.exception
    assert any(e.value.startswith("That matches the lesson.") for e in at.success)
    assert f"{lesson_id}/{step['id']}" in lb.load(private / "progress.json")["done"]


def test_a_planned_game_shows_coming_soon(private):
    at = AppTest.from_function(_page, default_timeout=30).run()
    at.button(key="fg_open_lesson-board").click().run()
    assert "Coming soon" in _text(at)


def test_the_flag_off_shows_only_a_calm_note(private, monkeypatch):
    monkeypatch.setenv(li.FLAG_ENV, "0")
    at = AppTest.from_function(_page, default_timeout=30).run()
    assert "coming soon" in _text(at).lower() and not at.button


# ============================================================ the app.py hook
def test_one_games_nav_entry_next_to_cash_flow_quest_and_one_dispatch_block():
    games = APP[APP.index('"\U0001F3AE Games": ['):]
    games = games[:games.index("],")]
    assert games.index("Cash Flow Quest") < games.index("Family Games") < games.index("Sovereign Life")
    assert APP.count('"\U0001F3B2 Family Games",') == 1 and APP.count('if "Family Games" in active:') == 1
    block = APP[APP.index('if "Family Games" in active:'):APP.index('if "Sovereign Life" in active:')]
    assert "family_games_ui.render(active)" in block and "except Exception" in block


def test_no_other_route_matches_the_new_tab_name():
    routes = set(re.findall(r'(?:if|elif) "([^"]+)" in active', APP)) - {"Family Games"}
    assert not [r for r in routes if r in "\U0001F3B2 Family Games"]
