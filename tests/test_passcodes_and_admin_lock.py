"""Passcodes live only as salted hashes outside the repo; Admin view needs the grown-up passcode each session.

No real passcodes appear here: every test uses throwaway codes and temp files.
"""
import ast
import json
import stat
from pathlib import Path

import pytest

import family_profiles as fp
import portal_nav

ROOT = Path(__file__).resolve().parents[1]
APP = (ROOT / "app.py").read_text(encoding="utf-8")


@pytest.fixture
def temp_store(tmp_path, monkeypatch):
    """Point the module at temp registry + passcode files and empty in-memory state."""
    monkeypatch.setattr(fp, "PASSCODE_FILE", tmp_path / "cfg" / "family_passcodes.json")
    monkeypatch.setattr(fp, "FAMILY_REGISTRY_PATH", tmp_path / "family_registry.json")
    saved_reg, saved_hash = dict(fp.FAMILY_REGISTRY), dict(fp._PASSCODE_HASHES)
    fp.FAMILY_REGISTRY.clear()
    fp._PASSCODE_HASHES.clear()
    yield tmp_path
    fp.FAMILY_REGISTRY.clear(); fp.FAMILY_REGISTRY.update(saved_reg)
    fp._PASSCODE_HASHES.clear(); fp._PASSCODE_HASHES.update(saved_hash)


def _family(fid, operator=False):
    return {"family_id": fid, "display_name": fid, "kid_name": "Explorer", "kid_age": 9,
            "parent_name": "Parent", "emoji": "🦅", "color": "#fff", "is_operator": operator}


def _set_code(fid, code):
    salt, digest = fp._hash_passcode(fp.normalize_passcode(code))
    fp._PASSCODE_HASHES[fid] = {"salt": salt, "hash": digest}


# ---- nothing secret in the code ----
def _module_assign_names(path):
    return {t.id for n in ast.parse(path.read_text(encoding="utf-8")).body if isinstance(n, ast.Assign)
            for t in n.targets if isinstance(t, ast.Name)}


def test_no_plaintext_passcode_tables_in_tracked_code():
    names = _module_assign_names(ROOT / "family_profiles.py")
    assert "_LEGACY_DEMO_PASSCODES" not in names and "PASSCODES" not in names
    src = (ROOT / "family_profiles.py").read_text(encoding="utf-8")
    assert '"passcodes"' not in src.split("def _load_registry")[0], "the registry writer never writes plaintext"
    tree = ast.parse((ROOT / "family_onboard.py").read_text(encoding="utf-8"))
    gift = next(n.value for n in tree.body if isinstance(n, ast.Assign) and getattr(n.targets[0], "id", "") == "GIFT_FAMILIES")
    for fam in gift.values:
        assert "code" not in {k.value for k in fam.keys}
    for prof in ast.literal_eval(ast.unparse(next(
            n.value for n in ast.parse(src).body if isinstance(n, ast.Assign) and getattr(n.targets[0], "id", "") == "_LEGACY_DEMO_REGISTRY"))).values():
        assert not {"passcode", "code", "pin", "password"} & set(prof)


def test_passcode_file_lives_outside_the_repo_by_default():
    default = Path.home() / ".config" / "aubie" / "family_passcodes.json"
    assert "AUBIE_FAMILY_PASSCODES_FILE" in (ROOT / "family_profiles.py").read_text(encoding="utf-8")
    assert ROOT not in default.parents


# ---- storage ----
def test_registry_is_written_with_profiles_only(temp_store):
    fp.FAMILY_REGISTRY["fam1"] = _family("fam1")
    _set_code("fam1", "throwaway-code-one")
    fp._save_registry()
    doc = json.loads(fp.FAMILY_REGISTRY_PATH.read_text())
    assert set(doc) == {"families"}


def test_old_registry_is_migrated_plaintext_dropped_hashes_moved(temp_store):
    salt, digest = fp._hash_passcode("throwaway-hashed")
    fp.FAMILY_REGISTRY_PATH.write_text(json.dumps({
        "families": {"a": _family("a"), "b": _family("b")},
        "passcodes": {"throwaway-plain": "a"},
        "passcode_hashes": {"b": {"salt": salt, "hash": digest}},
    }))
    fp._load_registry()
    assert set(json.loads(fp.FAMILY_REGISTRY_PATH.read_text())) == {"families"}
    assert fp.FamilyAuth().authenticate("throwaway-plain") is None
    assert fp.FamilyAuth().authenticate("throwaway-hashed")["family_id"] == "b"
    f = Path(fp.PASSCODE_FILE)
    assert stat.S_IMODE(f.stat().st_mode) == 0o600 and stat.S_IMODE(f.parent.stat().st_mode) == 0o700
    assert set(json.loads(f.read_text())["hashes"]) == {"b"}
    assert "throwaway" not in f.read_text()


