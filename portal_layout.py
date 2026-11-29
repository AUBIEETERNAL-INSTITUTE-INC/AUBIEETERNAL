"""Institute portal layout: Home hero, light library panel, and a two-column lesson page.

Feature flag: AUBIE_PORTAL_LIBRARY_LAYOUT. OFF by default so the live portal is unchanged until a grown-up
turns it on. "1"/"true"/"on"/"yes" turns it on; "0"/"false"/"off"/"no" turns it off. DEFAULT_ON is the
one-line switch.

This is a rearrangement of screens the Institute already has. The gold star A logo, the name
AUBIEETERNAL Institute, and https://aubieeternal-institute.org are the only brand on these screens.
The tutor stays in the portal, on this computer. No outside lesson-map assets, names, or photographs.
"""
from __future__ import annotations

import os
from pathlib import Path

FLAG_ENV = "AUBIE_PORTAL_LIBRARY_LAYOUT"
DEFAULT_ON = False
_aubie_disk_mtime = Path(__file__).stat().st_mtime
SITE_NAME = "AUBIEETERNAL Institute"
SITE_URL = "https://aubieeternal-institute.org"
TAGLINE = "A free learning program for families."
FOOTER = "AUBIEETERNAL Institute: a free learning program for families. https://aubieeternal-institute.org"
LOGO_PATH = Path(__file__).resolve().parent / "assets" / "icon" / "icon-master.png"

# Home track cards, in the order families see them. "open" is "library" (Lesson Library, filtered
# to that series) or "map" (Learning Map), used when the track is not in the Lesson Library yet.
TRACKS: tuple[dict[str, str], ...] = (
    {
        "id": "what-is-money",
        "series": "What is Money",
        "blurb": "How money works, in plain words for families.",
        "open": "library",
    },
    {
        "id": "digital-safety",
        "series": "Digital Safety",
        "blurb": "Stay safer on apps and online, with a grown-up nearby.",
        "open": "library",
    },
    {
        "id": "open-source-learning",
        "series": "Open-Source Learning",
        "blurb": "Free tools families can use to learn together.",
        "open": "map",
    },
    {
        "id": "intro-python",
        "series": "Intro to Python",
        "blurb": "Write your first programs right in the browser.",
        "open": "library",
    },
)

MODES = ("Read", "Practice", "Ask the tutor")
STATE_TRACK = "ll_track"
STATE_SEARCH = "ll_search"
STATE_MODE = "ll_mode"
STATE_CONTINUE = "ll_continue"
ALL_TRACKS = "All"

CHROME_CSS = """
<style>
.ae-chrome {
    display: flex;
    align-items: center;
    gap: 0.9rem;
    padding: 0.4rem 0 0.8rem 0;
}
.ae-wordmark {
    font-family: 'Exo 2', sans-serif;
    font-size: 1.45rem;
    font-weight: 700;
    letter-spacing: 0;
    color: #1a1a1a;
    line-height: 1.2;
}
.ae-tagline {
    font-family: 'Exo 2', sans-serif;
    font-size: 0.95rem;
    color: #333333;
    margin-top: 0.15rem;
}
[data-testid="stToolbar"],
[data-testid="stAppDeployButton"],
.stAppDeployButton,
.stAppToolbar {
    display: none !important;
}
.ae-hero {
    background: #16102a;
    color: #f4f0e6;
    border-radius: 14px;
    padding: 1.5rem 1.4rem 1.35rem 1.4rem;
    margin: 0.4rem 0 1.1rem 0;
}
.ae-hero h1 {
    font-family: 'Exo 2', sans-serif !important;
    font-size: 1.85rem !important;
    font-weight: 700 !important;
    color: #f4f0e6 !important;
    letter-spacing: 0 !important;
    margin: 0 0 0.45rem 0 !important;
    line-height: 1.25 !important;
}
.ae-hero p {
    font-family: 'Exo 2', sans-serif;
    font-size: 1.05rem;
    line-height: 1.6;
    color: #e6e1d4;
    margin: 0;
}
.ae-card-title {
    font-family: 'Exo 2', sans-serif;
    font-size: 1.05rem;
    font-weight: 700;
    color: #1a1a1a;
    margin-bottom: 0.25rem;
}
.ae-card-blurb {
    font-family: 'Exo 2', sans-serif;
    font-size: 0.95rem;
    line-height: 1.5;
    color: #333333;
    margin: 0;
}
button[kind="primary"],
div[data-testid="stBaseButton-primary"] button,
.stButton > button[kind="primary"] {
    background: #c9a227 !important;
    background-image: none !important;
    color: #1a1408 !important;
    border: 1px solid #b39120 !important;
    border-radius: 999px !important;
    font-family: 'Exo 2', sans-serif !important;
    font-weight: 700 !important;
    letter-spacing: 0.02em !important;
}
button[kind="primary"]:hover,
div[data-testid="stBaseButton-primary"] button:hover,
.stButton > button[kind="primary"]:hover {
    background: #d4ad3a !important;
    border-color: #c9a227 !important;
}
</style>
"""

