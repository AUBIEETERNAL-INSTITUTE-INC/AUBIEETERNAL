"""models/state.py must import under current pydantic, and keep its runtime cache out of the saved file."""
from pathlib import Path


def test_app_state_imports_and_saves_without_runtime_cache(tmp_path):
    import models.state as ms

    state = ms.AppState(family=ms.FamilyProfile.create_default())
    state._runtime_cache["scratch"] = 1
    assert "_runtime_cache" not in state.model_dump()

    path = Path(tmp_path) / "app_state.json"
    state.save(path)
    assert "runtime_cache" not in path.read_text()
    assert ms.AppState.load(path)._runtime_cache == {}
