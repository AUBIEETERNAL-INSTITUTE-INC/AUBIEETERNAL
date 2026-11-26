# Vendored third-party files (served by the portal itself; nothing is loaded from the internet at run time)

| Component | Version | License | Source (build time only) | Pinned archive SHA |
|---|---|---|---|---|
| Pyodide (core only: Python 3.14 in WebAssembly) | 314.0.7 | MPL-2.0 | github.com/pyodide/pyodide releases, `pyodide-core-314.0.7.tar.bz2` | sha256 2abdcc2e35208af406e07724cffa85bc582ced97e9028383ecf5462541393f95 (equals GitHub's published asset digest) |
| CodeMirror 5 (editor + Python mode) | 5.65.21 | MIT (see codemirror/LICENSE) | npm `codemirror@5.65.21` | sha512 matches the npm registry integrity value |

Only the files listed in SHA256SUMS are vendored. `tests/test_coding_editor_vendor.py` fails if any file differs from SHA256SUMS or if a file in this folder is not listed.
Pyodide's MPL-2.0 applies to the Pyodide files themselves; the Institute's own code in this repository is unaffected. To update: download the new release, verify its published digest, replace the files, regenerate SHA256SUMS, and update this table.
