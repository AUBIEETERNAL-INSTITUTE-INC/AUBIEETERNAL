"""lemonade_ui.py: the Lemonade Stand page in the portal's Games menu.

Shows games/lemonade-stand/index.html (a self-contained budgeting game: no network, no storage, no accounts)
inside the portal. The page loads its rules from game-logic.js, so that file is inlined here to keep the frame
a single document. Reads two files inside the repository. Writes nothing.
"""
from __future__ import annotations

from pathlib import Path

GAME_DIR = Path(__file__).resolve().parent / "games" / "lemonade-stand"
HTML_FILE = GAME_DIR / "index.html"
LOGIC_FILE = GAME_DIR / "game-logic.js"
SCRIPT_TAG = '<script src="game-logic.js"></script>'


def embedded_html(html: str | None = None, logic: str | None = None) -> str:
    """The game page with game-logic.js inlined, ready for a portal frame."""
    html = HTML_FILE.read_text(encoding="utf-8") if html is None else html
    logic = LOGIC_FILE.read_text(encoding="utf-8") if logic is None else logic
    if SCRIPT_TAG not in html or "</script" in logic.lower():
        raise ValueError("lemonade page and logic file do not fit together")
    return html.replace(SCRIPT_TAG, "<script>\n" + logic + "\n</script>", 1)


def render() -> None:
    import streamlit as st
    import streamlit.components.v1 as components

    st.markdown("### 🍋 Lemonade Stand")
    st.caption("A pretend money game. Buy supplies, set a price, and see what you earn. Nothing is saved or sent anywhere.")
    try:
        page = embedded_html()
    except Exception:
        st.error("The Lemonade Stand game is not available right now. Please try another game.")
        return
    components.html(page, height=900, scrolling=True)
