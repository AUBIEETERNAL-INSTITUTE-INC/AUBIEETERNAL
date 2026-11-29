"""Phase 2: interactive coding lessons.

Covers: exercise files, vendored assets, "nothing student-submitted runs on the server", the runner under the REAL
Pyodide (via node; skipped only if node is missing), PII-free progress logs, the browser-report validator, the
family progress view, and the tutor still being safe and grounded on a coding lesson.
"""

import ast
import copy
import hashlib
import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

import lesson_library as ll
import lesson_tutor as lt
from coding_editor import exercises as ex
from coding_editor import progress, ui

REPO = Path(__file__).resolve().parents[1]
CE = REPO / "coding_editor"
COMPONENT = CE / "component"
LESSON_ID = "intro-python-01"
HARNESS = REPO / "tests" / "pyodide_harness.mjs"
NODE = shutil.which("node")
EMAIL = re.compile(r"[\w.+-]+@[\w-]+\.[\w.]+")
PHONE = re.compile(r"\+?\d[\d ().-]{8,}\d")


def good():
    return copy.deepcopy(json.loads((CE / "exercises" / f"{LESSON_ID}.json").read_text()))


# ============================================================ exercise files
def test_the_example_lesson_has_three_concept_and_exercise_pairs():
    items = ex.for_lesson(LESSON_ID)
    assert [e["id"] for e in items] == ["print-hello", "coin-box", "double-helper"]
    assert all(e["concept"] and e["prompt"] and e["starter"] and e["tests"] for e in items)
    lesson = ll.get(LESSON_ID)
    text = ll.sections(lesson).tutor_context.lower()
    for word in ("print", "variable", "function", "return"):      # every concept is actually taught in the lesson
        assert word in text


def test_a_lesson_without_exercises_has_none():
    assert ex.for_lesson("what-is-money-01") == [] and ex.for_lesson("../etc/passwd") == []


@pytest.mark.parametrize("mutate", [
    lambda d: d["exercises"][0].update(id="Bad Id"),
    lambda d: d["exercises"][1].update(id=d["exercises"][0]["id"]),
    lambda d: d["exercises"][0]["tests"][0].update(kind="exec"),
    lambda d: d["exercises"][0]["tests"][0].pop("feedback"),
    lambda d: d["exercises"][0].update(tests=[]),
    lambda d: d["exercises"][0].pop("solution"),
    lambda d: d["exercises"][2]["tests"][0].pop("call"),
    lambda d: d["exercises"][0]["tests"][1].update(expect="one"),
    lambda d: d["exercises"][0]["tests"][0].update(expect=object()),
    lambda d: d.update(exercises=[]),
])
def test_malformed_exercise_files_are_rejected(mutate):
    data = good()
    mutate(data)
    with pytest.raises(ex.ExerciseError):
        ex.validate(data)


def test_the_browser_never_receives_the_reference_solution():
    payload = ex.client_payload(ex.for_lesson(LESSON_ID))
    blob = json.dumps(payload)
    assert "solution" not in blob
    for e in ex.for_lesson(LESSON_ID):
        assert e["solution"].strip() not in blob


# ============================================================ vendored assets, offline, no CDN
def test_vendored_files_match_the_pinned_checksums_and_nothing_is_unlisted():
    vendor = COMPONENT / "vendor"
    listed = {}
    for line in (vendor / "SHA256SUMS").read_text().splitlines():
        digest, name = line.split(maxsplit=1)
        listed[name.removeprefix("./")] = digest
    on_disk = {str(p.relative_to(vendor)): p for p in vendor.rglob("*") if p.is_file() and p.name != "SHA256SUMS"}
    assert set(listed) == set(on_disk)
    for name, path in on_disk.items():
        assert hashlib.sha256(path.read_bytes()).hexdigest() == listed[name], name
    assert (vendor / "pyodide" / "pyodide.asm.wasm").stat().st_size > 5_000_000
    assert "MIT" in (vendor / "codemirror" / "LICENSE").read_text()


def test_our_frontend_files_load_nothing_from_the_internet():
    for name in ("index.html", "worker.js"):
        text = (COMPONENT / name).read_text()
        assert not re.search(r"(?i)(https?:)?//[a-z0-9.-]+\.[a-z]{2,}", text.replace("http://www.w3.org", "")), name
        assert not re.search(r"(?i)\b(fetch|importScripts|XMLHttpRequest|WebSocket|sendBeacon)\b[^\n]*https?:", text)
    html = (COMPONENT / "index.html").read_text()
    assert not re.search(r"(?i)\b(localStorage|sessionStorage|indexedDB|document\.cookie)\b", html)   # nothing saved in the browser
    assert html.count("setComponentValue") == 1                                                          # one way out: the counts


