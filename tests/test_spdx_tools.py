"""Second opinion: check our output with spdx-tools, the official SPDX Python library.

The JSON schema only checks the shape of the document. spdx-tools also checks
its meaning, for example that every relationship points to something that exists.
Needs: pip install -r requirements-dev.txt
"""

import json

import pytest

from conftest import FIXED_TIME
from spdx_export.benchmark import make_scan
from spdx_export.pipeline import convert
from spdx_export.serializer import write_json
from spdx_export.validator import validate

pytest.importorskip("spdx_tools", reason="needs requirements-dev.txt")
from spdx_tools.spdx.parser.parse_anything import parse_file  # noqa: E402
from spdx_tools.spdx.validation.document_validator import validate_full_spdx_document  # noqa: E402


def check(doc, tmp_path):
    """Write the document, read it back with spdx-tools, return it and any errors."""
    out = tmp_path / "bom.spdx.json"
    write_json(doc, out)
    parsed = parse_file(str(out))
    return parsed, [m.validation_message for m in validate_full_spdx_document(parsed)]


@pytest.mark.parametrize("name", ["valid_scan.json", "valid_scan.csv", "missing_fields_scan.json"])
def test_samples_pass_spdx_tools(samples, tmp_path, name):
    doc, _ = convert(samples / name, created=FIXED_TIME)
    parsed, errors = check(doc, tmp_path)
    assert errors == []
    # nothing was lost when another tool read the file
    assert len(parsed.packages) == len(doc["packages"])
    assert len(parsed.files) == len(doc["files"])
    assert len(parsed.relationships) == len(doc["relationships"])


def test_larger_scan_passes_spdx_tools(tmp_path):
    scan = tmp_path / "scan.json"
    scan.write_text(json.dumps(make_scan(5, 4)), encoding="utf-8")
    doc, _ = convert(scan, created=FIXED_TIME)
    parsed, errors = check(doc, tmp_path)
    assert errors == []
    assert (len(parsed.packages), len(parsed.files)) == (5, 20)


def test_spdx_tools_catches_broken_link_the_schema_misses(samples, tmp_path):
    doc, _ = convert(samples / "valid_scan.json", created=FIXED_TIME)
    doc["relationships"][0]["relatedSpdxElement"] = "SPDXRef-Package-does-not-exist"
    assert validate(doc) == []  # the shape is still correct
    _, errors = check(doc, tmp_path)
    assert any("SPDXRef-Package-does-not-exist" in e for e in errors)
