"""Exercise runner. It runs INSIDE the learner's browser (Pyodide, Python compiled to WebAssembly).

It is shipped to the browser as a static file and is never imported or executed by the portal's server code.
Pure standard library, so the very same file can also be checked in CI against the authors' reference solutions.

run_exercise(code, tests_json) -> JSON string:
  {"ok": bool, "error": str|None, "stdout": str, "passed": n, "total": m,
   "results": [{"id", "passed", "feedback", "got"}]}

Test kinds (data, written by the exercise author, never by the learner):
  stdout        the program's printed output equals `expect` (compared line by line, trailing spaces ignored)
  stdout_lines  the program printed exactly `expect` non-empty lines
  call          evaluate the expression `call` in the learner's namespace and compare to `expect` (JSON)

Safety inside the sandbox: output is capped, a line-event budget stops endless loops (the browser also terminates
the worker if a loop ignores it), the stop signal is a BaseException so `except Exception` cannot swallow it, and
sys.stdout / sys.settrace are always restored.
"""

import json
import sys

VERSION = 1
STEP_LIMIT = 400_000          # traced line events per run of the learner's code, and again per test expression
OUT_LIMIT = 4_000             # characters of printed output kept
GOT_LIMIT = 80                # characters of a returned value shown back to the learner


class _Stop(BaseException):
    """Raised by our own limits. A BaseException on purpose: `except Exception:` in student code won't catch it."""


class _Capture:
    def __init__(self, limit):
        self.parts, self.size, self.limit = [], 0, limit

    def write(self, text):
        text = str(text)
        self.size += len(text)
        if self.size > self.limit:
            raise _Stop("output")
        self.parts.append(text)
        return len(text)

    def flush(self):
        pass

    def getvalue(self):
        return "".join(self.parts)


def _tracer_factory(limit):
    count = [0]

    def tracer(frame, event, arg):
        count[0] += 1
        if count[0] > limit:
            raise _Stop("steps")
        return tracer
    return tracer


def _no_input(*args, **kwargs):
    raise RuntimeError("input() is not available in these exercises")


def _norm_out(text):
    return "\n".join(line.rstrip() for line in str(text).strip().splitlines())


def _same(a, b):
    """JSON-style equality: bool is not int, tuples count as lists, floats compare with a small tolerance."""
    if isinstance(a, bool) or isinstance(b, bool):
        return isinstance(a, bool) and isinstance(b, bool) and a == b
    if isinstance(a, (list, tuple)) and isinstance(b, (list, tuple)):
        return len(a) == len(b) and all(_same(x, y) for x, y in zip(a, b))
    if isinstance(a, dict) and isinstance(b, dict):
        return a.keys() == b.keys() and all(_same(a[k], b[k]) for k in a)
    if isinstance(a, (int, float)) and isinstance(b, (int, float)):
        return abs(a - b) <= 1e-9 * max(1.0, abs(a), abs(b))
    return type(a) is type(b) and a == b


def _short(value):
    text = repr(value)
    return text if len(text) <= GOT_LIMIT else text[: GOT_LIMIT - 1] + "…"


def _friendly(exc):
    """A short, kind description of an exception raised by the learner's code."""
    if isinstance(exc, _Stop):
        if exc.args and exc.args[0] == "output":
            return "Your program printed far too much. Look for a loop that prints forever."
        return "Your code ran for too long. Look for a loop that never ends."
    if isinstance(exc, NameError):
        name = getattr(exc, "name", None)
        return f"We could not find a name '{name}'. Check the spelling and that you made it." if name else "A name was not found. Check the spelling."
    if isinstance(exc, TypeError):
        return "Python says: " + str(exc)[:100]
    if isinstance(exc, ZeroDivisionError):
        return "Your code divided by zero."
    return f"Your code stopped with {type(exc).__name__}: {str(exc)[:90]}"


def _line_of(exc):
    tb = exc.__traceback__
    line = None
    while tb is not None:
        if tb.tb_frame.f_code.co_filename == "<your code>":
            line = tb.tb_lineno
        tb = tb.tb_next
    return line


def _evaluate(expression, namespace, limit):
    """Evaluate one author-written test expression in the learner's namespace, under the step budget."""
    code = compile(expression, "<test>", "eval")
    sys.settrace(_tracer_factory(limit))
    try:
        return eval(code, namespace)
    finally:
        sys.settrace(None)


def run_exercise(code, tests_json):
    tests = json.loads(tests_json)
    out = {"ok": False, "error": None, "stdout": "", "passed": 0, "total": len(tests), "results": []}
    namespace = {"__name__": "__main__", "input": _no_input}
    real_stdout = sys.stdout
    capture = _Capture(OUT_LIMIT * 4)
    exec_error = None
    try:
        try:
            compiled = compile(code, "<your code>", "exec")
        except SyntaxError as exc:
            out["error"] = f"Python could not read your code. Problem on line {exc.lineno}: {exc.msg}."
            out["results"] = [{"id": t["id"], "passed": False, "feedback": "Fix the problem above, then press Run again.", "got": None} for t in tests]
            return json.dumps(out)
        sys.stdout = capture
        sys.settrace(_tracer_factory(STEP_LIMIT))
        try:
            exec(compiled, namespace)
        except BaseException as exc:                                   # the learner's code failed part-way
            exec_error = exc
        finally:
            sys.settrace(None)
        printed = capture.getvalue()
        if exec_error is not None:
            line = _line_of(exec_error)
            out["error"] = _friendly(exec_error) + (f" (line {line})" if line else "")
        for test in tests:
            result = {"id": test["id"], "passed": False, "feedback": None, "got": None}
            kind = test.get("kind")
            try:
                if kind == "stdout":
                    ok = exec_error is None and _norm_out(printed) == _norm_out(test["expect"])
                    result["got"] = None if ok else _short(_norm_out(printed))
                elif kind == "stdout_lines":
                    lines = [ln for ln in printed.splitlines() if ln.strip()]
                    ok = exec_error is None and len(lines) == test["expect"]
                    result["got"] = None if ok else f"{len(lines)} line(s) printed"
                elif kind == "call":
                    sys.stdout = _Capture(OUT_LIMIT)                    # prints made by the function under test are discarded
                    try:
                        value = _evaluate(test["call"], namespace, STEP_LIMIT)
                    finally:
                        sys.stdout = capture
                    ok = _same(value, test["expect"])
                    result["got"] = None if ok else _short(value)
                else:
                    ok, result["got"] = False, "unknown test kind"
            except BaseException as exc:                               # an error inside the learner's function
                ok, result["got"] = False, None
                result["feedback"] = _friendly(exc)
            result["passed"] = bool(ok)
            if not ok and result["feedback"] is None:
                result["feedback"] = test.get("feedback") or "Not quite yet. Read the prompt again and try a small change."
            elif not ok:
                result["feedback"] += " " + (test.get("feedback") or "")
                result["feedback"] = result["feedback"].strip()
            out["results"].append(result)
        out["passed"] = sum(1 for r in out["results"] if r["passed"])
        out["ok"] = out["passed"] == out["total"] and out["total"] > 0
        out["stdout"] = printed[:OUT_LIMIT]
        return json.dumps(out)
    finally:
        sys.stdout = real_stdout
        sys.settrace(None)
