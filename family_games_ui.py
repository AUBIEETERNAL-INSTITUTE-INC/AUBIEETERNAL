"""The Family Games page (Games menu, next to Cash Flow Quest). Plain Streamlit widgets only; nothing from the internet.

Game state lives in the browser session. No names, no typed text, pretend tokens and stars only.
"""

from __future__ import annotations

import secrets
import string

import streamlit as st

import family_games as fg
import lesson_badges as lb
import lesson_interactive as li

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
                lb.mark_done(lesson_id, step["id"])
                lb.award(packs)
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


def _render_game(game: fg.Game) -> None:
    _back()
    st.subheader(game.name)
    st.caption(f"Goes with: {game.lessons}")
    if not game.built:
        st.info(NOTE_SOON)
        st.markdown(game.what)
        return
    try:
        if game.id == "own-pace-quiz":
            _own_pace_quiz()
            return
        words = fg.load_words()
        if game.id == "word-rescue":
            _word_rescue(words)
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
