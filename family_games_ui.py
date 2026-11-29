"""The Family Games page (Games menu, next to Cash Flow Quest). Plain Streamlit widgets only; nothing from the internet.

Game state lives in the browser session. No names, no typed text, pretend tokens and stars only.
"""

from __future__ import annotations

import secrets
import string
import time

import streamlit as st

import family_games as fg
import lesson_badges as lb
import lesson_interactive as li
import lesson_interactive_ui as liu

TITLE = "Family Games"
NOTE_TOP = ("Lesson games to play together. All tokens and stars are pretend. Nothing you do here is sent anywhere, "
            "and no names are kept.")
NOTE_OFF = "Family Games are coming soon."
NOTE_UNAVAILABLE = "This game is not available right now. Please try another one."
NOTE_SOON = "Coming soon. This game is planned and not playable yet."
_STATE_GAME = "fg_game"


def _seed() -> int:
    return secrets.randbelow(10**9)


def _back() -> None:
    if st.button("← All games", key="fg_back"):
        st.session_state[_STATE_GAME] = None
        st.rerun()


def _lesson_filter(words: list[dict], key: str) -> str | None:
    labels = {"All lessons": None}
    labels.update({w["lesson"].replace("-", " ").title(): w["lesson"] for w in words})
    pick = st.selectbox("Words from", list(labels), key=key)
    return labels[pick]


def _word_rescue(words: list[dict]) -> None:
    st.caption("Guess the letters of a word from the lessons. Each miss drips one pretend token out of the jar.")
    if "fg_rescue" not in st.session_state or st.button("New word", key="fg_rescue_new"):
        st.session_state["fg_rescue"] = fg.rescue_new(words, _seed())
    state = st.session_state["fg_rescue"]
    st.markdown(f"### {fg.rescue_masked(state)}")
    st.caption(f"Clue: {state['clue']}")
    st.markdown("Tokens in the jar: " + "🪙" * fg.rescue_tokens_left(state) + "▫️" * state["misses"])
    status = fg.rescue_status(state)
    if status == "won":
        st.success(f"You rescued the word: {state['word'].upper()}. Every token you kept is a pretend star.")
        return
    if status == "lost":
        st.info(f"The jar is empty. The word was {state['word'].upper()}. Press New word to try another.")
        return
    left = [c for c in string.ascii_lowercase if c not in state["guessed"]]
    letter = st.selectbox("Pick a letter", left, index=None, key="fg_rescue_letter")
    if st.button("Guess", key="fg_rescue_guess") and letter:
        st.session_state["fg_rescue"] = fg.rescue_guess(state, letter)
        st.rerun()
    if state["guessed"]:
        st.caption("Tried: " + " ".join(c.upper() for c in state["guessed"]))


def _cards(words: list[dict], mode: str) -> None:
    key = f"fg_cards_{mode}"
    if mode == "describe-it":
        st.caption("Hand the screen to one person. They describe the word without saying it. Everyone else guesses.")
    else:
        st.caption("Hand the screen to one person. They act out the word without speaking. Everyone else guesses.")
    lesson = _lesson_filter(words, key + "_lesson")
    if key not in st.session_state or st.button("New round", key=key + "_new") or st.session_state.get(key + "_for") != lesson:
        st.session_state[key] = fg.cards_new(words, _seed(), lesson)
        st.session_state[key + "_for"] = lesson
    state = st.session_state[key]
    card = fg.cards_current(state, words)
    if card is None:
        st.success(f"Round done. Guessed: {state['got']}. Passed: {state['passed']}. Press New round to play again.")
        return
    st.caption(f"Card {state['pos'] + 1} of {len(state['order'])}")
    with st.container(border=True):
        st.markdown(f"## {card['word'].upper()}")
        if mode == "describe-it":
            st.caption(f"Helper idea: {card['clue']}")
    c1, c2 = st.columns(2)
    if c1.button("Got it", key=key + "_got"):
        st.session_state[key] = fg.cards_act(state, "got")
        st.rerun()
    if c2.button("Pass", key=key + "_pass"):
        st.session_state[key] = fg.cards_act(state, "pass")
        st.rerun()


