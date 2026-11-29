"""Streamlit side of the coding practice: the in-browser editor component, the result handler, the family progress view.

The learner's code runs in their browser only. The page receives back five small facts per Run: lesson id, exercise
id, how many checks passed, how many there were, and a random run id used to avoid double counting. Never the code.
"""

from __future__ import annotations

from pathlib import Path

import streamlit as st
import streamlit.components.v1 as components

from coding_editor import exercises as ex
from coding_editor import progress

COMPONENT_DIR = Path(__file__).resolve().parent / "component"
NOTE_LOCAL = ("Your code runs in this browser only. It is never sent anywhere, and nothing you type is saved. "
              "Please don't put names or personal details in your code.")
NOTE_PROGRESS = "Only counts are kept on this computer: which exercises were finished and how many tries. No names, no accounts, no code."
NOTE_UNAVAILABLE = "Coding practice is not available right now. You can still read the lesson."
_STATE_SEEN = "cl_seen_runs"

_component = None


def _get_component():
    global _component
    if _component is None:
        _component = components.declare_component("aubie_coding_editor", path=str(COMPONENT_DIR))
    return _component


def accept_run(value, lesson_id: str, exercises: list[dict], seen: set, *, path: Path | None = None) -> bool:
    """Validate one Run report from the browser (never trusted) and, if it is genuine and new, log its counts."""
    if not isinstance(value, dict) or set(value) != {"lesson", "exercise", "passed", "total", "run"}:
        return False
    run = value["run"]
    if not isinstance(run, str) or not (4 <= len(run) <= 40) or run in seen:
        return False
    if value["lesson"] != lesson_id:
        return False
    match = next((e for e in exercises if e["id"] == value["exercise"]), None)
    if match is None or value["total"] != len(match["tests"]):
        return False
    seen.add(run)
    return progress.record_attempt(lesson_id, value["exercise"], value["passed"], value["total"], path=path)


def render_practice(lesson, exercises: list[dict] | None = None, *, key_suffix: str = "",
                    heading: str = "Practice coding") -> None:
    """The editor + Run button for a lesson that has exercises. Does nothing for lessons without any.

    ``exercises`` lets the interactive lesson steps reuse this SAME in-browser component and progress log for a
    mini challenge (already validated by the caller); by default the lesson's own exercise file is used."""
    if exercises is None:
        try:
            exercises = ex.for_lesson(lesson.id)
        except ex.ExerciseError:
            st.warning(NOTE_UNAVAILABLE)
            return
    if not exercises:
        return
    if heading:
        st.subheader(heading)
    st.caption(NOTE_LOCAL)
    value = _get_component()(lesson_id=lesson.id, exercises=ex.client_payload(exercises),
                             key=f"cl_editor_{lesson.id}{key_suffix}", default=None)
    seen = st.session_state.setdefault(_STATE_SEEN, set())
    try:
        accept_run(value, lesson.id, exercises, seen)
    except OSError:
        pass                      # a full or read-only disk must never break the lesson page
    try:
        s = progress.summary(lesson.id, [e["id"] for e in exercises])
        st.caption(f"Finished {s['completed_count']} of {s['total']} exercises on this computer.")
    except OSError:
        pass


def render_family_progress(lessons: list) -> None:
    """A light, local view for a parent: which coding exercises were finished. Counts and dates only."""
    st.subheader("Family progress")
    st.caption(NOTE_PROGRESS)
    shown = False
    for lesson in lessons:
        try:
            exercises = ex.for_lesson(lesson.id)
        except ex.ExerciseError:
            continue
        if not exercises:
            continue
        shown = True
        s = progress.summary(lesson.id, [e["id"] for e in exercises])
        with st.container(border=True):
            st.markdown(f"**{lesson.label}**")
            st.progress(s["completed_count"] / s["total"], text=f"{s['completed_count']} of {s['total']} exercises finished")
            for e in exercises:
                st.markdown(f"{'✅' if e['id'] in s['completed'] else '⬜'} {e['concept']}")
            st.caption(f"Tries so far: {s['attempts']}" + (f". Last practiced: {s['last_date']}." if s["last_date"] else "."))
    if not shown:
        st.info("No coding lessons yet.")