PAGE_CSS = """
<style>
div[data-testid="stMainBlockContainer"],
.stMainBlockContainer.block-container,
.block-container {
    background: #f6f4ef !important;
    color: #1b1b1b !important;
    border-radius: 14px !important;
    box-shadow: 0 1px 4px rgba(0, 0, 0, 0.12);
    padding-top: 1.1rem !important;
    padding-bottom: 2rem !important;
}
div[data-testid="stMainBlockContainer"] h1,
div[data-testid="stMainBlockContainer"] h2,
div[data-testid="stMainBlockContainer"] h3,
.block-container h1,
.block-container h2,
.block-container h3 {
    font-family: 'Exo 2', sans-serif !important;
    color: #1a1a1a !important;
    letter-spacing: 0 !important;
}
div[data-testid="stMainBlockContainer"] p,
div[data-testid="stMainBlockContainer"] li,
div[data-testid="stMainBlockContainer"] [data-testid="stMarkdown"],
div[data-testid="stMainBlockContainer"] [data-testid="stCaptionContainer"],
.block-container p,
.block-container li {
    font-family: 'Exo 2', sans-serif !important;
    font-size: 1.05rem !important;
    line-height: 1.7 !important;
    color: #1b1b1b !important;
}
div[data-testid="stExpander"] {
    background: #ffffff !important;
    border: 1px solid #e4e0d6 !important;
    border-radius: 12px !important;
}
div[data-testid="stRadio"] label,
div[data-testid="stRadio"] p {
    font-family: 'Exo 2', sans-serif !important;
    color: #1a1a1a !important;
}
div[data-testid="stMainBlockContainer"] .ae-hero h1 {
    color: #f4f0e6 !important;
    font-size: 1.85rem !important;
}
div[data-testid="stMainBlockContainer"] .ae-hero p {
    color: #e6e1d4 !important;
}
div[data-testid="stMainBlockContainer"] .stTextInput > div > div > input,
div[data-testid="stMainBlockContainer"] .stTextArea textarea,
div[data-testid="stMainBlockContainer"] input {
    background: #ffffff !important;
    color: #1a1a1a !important;
    border: 1px solid #d4d0c6 !important;
    font-family: 'Exo 2', sans-serif !important;
}
div[data-testid="stMainBlockContainer"] .stButton > button,
div[data-testid="stMainBlockContainer"] [data-testid="stBaseButton-secondary"],
div[data-testid="stMainBlockContainer"] [data-testid="stBaseButton-secondary"] p {
    background: #16102a !important;
    color: #f4f0e6 !important;
    border: 1px solid #16102a !important;
    border-radius: 10px !important;
    font-family: 'Exo 2', sans-serif !important;
    letter-spacing: 0 !important;
}
div[data-testid="stMainBlockContainer"] button[kind="primary"],
div[data-testid="stMainBlockContainer"] .stButton > button[kind="primary"],
div[data-testid="stMainBlockContainer"] [data-testid="stBaseButton-primary"],
div[data-testid="stMainBlockContainer"] [data-testid="stBaseButton-primary"] p {
    background: #c9a227 !important;
    color: #1a1408 !important;
    border: 1px solid #b39120 !important;
    border-radius: 999px !important;
    font-family: 'Exo 2', sans-serif !important;
    font-weight: 700 !important;
}
[data-testid="stToolbar"],
[data-testid="stAppDeployButton"],
.stAppDeployButton,
.stAppToolbar {
    display: none !important;
}
</style>
"""