def _own_pace_quiz() -> None:
    st.caption("Go through the lesson check-in questions at your own pace. Each answer is checked right away.")
    packs = li.all_packs()
    if "fg_quiz" not in st.session_state or st.button("Start over", key="fg_quiz_new"):
        st.session_state["fg_quiz"] = fg.quiz_new(packs)
        st.session_state.pop("fg_quiz_fb", None)
    state = st.session_state["fg_quiz"]
    cur = fg.quiz_current(state, packs)
    if cur is None:
        st.success(f"All done: {state['right']} of {len(state['items'])} matched the lessons on the first try.")
        return
    lesson_id, step = cur
    st.caption(f"Question {state['pos'] + 1} of {len(state['items'])}")
    view = li.client_view(step)
    pick = st.radio(view["prompt"], view["choices"], index=None, key=f"fg_quiz_pick_{state['pos']}")
    if not state["answered"] and st.button("Check", key="fg_quiz_check"):
        new, fb = fg.quiz_answer(state, packs, view["choices"].index(pick) if pick in view["choices"] else None)
        st.session_state["fg_quiz"], st.session_state["fg_quiz_fb"] = new, fb
        if fb is not None and fb.correct:
            try:
                if lb.mark_done(lesson_id, step["id"]):
                    lb.award(packs)
                    liu.sync_family_progress()
            except OSError:
                pass
        st.rerun()
    fb = st.session_state.get("fg_quiz_fb")
    if fb is not None:
        (st.success if fb.correct else st.info)(fb.text)
    if state["answered"] and st.button("Next question", key="fg_quiz_next"):
        st.session_state["fg_quiz"] = fg.quiz_next(state)
        st.session_state.pop("fg_quiz_fb", None)
        st.rerun()


def _quiz_radio(step: dict, key: str):
    view = li.client_view(step)
    pick = st.radio(view["prompt"], view["choices"], index=None, key=key)
    return view["choices"].index(pick) if pick in view["choices"] else None


def _show_fb(key: str) -> None:
    fb = st.session_state.get(key)
    if fb is not None:
        (st.success if getattr(fb, "correct", False) else st.info)(fb.text)


def _draw_it(words: list[dict]) -> None:
    st.caption("Hand the screen to one person. They draw the word on paper, with no letters or numbers, "
               f"before the {fg.DRAW_SECONDS}-second timer runs out. Everyone else guesses out loud.")
    lesson = _lesson_filter(words, "fg_draw_lesson")
    if "fg_draw" not in st.session_state or st.button("New word", key="fg_draw_new") or st.session_state.get("fg_draw_for") != lesson:
        st.session_state["fg_draw"] = fg.draw_new(words, _seed(), lesson)
        st.session_state["fg_draw_for"] = lesson
    state = st.session_state["fg_draw"]
    with st.container(border=True):
        st.markdown(f"## {state['word'].upper()}")
    status = fg.draw_status(state, time.time())
    if status == "ready":
        if st.button("Start the timer", key="fg_draw_start"):
            st.session_state["fg_draw"] = fg.draw_start(state, time.time())
            st.rerun()
        return
    if status == "drawing":
        _draw_timer()
        if st.button("We guessed it", key="fg_draw_got"):
            st.session_state["fg_draw"] = fg.draw_finish(state, time.time(), True)
            st.rerun()
        return
    if status == "guessed":
        st.success("Guessed before the timer ran out. One pretend star for the family.")
    else:
        st.info(f"Time is up. The word was {state['word'].upper()}. Press New word to play again.")


@st.fragment(run_every=1)
def _draw_timer() -> None:
    state = st.session_state.get("fg_draw")
    if state:
        left = fg.draw_left(state, time.time())
        st.progress(left / state["seconds"], text=f"{left} seconds left")


def _quiz_race() -> None:
    st.caption("Take turns. Each player answers one lesson question per turn. Players are numbered; no names are used.")
    packs = li.all_packs()
    players = st.selectbox("How many players?", list(range(2, fg.MAX_PLAYERS + 1)), key="fg_race_players")
    if "fg_race" not in st.session_state or st.button("New race", key="fg_race_new") or st.session_state["fg_race"]["players"] != players:
        st.session_state["fg_race"] = fg.race_new(packs, players, _seed())
        st.session_state.pop("fg_race_fb", None)
    state = st.session_state["fg_race"]
    st.markdown(" · ".join(f"Player {i + 1}: {'⭐' * s or '0'}" for i, s in enumerate(state["scores"])))
    cur = fg.race_current(state, packs)
    if cur is None:
        leaders = fg.race_leaders(state)
        st.success("Race done. Most stars: " + ", ".join(f"Player {i + 1}" for i in leaders) + ". Press New race to play again.")
        return
    st.subheader(f"Player {fg.race_turn(state) + 1}'s turn")
    st.caption(f"Question {state['pos'] + 1} of {len(state['items'])} · from {fg.lesson_label(cur[0])}")
    choice = _quiz_radio(cur[1], f"fg_race_pick_{state['pos']}")
    if not state["answered"] and st.button("Check", key="fg_race_check"):
        st.session_state["fg_race"], st.session_state["fg_race_fb"] = fg.race_answer(state, packs, choice)
        st.rerun()
    _show_fb("fg_race_fb")
    if state["answered"] and st.button("Next player", key="fg_race_next"):
        st.session_state["fg_race"] = fg.race_next(state)
        st.session_state.pop("fg_race_fb", None)
        st.rerun()


