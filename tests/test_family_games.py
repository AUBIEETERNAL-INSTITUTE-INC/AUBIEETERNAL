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
def test_ten_games_all_built():
    assert len(fg.GAMES) == 10 and len({g.id for g in fg.GAMES}) == 10
    assert all(g.built for g in fg.GAMES)
    assert all(g.effort in {"S", "M", "L"} and g.what and g.lessons for g in fg.GAMES)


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
    import family_profiles
    monkeypatch.setenv("AUBIE_LESSON_PROGRESS_DIR", str(tmp_path))
    (tmp_path / "families").mkdir()
    monkeypatch.setattr(family_profiles, "FAMILIES_DIR", tmp_path / "families")
    monkeypatch.delenv(li.FLAG_ENV, raising=False)
    return tmp_path


def _text(at):
    return "\n".join(str(e.value) for g in (at.markdown, at.caption, at.subheader, at.header, at.info, at.success) for e in g)


def test_the_page_lists_all_ten_games(private):
    at = AppTest.from_function(_page, default_timeout=30).run()
    assert not at.exception, at.exception
    text = _text(at)
    assert all(g.name in text for g in fg.GAMES) and "coming soon" not in text
    assert [b.label for b in at.button].count("Play") == 10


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


def test_the_games_menu_entry_follows_the_flag(monkeypatch):
    start = APP.index("    try:                                    # the Family Games menu entry follows the lesson-interactive flag")
    snippet = APP[start:APP.index("    _NAV_CATEGORIES = dict(_NAV_FAMILY)")]
    code = "\n".join(line[4:] for line in snippet.splitlines())
    for flag, expect in (("1", True), ("0", False)):
        monkeypatch.setenv(li.FLAG_ENV, flag)
        ns = {"_NAV_FAMILY": {"\U0001F3AE Games": ["\U0001F30A Cash Flow Quest", "\U0001F3B2 Family Games"]}}
        exec(compile(code, "nav-snippet", "exec"), ns)      # test-only: runs the app.py snippet in isolation
        assert ("\U0001F3B2 Family Games" in ns["_NAV_FAMILY"]["\U0001F3AE Games"]) is expect
        assert "\U0001F30A Cash Flow Quest" in ns["_NAV_FAMILY"]["\U0001F3AE Games"]
    block = APP[APP.index('if "Family Games" in active:'):APP.index('if "Sovereign Life" in active:')]
    assert "family_games_ui.render(active)" in block and "except Exception" in block


def test_no_other_route_matches_the_new_tab_name():
    routes = set(re.findall(r'(?:if|elif) "([^"]+)" in active', APP)) - {"Family Games"}
    assert not [r for r in routes if r in "\U0001F3B2 Family Games"]


# ============================================================ Draw It
def test_draw_it_timer_and_results():
    words = fg.load_words()
    s = fg.draw_new(words, 1)
    assert fg.draw_status(s, 0) == "ready" and fg.draw_left(s, 0) == fg.DRAW_SECONDS
    assert fg.draw_finish(s, 5, True) == s                                   # cannot finish before starting
    s = fg.draw_start(s, 100.0)
    assert fg.draw_start(s, 150.0) == s                                      # starting twice changes nothing
    assert fg.draw_status(s, 110) == "drawing" and fg.draw_left(s, 110) == 50
    assert fg.draw_finish(s, 120, True)["result"] == "guessed"
    assert fg.draw_status(s, 100 + fg.DRAW_SECONDS) == "time" and fg.draw_left(s, 1000) == 0
    assert fg.draw_finish(s, 100 + fg.DRAW_SECONDS + 1, True)["result"] == "time"
    assert fg.draw_new(words, 2, lesson="digital-safety-meta-apps")["lesson"] == "digital-safety-meta-apps"


# ============================================================ Quiz Race
def test_quiz_race_turns_and_scores_without_names():
    packs = li.all_packs()
    s = fg.race_new(packs, 3, 7)
    assert s["players"] == 3 and len(s["items"]) == 3 * fg.RACE_ROUNDS and set(s) == {"players", "scores", "items", "pos", "answered", "last"}
    turns = []
    while fg.race_current(s, packs):
        turns.append(fg.race_turn(s))
        _, step = fg.race_current(s, packs)
        pick = step["answer"] if fg.race_turn(s) == 1 else (step["answer"] + 1) % len(step["choices"])
        s, fb = fg.race_answer(s, packs, pick)
        assert fg.race_answer(s, packs, pick) == (s, None)                  # one answer per turn
        s = fg.race_next(s)
    assert turns[:6] == [0, 1, 2, 0, 1, 2] and s["scores"] == [0, fg.RACE_ROUNDS, 0] and fg.race_leaders(s) == [1]
    assert fg.race_new(packs, 9, 1)["players"] == fg.MAX_PLAYERS and fg.race_new(packs, "x", 1)["players"] == 2