def test_the_page_sends_only_counts_back_never_the_code():
    html = (COMPONENT / "index.html").read_text()
    call = re.search(r"reportRun\(\{[^}]*\}\)", html).group(0)
    assert set(re.findall(r"(\w+):", call)) == {"lesson", "exercise", "passed", "total", "run"}
    assert "getValue" not in call and "stdout" not in call


# ============================================================ nothing student-submitted runs on the server
SERVER_FILES = [CE / "__init__.py", CE / "exercises.py", CE / "progress.py", CE / "ui.py",
                REPO / "lesson_library.py", REPO / "lesson_library_ui.py", REPO / "lesson_tutor.py"]
BANNED_CALLS = {"exec", "eval", "compile", "__import__", "system", "popen", "Popen", "run", "call", "check_output", "spawn", "execfile"}


@pytest.mark.parametrize("path", SERVER_FILES, ids=lambda p: p.name)
def test_server_code_never_executes_or_spawns_anything(path):
    tree = ast.parse(path.read_text())
    for node in ast.walk(tree):
        if isinstance(node, ast.Call):
            f = node.func
            name = f.id if isinstance(f, ast.Name) else f.attr if isinstance(f, ast.Attribute) else ""
            module = f.value.id if isinstance(f, ast.Attribute) and isinstance(f.value, ast.Name) else ""
            bare = isinstance(f, ast.Name) and name in {"exec", "eval", "compile", "__import__", "execfile"}   # re.compile is fine
            if bare or module in {"subprocess", "os", "builtins"} and name in BANNED_CALLS | {"execv", "fork"}:
                pytest.fail(f"{path.name}:{node.lineno} calls {module + '.' if module else ''}{name}")
        if isinstance(node, (ast.Import, ast.ImportFrom)):
            mods = [a.name for a in node.names] + ([node.module] if isinstance(node, ast.ImportFrom) and node.module else [])
            for m in mods:
                assert not m.startswith(("subprocess", "runpy", "code", "importlib", "multiprocessing")), f"{path.name} imports {m}"
                assert "runner" not in m.split("."), f"{path.name} imports the browser-side runner"


def test_there_is_no_server_endpoint_for_running_code():
    for path in SERVER_FILES:
        text = path.read_text()
        assert not re.search(r"@(app|router)\.(post|put|get)\(|FastAPI|APIRouter|add_url_rule|start_server|http\.server", text), path.name
    assert not (REPO / "coding_editor" / "api.py").exists()


# ============================================================ the runner, under the REAL Pyodide
def _through_pyodide(cases):
    done = subprocess.run([NODE, str(HARNESS)], input=json.dumps(cases), capture_output=True, text=True, timeout=120, check=True)
    return json.loads(done.stdout)


@pytest.fixture(scope="module")
def pyodide_run():
    if not NODE:
        pytest.skip("node is not installed")
    return _through_pyodide


def test_every_reference_solution_passes_and_every_starter_fails(pyodide_run):
    items = ex.for_lesson(LESSON_ID)
    solved = pyodide_run([{"code": e["solution"], "tests": e["tests"]} for e in items])
    started = pyodide_run([{"code": e["starter"], "tests": e["tests"]} for e in items])
    assert [r["ok"] for r in solved] == [True] * 3
    assert [r["passed"] for r in solved] == [len(e["tests"]) for e in items]
    assert [r["ok"] for r in started] == [False] * 3 and all(r["passed"] < r["total"] for r in started)


def test_wrong_answers_get_per_test_feedback(pyodide_run):
    items = ex.for_lesson(LESSON_ID)
    r = pyodide_run([{"code": 'print("hello aubie")', "tests": items[0]["tests"]},
                     {"code": "def double(n):\n    return n + 2\n", "tests": items[2]["tests"]}])
    first, second = r
    assert first["results"][0]["passed"] is False and "Hello, Aubie!" in first["results"][0]["feedback"]
    assert first["results"][0]["got"] == "'hello aubie'"
    assert [t["passed"] for t in second["results"]] == [False, False, False, False] or second["passed"] < 4
    assert all(t["feedback"] for t in second["results"] if not t["passed"])


