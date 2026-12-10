# SPDX Export Tool

![tests](https://github.com/bibekbrg/spdx-export-tool/actions/workflows/ci.yml/badge.svg)

Converts compliance scan records (**JSON** or **CSV**) into a validated **SPDX 2.3 JSON** SBOM. It checks the output against the official SPDX schema, lists every gap in a report, and **never makes up missing values**.

**Live:** https://spdx-export-tool.onrender.com · Built for an Open Source Developer OJT (Project G370).

| PRD metric | Target | Result |
|---|---|---|
| SPDX 2.3 schema conformance | 100% | 100% (also 0 errors from `spdx-tools`) |
| Test coverage | ≥ 85% | 90% (87 tests) |
| 1,000 files + 50 packages | < 3.0 s | ~0.15 s |
| Fabricated values | 0 | 0 |

## Contents

[Quick start](#quick-start) · [Usage](#usage) · [Input format](#input-format) · [Field mapping](#field-mapping) · [Missing data](#missing-data) · [How it works](#how-it-works) · [Testing](#testing) · [Deployment](#deployment) · [Limitations](#limitations) · [License](#license)

## Quick start

Needs Python 3.10+.

```bash
git clone https://github.com/bibekbrg/spdx-export-tool.git
cd spdx-export-tool
python -m venv .venv
.venv\Scripts\activate            # Linux/macOS: source .venv/bin/activate
pip install -r requirements.txt
pip install -e .
```

This installs three commands: `spdx-export`, `spdx-export-web` and `spdx-export-benchmark`.

**Windows shortcuts:**
- **`web.bat`** opens the web page at http://127.0.0.1:8000. Drop in a scan or click a sample to see the result, package tree, relationships, gap report and SPDX JSON, then download the file. It also runs a 1,000-file speed test.
- **`demo.bat`** runs 5 cases in the terminal: valid JSON, the same data as CSV, missing fields, a broken scan and the speed test.

## Usage

```bash
spdx-export --input samples/valid_scan.json --output bom.spdx.json
```

```
SPDX Export Tool 0.1.0
  Input   : samples/valid_scan.json
  Read    : 3 packages, 5 files, 2 relationships
  Schema  : valid against official SPDX 2.3 schema
  Gaps    : 0 errors, 0 warnings, 0 info
  Output  : bom.spdx.json
  Result  : SUCCESS
```

| Option | Meaning |
|---|---|
| `-i`, `--input` | Scan file, `.json` or `.csv` |
| `-o`, `--output` | Where to write the SPDX JSON |
| `--created` | Fixed creation time `YYYY-MM-DDThh:mm:ssZ`, for byte-identical output on every run |
| `--creator` | Adds `Person: <name>` to the creators |
| `--namespace-base` | Base URL for `documentNamespace` (default `https://spdx.org/spdxdocs`) |
| `--gap-report FILE` | Also save the gap report as a text file |
| `-q`, `--quiet` | Print only the summary (errors are always shown) |

**Exit codes:** `0` success (warnings allowed) · `1` input errors · `2` failed the schema check · `3` wrong usage or unreadable input. No file is written for 1, 2 or 3, so a release pipeline can stop on a bad SBOM.

**Gap report:** one line per problem: severity, where, field, message.

```
WARNING  packages[1]      supplier           missing: written as NOASSERTION
INFO     packages[1]      version            missing: versionInfo omitted
ERROR    files[0]         sha1               missing: SPDX 2.3 requires a SHA1 for every file; never invented
```

**From Python:**

```python
from spdx_export.pipeline import convert
from spdx_export.serializer import write_json
from spdx_export.validator import validate

doc, gaps = convert("samples/valid_scan.json", created="2026-01-01T00:00:00Z")
if doc is not None and not validate(doc):
    write_json(doc, "bom.spdx.json")
```

**Web page:** `spdx-export-web` (or `--port 8010` if 8000 is busy). It listens only on your own computer, and uploads are limited to 20 MB. Run locally, files stay on your computer. On a hosted copy, files are sent to that server to be converted, and the temporary copy is deleted afterwards. Web downloads record the current time; for identical files, use the command line with `--created`.

## Input format

Examples are in [`samples/`](samples/README.md). JSON and CSV carry the same information.

**JSON:** one object with `document_name` (optional), `packages`, `files` and `relationships` (optional).

| Record | Field | Required | Notes |
|---|---|---|---|
| package | `id` | **yes** | Unique in the file; files and relationships point to it |
| package | `name` | **yes** | |
| package | `version`, `supplier`, `origin`, `declared_license`, `concluded_license`, `copyright` | no | `origin` = download location |
| file | `package_id` | **yes** | Must match a package `id`. Each file automatically becomes `package CONTAINS file` |
| file | `path` | **yes** | Relative to the package root |
| file | `sha1` | **yes** | 40 hex characters |
| file | `found_license`, `concluded_license`, `copyright` | no | |
| relationship | `from`, `type`, `to` | **yes** | Package `id`s; `type` is `DEPENDS_ON` or `CONTAINS` |

**CSV:** one row per file, with package details repeated on each of its rows. The first row is the header; the file is UTF-8 (a BOM from Excel is fine). Columns: `package_id`, `package_name`, `version`, `supplier`, `origin`, `declared_license`, `concluded_license`, `package_copyright`, `file_path`, `sha1`, `found_license`, `file_concluded_license`, `file_copyright`, `depends_on` (package IDs separated by `;`). Only `package_id` and `package_name` must exist; a package with no files has an empty `file_path` and `sha1`.

**Special values:** empty or missing = unknown (see [Missing data](#missing-data)). `NONE` = checked, there is none. `NOASSERTION` = not checked or can't say. Both are passed through as given.

## Field mapping

Every output value comes from the input or from a fixed rule. Nothing is guessed.

| SPDX field | From | Rule |
|---|---|---|
| `spdxVersion`, `dataLicense`, `SPDXID` | constant | `SPDX-2.3`, `CC0-1.0`, `SPDXRef-DOCUMENT` |
| `name` | `document_name` | Input file name if missing |
| `documentNamespace` | generated | `<namespace-base>/<name>-<first 12 chars of SHA-256 of the input file>` |
| `creationInfo` | generated | `--created` or the current UTC time; creators `Tool: spdx-export-<version>` (+ `Person:` from `--creator`) |
| Package `SPDXID` | `id`, `name`, `version` | `SPDXRef-Package-<name>-<version>-<6-char hash of id>` |
| `versionInfo` | `version` | Left out if missing |
| `supplier` | `supplier` | `Organization: <supplier>` |
| `downloadLocation` | `origin` | |
| `licenseDeclared`, `licenseConcluded`, `copyrightText` | same-named input fields | |
| `filesAnalyzed`, `packageVerificationCode` | file SHA1s | `true` if the package has files; code = SHA1 of the package's sorted file SHA1s |
| File `SPDXID` | `package_id`, `path` | `SPDXRef-File-<path>-<6-char hash of package_id + path>` |
| `fileName` | `path` | Forward slashes, prefixed with `./` |
| `checksums` | `sha1` | `SHA1`, lower case |
| `licenseInfoInFiles` | `found_license` | |
| `DESCRIBES` | generated | Document → every package that no other package depends on or contains |
| `CONTAINS`, `DEPENDS_ON` | input | Package → file (automatic), and package → package from `relationships` / `depends_on` |

Output is deterministic: packages and files are sorted by SPDXID, relationships by (from, type, to), and JSON keys are sorted with a 2-space indent.

## Missing data

| Situation | Result | Example |
|---|---|---|
| SPDX allows "unknown" | Written as `NOASSERTION`, **warning** | `supplier`, `origin`, licenses, copyright |
| Field is optional | Left out, **info** | `version` |
| Field is required | Record rejected, **error**, no file written | Package `id` or `name`; file `package_id`, `path` or `sha1` |

`NONE` is never used to fill a gap. Other errors: a SHA1 that isn't 40 hex characters, a duplicate package `id` (both rejected), a relationship to an unknown `id`, an unknown relationship type, a package relating to itself, the same file listed twice with different SHA1s, and a `CONTAINS` loop. A `DEPENDS_ON` loop is a warning, because it happens in real projects. A duplicate relationship, or the same file listed twice with the same SHA1, is merged as info.

## How it works

```mermaid
flowchart LR
    A[Scan file<br/>JSON / CSV] --> B[Read + check<br/>adapters.py]
    B --> C[Model objects<br/>model.py]
    C --> D[SPDXIDs<br/>spdxid.py]
    D --> E[Map to SPDX 2.3<br/>mapper.py]
    E --> F{Schema check<br/>validator.py}
    F -- valid --> G[bom.spdx.json + gap report<br/>exit 0]
    F -- invalid --> H[Errors listed<br/>no file]
```

```
src/spdx_export/
  adapters.py    read JSON/CSV, reject bad records, find loops (DFS)
  model.py       dataclasses: Package, File, Relationship, Diagnostic, ScanData
  spdxid.py      deterministic SPDXRef-... IDs
  mapper.py      build the SPDX 2.3 document, apply the missing-data rules
  validator.py   check against the official SPDX 2.3 JSON schema (schemas/)
  serializer.py  write stable, pretty UTF-8 JSON
  pipeline.py    the steps in order, for use from Python
  cli.py         the spdx-export command
  web.py         web page server (spdx-export-web); page in webui/
  benchmark.py   speed test (spdx-export-benchmark)
tests/           pytest tests
samples/         sample scans and the expected output
demo.bat, web.bat
```

There is no database: the tool reads one file, works in memory and writes one file. **Stack:** Python 3.10+, jsonschema, pytest, coverage.py, GitHub Actions; the web page is plain HTML, CSS and JavaScript.

## Testing

```bash
pip install -r requirements-dev.txt       # test tools, including spdx-tools
python -m pytest
python -m coverage run --source=src -m pytest && python -m coverage report
spdx-export-benchmark                     # 1,000 files + 50 packages, time per step
```

GitHub Actions runs every test on Python 3.10 and 3.12 on each push, fails below 85% coverage, and checks a generated file with `pyspdxtools`. The tests cover each module, the command and every exit code, the web page over real HTTP, byte-for-byte output against [`samples/expected/valid_scan.spdx.json`](samples/expected/valid_scan.spdx.json), speed, and edge cases: Excel BOM files, header case and spaces, empty files, wrong types, Unicode, numeric versions, packages without files, duplicates and loops.

`spdx-tools`, the official SPDX Python library, checks meaning as well as shape. For example, it catches a relationship to an element that doesn't exist, which the JSON schema allows. **Known limits:** the export itself runs only the JSON schema check, so an invalid download location (such as `my laptop`) or a license that isn't on the SPDX License List passes the export but is reported by `spdx-tools`.

## Deployment

The live site runs on Render's free plan from [`render.yaml`](render.yaml): it installs with `pip install -r requirements.txt && pip install -e .` and starts `python -m spdx_export.web --host 0.0.0.0 --no-browser`, which reads the port from `$PORT`. The free server sleeps when idle, so the first visit can take about a minute.

## Limitations

- Output is SPDX 2.3 JSON only. Tag:Value and SPDX 3.0 are possible future work.
- Licenses are copied as given. Checking them against the SPDX License List, and handling custom `LicenseRef-` licenses, depends on the mentor's decision.
- The tool documents what the scan says. It does not give legal approval of license compliance.

## License

[MIT](LICENSE) © 2026 Bibek Roy. Issues and pull requests are welcome at https://github.com/bibekbrg/spdx-export-tool/issues.