def enabled(environ: dict | None = None) -> bool:
    raw = (os.environ if environ is None else environ).get(FLAG_ENV)
    if raw is None or not str(raw).strip():
        return DEFAULT_ON
    return str(raw).strip().lower() not in {"0", "false", "off", "no"}


def filter_track(lessons: list, track: str) -> list:
    if not track or track == ALL_TRACKS:
        return list(lessons)
    return [item for item in lessons if item.series == track]


def search_lessons(lessons: list, query: str) -> list:
    needle = (query or "").strip().lower()
    if not needle:
        return list(lessons)
    hits = []
    for item in lessons:
        blob = " ".join((item.label, item.title, item.series, item.age_text)).lower()
        if needle in blob:
            hits.append(item)
    return hits


def neighbors(lessons: list, lesson) -> tuple[object | None, object | None]:
    same = [item for item in lessons if item.series == lesson.series]
    index = next((n for n, item in enumerate(same) if item.id == lesson.id), None)
    if index is None:
        return None, None
    prev_item = same[index - 1] if index > 0 else None
    next_item = same[index + 1] if index + 1 < len(same) else None
    return prev_item, next_item


def progress_mark(lesson_id: str) -> str:
    """A short progress line for a card, or empty when nothing is recorded. Local progress only."""
    try:
        import lesson_badges as lb
        import lesson_interactive as li
        if not li.enabled():
            return ""
        pack = li.load(lesson_id)
        if pack is None or not pack.steps:
            return ""
        state = lb.load()
        done = sum(1 for step in pack.steps if lb.is_done(state, lesson_id, step["id"]))
        if done <= 0:
            return ""
        xp = sum(int(step.get("xp") or 0) for step in pack.steps if lb.is_done(state, lesson_id, step["id"]))
        line = f"{done} of {len(pack.steps)} steps"
        if xp:
            line += f" · {xp} XP"
        return line
    except Exception:  # noqa: BLE001 - a progress miss must never hide a lesson card
        return ""


def continue_lesson(lessons: list, session: dict | None = None) -> object | None:
    """The lesson to offer on the Home Continue card, or None. Local session and progress only."""
    by_id = {item.id: item for item in lessons}
    if session:
        saved = session.get(STATE_CONTINUE) or session.get("ll_open")
        if saved in by_id:
            return by_id[saved]
    for item in lessons:
        if progress_mark(item.id):
            return item
    return None


def track_series() -> list[str]:
    return [row["series"] for row in TRACKS]


def inject_chrome_css() -> None:
    import streamlit as st
    st.markdown(CHROME_CSS, unsafe_allow_html=True)


def inject_page_css() -> None:
    import streamlit as st
    st.markdown(PAGE_CSS, unsafe_allow_html=True)


def render_chrome() -> None:
    """Slim Institute header: gold star A, wordmark, short tagline. Replaces the old global hero."""
    import base64
    import streamlit as st

    logo = ""
    if LOGO_PATH.is_file():
        logo = (
            '<img alt="" width="72" height="72" style="border-radius:12px;flex:0 0 auto;" src="data:image/png;base64,'
            + base64.b64encode(LOGO_PATH.read_bytes()).decode("ascii")
            + '">'
        )
    st.markdown(
        '<div style="display:flex;align-items:center;gap:16px;margin:0 0 0.6rem 0;">'
        + logo
        + '<div>'
        + f'<div class="ae-wordmark">{SITE_NAME}</div>'
        + f'<div class="ae-tagline">{TAGLINE}</div>'
        + '</div></div>',
        unsafe_allow_html=True,
    )


