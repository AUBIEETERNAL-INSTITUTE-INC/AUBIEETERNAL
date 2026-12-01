// Runs the learner's Python inside a Web Worker (Pyodide = Python compiled to WebAssembly) in the learner's own browser.
// Everything is loaded from this same folder; nothing is fetched from the internet. Nothing is sent to the server.
import { loadPyodide } from "./vendor/pyodide/pyodide.mjs";

let ready = null;

async function init() {
  const pyodide = await loadPyodide({ indexURL: new URL("./vendor/pyodide/", self.location.href).href });
  const source = await (await fetch(new URL("./runner.py", self.location.href))).text();
  pyodide.FS.writeFile("/runner.py", source);
  pyodide.runPython("import sys\nsys.path.insert(0, '/')\nimport runner");
  return pyodide;
}

self.onmessage = async (event) => {
  const { id, type, code, tests } = event.data;
  try {
    ready = ready || init();
    const pyodide = await ready;
    if (type === "warm") { self.postMessage({ id, ok: true, warm: true }); return; }
    pyodide.globals.set("_code", String(code));
    pyodide.globals.set("_tests", JSON.stringify(tests));
    const out = pyodide.runPython("runner.run_exercise(_code, _tests)");
    self.postMessage({ id, ok: true, result: JSON.parse(out) });
  } catch (err) {
    self.postMessage({ id, ok: false, error: String((err && err.message) || err).slice(0, 300) });
  }
};
