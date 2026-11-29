"""Interactive lesson steps (phase 2): content, checking, badges, hints, safety, and the lesson page."""

import ast
import copy
import importlib.util
import json
import re
import shutil
import subprocess
from datetime import date
from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

import lesson_badges as lb
import lesson_hints as lh
import lesson_interactive as li
import lesson_library as ll
import lesson_tutor as lt
from coding_editor import exercises as ex

REPO = Path(__file__).resolve().parents[1]
SIDECARS = sorted((REPO / "lessons" / "interactive").glob("*.json"))
NEW_PY = [REPO / n for n in ("lesson_interactive.py", "lesson_badges.py", "lesson_hints.py", "lesson_interactive_ui.py",
                             "family_games.py", "family_games_ui.py")]
NODE = shutil.which("node")
HARNESS = REPO / "tests" / "pyodide_harness.mjs"
BANNED_WORDS = re.compile(r"(?i)\b(school|class(es|room)?|teachers?|degrees?|grades?|students?|colleges?|universit(y|ies))\b")
SEEDED = {"what-is-money-01", "what-is-money-02", "what-is-money-04", "intro-python-01", "digital-safety-meta-apps"}


def pack(lesson_id):
    return li.load(lesson_id)


def raw(lesson_id):
    return copy.deepcopy(json.loads((li.DIR / f"{lesson_id}.json").read_text()))


# ============================================================ content: seeded, valid, grounded
def test_every_seeded_lesson_has_a_valid_pack():
    packs = {p.lesson_id: p for p in li.all_packs()}
    assert SEEDED <= set(packs)
    for lid in SEEDED:
        kinds = {s["kind"] for s in packs[lid].steps}
        assert {"quiz", "match"} <= kinds, lid
    assert any(s["kind"] == "challenge" for p in packs.values() for s in p.steps)
    assert any(s["kind"] == "sort" for p in packs.values() for s in p.steps)


def test_every_library_lesson_with_a_pack_points_at_its_own_markdown():
    for lesson in ll.library():
        p = li.load(lesson.id)
        if p is not None:
            assert (REPO / p.lesson_md).resolve() == lesson.md_path.resolve(), lesson.id


@pytest.mark.parametrize("lesson_id", sorted(SEEDED))
def test_every_step_is_grounded_in_a_word_for_word_quote_from_its_lesson(lesson_id):
    assert li.ungrounded_quotes(pack(lesson_id)) == []


def test_the_grounding_check_catches_an_invented_quote(tmp_path):
    data = raw("what-is-money-02")
    data["steps"][0]["source"] = ["Money grows on trees in this lesson."]
    p = li.validate(data)
    assert li.ungrounded_quotes(p) and "grows on trees" in li.ungrounded_quotes(p)[0]


@pytest.mark.parametrize("mutate", [
    lambda d: d["steps"][0].update(kind="essay"),
    lambda d: d["steps"][1].update(id=d["steps"][0]["id"]),
    lambda d: d["steps"][0].update(answer=9),
    lambda d: d["steps"][0].update(answer=True),
    lambda d: d["steps"][0].pop("hint"),
    lambda d: d["steps"][0].update(source=[]),
    lambda d: d["steps"][0].update(xp=0),
    lambda d: d["steps"][2].update(pairs=[["a", "b"]]),
    lambda d: d["steps"][0].update(choices=["Same", "same"]),
    lambda d: d.update(lesson_md="../../etc/passwd.md"),
    lambda d: d["steps"][4]["exercise"].pop("solution"),
    lambda d: d["steps"][4]["exercise"]["tests"][0].update(kind="exec"),
])
def test_a_malformed_pack_fails_loudly(mutate):
    data = raw("what-is-money-02")
    mutate(data)
    with pytest.raises(li.InteractiveError):
        li.validate(data)


def test_unknown_or_hostile_lesson_ids_have_no_pack():
    assert li.load("no-such-lesson") is None and li.load("../etc/passwd") is None and li.load("") is None