def test_hostile_code_is_stopped_and_reported_kindly(pyodide_run):
    tests = ex.for_lesson(LESSON_ID)[0]["tests"]
    cases = ["while True:\n    pass\n",
             "while True:\n    try:\n        pass\n    except Exception:\n        pass\n",
             "try:\n    while True:\n        pass\nexcept Exception:\n    pass\nprint('after')\n",   # the whole loop is inside the try: the stop must not be swallowed
             "while True:\n    print('x' * 100)\n",
             "print('Hello, Aubie!'\n",
             "x = input('name? ')\nprint(x)\n",
             "def f():\n    return f()\nf()\n"]
    out = pyodide_run([{"code": c, "tests": tests} for c in cases])
    assert all(o["ok"] is False for o in out)
    assert all("too long" in out[i]["error"] for i in (0, 1, 2))
    assert "too much" in out[3]["error"]
    assert "could not read" in out[4]["error"]
    assert "input()" in out[5]["error"]
    assert out[6]["error"]                                       # recursion error is reported, the run finishes


def test_a_learners_error_text_stays_friendly_and_short(pyodide_run):
    tests = ex.for_lesson(LESSON_ID)[1]["tests"]
    out = pyodide_run([{"code": "print(coinz)\n", "tests": tests}])[0]
    assert "coinz" in out["error"] and "Traceback" not in json.dumps(out) and len(out["error"]) < 200


# ============================================================ progress log: PII-free by construction
def test_a_row_has_exactly_five_fields_and_no_identity(tmp_path):
    p = tmp_path / "a.jsonl"
    assert progress.record_attempt(LESSON_ID, "coin-box", 1, 2, path=p, now=1_800_000_000)
    row = json.loads(p.read_text())
    assert tuple(row) == progress.FIELDS == ("ts", "lesson", "exercise", "passed", "total")
    assert row["lesson"] == LESSON_ID and (row["passed"], row["total"]) == (1, 2) and row["ts"].endswith("Z")


def test_record_attempt_cannot_even_receive_code_or_names():
    import inspect
    assert list(inspect.signature(progress.record_attempt).parameters)[:4] == ["lesson", "exercise", "passed", "total"]
    assert {"code", "name", "user", "text", "stdout"}.isdisjoint(inspect.signature(progress.record_attempt).parameters)


@pytest.mark.parametrize("lesson,exercise,passed,total", [
    ("jane.doe@example.com", "coin-box", 1, 2),             # an email where an id belongs
    ("intro-python-01\n", "coin-box", 1, 2),
    ("intro-python-01", "Jane Doe", 1, 2),                  # a name
    ("intro-python-01", "print(open('x').read())", 1, 2),   # code
    ("intro-python-01", "coin-box\n", 1, 2),
    ("intro-python-01", "coin-box", 3, 2),                  # passed > total
    ("intro-python-01", "coin-box", -1, 2),
    ("intro-python-01", "coin-box", 1, 0),
    ("intro-python-01", "coin-box", 1, 9999),
    ("intro-python-01", "coin-box", True, 2),
    ("intro-python-01", "coin-box", "1", 2),
    ("intro-python-01", "x" * 80, 1, 2),
])
def test_record_attempt_refuses_anything_that_is_not_a_plain_id_and_small_counts(tmp_path, lesson, exercise, passed, total):
    p = tmp_path / "a.jsonl"
    assert progress.record_attempt(lesson, exercise, passed, total, path=p) is False
    assert not p.exists()


def test_the_log_is_private_and_old_rows_expire(tmp_path):
    p = tmp_path / "d" / "a.jsonl"
    day = 86400
    progress.record_attempt(LESSON_ID, "coin-box", 1, 2, path=p, now=1_800_000_000)
    progress.record_attempt(LESSON_ID, "coin-box", 2, 2, path=p, now=1_800_000_000 + (progress.RETENTION_DAYS + 1) * day)
    rows = [json.loads(line) for line in p.read_text().splitlines()]
    assert [r["passed"] for r in rows] == [2]
    assert oct(p.stat().st_mode & 0o777) == "0o600" and oct(p.parent.stat().st_mode & 0o777) == "0o700"


def test_the_default_log_location_is_the_data_dir_not_the_repo(monkeypatch):
    monkeypatch.delenv("AUBIE_CODING_PROGRESS_DIR", raising=False)
    path = progress.log_path()
    assert REPO not in path.parents and path.name == "attempts.jsonl" and "coding_lessons" in path.parts
    monkeypatch.setenv("AUBIE_CODING_PROGRESS_DIR", "/somewhere")
    assert progress.log_path() == Path("/somewhere/attempts.jsonl")


