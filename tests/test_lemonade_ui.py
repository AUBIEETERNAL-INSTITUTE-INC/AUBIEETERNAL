"""Lemonade Stand in the portal's Games menu: one nav entry per menu, one route, the page embeds cleanly."""
import ast
import re
import shutil
import subprocess
from pathlib import Path

import pytest

import lemonade_ui
import portal_nav

ROOT = Path(__file__).resolve().parents[1]
APP = (ROOT / "app.py").read_text(encoding="utf-8")
ENTRY = "🍋 Lemonade Stand"


def test_one_entry_in_each_games_menu_next_to_family_games():
    games = APP[APP.index('"🎮 Games": ['):]
    games = games[:games.index("],")]
    assert games.count(ENTRY) == 1
    assert games.index("Family Games") < games.index("Lemonade Stand") < games.index("Sovereign Life")
    assert APP.count(f'"{ENTRY}",') == 1
    play = portal_nav.GROUPS["🎮 Play"]
    assert play.count(ENTRY) == 1 and play.index("🎲 Family Games") < play.index(ENTRY) < play.index("🎮 Daily Quests")


def test_one_route_block_and_no_other_route_matches():
    assert APP.count('if "Lemonade Stand" in active:') == 1
    block = APP[APP.index('if "Lemonade Stand" in active:'):APP.index('if active == "Campus Map"')]
    assert "lemonade_ui.render()" in block and "except Exception" in block
    routes = set(re.findall(r'(?:if|elif) "([^"]+)" in active', APP)) - {"Lemonade Stand"}
    assert not [r for r in routes if r in ENTRY]


def test_embedded_page_inlines_the_logic_and_loads_nothing_from_outside():
    page = lemonade_ui.embedded_html()
    assert lemonade_ui.SCRIPT_TAG not in page and "<script src" not in page
    assert "LemonadeStand" in page and "formatMoney" in page
    assert not re.search(r"(?i)https?://|fetch\(|XMLHttpRequest|WebSocket|localStorage", page)


def test_embedded_page_rejects_a_mismatched_pair():
    with pytest.raises(ValueError):
        lemonade_ui.embedded_html(html="<html></html>", logic="x")
    with pytest.raises(ValueError):
        lemonade_ui.embedded_html(html=lemonade_ui.HTML_FILE.read_text(encoding="utf-8"), logic="</script><b>")


@pytest.mark.skipif(shutil.which("node") is None, reason="node not installed")
def test_inlined_page_script_still_parses():
    page = lemonade_ui.embedded_html()
    blocks = re.findall(r"<script>(.*?)</script>", page, flags=re.S)
    assert len(blocks) == 2
    for b in blocks:
        r = subprocess.run(["node", "--check", "-"], input=b, text=True, capture_output=True)
        assert r.returncode == 0, r.stderr


def test_new_python_has_no_network_or_process_paths():
    tree = ast.parse((ROOT / "lemonade_ui.py").read_text(encoding="utf-8"))
    mods = {a.name.split(".")[0] for n in ast.walk(tree) if isinstance(n, ast.Import) for a in n.names}
    mods |= {(n.module or "").split(".")[0] for n in ast.walk(tree) if isinstance(n, ast.ImportFrom)}
    assert not mods & {"subprocess", "socket", "urllib", "requests", "httpx", "http", "ctypes", "pickle", "shutil", "os"}
    calls = {getattr(n.func, "id", None) or getattr(n.func, "attr", None) for n in ast.walk(tree) if isinstance(n, ast.Call)}
    assert not calls & {"exec", "eval", "compile", "__import__", "system", "popen", "Popen", "write_text", "open"}
