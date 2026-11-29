"""Streamlit pages for the Lesson Library and the per-lesson "Ask the tutor" box.

app.py only needs a nav entry and one call: ``lesson_library_ui.render(active)``.
Wording: learners and families. This is education, not financial advice. The tutor is local and lesson-only.
"""

from __future__ import annotations

import streamlit as st

import lesson_library as ll
import lesson_tutor as lt
import lesson_interactive
import lesson_interactive_ui
from coding_editor import ui as coding_ui

TITLE = "Lesson Library"
NOTE_EDUCATION = "This is education, not financial advice. All money in these lessons is pretend."
NOTE_SCOPE = "This tutor can only help with this lesson."
NOTE_ADULT = ("A parent or another adult should sit with younger learners. The tutor is a computer program, "
              "not a person, and it is not for emergencies.")
NOTE_PRIVACY = "Please don't type names, ages, emails, phone numbers, or addresses. Questions stay on this computer."
NOTE_UNAVAILABLE = "The Lesson Library is not available right now. Please try again later."
NOTE_NO_VIDEO = "The video could not be loaded. You can still read the lesson below."
FOOTER = "AUBIEETERNAL Institute: a free learning program for families. https://aubieeternal-institute.org"

_STATE_OPEN = "ll_open"
_STATE_BAND = "ll_band"
_STATE_LIMITER = "ll_limiter"
_STATE_PROGRESS = "ll_progress"
NOTE_CODING = "This is education. Coding practice runs in your own browser."
NOTE_SAFETY = ("This is education, not legal or technical support. App menus change, so check the app's own Help Center "
               "if a screen looks different. Never type a password, PIN, or code into a chat.")


def _limiter() -> lt.RateLimiter:
    if _STATE_LIMITER not in st.session_state:
        st.session_state[_STATE_LIMITER] = lt.RateLimiter()      # one per browser session
    return st.session_state[_STATE_LIMITER]


def _render_list(lessons: list[ll.Lesson]) -> None:
    if st.button("Family progress", key="ll_progress_btn"):
        st.session_state[_STATE_PROGRESS] = True
        st.rerun()
    band = st.radio("Show lessons for", ll.FILTERS, horizontal=True, key=_STATE_BAND)
    shown = ll.filter_lessons(lessons, band)
    if not shown:
        st.info("No lessons match that filter yet.")
        return
    for series in dict.fromkeys(lesson.series for lesson in shown):
        st.subheader(series)
        for lesson in (item for item in shown if item.series == series):
            with st.container(border=True):
                st.markdown(f"**{lesson.label}**")
                if lesson.age_text:
                    st.caption(lesson.age_text)
                if st.button("Open lesson", key=f"ll_open_{lesson.id}"):
                    st.session_state[_STATE_OPEN] = lesson.id
                    st.rerun()


def _render_reading(lesson: ll.Lesson) -> None:
    parts = ll.sections(lesson)
    with st.expander(parts.kid_title, expanded=True):
        st.markdown(parts.kid)
    if parts.guides:
        with st.expander("Read: app-by-app guides", expanded=False):
            st.markdown(parts.guides)
    with st.expander("Read: for the grown-up guide", expanded=False):
        st.markdown(parts.adult)
    if parts.reflection:
        with st.expander("Think about it together", expanded=False):
            st.markdown(parts.reflection)
    if parts.activity:
        with st.expander("Try it as a family", expanded=False):
            st.markdown(parts.activity)


def _series_note(lesson: ll.Lesson) -> str:
    if lesson.series == ll.SERIES:
        return NOTE_EDUCATION
    if lesson.series == ll.SAFETY_SERIES:
        return NOTE_SAFETY
    return NOTE_CODING


def _render_tutor(lesson: ll.Lesson) -> None:
    st.subheader("Ask the tutor")
    st.caption(NOTE_SCOPE)
    st.caption(_series_note(lesson))
    st.caption(NOTE_ADULT)
    st.caption(NOTE_PRIVACY)
    reply_key = f"ll_reply_{lesson.id}"
    with st.form(key=f"ll_ask_{lesson.id}", clear_on_submit=True):
        question = st.text_area("Your question about this lesson", max_chars=lt.MAX_CHARS, height=100,
                                key=f"ll_q_{lesson.id}")
        sent = st.form_submit_button("Ask")
    if sent:
        with st.spinner("Thinking about the lesson..."):
            st.session_state[reply_key] = lt.ask(lesson, question, limiter=_limiter())
    reply = st.session_state.get(reply_key)
    if reply is not None:
        (st.warning if reply.reason == "crisis" else st.info)(reply.text)


def _render_lesson(lesson: ll.Lesson) -> None:
    if st.button("← All lessons", key="ll_back"):
        st.session_state[_STATE_OPEN] = None
        st.rerun()
    st.header(lesson.label)
    st.caption(f"{lesson.series} | {lesson.age_text}" if lesson.age_text else lesson.series)
    st.caption(_series_note(lesson))
    if lesson.video_path is not None:
        try:
            st.video(str(lesson.video_path))
        except Exception:  # noqa: BLE001 - a missing or unreadable video must not hide the reading
            st.warning(NOTE_NO_VIDEO)
    try:
        _render_reading(lesson)
    except ll.LessonLibraryError:
        st.warning("This lesson's reading could not be loaded right now.")
        return
    if lesson_interactive.enabled():
        st.divider()
        try:
            lesson_interactive_ui.render(lesson, _limiter())
        except Exception:  # noqa: BLE001 - the activities must never hide the reading or the tutor
            st.warning(lesson_interactive_ui.NOTE_UNAVAILABLE)
    st.divider()
    coding_ui.render_practice(lesson)
    st.divider()
    _render_tutor(lesson)


def render(active: str = "") -> None:
    """The whole Lesson Library page. ``active`` is the portal's active tab name (unused; kept for the hook)."""
    st.header(f"\U0001F4D6 {TITLE}")
    try:
        lessons = ll.library()
    except ll.LessonLibraryError:
        st.error(NOTE_UNAVAILABLE)
        return
    chosen = next((item for item in lessons if item.id == st.session_state.get(_STATE_OPEN)), None)
    if chosen is None and st.session_state.get(_STATE_PROGRESS):
        if st.button("← All lessons", key="ll_progress_back"):
            st.session_state[_STATE_PROGRESS] = False
            st.rerun()
        coding_ui.render_family_progress(lessons)
        if lesson_interactive.enabled():
            lesson_interactive_ui.render_badges()
    elif chosen is None:
        st.caption(NOTE_EDUCATION)
        _render_list(lessons)
    else:
        _render_lesson(chosen)
    st.caption(FOOTER)