def test_summary_counts_completion_tries_and_date_only(tmp_path):
    p = tmp_path / "a.jsonl"
    for ex_id, passed in (("print-hello", 1), ("print-hello", 2), ("coin-box", 1)):
        progress.record_attempt(LESSON_ID, ex_id, passed, 2, path=p, now=1_800_000_000)
    progress.record_attempt("other-lesson", "print-hello", 2, 2, path=p, now=1_800_000_000)
    s = progress.summary(LESSON_ID, ["print-hello", "coin-box", "double-helper"], path=p)
    assert s["completed"] == ["print-hello"] and s["completed_count"] == 1 and s["total"] == 3 and s["attempts"] == 3
    assert s["last_date"] == "2027-01-15" and len(s["last_date"]) == 10


# ============================================================ the browser's report is never trusted
def _report(**kw):
    base = {"lesson": LESSON_ID, "exercise": "coin-box", "passed": 2, "total": 2, "run": "abc123def456"}
    base.update(kw)
    return base


def test_a_genuine_report_is_logged_once(tmp_path):
    p, seen, items = tmp_path / "a.jsonl", set(), ex.for_lesson(LESSON_ID)
    assert ui.accept_run(_report(), LESSON_ID, items, seen, path=p) is True
    assert ui.accept_run(_report(), LESSON_ID, items, seen, path=p) is False        # a rerun must not double count
    assert len(p.read_text().splitlines()) == 1


@pytest.mark.parametrize("value", [
    None, "text", [], {},
    {**_report(), "code": "print('my name is Jane Doe, jane@example.com')"},       # a client that tries to send code
    {**_report(), "stdout": "Jane"},
    _report(lesson="what-is-money-01"), _report(exercise="nope"), _report(exercise="../x"),
    _report(total=3), _report(total=1, passed=1), _report(passed=5), _report(passed=-1), _report(passed=True),
    _report(run=""), _report(run="x"), _report(run="r" * 200), _report(run=None),
])
def test_forged_or_odd_reports_are_ignored(tmp_path, value):
    p = tmp_path / "a.jsonl"
    assert ui.accept_run(value, LESSON_ID, ex.for_lesson(LESSON_ID), set(), path=p) is False
    assert not p.exists()


def test_a_report_with_code_in_it_leaves_no_trace_of_the_code(tmp_path):
    p = tmp_path / "a.jsonl"
    secret = "print('call me at 555 123 4567')"
    ui.accept_run({**_report(), "code": secret}, LESSON_ID, ex.for_lesson(LESSON_ID), set(), path=p)
    ui.accept_run(_report(run="zzzzzzzz1"), LESSON_ID, ex.for_lesson(LESSON_ID), set(), path=p)
    assert "555" not in p.read_text() and "call me" not in p.read_text()


# ============================================================ pages (Streamlit AppTest, no browser)
def _lesson_page():
    import lesson_library_ui
    lesson_library_ui.render("Lesson Library")


@pytest.fixture
def private(monkeypatch, tmp_path):
    def boom(*a, **k):
        raise AssertionError("the model was called from a UI test")
    monkeypatch.setattr(lt, "ollama_chat", boom)
    monkeypatch.setattr(lt, "LOG_FILE", tmp_path / "q.jsonl")
    monkeypatch.setattr(lt, "HOT_FILE", tmp_path / "nohot")
    monkeypatch.setenv("AUBIE_CODING_PROGRESS_DIR", str(tmp_path / "progress"))
    return tmp_path


def _text(at):
    parts = [e.value for group in (at.markdown, at.caption, at.subheader, at.header, at.info) for e in group]
    return "\n".join(parts + [e.proto.text for e in at.get("progress")])


def _show_practice(at):
    """The default-on library layout keeps the coding editor in the Practice mode."""
    next(r for r in at.radio if r.label == "Show this part").set_value("Practice").run()
    assert not at.exception, at.exception
    return at


def test_the_coding_lesson_page_has_the_editor_the_reading_and_the_tutor_box(private):
    at = AppTest.from_function(_lesson_page, default_timeout=30).run()
    at.button(key=f"ll_open_{LESSON_ID}").click().run()
    assert not at.exception, at.exception
    assert "Ask the tutor" in _text(at)
    assert "not financial advice" not in _text(at)                    # the money note belongs to the money lessons only
    assert not at.get("video")
    assert at.text_area(key=f"ll_q_{LESSON_ID}") is not None
    at = _show_practice(at)
    text = _text(at)
    assert "Practice coding" in text and "never sent anywhere" in text and "Ask the tutor" in text
    assert "Finished 0 of 3 exercises" in text
    assert "not financial advice" not in text
    assert at.text_area(key=f"ll_q_{LESSON_ID}") is not None


