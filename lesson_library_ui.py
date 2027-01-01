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
import portal_layout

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
NOTE_OPEN = "This is education. Try the family activity together at home."
NOTE_HOW = "This is education. Try the family activity together at home, with a grown-up nearby."
NOTE_CODING = "This is education. Coding practice runs in your own browser."
NOTE_SAFETY = ("This is education, not legal or technical support. App menus change, so check the app's own Help Center "
               "if a screen looks different. Never type a password, PIN, or code into a chat.")


def _limiter() -> lt.RateLimiter:
    if _STATE_LIMITER not in st.session_state:
        st.session_state[_STATE_LIMITER] = lt.RateLimiter()      # one per browser session
    return st.session_state[_STATE_LIMITER]


def _open_lesson(lesson_id: str) -> None:
    st.session_state[_STATE_OPEN] = lesson_id
    st.session_state[portal_layout.STATE_CONTINUE] = lesson_id
    st.rerun()


def _render_list(lessons: list[ll.Lesson]) -> None:
    if portal_layout.enabled():
        _render_list_layout(lessons)
        return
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


def _render_filters(lessons: list[ll.Lesson]) -> None:
    """Track chips, age-band chips, and the search box. Mounted on every library view so the keys stay live."""
    series = [portal_layout.ALL_TRACKS] + list(dict.fromkeys(item.series for item in lessons))
    st.radio("Tracks", series, horizontal=True, key=portal_layout.STATE_TRACK)
    st.radio("Show lessons for", ll.FILTERS, horizontal=True, key=_STATE_BAND)
    st.text_input("Find a lesson", key=portal_layout.STATE_SEARCH, placeholder="Search by title or track")


def _render_list_layout(lessons: list[ll.Lesson]) -> None:
    head, action = st.columns([3, 1])
    with action:
        if st.button("Family progress", key="ll_progress_btn"):
            st.session_state[_STATE_PROGRESS] = True
            st.rerun()
    _render_filters(lessons)
    track = st.session_state.get(portal_layout.STATE_TRACK) or portal_layout.ALL_TRACKS
    band = st.session_state.get(_STATE_BAND) or ll.FILTERS[0]
    query = st.session_state.get(portal_layout.STATE_SEARCH) or ""
    shown = portal_layout.search_lessons(
        portal_layout.filter_track(ll.filter_lessons(lessons, band), track),
        query,
    )
    if not shown:
        st.info("No lessons match that filter yet.")
        return
    for series_name in dict.fromkeys(item.series for item in shown):
        st.subheader(series_name)
        group = [item for item in shown if item.series == series_name]
        for i in range(0, len(group), 2):
            cols = st.columns(2)
            for col, lesson in zip(cols, group[i:i + 2]):
                with col:
                    with st.container(border=True):
                        st.markdown(f"**{lesson.label}**")
                        st.caption(lesson.series)
                        if lesson.age_text:
                            st.caption(lesson.age_text)
                        mark = portal_layout.progress_mark(lesson.id)
                        if mark:
                            st.caption(mark)
                        if st.button("Open lesson", key=f"ll_open_{lesson.id}"):
                            _open_lesson(lesson.id)


def _render_reading(lesson: ll.Lesson) -> None:
    href = ll.family_night_url(lesson.id)
    if href:
        st.markdown(f"[Print the Family Money Night sheet]({href})")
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
    if lesson.series in (ll.SERIES, ll.MATH_SERIES):
        return NOTE_EDUCATION
    if lesson.series == ll.SAFETY_SERIES:
        return NOTE_SAFETY
    if lesson.series == ll.OPEN_SERIES:
        return NOTE_OPEN
    if lesson.series == ll.HOW_SERIES:
        return NOTE_HOW
    if lesson.series == ll.WONDER_SERIES:
        return NOTE_HOW
    if lesson.series == ll.FAMILY_REEL_SERIES:
        return NOTE_HOW
    if lesson.series == ll.MONEY_BASICS_SERIES:
        return NOTE_HOW
    if lesson.series == ll.CORE_RW_SERIES:
        return NOTE_HOW
    if lesson.series == ll.QUEST_PLANNING_SERIES:
        return NOTE_HOW
    if lesson.series == ll.STOIC_PRACTICE_SERIES:
        return NOTE_HOW
    if lesson.series == ll.SOCRATIC_DISCUSSION_SERIES:
        return NOTE_HOW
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


