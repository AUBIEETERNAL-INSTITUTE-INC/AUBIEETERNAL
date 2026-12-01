"""Make the repo root importable for the new Lesson Library tests; register the opt-in `live` marker."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))


def pytest_configure(config):
    config.addinivalue_line("markers", "live: opt-in smoke test against the real local model (set LESSON_TUTOR_LIVE=1)")
