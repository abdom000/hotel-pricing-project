"""The modules of the server are built as docs/09, "Modules", describes them."""

import ast
import re

import pytest
from sqlalchemy import inspect

from hotel_pricing import access, demand, events, pricing
from hotel_pricing.database import Table
from support import PROJECT, new_database

pytestmark = pytest.mark.phase(2)

MODULES = {"Access": access, "Events": events, "Demand": demand, "Pricing": pricing}


def described_modules():
    """Name, tables and allowed modules of every row in the table of docs/09."""
    text = (PROJECT / "docs" / "09-architecture.md").read_text()
    rows = re.findall(r"^\| (\w+) \| [^|]+ \| (`[^|]+) \| ([^|]+) \| [^|]+ \|$", text, re.MULTILINE)
    return {
        name: (set(re.findall(r"`(\w+)`", tables)), set(re.findall(r"[A-Z]\w+", may_use)))
        for name, tables, may_use in rows
    }


def test_every_module_is_described():
    assert described_modules().keys() == MODULES.keys()


@pytest.mark.parametrize("name", MODULES)
def test_a_module_owns_only_its_tables(name):
    """Tables without a class belong to parts that are not built yet."""
    tables, _ = described_modules()[name]
    here = {
        value.__tablename__
        for value in vars(MODULES[name]).values()
        if isinstance(value, type) and issubclass(value, Table) and value is not Table
        if value.__module__ == MODULES[name].__name__
    }
    assert here <= tables


@pytest.mark.parametrize("name", MODULES)
def test_a_module_uses_only_the_modules_that_are_allowed(name):
    """docs/09: "No two modules use each other." """
    _, allowed = described_modules()[name]
    code = ast.parse((PROJECT / "server" / "hotel_pricing" / f"{name.lower()}.py").read_text())
    imported = set()
    for node in ast.walk(code):
        if isinstance(node, ast.ImportFrom):
            imported |= {node.module, *(f"{node.module}.{alias.name}" for alias in node.names)}
        if isinstance(node, ast.Import):
            imported |= {alias.name for alias in node.names}
    others = MODULES.keys() - {name}
    assert {other for other in others if f"hotel_pricing.{other.lower()}" in imported} <= allowed


def test_the_classes_have_the_columns_of_their_tables(tmp_path):
    """A forgotten column would be noticed only much later, when its values are missing."""
    tables = inspect(new_database(tmp_path))
    for table in Table.metadata.tables.values():
        real = {
            column["name"]: (column["nullable"], bool(column["primary_key"]))
            for column in tables.get_columns(table.name)
        }
        assert {c.name: (c.nullable, c.primary_key) for c in table.columns} == real, table.name
