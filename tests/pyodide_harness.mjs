// Test helper: runs cases through the REAL vendored Pyodide + runner.py (the same files the browser uses).
// stdin: JSON [{code, tests}]   stdout: JSON [result-object]
import { loadPyodide } from "../coding_editor/component/vendor/pyodide/pyodide.mjs";
import { readFileSync } from "node:fs";
import { fileURLToPath } from "node:url";
import path from "node:path";

const here = path.dirname(fileURLToPath(import.meta.url));
const comp = path.join(here, "..", "coding_editor", "component");
const cases = JSON.parse(readFileSync(0, "utf8"));
const py = await loadPyodide({ indexURL: path.join(comp, "vendor", "pyodide") + "/" });
py.FS.writeFile("/runner.py", readFileSync(path.join(comp, "runner.py"), "utf8"));
py.runPython("import sys\nsys.path.insert(0, '/')\nimport runner");
const out = [];
for (const c of cases) {
  py.globals.set("_code", c.code);
  py.globals.set("_tests", JSON.stringify(c.tests));
  out.push(JSON.parse(py.runPython("runner.run_exercise(_code, _tests)")));
}
process.stdout.write(JSON.stringify(out));
