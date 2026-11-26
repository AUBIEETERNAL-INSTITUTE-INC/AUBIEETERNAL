"""Local, PII-free record of coding practice.

A row is exactly: ts, lesson, exercise, passed, total. Nothing else. There is no name, no account, no family id,
no address, and never the learner's code or what it printed. The file lives on the same machine as the portal and is
never sent anywhere. Because rows carry no identity, progress is a count for this installation, not for a person.
"""

from __future__ import annotations

import json
import os
import re
import time
from datetime import datetime, timezone
from pathlib import Path

FIELDS = ("ts", "lesson", "exercise", "passed", "total")
ID_RE = re.compile(r"^[a-z0-9][a-z0-9-]{0,39}$")
RETENTION_DAYS = 365
MAX_ROWS = 20000


def log_path() -> Path:
    override = os.environ.get("AUBIE_CODING_PROGRESS_DIR")
    if override:
        return Path(override) / "attempts.jsonl"
    try:
        from utils.file_io import DATA_DIR
        base = Path(DATA_DIR)
    except Exception:  # noqa: BLE001 - fall back to the documented local default
        base = Path(os.path.expanduser("~/.aubieeternal/main"))
    return base / "coding_lessons" / "attempts.jsonl"


def _valid(lesson: str, exercise: str, passed: int, total: int) -> bool:
    return (isinstance(lesson, str) and ID_RE.fullmatch(lesson) is not None
            and isinstance(exercise, str) and ID_RE.fullmatch(exercise) is not None
            and all(isinstance(n, int) and not isinstance(n, bool) for n in (passed, total))
            and 1 <= total <= 50 and 0 <= passed <= total)


def _read(path: Path) -> list[dict]:
    rows = []
    try:
        with path.open(encoding="utf-8") as fh:
            for line in fh:
                try:
                    row = json.loads(line)
                except ValueError:
                    continue
                if isinstance(row, dict) and set(row) == set(FIELDS):
                    rows.append(row)
    except OSError:
        pass
    return rows


def record_attempt(lesson: str, exercise: str, passed: int, total: int, *,
                   path: Path | None = None, now: float | None = None) -> bool:
    """Append one attempt. Returns False (and writes nothing) if any value is not a plain id / small count."""
    if not _valid(lesson, exercise, passed, total):
        return False
    path = Path(path) if path else log_path()
    stamp = time.time() if now is None else now
    row = {"ts": datetime.fromtimestamp(stamp, timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
           "lesson": lesson, "exercise": exercise, "passed": passed, "total": total}
    path.parent.mkdir(parents=True, exist_ok=True)
    try:
        os.chmod(path.parent, 0o700)
    except OSError:
        pass
    cutoff = datetime.fromtimestamp(stamp - RETENTION_DAYS * 86400, timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    kept = [r for r in _read(path) if r["ts"] >= cutoff][-(MAX_ROWS - 1):]
    kept.append(row)
    tmp = path.with_suffix(".tmp")
    fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w", encoding="utf-8") as fh:
        for r in kept:
            fh.write(json.dumps(r, separators=(",", ":")) + "\n")
    os.replace(tmp, path)
    return True


def summary(lesson: str, exercise_ids: list[str], *, path: Path | None = None) -> dict:
    """Counts only: which exercises were ever completed, how many tries, and the last practice DATE (no time)."""
    rows = [r for r in _read(Path(path) if path else log_path()) if r["lesson"] == lesson and r["exercise"] in exercise_ids]
    done = {r["exercise"] for r in rows if r["passed"] == r["total"]}
    return {"lesson": lesson, "completed": sorted(done), "completed_count": len(done), "total": len(exercise_ids),
            "attempts": len(rows), "last_date": max((r["ts"][:10] for r in rows), default=None)}
