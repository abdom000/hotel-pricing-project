"""Phase 1: NFR-3: "... the application refuses to start and names the missing variable when a
required setting is absent." The settings and commands are described in docs/11, "Commands".
"""

import pytest

from hotel_pricing.database import open_database
from support import PROJECT, command, free_port, rows, running_server

pytestmark = pytest.mark.phase(1)

NAMES = ["DATABASE_PATH", "PUBLIC_ADDRESS"]


def complete(folder):
    return {"DATABASE_PATH": f"{folder}/hotel.db", "PUBLIC_ADDRESS": "https://hotel.example"}


def assert_stopped(result, *names):
    """The command names exactly these settings, and nobody has to read a traceback."""
    assert result.returncode != 0
    assert [name for name in NAMES if name in result.stderr] == list(names)
    assert "Traceback" not in result.stderr


@pytest.mark.parametrize("value", [None, "", "  "], ids=["absent", "empty", "only spaces"])
@pytest.mark.parametrize("missing", NAMES)
@pytest.mark.parametrize("name", ["serve", "migrate"])
def test_a_command_names_the_missing_setting_and_stops(tmp_path, name, missing, value):
    settings = complete(tmp_path) | {missing: value}
    settings = {key: text for key, text in settings.items() if text is not None}
    assert_stopped(command(name, folder=tmp_path, **settings), missing)


def test_all_missing_settings_are_named_at_once(tmp_path):
    assert_stopped(command("serve", folder=tmp_path), *NAMES)


@pytest.mark.parametrize(
    "address",
    [
        "hotel.example",
        "ftp://hotel.example",
        "https://",
        "https://hotel.example/",
        "https://hotel.example/calendar",
        "https://hotel.example?x=1",
        "https://anna@hotel.example",
        "https://Hotel.example",
        "https://hotel.example:443",
        "http://hotel.example",
        "http://localhost.example",
    ],
)
def test_an_address_that_no_browser_would_send_is_refused(tmp_path, address):
    """With a wrong address the server would refuse every sign-in (ADR-011). Only this computer may
    use http, because the cookie needs HTTPS everywhere else.
    """
    settings = complete(tmp_path) | {"PUBLIC_ADDRESS": address}
    assert_stopped(command("serve", folder=tmp_path, **settings), "PUBLIC_ADDRESS")


@pytest.mark.parametrize(
    "address",
    ["https://hotel.example:08443", "https://hotel.example:100000", "http://localhost:08000"],
)
def test_a_port_that_no_browser_would_write_is_refused(tmp_path, address):
    """docs/11, "Commands": the address "exactly as a browser writes it"."""
    settings = complete(tmp_path) | {"PUBLIC_ADDRESS": address}
    assert_stopped(command("serve", folder=tmp_path, **settings), "PUBLIC_ADDRESS")


@pytest.mark.parametrize("path", ["hotel.db", "data/hotel.db", "{folder}/missing/hotel.db", "/"])
@pytest.mark.parametrize("name", ["serve", "migrate"])
def test_a_wrong_path_of_the_database_is_refused(tmp_path, name, path):
    """Without the first "/" the file is inside the container, and the next deployment deletes it.
    A missing folder means that /data is not there. Creating it would hide the same mistake.
    """
    (tmp_path / "data").mkdir()
    settings = complete(tmp_path) | {"DATABASE_PATH": path.format(folder=tmp_path)}
    assert_stopped(command(name, folder=tmp_path, **settings), "DATABASE_PATH")
    assert not (tmp_path / "missing").exists()


@pytest.mark.parametrize(
    "address", ["https://hotel.example", "https://hotel.example:8443", "http://localhost:8000"]
)
def test_the_server_starts_when_every_setting_is_right(tmp_path, address):
    """Without this test, a server that never starts would pass all the others."""
    settings = complete(tmp_path) | {"PUBLIC_ADDRESS": address}
    with running_server(tmp_path, free_port(), tmp_path / "server.log", **settings):
        pass


def test_the_migrate_command_creates_the_tables(tmp_path):
    """Every start of the website runs it, so the second time has to work too (phase 11)."""
    for _ in range(2):
        result = command("migrate", folder=tmp_path, **complete(tmp_path))
        assert result.returncode == 0, result.stderr
    assert rows(open_database(tmp_path / "hotel.db"), "hotels") == []


def test_the_example_file_names_every_setting_without_a_value():
    """docs/10, "Rules": ".env.example lists the names without real values"."""
    lines = (PROJECT / ".env.example").read_text().splitlines()
    settings = [line for line in lines if line and not line.startswith("#")]
    assert {f"{name}=" for name in NAMES} <= set(settings)
    assert all(line.endswith("=") for line in settings)