def _render_video(lesson: ll.Lesson) -> None:
    if lesson.video_path is not None:
        try:
            st.video(str(lesson.video_path))
        except Exception:  # noqa: BLE001 - a missing or unreadable video must not hide the reading
            st.warning(NOTE_NO_VIDEO)


def _render_practice(lesson: ll.Lesson) -> None:
    if lesson_interactive.enabled():
        try:
            lesson_interactive_ui.render(lesson, _limiter())
        except Exception:  # noqa: BLE001 - the activities must never hide the reading or the tutor
            st.warning(lesson_interactive_ui.NOTE_UNAVAILABLE)
    coding_ui.render_practice(lesson)


def _render_lesson(lesson: ll.Lesson) -> None:
    if portal_layout.enabled():
        _render_lesson_layout(lesson)
        return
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


def _render_lesson_layout(lesson: ll.Lesson) -> None:
    if st.button("← All lessons", key="ll_back"):
        st.session_state[_STATE_OPEN] = None
        st.rerun()
    try:
        catalog = ll.library()
    except ll.LessonLibraryError:
        catalog = [lesson]
    prev_item, next_item = portal_layout.neighbors(catalog, lesson)
    st.radio("Show this part", portal_layout.MODES, horizontal=True, key=portal_layout.STATE_MODE)
    mode = st.session_state.get(portal_layout.STATE_MODE) or portal_layout.MODES[0]
    main, side = st.columns([2, 1])
    with main:
        st.header(lesson.label)
        st.caption(f"{lesson.series} | {lesson.age_text}" if lesson.age_text else lesson.series)
        st.caption(_series_note(lesson))
        if mode == "Read":
            _render_video(lesson)
            try:
                _render_reading(lesson)
            except ll.LessonLibraryError:
                st.warning("This lesson's reading could not be loaded right now.")
        elif mode == "Practice":
            _render_practice(lesson)
        else:
            st.caption("Ask the tutor is in the side column on a wide screen, and just below on a phone.")
    with side:
        _render_tutor(lesson)
        portal_layout.render_lesson_side_progress(lesson)
        nav = st.columns(2)
        with nav[0]:
            if prev_item is not None and st.button(f"← Previous", key="ll_prev"):
                _open_lesson(prev_item.id)
        with nav[1]:
            if next_item is not None and st.button("Next →", key="ll_next"):
                _open_lesson(next_item.id)
        if prev_item is not None:
            st.caption(f"Previous: {prev_item.label}")
        if next_item is not None:
            st.caption(f"Next: {next_item.label}")


def render(active: str = "") -> None:
    """The whole Lesson Library page. ``active`` is the portal's active tab name (unused; kept for the hook)."""
    if portal_layout.enabled():
        portal_layout.inject_page_css()
        st.session_state.setdefault(portal_layout.STATE_TRACK, portal_layout.ALL_TRACKS)
        st.session_state.setdefault(portal_layout.STATE_SEARCH, "")
        st.session_state.setdefault(portal_layout.STATE_MODE, portal_layout.MODES[0])
    st.header(f"\U0001F4D6 {TITLE}")
    try:
        lessons = ll.library()
    except ll.LessonLibraryError:
        st.error(NOTE_UNAVAILABLE)
        return
    chosen = next((item for item in lessons if item.id == st.session_state.get(_STATE_OPEN)), None)
    if portal_layout.enabled() and (chosen is not None or st.session_state.get(_STATE_PROGRESS)):
        with st.expander("Find another lesson", expanded=False):
            _render_filters(lessons)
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