# ============================================================ the page never receives answers
@pytest.mark.parametrize("lesson_id", sorted(SEEDED))
def test_the_client_view_has_no_answers_hints_sources_or_solutions(lesson_id):
    for step in pack(lesson_id).steps:
        view = li.client_view(step)
        assert not set(view) & {"answer", "why", "pairs", "order", "never_say", "source", "hint"}
        if step["kind"] == "match":
            assert sorted(view["right"]) == sorted(p[1] for p in step["pairs"]) and view["right"] != [p[1] for p in step["pairs"]]
        if step["kind"] == "sort":
            assert sorted(view["items"]) == sorted(step["order"]) and view["items"] != step["order"]
        if step["kind"] == "challenge":
            assert "solution" not in json.dumps(view)


def test_the_shuffle_is_stable_across_reruns():
    assert li.shuffled(list("abcd"), "x") == li.shuffled(list("abcd"), "x")


# ============================================================ checking
def test_quiz_scoring_and_instant_feedback():
    step = pack("what-is-money-02").step("q-even-week")
    right = li.check_quiz(step, step["answer"])
    wrong = li.check_quiz(step, (step["answer"] + 1) % 3)
    assert right.correct and right.text.startswith("That matches the lesson.")
    assert not wrong.correct and wrong.text.startswith("Not quite yet.") and step["why"] in wrong.text
    for bad in (None, -1, 3, "0", True):
        assert li.check_quiz(step, bad) == li.Feedback(False, "Pick one answer first.")


def test_match_checking_gives_per_item_feedback():
    step = pack("what-is-money-02").step("m-bathtub")
    good = {l: r for l, r in step["pairs"]}
    assert li.check_match(step, good).correct
    half = dict(good, **{"The tap": "Money out", "The drain": "Money in"})
    fb = li.check_match(step, half)
    assert not fb.correct and fb.text.startswith("1 of 3") and dict(fb.items) == {"The tap": False, "The drain": False, "The water in the tub": True}
    assert not li.check_match(step, {}).correct and not li.check_match(step, "junk").correct


def test_sort_checking_counts_positions():
    step = pack("what-is-money-04").step("s-extra-notes")
    assert li.check_sort(step, step["order"]).correct
    swapped = [step["order"][1], step["order"][0]] + step["order"][2:]
    fb = li.check_sort(step, swapped)
    assert not fb.correct and fb.text.startswith("2 of 4")
    assert "Tap all 4" in li.check_sort(step, step["order"][:2]).text
    assert not li.check_sort(step, None).correct


# ============================================================ mini challenges: the existing sandbox only
def _challenges():
    return [s["exercise"] for p in li.all_packs() for s in p.steps if s["kind"] == "challenge"]


def test_challenges_pass_the_python_practice_validator():
    items = _challenges()
    assert len(items) >= 3
    ex.validate({"lesson_id": "challenges", "exercises": items})