def _lesson_board() -> None:
    st.caption("Pick a square. Answer the lesson question together. Harder rows are worth more pretend points.")
    packs = li.all_packs()
    if "fg_board" not in st.session_state or st.button("New board", key="fg_board_new"):
        st.session_state["fg_board"] = fg.board_new(packs)
        st.session_state.pop("fg_board_fb", None)
    state = st.session_state["fg_board"]
    st.markdown(f"**Pretend points:** {state['score']}")
    opened = fg.board_open_step(state, packs)
    if opened is not None:
        lid, step, value = opened
        st.subheader(f"{fg.lesson_label(lid)} for {value}")
        choice = _quiz_radio(step, f"fg_board_pick_{state['open'][0]}_{state['open'][1]}")
        if st.button("Check", key="fg_board_check"):
            st.session_state["fg_board"], st.session_state["fg_board_fb"] = fg.board_answer(state, packs, choice)
            st.rerun()
        return
    _show_fb("fg_board_fb")
    cols = st.columns(len(state["cols"]))
    for c, col in enumerate(state["cols"]):
        cols[c].markdown(f"**{fg.lesson_label(col['lesson'])}**")
        for r in range(len(col["cells"])):
            mark = state["done"].get(f"{c}-{r}")
            label = f"{fg.board_value(r)}" if mark is None else ("✔️" if mark else "➖")
            if cols[c].button(label, key=f"fg_board_cell_{c}_{r}", disabled=mark is not None):
                st.session_state["fg_board"] = fg.board_pick(state, c, r)
                st.session_state.pop("fg_board_fb", None)
                st.rerun()
    if fg.board_finished(state):
        st.success(f"Board finished with {state['score']} pretend points.")


def _vault_escape() -> None:
    st.caption(f"Solve four What is Money puzzles to open four locks. Inside the vault: {fg.VAULT_TOKENS} pretend tokens.")
    packs = li.all_packs()
    if "fg_vault" not in st.session_state or st.button("Start again", key="fg_vault_new"):
        st.session_state["fg_vault"] = fg.vault_new(packs)
        st.session_state.pop("fg_vault_fb", None)
    state = st.session_state["fg_vault"]
    st.markdown("Locks: " + " ".join("🔓" if i < len(state["solved"]) else "🔒" for i in range(len(fg.VAULT_PUZZLES))))
    if fg.vault_open(state):
        st.success(f"The vault is open: {'🪙' * fg.VAULT_TOKENS} {fg.VAULT_TOKENS} pretend tokens. Solved in {state['tries']} tries.")
        return
    lid, step = fg.vault_current(state, packs)
    st.subheader(f"Lock {state['pos'] + 1}: {fg.lesson_label(lid)}")
    key = f"fg_vault_{state['pos']}"
    view = li.client_view(step)
    if step["kind"] == "quiz":
        answer = _quiz_radio(step, key + "_pick")
    elif step["kind"] == "match":
        st.markdown(view["prompt"])
        answer = {}
        for i, left in enumerate(view["left"]):
            val = st.selectbox(left, ["Choose..."] + view["right"], key=f"{key}_m{i}")
            if val != "Choose...":
                answer[left] = val
    else:
        st.markdown(view["prompt"])
        answer = st.multiselect("Tap the steps in order (first one first)", view["items"], key=key + "_order")
    if st.button("Try the lock", key="fg_vault_try"):
        st.session_state["fg_vault"], st.session_state["fg_vault_fb"] = fg.vault_try(state, packs, answer)
        st.rerun()
    _show_fb("fg_vault_fb")


def _word_builder(words: list[dict]) -> None:
    st.caption("Tap letter tiles to build words from the lessons. Each letter is worth one pretend star.")
    if "fg_wb" not in st.session_state or st.button("New tiles", key="fg_wb_new"):
        st.session_state["fg_wb"] = fg.builder_new(words, _seed())
        st.session_state.pop("fg_wb_msg", None)
    state = st.session_state["fg_wb"]
    st.caption(f"Clue for the longest word: {state['clue']}")
    st.markdown(f"### {fg.builder_word(state).upper() or '...'}")
    cols = st.columns(len(state["tiles"]))
    for i, letter in enumerate(state["tiles"]):
        if cols[i].button(letter.upper(), key=f"fg_wb_tile_{i}", disabled=i in state["built"]):
            st.session_state["fg_wb"] = fg.builder_tap(state, i)
            st.rerun()
    c1, c2 = st.columns(2)
    if c1.button("Undo", key="fg_wb_undo"):
        st.session_state["fg_wb"] = fg.builder_undo(state)
        st.rerun()
    if c2.button("Check word", key="fg_wb_check"):
        st.session_state["fg_wb"], st.session_state["fg_wb_msg"] = fg.builder_check(state, words)
        st.rerun()
    if st.session_state.get("fg_wb_msg"):
        st.info(st.session_state["fg_wb_msg"])
    st.markdown(f"**Pretend stars:** {state['stars']} · Found: {', '.join(w.upper() for w in state['found']) or 'none yet'}")
    if fg.builder_solved(state):
        st.success("You found the clue word. Press New tiles for another set.")


