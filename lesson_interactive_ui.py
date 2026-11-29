"""Streamlit side of the interactive lesson steps: check-ins, match, sort, mini challenges, hints, XP and badges.

Only plain Streamlit widgets are used (radio, selectbox, multiselect, buttons). The mini challenges reuse the existing
in-browser Python practice component. No HTML, no scripts, nothing loaded from the internet, no free-text boxes.
"""

from __future__ import annotations

import streamlit as st

import lesson_badges as lb
import lesson_hints as lh
import lesson_interactive as li
from coding_editor import progress as coding_progress
from coding_editor import ui as coding_ui

HEADING = "Try it"
NOTE_STEPS = "Quick check-ins and activities from this lesson. Answers are checked on this computer."
NOTE_SAVED = ("Only finished steps and dates are kept on this computer. No names, no accounts, no answers. "
              "Lesson XP and badges also count in your family progress.")
NOTE_UNAVAILABLE = "The activities for this lesson are not available right now. You can still read the lesson."
NOTE_HINT_HELP = "A hint is a small nudge, not the answer."
CHOOSE = "Choose..."
KIND_LABEL = {"quiz": "✅ Check-in", "match": "🧩 Match", "sort": "🔢 Put in order", "challenge": "🐍 Mini challenge"}


def _k(lesson_id: str, step_id: str, part: str) -> str:
    return f"li_{part}_{lesson_id}_{step_id}"


