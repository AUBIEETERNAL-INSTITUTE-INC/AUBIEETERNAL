"""save_session_snapshot must work on a first run, before the data folder exists."""
import importlib
import json

import pytest


@pytest.mark.parametrize("modname", ["utils.file_io", "file_io"])
def test_snapshot_creates_missing_data_dir(modname, tmp_path, monkeypatch):
    fio = importlib.import_module(modname)
    monkeypatch.setattr(fio, "DATA_DIR", tmp_path / "not-created-yet" / "main")
    path = fio.save_session_snapshot({"xp": 5}, family_id="fam")
    saved = json.loads(open(path).read())
    assert saved["xp"] == 5 and "snapshot_at" in saved
