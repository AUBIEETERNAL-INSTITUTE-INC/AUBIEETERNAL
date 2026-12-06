"""The two flashcard draft scripts must import using only files in this repo (thermal guard lives in swarm/)."""
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]


@pytest.mark.parametrize("name", ["draft_flashcard_decks", "draft_money_smarts"])
def test_draft_script_imports_with_an_empty_home(name, tmp_path):
    code = f"import sys; sys.path.insert(0, 'scripts'); import {name}"
    r = subprocess.run([sys.executable, "-c", code], cwd=ROOT, env={"HOME": str(tmp_path), "PATH": "/usr/bin"},
                       capture_output=True, text=True)
    assert r.returncode == 0, r.stderr[-400:]