# ============================================================ Lesson Board
def test_lesson_board_grid_scoring_and_finish():
    packs = li.all_packs()
    s = fg.board_new(packs)
    assert [c["lesson"] for c in s["cols"]] == [p.lesson_id for p in packs if any(x["kind"] == "quiz" for x in p.steps)]
    assert fg.board_pick(s, 99, 0) == s and fg.board_pick(s, 0, 9) == s
    total = 0
    for c, col in enumerate(s["cols"]):
        for r in range(len(col["cells"])):
            s = fg.board_pick(s, c, r)
            assert fg.board_pick(s, 0, 0) == s                               # one square at a time
            _, step, value = fg.board_open_step(s, packs)
            s, fb = fg.board_answer(s, packs, step["answer"])
            assert fb.correct and fg.board_pick(s, c, r) == s                # a used square stays closed
            total += value
    assert fg.board_finished(s) and s["score"] == total


# ============================================================ Token Vault Escape
def test_vault_escape_uses_what_is_money_puzzles_and_opens():
    packs = li.all_packs()
    assert all(lid.startswith("what-is-money-") for lid, _ in fg.VAULT_PUZZLES)
    s = fg.vault_new(packs)
    while not fg.vault_open(s):
        _, step = fg.vault_current(s, packs)
        wrong = {"quiz": (step.get("answer", 0) + 1) % 3, "match": {}, "sort": []}[step["kind"]]
        s2, fb = fg.vault_try(s, packs, wrong)
        assert not getattr(fb, "correct", False) and s2["pos"] == s["pos"]
        right = {"quiz": step.get("answer"), "match": {l: r for l, r in step.get("pairs", [])}, "sort": step.get("order")}[step["kind"]]
        s, fb = fg.vault_try(s, packs, right)
        assert fb.correct
    assert fg.vault_current(s, packs) is None and len(s["solved"]) == 4


def test_vault_fails_loudly_if_a_puzzle_disappears():
    packs = [p for p in li.all_packs() if p.lesson_id != "what-is-money-04"]
    with pytest.raises(fg.GameError):
        fg.vault_new(packs)


# ============================================================ Word Builder
def test_word_builder_tiles_build_and_score():
    words = fg.load_words()
    s = fg.builder_new(words, 11)
    assert sorted(s["tiles"])[:0] == [] and len(s["tiles"]) == len(s["target"]) + fg.EXTRA_LETTERS
    for ch in s["target"]:
        i = next(i for i, t in enumerate(s["tiles"]) if t == ch and i not in s["built"])
        s = fg.builder_tap(s, i)
    assert fg.builder_tap(s, s["built"][0]) == s and fg.builder_tap(s, 99) == s and fg.builder_tap(s, True) == s
    assert fg.builder_word(s) == s["target"]
    s, msg = fg.builder_check(s, words)
    assert fg.builder_solved(s) and s["stars"] == len(s["target"]) and "lesson word" in msg
    s = fg.builder_tap(fg.builder_tap(fg.builder_tap(s, 0), 1), 2)
    s, msg = fg.builder_check(s, words)
    assert s["built"] == [] and s["stars"] >= len(s["target"])
    assert fg.builder_check(fg.builder_tap(s, 0), words)[1].startswith("Build a word")


# ============================================================ Question Wheel
def test_question_wheel_spins_lessons_and_family_cards():
    packs = li.all_packs()
    spins = {fg.wheel_spin(packs, [], seed)["section"] for seed in range(60)}
    assert spins == set(fg.wheel_sections(packs, [])) and fg.FAMILY not in spins
    cards, msg = fg.wheel_add_card([], "What is the tap?", "Money in")
    assert cards == [{"q": "What is the tap?", "a": "Money in"}] and "not saved" in msg
    assert fg.FAMILY in fg.wheel_sections(packs, cards)
    spin = next(fg.wheel_spin(packs, cards, s) for s in range(200) if fg.wheel_spin(packs, cards, s)["section"] == fg.FAMILY)
    assert spin["card"] == 0 and spin["step"] is None