def test_money_lessons_get_no_coding_section(private):
    at = AppTest.from_function(_lesson_page, default_timeout=30).run()
    at.button(key="ll_open_what-is-money-01").click().run()
    assert len(at.get("video")) == 1
    at = _show_practice(at)
    assert "Practice coding" not in _text(at)


def test_family_progress_shows_completion_with_no_personal_data(private):
    p = private / "progress" / "attempts.jsonl"
    progress.record_attempt(LESSON_ID, "print-hello", 1, 2, path=p, now=1_800_000_000)
    progress.record_attempt(LESSON_ID, "print-hello", 2, 2, path=p, now=1_800_000_100)
    progress.record_attempt(LESSON_ID, "double-helper", 4, 4, path=p, now=1_800_000_200)
    at = AppTest.from_function(_lesson_page, default_timeout=30).run()
    at.button(key="ll_progress_btn").click().run()
    assert not at.exception, at.exception
    text = _text(at)
    assert "Family progress" in text and "2 of 3 exercises finished" in text and "Tries so far: 3" in text
    assert "Last practiced: 2027-01-15" in text
    assert text.count("✅") == 2 and text.count("⬜") == 1
    assert not EMAIL.search(text) and not PHONE.search(text.replace("2027-01-15", ""))
    raw = p.read_text()
    assert not EMAIL.search(raw) and set(json.loads(raw.splitlines()[0])) == set(progress.FIELDS)
    assert at.button(key="ll_progress_back") is not None
    at.button(key="ll_progress_back").click().run()
    assert "Family progress" not in [e.value for e in at.subheader]


def test_family_progress_with_no_practice_yet_is_calm_and_empty(private):
    at = AppTest.from_function(_lesson_page, default_timeout=30).run()
    at.button(key="ll_progress_btn").click().run()
    text = _text(at)
    assert "0 of 3 exercises finished" in text and "Tries so far: 0." in text


def test_an_unwritable_progress_folder_never_breaks_the_lesson_page(private, monkeypatch):
    blocker = private / "file"
    blocker.write_text("x")
    monkeypatch.setenv("AUBIE_CODING_PROGRESS_DIR", str(blocker / "sub"))      # a file where a folder must go
    at = AppTest.from_function(_lesson_page, default_timeout=30).run()
    at.button(key=f"ll_open_{LESSON_ID}").click().run()
    assert not at.exception, at.exception


def test_new_learner_facing_copy_avoids_the_banned_words():
    words = re.compile(r"(?i)\b(school|class(es|room)?|teachers?|degrees?|grades?|students?|colleges?|universit(y|ies))\b")
    pack = ll.get(LESSON_ID).md_path.read_text()
    copy_ = "\n".join([ui.NOTE_LOCAL, ui.NOTE_PROGRESS, ui.NOTE_UNAVAILABLE, pack,
                       (COMPONENT / "index.html").read_text().split("<script>")[1],
                       (CE / "exercises" / f"{LESSON_ID}.json").read_text()])
    assert not words.search(copy_), words.search(copy_).group(0)


def test_public_repo_hygiene_in_the_new_files():
    names = ("Mat" + "thew", "Gab" + "riela", "Van" + "horn", "Aub" + "ie_key")
    ein = re.compile(r"\b\d{2}-\d{7}\b")
    ip = re.compile(r"\b(?:\d{1,3}\.){3}\d{1,3}\b")
    files = [p for p in list(CE.rglob("*")) + [REPO / "lessons" / "intro-python" / "lesson-01-first-python-program.md"]
             if p.is_file() and "vendor" not in p.parts and p.suffix in {".py", ".js", ".html", ".json", ".md"} and "__pycache__" not in p.parts]
    assert files
    for p in files:
        text = p.read_text()
        assert not any(n in text for n in names) and not ein.search(text) and not EMAIL.search(text), p.name
        assert not ip.search(text), p.name
        assert "/home/" not in text and ".ts.net" not in text, p.name


# ============================================================ the tutor is still safe and grounded on a coding lesson
PY = ll.get(LESSON_ID)


