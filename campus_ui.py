"""campus_ui.py: the Campus Map page in the portal (campus prototype, behind AUBIE_PORTAL_GROUPED_NAV).

Shows campus/index.html (a self-contained canvas page: no network, no outside scripts) and, under it, one
button per building that opens the matching portal page in this same window. The buttons are the reliable,
keyboard-friendly way in; the map is the fun way in.

Reads one file inside the repository. Writes nothing.
"""
from __future__ import annotations

import json
import re
from pathlib import Path

CAMPUS_HTML = Path(__file__).resolve().parent / "campus" / "index.html"
_DATA_RE = re.compile(r'<script type="application/json" id="campus-buildings">(.*?)</script>', re.S)
STATUS_TEXT = {"ready": "Open", "starting": "Starting", "soon": "Coming soon"}


def load_html(path: Path = CAMPUS_HTML) -> str:
    return path.read_text(encoding="utf-8")


def load_buildings(html: str | None = None) -> list[dict]:
    """The building list embedded in campus/index.html (the single source of truth for the map)."""
    m = _DATA_RE.search(html if html is not None else load_html())
    if not m:
        raise ValueError("campus/index.html has no campus-buildings data block")
    return json.loads(m.group(1))


def embedded_html(html: str | None = None) -> str:
    """Inside the portal the map runs in a frame, so its own links open the page in a new tab."""
    return (html if html is not None else load_html()).replace("/*EMBED*/false", "true", 1)


def render() -> None:
    import streamlit as st
    import streamlit.components.v1 as components

    st.markdown("### 🧭 Campus Map")
    st.caption("Walk your avatar to a building, or use the buttons below. Both open the same pages.")
    try:
        html = load_html()
        buildings = load_buildings(html)
    except Exception:
        st.error("The campus map is not available right now. The buttons in the sidebar still work.")
        return
    components.html(embedded_html(html), height=820, scrolling=True)
    cols = st.columns(3)
    for i, b in enumerate(buildings):
        with cols[i % 3]:
            label = f"{b['emoji']} {b['name']} · {STATUS_TEXT.get(b['status'], 'Coming soon')}"
            if st.button(label, key=f"campus_{b['id']}", use_container_width=True, help=b["about"]):
                st.session_state.active_tab = b["tab"]
                st.rerun()