def test_family_cards_are_capped_scrubbed_and_crisis_safe():
    cards, _ = fg.wheel_add_card([], "Call me at 555-123-4567 or mom@example.com", "My name is Sam and I'm 9")
    assert "555" not in cards[0]["q"] and "@" not in cards[0]["q"] and "Sam" not in cards[0]["a"]
    assert fg.wheel_add_card([], "", "x")[0] == [] and fg.wheel_add_card([], "x" * 500, "y")[0][0]["q"] == "x" * fg.MAX_CARD_CHARS
    full = [{"q": "q", "a": "a"}] * fg.MAX_FAMILY_CARDS
    assert fg.wheel_add_card(full, "q", "a")[0] == full
    import lesson_tutor as lt
    out, msg = fg.wheel_add_card([], "I want to hurt myself", "x")
    assert out == [] and msg == lt.MSG_CRISIS


# ============================================================ every game plays on the page
@pytest.mark.parametrize("gid", ["draw-it", "quiz-race", "lesson-board", "vault-escape", "word-builder", "question-wheel"])
def test_each_new_game_opens_and_takes_a_first_action(private, gid):
    at = AppTest.from_function(_page, default_timeout=30).run()
    at.button(key=f"fg_open_{gid}").click().run()
    assert not at.exception, at.exception
    first = {"draw-it": "fg_draw_start", "quiz-race": "fg_race_check", "lesson-board": "fg_board_cell_0_0",
             "vault-escape": "fg_vault_try", "word-builder": "fg_wb_tile_0", "question-wheel": "fg_wheel_spin"}[gid]
    at.button(key=first).click().run()
    assert not at.exception, at.exception


def test_quiz_race_on_the_page_scores_player_one(private):
    at = AppTest.from_function(_page, default_timeout=30).run()
    at.button(key="fg_open_quiz-race").click().run()
    _, step = fg.race_current(at.session_state["fg_race"], li.all_packs())
    at.radio(key="fg_race_pick_0").set_value(step["choices"][step["answer"]]).run()
    at.button(key="fg_race_check").click().run()
    assert at.session_state["fg_race"]["scores"][0] == 1
    at.button(key="fg_race_next").click().run()
    assert "Player 2's turn" in _text(at)


def test_lesson_board_on_the_page_adds_points(private):
    at = AppTest.from_function(_page, default_timeout=30).run()
    at.button(key="fg_open_lesson-board").click().run()
    at.button(key="fg_board_cell_0_1").click().run()
    _, step, value = fg.board_open_step(at.session_state["fg_board"], li.all_packs())
    at.radio(key="fg_board_pick_0_1").set_value(step["choices"][step["answer"]]).run()
    at.button(key="fg_board_check").click().run()
    assert at.session_state["fg_board"]["score"] == value == 200


def test_family_cards_are_session_only(private):
    at = AppTest.from_function(_page, default_timeout=30).run()
    at.button(key="fg_open_question-wheel").click().run()
    at.text_input(key="fg_wheel_q").input("What is the drain?")
    at.text_input(key="fg_wheel_a").input("Money out")
    at.button[[b.label for b in at.button].index("Add card")].click().run()
    assert at.session_state["fg_wheel_cards"] == [{"q": "What is the drain?", "a": "Money out"}]
    assert not any("drain" in p.read_text() for p in private.rglob("*") if p.is_file())


def test_draw_it_timer_runs_on_the_page(private):
    at = AppTest.from_function(_page, default_timeout=30).run()
    at.button(key="fg_open_draw-it").click().run()
    at.button(key="fg_draw_start").click().run()
    assert any("seconds left" in p.proto.text for p in at.get("progress"))
    at.button(key="fg_draw_got").click().run()
    assert any("Guessed before the timer" in e.value for e in at.success)


def test_every_string_in_the_games_and_lesson_ui_code_uses_family_wording():
    import ast
    banned = re.compile(r"(?i)\b(school|class(es|room)?|teachers?|degrees?|grades?|students?|colleges?|universit(y|ies)|"
                        r"kahoot|quizizz|heads up|pictionary|scrabble|jeopardy|trivial pursuit|hangman|charades|sats?|bitcoin)\b")
    for name in ("family_games.py", "family_games_ui.py", "lesson_interactive_ui.py", "lesson_hints.py", "lesson_badges.py"):
        tree = ast.parse((REPO / name).read_text())
        doc_nodes = {id(n.body[0].value) for n in ast.walk(tree)
                     if isinstance(n, (ast.Module, ast.FunctionDef, ast.ClassDef)) and n.body and isinstance(n.body[0], ast.Expr)}
        for node in ast.walk(tree):
            if isinstance(node, ast.Constant) and isinstance(node.value, str) and id(node) not in doc_nodes:
                assert not banned.search(node.value), (name, node.value)
