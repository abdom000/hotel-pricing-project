"""tests/TRACEABILITY.md must quote the documents exactly and name only tests that exist."""

import re

from support import PROJECT

DOCUMENTS = ["04-functional-requirements", "05-non-functional-requirements", "06-domain-model"]


def test_the_table_of_tests_is_true():
    described = "\n".join((PROJECT / "docs" / f"{name}.md").read_text() for name in DOCUMENTS)
    plan = (PROJECT / "plans" / "price-calendar.md").read_text()
    table = (PROJECT / "tests" / "TRACEABILITY.md").read_text()
    row = r"^\| (\w+-\d+) \| (.+) \| (.+) \| (.+) \| (NOT WRITTEN|FAILING|PASSING) \|$"
    found = re.findall(row, table, re.MULTILINE)
    covered = re.findall(r"^\*\*Covers:\*\*.*$", plan, re.MULTILINE)
    assert {name for name, *_ in found} == set(re.findall(r"\w+-\d+", " ".join(covered)))
    for requirement, criterion, files, names, _ in found:
        beginning = rf"^(?:\| |\d\. \*\*){requirement}\b.*"
        assert criterion in re.search(beginning, described, re.MULTILINE)[0]
        for file, name in zip(files.split("<br>"), names.split("<br>"), strict=True):
            assert name in (PROJECT / "tests" / file).read_text(), f"{file} has no test {name}"