def _cpython_runner():
    spec = importlib.util.spec_from_file_location("runner_for_tests", REPO / "coding_editor" / "component" / "runner.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_every_reference_solution_passes_and_every_starter_fails_in_the_runner():
    runner = _cpython_runner()
    for e in _challenges():
        solved = json.loads(runner.run_exercise(e["solution"], json.dumps(e["tests"])))
        started = json.loads(runner.run_exercise(e["starter"], json.dumps(e["tests"])))
        assert solved["ok"], (e["id"], solved)
        assert not started["ok"], e["id"]


@pytest.mark.skipif(not NODE, reason="node is not installed")
def test_challenges_under_the_real_pyodide():
    items = _challenges()
    cases = [{"code": e["solution"], "tests": e["tests"]} for e in items] + [{"code": e["starter"], "tests": e["tests"]} for e in items]
    out = json.loads(subprocess.run([NODE, str(HARNESS)], input=json.dumps(cases), capture_output=True, text=True,
                                    timeout=180, check=True).stdout)
    n = len(items)
    assert [o["ok"] for o in out[:n]] == [True] * n and [o["ok"] for o in out[n:]] == [False] * n


def test_challenges_reuse_the_existing_component_and_no_new_exec_path():
    ui_src = (REPO / "lesson_interactive_ui.py").read_text()
    assert "coding_ui.render_practice(" in ui_src
    for path in NEW_PY:
        text = path.read_text()
        assert "declare_component" not in text and "components.html" not in text and "unsafe_allow_html" not in text, path.name


BANNED_CALLS = {"exec", "eval", "compile", "__import__", "system", "popen", "Popen", "run", "call", "check_output", "spawn", "execfile"}


@pytest.mark.parametrize("path", NEW_PY, ids=lambda p: p.name)
def test_new_server_code_never_executes_or_spawns_anything(path):
    for node in ast.walk(ast.parse(path.read_text())):
        if isinstance(node, ast.Call):
            f = node.func
            name = f.id if isinstance(f, ast.Name) else f.attr if isinstance(f, ast.Attribute) else ""
            module = f.value.id if isinstance(f, ast.Attribute) and isinstance(f.value, ast.Name) else ""
            if isinstance(f, ast.Name) and name in {"exec", "eval", "compile", "__import__", "execfile"}:
                pytest.fail(f"{path.name}:{node.lineno} calls {name}")
            if module in {"subprocess", "os", "builtins"} and name in BANNED_CALLS | {"execv", "fork"}:
                pytest.fail(f"{path.name}:{node.lineno} calls {module}.{name}")
        if isinstance(node, (ast.Import, ast.ImportFrom)):
            mods = [a.name for a in node.names] + ([node.module] if isinstance(node, ast.ImportFrom) and node.module else [])
            for m in mods:
                assert not m.startswith(("subprocess", "runpy", "code", "importlib", "multiprocessing", "requests", "urllib", "socket", "http")), m
                assert "runner" not in m.split("."), m


# ============================================================ progress, XP and badges
def test_mark_done_is_true_once_then_false(tmp_path):
    p = tmp_path / "progress.json"
    assert lb.mark_done("what-is-money-02", "q-positive", path=p, today=date(2026, 11, 29))
    assert not lb.mark_done("what-is-money-02", "q-positive", path=p)
    assert not lb.mark_done("../x", "q", path=p) and not lb.mark_done("what-is-money-02", "Bad Id", path=p)
    assert json.loads(p.read_text()) == {"badges": {}, "done": {"what-is-money-02/q-positive": "2026-11-29"}, "v": 1}
    assert oct(p.stat().st_mode & 0o777) == "0o600"


def test_xp_is_computed_never_stored_and_cannot_double_count(tmp_path):
    p = tmp_path / "progress.json"
    packs = li.all_packs()
    for _ in range(3):
        lb.mark_done("what-is-money-02", "m-bathtub", path=p)
    assert lb.xp(lb.load(p), packs) == 10
    assert "xp" not in p.read_text()


def test_badges_are_awarded_once(tmp_path):
    p = tmp_path / "progress.json"
    packs = li.all_packs()
    assert lb.award(packs, path=p) == []
    lb.mark_done("what-is-money-02", "m-bathtub", path=p)
    first = [b.id for b in lb.award(packs, path=p, today=date(2026, 11, 29))]
    assert first == ["first-step", "matcher"]
    assert lb.award(packs, path=p) == [] and lb.award(packs, path=p) == []
    assert [b.id for b in lb.earned(lb.load(p))] == ["first-step", "matcher"]


def test_finishing_a_whole_lesson_earns_lesson_explorer_and_xp_badges(tmp_path):
    p = tmp_path / "progress.json"
    packs = li.all_packs()
    for s in pack("intro-python-01").steps:
        lb.mark_done("intro-python-01", s["id"], path=p)
    ids = {b.id for b in lb.award(packs, path=p)}
    assert {"first-step", "lesson-explorer", "code-builder", "xp-50", "matcher", "in-order"} <= ids
    assert "money-thinker" not in ids


def test_a_damaged_file_reads_as_empty_and_unknown_fields_are_dropped(tmp_path):
    p = tmp_path / "progress.json"
    p.write_text("{not json")
    assert lb.load(p) == {"v": 1, "done": {}, "badges": {}}
    p.write_text(json.dumps({"v": 1, "done": {"a/b": "2026-01-01", "x": "y", "c/d": "Mateo"}, "badges": {"first-step": "2026-01-01"}, "name": "Mateo"}))
    assert lb.load(p) == {"v": 1, "done": {"a/b": "2026-01-01"}, "badges": {"first-step": "2026-01-01"}}


def test_mark_done_cannot_even_receive_names_or_answers():
    import inspect
    params = set(inspect.signature(lb.mark_done).parameters)
    assert params == {"lesson", "step", "path", "today"}


# ============================================================ hints: a nudge, never the answer
L2 = ll.get("what-is-money-02")


def _hint(step, reply, tmp_path, **kw):
    seen = []

    def model(messages):
        seen.append(messages)
        if isinstance(reply, Exception):
            raise reply
        return reply
    h = lh.hint(L2, step, model_call=model, log_path=tmp_path / "q.jsonl", hot_path=tmp_path / "nohot", **kw)
    return h, seen


def test_a_clean_nudge_from_the_tutor_is_shown(tmp_path):
    step = pack("what-is-money-02").step("q-even-week")
    h, seen = _hint(step, "Start by adding up everything that left the spend-now jar, the spending, the saving and the giving. "
                          "What total do you get when you add those together?", tmp_path)
    assert h.source == "tutor" and h.reason == "ok" and "spend-now jar" in h.text
    assert len(seen) == 1 and lh.QUESTION.format(prompt=step["prompt"]) in seen[0][-1]["content"]


def test_listing_every_choice_is_not_a_giveaway_but_naming_the_answer_is(tmp_path):
    step = pack("what-is-money-02").step("q-positive")
    assert not lh.gives_answer_away(step, "Could it be positive, negative, or even? Think about the tap and the drain.")
    assert lh.gives_answer_away(step, "The flow is positive. What happens to the water?")
    h, _ = _hint(step, "The flow is positive when the tap runs faster than the drain. What happens to the water in the tub?", tmp_path)
    assert h.source == "lesson" and h.reason == "leak" and h.text == step["hint"]


def test_never_say_phrases_matched_pairs_and_full_orders_are_caught():
    p4 = pack("what-is-money-04")
    assert lh.gives_answer_away(p4.step("q-later-jar"), "Her notes buy 2 cups now. Why?")
    assert lh.gives_answer_away(pack("what-is-money-02").step("m-bathtub"), "Think about it. The tap is money in, so what is the drain?")
    assert not lh.gives_answer_away(pack("what-is-money-02").step("m-bathtub"), "Think about the tap. Where does water come from?")
    order = p4.step("s-extra-notes")["order"]
    assert lh.gives_answer_away(p4.step("s-extra-notes"), " then ".join(order))
    ch = pack("intro-python-01").step("ch-triple")
    assert lh.gives_answer_away(ch, "Just write return n * 3 inside it.")
    assert not lh.gives_answer_away(ch, "Look at the double helper. Which number would you change?")


@pytest.mark.parametrize("problem,reason", [(lt.ModelTimeout(), "timeout"), (ConnectionError("down"), "error")])
def test_offline_or_slow_model_falls_back_to_the_authored_hint(tmp_path, problem, reason):
    step = pack("what-is-money-02").step("m-bathtub")
    h, _ = _hint(step, problem, tmp_path)
    assert (h.source, h.reason, h.text) == ("lesson", reason, step["hint"])


def test_cool_down_and_rate_limit_fall_back_without_calling_the_model(tmp_path):
    step = pack("what-is-money-02").step("m-bathtub")
    hot = tmp_path / "hot"
    hot.write_text("1")
    h = lh.hint(L2, step, model_call=lambda m: pytest.fail("model called while hot"), log_path=tmp_path / "q.jsonl", hot_path=hot)
    assert (h.source, h.reason) == ("lesson", "hot")
    limiter = lt.RateLimiter()
    limiter.allow = lambda: False
    h = lh.hint(L2, step, limiter=limiter, model_call=lambda m: pytest.fail("model called when limited"),
                log_path=tmp_path / "q.jsonl", hot_path=tmp_path / "nohot")
    assert (h.source, h.reason) == ("lesson", "rate_limit")


def test_the_default_hint_model_is_the_local_14b_with_a_short_timeout(monkeypatch):
    calls = []
    monkeypatch.setattr(lt, "ollama_chat", lambda messages, **kw: calls.append(kw) or "x")
    lh._default_model([{"role": "user", "content": "x"}])
    assert calls == [{"timeout": lh.HINT_TIMEOUT_S}] and lh.HINT_TIMEOUT_S < lt.TIMEOUT_S
    assert lt.MODEL == "qwen2.5:14b" and lt.OLLAMA_URL == "http://127.0.0.1:11434"
    src = (REPO / "lesson_hints.py").read_text()
    assert "35b" not in src.lower() and "18080" not in src and "OLLAMA_URL =" not in src and "MODEL =" not in src


def test_every_authored_hint_does_not_give_its_own_answer_away():
    for p in li.all_packs():
        for s in p.steps:
            assert not lh.gives_answer_away(s, s["hint"]), (p.lesson_id, s["id"])


# ============================================================ wording, hosts, hygiene
def _learner_copy():
    texts = [p.read_text() for p in SIDECARS]
    import lesson_interactive_ui as liu
    import family_games as fg
    import family_games_ui as fgu
    for module in (liu, fgu, lh):
        texts += [v for n, v in vars(module).items() if re.match(r"(NOTE|HEADING|TITLE|CHOOSE|QUESTION|KIND_LABEL)", n) and isinstance(v, (str, dict))
                  for v in ([v] if isinstance(v, str) else list(v.values()))]
    texts += [g.name + " " + g.what + " " + g.lessons for g in fg.GAMES]
    texts += [b.name + " " + b.how for b in lb.BADGES]
    return "\n".join(texts)


def test_learner_facing_copy_uses_learner_and_family_wording_only():
    text = _learner_copy()
    assert not BANNED_WORDS.search(text), BANNED_WORDS.search(text).group(0)
    for tm in ("Kahoot", "Quizizz", "Heads Up", "Pictionary", "Scrabble", "Jeopardy", "Trivial Pursuit", "Hangman", "Charades"):
        assert tm.lower() not in text.lower(), tm


def test_no_real_money_or_coins_in_the_new_content():
    text = _learner_copy().lower()
    assert not re.search(r"\b(sats?|satoshis?|bitcoin|btc|invest\w*)\b|\$\d", text)


def test_no_links_to_outside_hosts_in_new_code_or_content():
    url = re.compile(r"https?://(?!127\.0\.0\.1|localhost)[^\s\"')]+")
    for path in NEW_PY + SIDECARS:
        assert not url.search(path.read_text()), (path.name, url.search(path.read_text()).group(0))


def test_public_repo_hygiene_in_the_new_files():
    names = ("Mat" + "thew", "Gab" + "riela", "Van" + "horn")
    ip = re.compile(r"\b(?:\d{1,3}\.){3}\d{1,3}\b")
    for path in NEW_PY + SIDECARS:
        text = path.read_text()
        assert not any(n in text for n in names), path.name
        assert "/home/" not in text and ".ts.net" not in text and not re.search(r"[\w.+-]+@[\w-]+\.[\w.]+", text), path.name
        assert not ip.search(text.replace("127.0.0.1", "")), path.name


# ============================================================ flag
def test_the_flag_defaults_on_and_turns_off(monkeypatch):
    monkeypatch.delenv(li.FLAG_ENV, raising=False)
    assert li.enabled() is li.DEFAULT_ON is True
    for off in ("0", "false", "OFF", "no"):
        monkeypatch.setenv(li.FLAG_ENV, off)
        assert li.enabled() is False
    monkeypatch.setenv(li.FLAG_ENV, "1")
    assert li.enabled() is True


# ============================================================ the lesson page (Streamlit AppTest, no browser)
def _page():
    import lesson_library_ui
    lesson_library_ui.render("Lesson Library")


@pytest.fixture
def private(monkeypatch, tmp_path):
    monkeypatch.setattr(lt, "ollama_chat", lambda *a, **k: (_ for _ in ()).throw(AssertionError("model called in a UI test")))
    monkeypatch.setattr(lt, "LOG_FILE", tmp_path / "q.jsonl")
    monkeypatch.setattr(lt, "HOT_FILE", tmp_path / "nohot")
    monkeypatch.setenv("AUBIE_CODING_PROGRESS_DIR", str(tmp_path / "coding"))
    monkeypatch.setenv("AUBIE_LESSON_PROGRESS_DIR", str(tmp_path / "lessons"))
    import family_profiles
    (tmp_path / "families").mkdir()
    monkeypatch.setattr(family_profiles, "FAMILIES_DIR", tmp_path / "families")
    monkeypatch.delenv(li.FLAG_ENV, raising=False)
    return tmp_path


def _text(at):
    parts = [e.value for group in (at.markdown, at.caption, at.subheader, at.header, at.info, at.success) for e in group]
    return "\n".join(str(p) for p in parts)


def _open(lesson_id):
    at = AppTest.from_function(_page, default_timeout=30).run()
    at.button(key=f"ll_open_{lesson_id}").click().run()
    assert not at.exception, at.exception
    return at


def _show_practice(at):
    """Practice and Read are separate modes in the default-on library layout."""
    next(r for r in at.radio if r.label == "Show this part").set_value("Practice").run()
    assert not at.exception, at.exception
    return at


def test_the_lesson_page_shows_the_steps_and_a_quiz_gives_instant_feedback(private):
    at = _show_practice(_open("what-is-money-02"))
    assert "Try it" in _text(at) and "0 of 5 steps done" in str([p.proto.text for p in at.get("progress")])
    step = pack("what-is-money-02").step("q-positive")
    radio = at.radio(key="li_pick_what-is-money-02_q-positive")
    radio.set_value(step["choices"][step["answer"]]).run()
    at.button(key="li_check_what-is-money-02_q-positive").click().run()
    assert not at.exception, at.exception
    assert any(e.value.startswith("That matches the lesson.") for e in at.success)
    state = lb.load(private / "lessons" / "progress.json")
    assert "what-is-money-02/q-positive" in state["done"] and "first-step" in state["badges"]


def test_a_wrong_quiz_answer_is_explained_and_not_saved(private):
    at = _show_practice(_open("what-is-money-02"))
    at.radio(key="li_pick_what-is-money-02_q-positive").set_value("Negative").run()
    at.button(key="li_check_what-is-money-02_q-positive").click().run()
    assert any(e.value.startswith("Not quite yet.") for e in at.info)
    assert not (private / "lessons" / "progress.json").exists()


def test_match_and_sort_work_with_plain_widgets(private):
    at = _show_practice(_open("what-is-money-02"))
    step = pack("what-is-money-02").step("m-bathtub")
    for i, (_, right) in enumerate(step["pairs"]):
        at.selectbox(key=f"li_m{i}_what-is-money-02_m-bathtub").set_value(right)
    at.run()
    at.button(key="li_check_what-is-money-02_m-bathtub").click().run()
    assert any(e.value == "Every match fits the lesson." for e in at.success)
    at2 = _show_practice(_open("what-is-money-04"))
    s = pack("what-is-money-04").step("s-extra-notes")
    at2.multiselect(key="li_order_what-is-money-04_s-extra-notes").set_value(s["order"]).run()
    at2.button(key="li_check_what-is-money-04_s-extra-notes").click().run()
    assert any(e.value == "That is the order in the lesson." for e in at2.success)


def test_a_hint_button_with_the_model_off_shows_the_authored_hint(private, monkeypatch):
    monkeypatch.setattr(lt, "ollama_chat", lambda *a, **k: (_ for _ in ()).throw(ConnectionError("off")))
    at = _show_practice(_open("what-is-money-02"))
    at.button(key="li_hint_what-is-money-02_m-bathtub_btn").click().run()
    assert not at.exception, at.exception
    step = pack("what-is-money-02").step("m-bathtub")
    assert any(e.value == f"{lh.NOTE_AUTHORED} {step['hint']}" for e in at.info)


def test_the_flag_off_hides_the_steps_and_keeps_the_rest(private, monkeypatch):
    monkeypatch.setenv(li.FLAG_ENV, "0")
    at = _show_practice(_open("what-is-money-02"))
    text = _text(at)
    assert "Try it" not in text and "Ask the tutor" in text


def test_family_progress_shows_badges_and_lesson_xp(private):
    at = AppTest.from_function(_page, default_timeout=30).run()
    at.button(key="ll_progress_btn").click().run()
    assert not at.exception, at.exception
    text = _text(at)
    assert "Badges and lesson XP" in text and "Lesson XP:** 0" in text and "First Check-in" in text


def test_the_coding_lesson_keeps_its_practice_and_adds_challenges(private):
    at = _show_practice(_open("intro-python-01"))
    text = _text(at)
    assert "Practice coding" in text and "Finished 0 of 3 exercises" in text and "Finished 0 of 2 exercises" in text
    assert "Mini challenge" in text


# ============================================================ phase 2b: Digital Safety in the Library
DS = "digital-safety-meta-apps"


def test_the_digital_safety_lesson_is_listed_with_audiences_not_ages():
    lesson = ll.get(DS)
    assert lesson.series == ll.SAFETY_SERIES and lesson.video_path is None
    assert lesson.label == "Lesson 1: Using Facebook, Instagram, WhatsApp, and Messenger safely"
    assert lesson in ll.filter_lessons(ll.library(), "Younger learners") and lesson in ll.filter_lessons(ll.library(), "Older stretch notes")
    assert not BANNED_WORDS.search(lesson.label + lesson.age_text)


def test_the_digital_safety_sections_map_to_the_right_labels():
    s = ll.sections(ll.get(DS))
    assert s.kid.startswith("## For the whole family") and "four habits" in s.kid
    assert s.guides.startswith("## App-by-app guides") and "#### Messenger" in s.guides
    assert s.adult.startswith("## For the grown-up guide") and "Family Center" in s.adult
    assert s.activity.startswith("## Family activity") and "15 minutes" in s.activity
    assert s.reflection.startswith("## Reflection questions") and "For teens" in s.reflection
    assert "## Common mistakes" in s.extra and "## Check for understanding" in s.extra
    assert s.kid_title == "Read: for the whole family"


def test_the_digital_safety_reading_never_shows_answers_sources_or_internal_notes():
    s = ll.sections(ll.get(DS))
    everything = s.reading + s.extra
    for hidden in ("**Answers**", "A1.", "Verified Sources", "DRAFT ONLY", "Gab" + "riela", "Mat" + "thew", "Gate 2"):
        assert hidden not in everything, hidden


def test_every_tutor_context_fits_the_local_model_window():
    for lesson in ll.library():
        assert len(ll.sections(lesson).tutor_context) <= ll.TUTOR_CONTEXT_MAX, lesson.id
    s = ll.sections(ll.get(DS))
    assert s.guides not in s.tutor_context and s.kid in s.tutor_context and "## Check for understanding" in s.tutor_context


def test_the_other_lessons_keep_their_old_labels():
    for lid in ("what-is-money-01", "intro-python-01"):
        s = ll.sections(ll.get(lid))
        assert s.kid_title == "Read: for younger learners" and s.guides == ""


def test_the_digital_safety_page_shows_reading_steps_and_its_own_note(private):
    at = _open(DS)
    text = _text(at)
    assert "not legal or technical support" in text and "not financial advice" not in text
    labels = [e.label for e in at.expander]
    assert "Read: for the whole family" in labels and "Read: app-by-app guides" in labels
    assert "Read: for the grown-up guide" in labels
    assert not at.get("video")
    at = _show_practice(at)
    assert "Try it" in _text(at)
    step = pack(DS).step("q-rush-message")
    at.radio(key=f"li_pick_{DS}_q-rush-message").set_value(step["choices"][0]).run()
    at.button(key=f"li_check_{DS}_q-rush-message").click().run()
    assert any(e.value.startswith("That matches the lesson.") for e in at.success)


# ============================================================ phase 2b: lesson XP in family progress (family_hud)
@pytest.fixture
def fam(monkeypatch, tmp_path):
    import family_profiles
    d = tmp_path / "families"
    d.mkdir()
    monkeypatch.setattr(family_profiles, "FAMILIES_DIR", d)
    return tmp_path


def test_family_sync_counts_each_step_and_badge_once(fam):
    import family_hud
    import family_profiles
    p = fam / "progress.json"
    lb.mark_done("what-is-money-02", "m-bathtub", path=p)
    lb.mark_done("what-is-money-02", "q-positive", path=p)
    lb.award(li.all_packs(), path=p)
    first = family_hud.sync_lesson_library_progress("default", path=p)
    assert first["xp_added"] == 15 and set(first["badges_added"]) == {"🌱 First Check-in", "🧩 Match Maker"}
    again = family_hud.sync_lesson_library_progress("default", path=p)
    assert again == {"xp_added": 0, "badges_added": []}
    stats = family_profiles.load_family_stats("default")
    assert stats["total_xp"] == 15 and stats["lesson_library_xp"] == 15 and stats["level"] == 1
    assert "lesson-library:what-is-money-02/m-bathtub" in stats["cross_tool_activities"]
    lb.mark_done("what-is-money-02", "q-even-week", path=p)
    assert family_hud.sync_lesson_library_progress("default", path=p)["xp_added"] == 5
    assert family_profiles.load_family_stats("default")["total_xp"] == 20


def test_family_sync_touches_only_xp_level_badges_and_activity_keys(fam):
    import family_hud
    import family_profiles
    before = family_profiles.load_family_stats("default")
    before.update({"lessons_completed": ["courage-1"], "coherence_history": [0.7], "certifications": ["x"], "total_xp": 40})
    family_profiles.save_family_stats(before, "default")
    before = family_profiles.load_family_stats("default")
    p = fam / "progress.json"
    lb.mark_done("intro-python-01", "ch-triple", path=p)
    lb.award(li.all_packs(), path=p)
    family_hud.sync_lesson_library_progress("default", path=p)
    after = family_profiles.load_family_stats("default")
    changed = {k for k in set(before) | set(after) if before.get(k) != after.get(k)}
    assert changed <= set(family_hud.LESSON_LIBRARY_FIELDS), changed
    assert after["lessons_completed"] == ["courage-1"] and after["total_xp"] == 55
    assert not any(n in json.dumps(after) for n in ("kid_name", "parent_name"))


def test_family_sync_ignores_bad_family_ids_and_never_touches_degrees(fam):
    import family_hud
    for bad in ("../x", "", "a b", None, "x" * 65):
        assert family_hud.sync_lesson_library_progress(bad, path=fam / "p.json") == {"xp_added": 0, "badges_added": []}
    src = (REPO / "family_hud.py").read_text()
    block = src[src.index("def sync_lesson_library_progress"):src.index('if __name__ == "__main__":')]
    assert "degree" not in block.replace("completion levels", "") .lower().replace("nothing used for completion levels", "")
    assert "lessons_completed" not in block.split('"""')[2] and "eligib" not in block


def test_the_parent_hud_shows_lesson_library_progress(fam, monkeypatch):
    import family_hud
    monkeypatch.setenv("AUBIE_LESSON_PROGRESS_DIR", str(fam))
    lb.mark_done("what-is-money-01", "q-three-jobs")
    hud = family_hud.FamilySession("A", 9, "B").get_parent_hud()["lesson_library"]
    assert hud["lesson_xp"] == 5 and hud["steps_done"] == 1 and hud["steps_total"] >= 20


def test_finishing_a_step_on_the_page_counts_in_family_progress(private):
    import family_profiles
    at = _show_practice(_open("what-is-money-02"))
    step = pack("what-is-money-02").step("q-positive")
    at.radio(key="li_pick_what-is-money-02_q-positive").set_value(step["choices"][step["answer"]]).run()
    at.button(key="li_check_what-is-money-02_q-positive").click().run()
    stats = family_profiles.load_family_stats("default")
    assert stats["lesson_library_xp"] == 5 and "lesson-library:what-is-money-02/q-positive" in stats["cross_tool_activities"]
    at.button(key="li_check_what-is-money-02_q-positive").click().run()            # checking again adds nothing
    assert family_profiles.load_family_stats("default")["lesson_library_xp"] == 5


def test_family_sync_does_not_leak_into_other_new_families(fam):
    import family_hud
    import family_profiles
    p = fam / "progress.json"
    lb.mark_done("what-is-money-02", "m-bathtub", path=p)
    assert family_hud.sync_lesson_library_progress("fam-a", path=p)["xp_added"] == 10
    assert family_hud.sync_lesson_library_progress("fam-b", path=p)["xp_added"] == 10
    assert family_profiles.DEFAULT_STATE["cross_tool_activities"] == []