def _question_wheel() -> None:
    st.caption("Spin the wheel to land on a lesson, then answer its question together. "
               "You can also write your own family cards; they stay only for this visit and are never saved or sent.")
    packs = li.all_packs()
    cards = st.session_state.setdefault("fg_wheel_cards", [])
    with st.expander("Add a family card (kept only for this visit)"):
        st.caption("Please don't write names, ages, emails, phone numbers, or addresses.")
        with st.form("fg_wheel_card_form", clear_on_submit=True):
            q = st.text_input("Question", max_chars=fg.MAX_CARD_CHARS, key="fg_wheel_q")
            a = st.text_input("Answer", max_chars=fg.MAX_CARD_CHARS, key="fg_wheel_a")
            if st.form_submit_button("Add card"):
                st.session_state["fg_wheel_cards"], st.session_state["fg_wheel_msg"] = fg.wheel_add_card(cards, q, a)
    if st.session_state.get("fg_wheel_msg"):
        st.info(st.session_state["fg_wheel_msg"])
    st.caption("Wheel sections: " + ", ".join(fg.lesson_label(s) if s != fg.FAMILY else "Family cards"
                                                 for s in fg.wheel_sections(packs, st.session_state["fg_wheel_cards"])))
    if st.button("🎡 Spin", key="fg_wheel_spin"):
        st.session_state["fg_wheel"] = fg.wheel_spin(packs, st.session_state["fg_wheel_cards"], _seed())
        st.session_state.pop("fg_wheel_fb", None)
        st.session_state.pop("fg_wheel_show", None)
    spin = st.session_state.get("fg_wheel")
    if not spin:
        return
    if spin["section"] == fg.FAMILY:
        card = st.session_state["fg_wheel_cards"][spin["card"]]
        st.subheader("Family card")
        st.markdown(card["q"])
        if st.button("Show the answer", key="fg_wheel_show_btn"):
            st.session_state["fg_wheel_show"] = True
        if st.session_state.get("fg_wheel_show"):
            st.info(card["a"])
        return
    st.subheader(f"The wheel landed on {fg.lesson_label(spin['section'])}")
    step = next(p for p in packs if p.lesson_id == spin["section"]).step(spin["step"])
    choice = _quiz_radio(step, f"fg_wheel_pick_{spin['section']}_{spin['step']}")
    if st.button("Check", key="fg_wheel_check"):
        st.session_state["fg_wheel_fb"] = li.check_quiz(step, choice)
    _show_fb("fg_wheel_fb")


def _render_game(game: fg.Game) -> None:
    _back()
    st.subheader(game.name)
    st.caption(f"Goes with: {game.lessons}")
    if not game.built:
        st.info(NOTE_SOON)
        st.markdown(game.what)
        return
    try:
        no_words = {"own-pace-quiz": _own_pace_quiz, "quiz-race": _quiz_race, "lesson-board": _lesson_board,
                    "vault-escape": _vault_escape, "question-wheel": _question_wheel}
        if game.id in no_words:
            no_words[game.id]()
            return
        words = fg.load_words()
        if game.id == "word-rescue":
            _word_rescue(words)
        elif game.id == "draw-it":
            _draw_it(words)
        elif game.id == "word-builder":
            _word_builder(words)
        else:
            _cards(words, game.id)
    except (fg.GameError, li.InteractiveError):
        st.warning(NOTE_UNAVAILABLE)


def render(active: str = "") -> None:
    st.header(f"\U0001F3B2 {TITLE}")
    if not li.enabled():
        st.info(NOTE_OFF)
        return
    chosen = next((g for g in fg.GAMES if g.id == st.session_state.get(_STATE_GAME)), None)
    if chosen is not None:
        _render_game(chosen)
        return
    st.caption(NOTE_TOP)
    for game in fg.GAMES:
        with st.container(border=True):
            st.markdown(f"**{game.name}**" + ("" if game.built else " · coming soon"))
            st.caption(game.what)
            if st.button("Play" if game.built else "See the plan", key=f"fg_open_{game.id}"):
                st.session_state[_STATE_GAME] = game.id
                st.rerun()