def _complete(lesson_id: str, step: dict, packs: list) -> None:
    """Record a finished step once, nudge the portal's session XP, and announce any new badge."""
    try:
        if lb.mark_done(lesson_id, step["id"]):
            if isinstance(st.session_state.get("xp"), int):
                st.session_state["xp"] += step["xp"]
                if "level" in st.session_state:
                    st.session_state["level"] = max(1, st.session_state["xp"] // 100 + 1)
            for badge in lb.award(packs):
                st.toast(f"Badge earned: {badge.name}")
            sync_family_progress()
    except OSError:
        pass                      # a full or read-only disk must never break the lesson page


def _family_id() -> str:
    fam = st.session_state.get("current_family")
    return fam.get("family_id", "default") if isinstance(fam, dict) and fam.get("family_id") else "default"


def sync_family_progress() -> None:
    """Count newly finished steps and badges in the family progress record (family_hud), once each."""
    try:
        import family_hud
        family_hud.sync_lesson_library_progress(_family_id())
    except Exception:  # noqa: BLE001 - family progress is a bonus; it must never break the lesson page
        pass


def _show_feedback(key: str) -> None:
    fb = st.session_state.get(key)
    if fb is None:
        return
    (st.success if fb.correct else st.info)(fb.text)
    for label, ok in fb.items:
        st.markdown(f"{'✔️' if ok else '➖'} {label}")


def _hint_button(lesson, step: dict, limiter) -> None:
    key = _k(lesson.id, step["id"], "hint")
    if st.button("💡 Hint", key=key + "_btn", help=NOTE_HINT_HELP):
        if key not in st.session_state:                      # one hint per step per visit: no repeat model calls
            with st.spinner("Finding a hint..."):
                h = lh.hint(lesson, step, limiter=limiter)
            st.session_state[key] = (lh.NOTE_TUTOR if h.source == "tutor" else lh.NOTE_AUTHORED) + " " + h.text
    if key in st.session_state:
        st.info(st.session_state[key])


def _quiz(lesson, step: dict, packs: list) -> None:
    view = li.client_view(step)
    pick = st.radio(view["prompt"], view["choices"], index=None, key=_k(lesson.id, step["id"], "pick"))
    if st.button("Check", key=_k(lesson.id, step["id"], "check")):
        fb = li.check_quiz(step, view["choices"].index(pick) if pick in view["choices"] else None)
        st.session_state[_k(lesson.id, step["id"], "fb")] = fb
        if fb.correct:
            _complete(lesson.id, step, packs)
    _show_feedback(_k(lesson.id, step["id"], "fb"))


def _match(lesson, step: dict, packs: list) -> None:
    view = li.client_view(step)
    st.markdown(view["prompt"])
    chosen = {}
    for i, left in enumerate(view["left"]):
        val = st.selectbox(left, [CHOOSE] + view["right"], key=_k(lesson.id, step["id"], f"m{i}"))
        if val != CHOOSE:
            chosen[left] = val
    if st.button("Check", key=_k(lesson.id, step["id"], "check")):
        fb = li.check_match(step, chosen)
        st.session_state[_k(lesson.id, step["id"], "fb")] = fb
        if fb.correct:
            _complete(lesson.id, step, packs)
    _show_feedback(_k(lesson.id, step["id"], "fb"))


def _sort(lesson, step: dict, packs: list) -> None:
    view = li.client_view(step)
    st.markdown(view["prompt"])
    order = st.multiselect("Tap the steps in order (first one first)", view["items"], key=_k(lesson.id, step["id"], "order"))
    for n, item in enumerate(order, 1):
        st.caption(f"{n}. {item}")
    if st.button("Check", key=_k(lesson.id, step["id"], "check")):
        fb = li.check_sort(step, order)
        st.session_state[_k(lesson.id, step["id"], "fb")] = fb
        if fb.correct:
            _complete(lesson.id, step, packs)
    _show_feedback(_k(lesson.id, step["id"], "fb"))


def _challenges(lesson, steps: list[dict], packs: list, state: dict, limiter) -> None:
    st.markdown(f"**{KIND_LABEL['challenge']}s**")
    for step in steps:
        st.caption(("✅ " if lb.is_done(state, lesson.id, step["id"]) else "") + step["prompt"])
    coding_ui.render_practice(lesson, [s["exercise"] for s in steps], key_suffix="_challenges", heading="")
    try:
        done = set(coding_progress.summary(lesson.id, [s["exercise"]["id"] for s in steps])["completed"])
    except OSError:
        done = set()
    for step in steps:
        if step["exercise"]["id"] in done and not lb.is_done(state, lesson.id, step["id"]):
            _complete(lesson.id, step, packs)
    for step in steps:
        _hint_button(lesson, step, limiter)


def render(lesson, limiter) -> None:
    """All interactive steps for one lesson. Does nothing for a lesson without a pack."""
    try:
        pack = li.load(lesson.id)
        packs = li.all_packs()
    except li.InteractiveError:
        st.warning(NOTE_UNAVAILABLE)
        return
    if pack is None:
        return
    state = lb.load()
    st.subheader(HEADING)
    st.caption(NOTE_STEPS)
    done_count = sum(lb.is_done(state, lesson.id, s["id"]) for s in pack.steps)
    st.progress(done_count / len(pack.steps), text=f"{done_count} of {len(pack.steps)} steps done. Lesson XP so far: {lb.xp(state, packs)}")
    render_fn = {"quiz": _quiz, "match": _match, "sort": _sort}
    for step in pack.steps:
        if step["kind"] == "challenge":
            continue
        with st.container(border=True):
            st.markdown(f"**{KIND_LABEL[step['kind']]}**" + (" · ✅ done" if lb.is_done(state, lesson.id, step["id"]) else ""))
            render_fn[step["kind"]](lesson, step, packs)
            _hint_button(lesson, step, limiter)
    challenges = [s for s in pack.steps if s["kind"] == "challenge"]
    if challenges:
        with st.container(border=True):
            _challenges(lesson, challenges, packs, state, limiter)
    st.caption(NOTE_SAVED)


def render_badges() -> None:
    """The badges and lesson XP panel for the Family progress view."""
    try:
        packs = li.all_packs()
    except li.InteractiveError:
        return
    state = lb.load()
    st.subheader("Badges and lesson XP")
    st.caption(NOTE_SAVED)
    st.markdown(f"**Lesson XP:** {lb.xp(state, packs)}")
    for badge in lb.BADGES:
        mark = "🏅" if badge.id in state["badges"] else "▫️"
        st.markdown(f"{mark} **{badge.name}**: {badge.how}")