def render_lesson_side_progress(lesson) -> None:
    """Compact steps / XP for this lesson only. Does not change how scores are stored."""
    import streamlit as st

    mark = progress_mark(lesson.id)
    if not mark:
        return
    try:
        import lesson_badges as lb
        import lesson_interactive as li
        pack = li.load(lesson.id)
        if pack is None or not pack.steps:
            return
        state = lb.load()
        done = sum(1 for step in pack.steps if lb.is_done(state, lesson.id, step["id"]))
        st.progress(done / len(pack.steps), text=mark)
    except Exception:  # noqa: BLE001
        st.caption(mark)


def _open_library(series: str | None = None) -> None:
    import streamlit as st
    if series:
        st.session_state[STATE_TRACK] = series
    else:
        st.session_state[STATE_TRACK] = ALL_TRACKS
    st.session_state.active_tab = "Lesson Library"
    st.rerun()


def render_home() -> None:
    """Welcome / Home: compact hero, track cards, optional Continue card, shortcuts into Play and Progress."""
    import streamlit as st
    import lesson_library as ll

    st.markdown(
        f'<div class="ae-hero"><h1>{SITE_NAME}</h1><p>{TAGLINE}</p></div>',
        unsafe_allow_html=True,
    )
    if st.button("Open the Lesson Library", type="primary", key="ae_open_library"):
        _open_library()

    links = st.columns(2)
    with links[0]:
        if st.button("Family Games", key="ae_open_games"):
            st.session_state.active_tab = "Family Games"
            st.rerun()
    with links[1]:
        if st.button("Family progress", key="ae_open_progress"):
            st.session_state.active_tab = "Parent Dashboard"
            st.rerun()

    lessons: list = []
    try:
        lessons = ll.library()
    except ll.LessonLibraryError:
        lessons = []

    continuing = continue_lesson(lessons, getattr(st, "session_state", {}))
    if continuing is not None:
        st.markdown("### Continue")
        with st.container(border=True):
            st.markdown(f"**{continuing.label}**")
            st.caption(continuing.series)
            mark = progress_mark(continuing.id)
            if mark:
                st.caption(mark)
            if st.button("Continue this lesson", type="primary", key="ae_continue"):
                st.session_state["ll_open"] = continuing.id
                st.session_state[STATE_CONTINUE] = continuing.id
                st.session_state.active_tab = "Lesson Library"
                st.rerun()

    st.markdown("### Tracks")
    counts = {}
    for item in lessons:
        counts[item.series] = counts.get(item.series, 0) + 1
    rows = [TRACKS[0:2], TRACKS[2:4]]
    for pair in rows:
        cols = st.columns(2)
        for col, track in zip(cols, pair):
            with col:
                with st.container(border=True):
                    st.markdown(f'<div class="ae-card-title">{track["series"]}</div>', unsafe_allow_html=True)
                    st.markdown(f'<div class="ae-card-blurb">{track["blurb"]}</div>', unsafe_allow_html=True)
                    n = counts.get(track["series"], 0)
                    if n:
                        started = sum(1 for item in lessons if item.series == track["series"] and progress_mark(item.id))
                        if started:
                            st.caption(f"{started} of {n} lessons started")
                        else:
                            st.caption(f"{n} lesson" if n == 1 else f"{n} lessons")
                    if track["open"] == "library":
                        if st.button(f'Open {track["series"]}', key=f'ae_track_{track["id"]}'):
                            _open_library(track["series"])
                    else:
                        st.caption("These lessons live on the Learning Map for now.")
                        if st.button("Open the Learning Map", key=f'ae_track_{track["id"]}'):
                            st.session_state.active_tab = "Curriculum Map"
                            st.rerun()

    st.caption("Ask the tutor is in every lesson. It runs on this computer, and it is not a person.")
    st.caption(FOOTER)
