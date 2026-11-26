"""The app.py hook stays tiny: one nav entry, one dispatch block, and no existing route that the new name could collide with."""

import re
import subprocess
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
SRC = (REPO / "app.py").read_text(encoding="utf-8")


def test_one_nav_entry_in_the_family_group_and_one_dispatch_block():
    assert SRC.count('"\U0001F4D6 Lesson Library",') == 1
    family = SRC[SRC.index('"\U0001F468\u200d\U0001F469\u200d\U0001F467 Family": ['):]
    assert family.index("Lesson Library") < family.index("Family Co-Learning") < family.index("],")
    assert SRC.count('if "Lesson Library" in active:') == 1
    block = SRC[SRC.index('if "Lesson Library" in active:'):SRC.index("# TAB: ORACLE")]
    assert "import lesson_library_ui" in block and "lesson_library_ui.render(active)" in block and "except Exception" in block


def test_no_other_route_matches_the_new_tab_name():
    routes = set(re.findall(r'(?:if|elif) "([^"]+)" in active', SRC)) - {"Lesson Library"}
    assert not [r for r in routes if r in "Lesson Library"]
    assert not [r for r in re.findall(r'active == "([^"]+)"', SRC) if "Lesson Library" in r]


def test_the_app_py_change_is_small_and_touches_nothing_else():
    diff = subprocess.run(["git", "diff", "--numstat", "main", "--", "app.py"], cwd=REPO, capture_output=True, text=True).stdout.split()
    if diff:                                                                    # empty once the branch is merged
        added, removed = int(diff[0]), int(diff[1])
        assert added <= 15 and removed == 0