def test_create_family_stores_hash_in_private_file_not_registry(temp_store):
    fp.FamilyAuth().create_family("newfam", "New Family", "throwaway-create")
    assert "throwaway-create" not in fp.FAMILY_REGISTRY_PATH.read_text()
    assert "throwaway-create" not in Path(fp.PASSCODE_FILE).read_text()
    assert fp.FamilyAuth().authenticate("throwaway-create")["family_id"] == "newfam"


def test_missing_or_broken_passcode_file_means_no_logins(temp_store):
    assert fp._load_passcode_hashes() == {}
    Path(fp.PASSCODE_FILE).parent.mkdir(parents=True)
    Path(fp.PASSCODE_FILE).write_text("{not json")
    assert fp._load_passcode_hashes() == {}


# ---- checking ----
def test_authenticate_uses_hashes_only_and_forgives_typing(temp_store):
    fp.FAMILY_REGISTRY["fam1"] = _family("fam1")
    _set_code("fam1", "abcd-efgh-jkmn-pqrs")
    auth = fp.FamilyAuth()
    assert auth.authenticate("ABCD EFGH JKMN PQRS")["family_id"] == "fam1"
    assert auth.authenticate("abcdefghjkmnpqrs")["family_id"] == "fam1"
    for wrong in ("", "   ", "fam1", "abcd-efgh-jkmn-pqrt", None):
        assert auth.authenticate(wrong) is None


def test_only_a_grown_up_passcode_unlocks(temp_store):
    fp.FAMILY_REGISTRY["kid"] = _family("kid")
    fp.FAMILY_REGISTRY["op"] = _family("op", operator=True)
    _set_code("kid", "throwaway-kid")
    _set_code("op", "throwaway-op")
    assert fp.verify_grownup("throwaway-op") is True
    assert fp.verify_grownup("throwaway-kid") is False
    assert fp.verify_grownup("") is False


# ---- Admin view lock ----
def test_admin_view_needs_the_passcode_and_locks_after_five_tries():
    session = {}
    ok = lambda c: c == "right"  # noqa: E731
    assert portal_nav.try_unlock_admin(session, "wrong", ok) is False and not session.get("admin_view")
    assert portal_nav.try_unlock_admin(session, "", ok) is False
    assert portal_nav.try_unlock_admin(session, "right", ok) is True and session["admin_view"] is True
    locked = {}
    for _ in range(portal_nav.MAX_UNLOCK_TRIES):
        portal_nav.try_unlock_admin(locked, "wrong", ok)
    assert portal_nav.try_unlock_admin(locked, "right", ok) is False and not locked.get("admin_view")


def test_app_admin_view_is_session_only_and_passcode_gated():
    assert "portal_ui_prefs" not in APP and "_ADMIN_PREFS" not in APP, "never seeded from or saved to a prefs file"
    assert "st.session_state.admin_view = False" in APP
    assert "st.session_state.admin_view = True" not in APP and "admin_view = True" not in APP
    assert 'st.text_input("Grown-up passcode", type="password", key="admin_view_passcode")' in APP
    assert "_pnav_gate_unlock(st.session_state, _gp, _verify_grownup)" in APP
    assert "from family_profiles import verify_grownup as _verify_grownup" in APP


def test_kid_view_still_cannot_reach_messaging_or_deep_links():
    assert 'if _pnav_gate.grownup_only(active) and not st.session_state.get("admin_view"):' in APP
    for r in ("Family Messaging", "Family Groups", "Family Messages"):
        assert portal_nav.grownup_only(r)


def test_live_portal_reloads_stale_modules_before_using_the_lock():
    guard = 'if not hasattr(_fp_mod, "verify_grownup"):\n        _il_mods.reload(_fp_mod)'
    assert guard in APP and 'if not hasattr(_pn_mod, "try_unlock_admin"):\n        _il_mods.reload(_pn_mod)' in APP
    assert APP.index(guard) < APP.index("from portal_nav import try_unlock_admin as _pnav_gate_unlock")
