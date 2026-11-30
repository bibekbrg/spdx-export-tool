# Testing & Verification

## How to run

```bash
pip install -r requirements-dev.txt                           # test tools, including spdx-tools
python -m pytest                                              # all tests
python -m coverage run --source=src -m pytest && python -m coverage report
spdx-export-benchmark                                         # speed test
```

Tests also run automatically on every push with GitHub Actions on Python 3.10 and 3.12. The build fails if coverage drops below 85%.

## Results

| Metric (from the PRD) | Target | Result |
|---|---|---|
| Official SPDX 2.3 schema conformance | 100% | **100%**: every generated document passes |
| Outside check with spdx-tools | 0 errors | **0 errors** on all 3 samples that convert and a 5-package, 20-file scan |
| Test coverage | ≥ 85% | **90%** (87 tests) |
| Speed: 1,000 files + 50 packages | < 3.0 s | **~0.15 s** (JSON and CSV) |
| Fabricated licenses, hashes, links | 0 | **0**: missing values become NOASSERTION or errors |
| Deterministic output | same input → same output | **Yes**: byte-for-byte check against `samples/expected/valid_scan.spdx.json` |

## What is tested

| Test file | Covers |
|---|---|
| `test_adapters.py` | Reading JSON and CSV, CSV = JSON, every kind of broken record, path cleaning |
| `test_spdxid.py` | IDs are repeatable, unique, and use only SPDX-allowed characters |
| `test_mapper.py` | Header, packages, files, verification code, relationships, NOASSERTION policy |
| `test_serializer.py` | Deterministic output, sorted keys, Unicode, exact match with the expected file |
| `test_validator.py` | Generated documents pass the official schema; broken documents are caught |
| `test_spdx_tools.py` | The official SPDX Python library reads our files with 0 errors, and catches a broken link the JSON schema misses |
| `test_cli.py` | The `spdx-export` command: success, warnings, all exit codes, gap report file |
| `test_edge_cases.py` | BOM files from Excel, header case/spaces, empty files, wrong types, whitespace values, numeric versions, Unicode names, packages without files, duplicates, circular relationships |
| `test_performance.py` | 1,000 files from JSON and CSV under 3 seconds |
| `test_web.py` | Web preview over real HTTP: page, samples, upload, wrong type, too-large file, speed test, no resources from other sites, upload wording, keyboard and screen-reader markup, templates, example matches real output |

## Outside check with spdx-tools

The JSON schema checks the shape of the file. `spdx-tools` also checks its meaning, such as whether every relationship points to something that exists. GitHub Actions runs these tests and checks a generated file. To check a file yourself:

```bash
spdx-export -i samples/valid_scan.json -o bom.spdx.json
pyspdxtools -i bom.spdx.json      # no output and exit code 0 means valid
```

**Known limits:** the export itself only runs the JSON schema check, and copies these values from the scan as they are. They pass the schema, but `spdx-tools` reports them:
- a download location (`origin`) that isn't a valid SPDX download location, such as `my laptop`
- a license that isn't on the SPDX License List, including a custom `LicenseRef-` with no license text in the file

## Edge cases handled

| Case | Behaviour |
|---|---|
| File saved with a BOM (Excel, Notepad) | Read normally |
| CSV header with different case/spaces | Accepted |
| CSV missing `package_id`/`package_name` columns | ERROR, names the missing columns |
| Empty file / header only / `{}` | ERROR "no valid packages found" |
| `packages` is not a list | ERROR |
| Value is only spaces | Treated as missing |
| Version written as a number (`2.5`) | Converted to text `"2.5"` |
| Unicode names, paths and copyright | Kept as is, output still valid |
| Package with no files | `filesAnalyzed: false`, no verification code |
| Same file listed twice, same SHA1 | Merged (INFO) |
| Same file listed twice, different SHA1 | ERROR |
| Same path in two different packages | Allowed, different SPDXIDs |
| Duplicate relationship | Ignored (INFO) |
| Lower-case relationship type | Accepted |
| `CONTAINS` loop (A contains B contains A) | ERROR, impossible in reality |
| `DEPENDS_ON` loop (A → B → C → A) | WARNING, exported, all packages described |
| Package relating to itself | ERROR |

## Sample fixtures

See [samples/README.md](../samples/README.md): a valid scan (JSON and CSV), a scan with missing fields, and a broken scan that triggers every error type.