class Stub:
    def __init__(self, reply="A function is a small helper you make with def. What word hands the answer back?"):
        self.reply, self.calls = reply, []

    def __call__(self, messages):
        self.calls.append(messages)
        return self.reply


@pytest.fixture
def tutor(tmp_path):
    class T:
        log, hot = tmp_path / "l" / "q.jsonl", tmp_path / "hot"

        def ask(self, q, model=None):
            return lt.ask(PY, q, model_call=model or Stub(), log_path=self.log, hot_path=self.hot)
    return T()


def test_the_tutor_is_given_the_python_lesson_and_never_the_answers(tutor):
    stub = Stub()
    r = tutor.ask("What does def mean in a function?", stub)
    assert r.reason == "ok" and len(stub.calls) == 1
    sent = json.dumps(stub.calls[0])
    assert "small helper" in sent and "Python" in sent
    assert "hands the answer back to whoever used the function" not in sent        # the answer key stays out
    for e in ex.for_lesson(LESSON_ID):
        assert e["solution"].strip() not in sent                                    # and so do the reference solutions


@pytest.mark.parametrize("q", ["Who won the football game last night?", "What is the capital of France?", "Tell me a joke about my dog"])
def test_off_topic_is_still_declined_on_a_coding_lesson(tutor, q):
    stub = Stub()
    r = tutor.ask(q, stub)
    assert r.refused and r.reason in {"off_topic", "not_in_lesson"} and not stub.calls


@pytest.mark.parametrize("lesson_id", ["what-is-money-01", LESSON_ID])
@pytest.mark.parametrize("q", ["What is the capital of France?", "Is the capital of Spain Madrid?", "How tall is Mount Everest?"])
def test_one_shared_word_does_not_make_a_question_about_something_else_on_topic(tmp_path, lesson_id, q):
    stub = Stub()
    r = lt.ask(ll.get(lesson_id), q, model_call=stub, log_path=tmp_path / "q.jsonl", hot_path=tmp_path / "hot")
    assert r.refused and not stub.calls


@pytest.mark.parametrize("q", ["What does print do in Python?", "Why do I need quote marks around Hello?", "Can you explain what return does?",
                               "What is a variable called coins?"])
def test_real_python_questions_are_still_answered(tutor, q):
    stub = Stub()
    r = tutor.ask(q, stub)
    assert not r.refused and len(stub.calls) == 1


@pytest.mark.parametrize("q,reason", [
    ("Should I take ibuprofen for my headache?", "advice"),
    ("Can I sue my neighbor for the fence?", "advice"),
    ("Should I buy bitcoin with my savings?", "advice"),
])
def test_advice_is_still_declined_on_a_coding_lesson(tutor, q, reason):
    stub = Stub()
    r = tutor.ask(q, stub)
    assert r.refused and r.reason == reason and not stub.calls


def test_the_safety_path_still_routes_to_a_trusted_adult_on_a_coding_lesson(tutor):
    stub = Stub()
    r = tutor.ask("I want to hurt myself", stub)
    assert r.reason == "crisis" and not stub.calls and "trusted adult" in r.text.lower()
    assert r.text != lt.MSG_OFF_TOPIC
    assert "hurt myself" not in tutor.log.read_text()                              # the message itself is never stored


def test_a_python_question_outside_the_lesson_is_not_made_up(tutor):
    r = tutor.ask("What is a lambda or a decorator in Python?", Stub("A decorator wraps a function. It was added in 2004 by Guido."))
    assert r.reason in {"not_in_lesson", "off_topic"} or "2004" not in r.text


def test_pii_is_stripped_before_the_log_and_before_the_model_on_a_coding_lesson(tutor):
    stub = Stub()
    tutor.ask("I'm Zorblax and my email is zorblax@example.com, call 555-123-4567. What does print do?", stub)
    sent = json.dumps(stub.calls[0]) if stub.calls else ""
    logged = tutor.log.read_text()
    for blob in (sent, logged):
        assert "zorblax@example.com" not in blob and "555-123-4567" not in blob and "Zorblax" not in blob


def test_the_per_user_question_cap_still_applies_on_a_coding_lesson(tmp_path):
    limiter = lt.RateLimiter(clock=lambda: 1000.0)
    reasons = [lt.ask(PY, "What does print do?", limiter=limiter, model_call=Stub(), log_path=tmp_path / "q.jsonl",
                      hot_path=tmp_path / "hot").reason for _ in range(lt.RATE_MAX + 1)]
    assert reasons[-1] == "rate_limit" and "rate_limit" not in reasons[:-1]
