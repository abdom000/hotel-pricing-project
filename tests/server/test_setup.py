"""Phase 2: the setup command (FR-16; docs/06, "Deleting"; docs/11, "Setup files")."""

import csv
import secrets
from datetime import datetime, timedelta, timezone
from functools import cached_property

import pytest
from pwdlib import PasswordHash
from sqlalchemy import text

from hotel_pricing.__main__ import main
from support import PROJECT, add, new_database, rows

pytestmark = pytest.mark.phase(2)

TABLES = ("hotels", "users", "holidays", "seasons")
FILES = {
    "hotels.csv": ["name", "Hotel A", "Hotel B"],
    "accounts.csv": [
        "email,role,hotel,password_variable",
        "anna@example.test,manager,Hotel A,PASSWORD_ANNA",
        "boris@example.test,manager,Hotel B,PASSWORD_BORIS",
        "olga@example.test,administrator,,PASSWORD_OLGA",
    ],
    "holidays.csv": [
        "date,name,impact",
        "2027-01-07,Christmas,medium",
        "2027-06-12,Russia Day,small",
    ],
    "seasons.csv": [
        "start_date,end_date,name,level",
        "2027-01-01,2027-01-31,January,low",
        "2027-06-01,2027-08-31,Summer,high",
    ],
}


class Setup:
    """Runs the setup command on a new database. A test can replace single lines of the files."""

    def __init__(self, folder, monkeypatch, capsys):
        self.folder = folder
        self.files = folder / "data"
        self.monkeypatch = monkeypatch
        self.capsys = capsys

    @cached_property
    def engine(self):
        engine = new_database(self.folder)
        self.files.mkdir()
        self.monkeypatch.setenv("DATABASE_PATH", str(engine.url.database))
        self.monkeypatch.setenv("PUBLIC_ADDRESS", "https://hotel.example")
        for name in ("ANNA", "BORIS", "OLGA"):
            self.monkeypatch.setenv(f"PASSWORD_{name}", secrets.token_urlsafe(16))
        return engine

    def __call__(self, **changes):
        """setup(holidays={2: "..."}) replaces line 2 of holidays.csv, and None removes it."""
        assert self.engine
        for name, lines in FILES.items():
            lines = list(lines)
            for number, line in changes.get(name.removesuffix(".csv"), {}).items():
                lines[number - 1 : number] = [] if line is None else [line]
            (self.files / name).write_text("\n".join(lines) + "\n", encoding="utf-8")
        return self.run()

    def run(self):
        code = main(["setup", "--data", str(self.files)])
        output = self.capsys.readouterr()
        return code, output.out, output.err


@pytest.fixture
def setup(tmp_path, monkeypatch, capsys):
    return Setup(tmp_path, monkeypatch, capsys)


def numbers(engine):
    return {table: len(rows(engine, table)) for table in TABLES}


def test_fr_16_running_the_command_twice_changes_nothing(setup):
    """FR-16: "Running the setup command twice leaves the same number of hotels, accounts, holidays
    and seasons as running it once."
    """
    assert setup()[0] == 0
    once = numbers(setup.engine)
    assert once == {"hotels": 2, "users": 3, "holidays": 2, "seasons": 2}
    assert setup()[0] == 0
    assert numbers(setup.engine) == once


def test_the_command_prints_what_is_in_the_database(setup):
    """It also prints the last covered day. After it, every day counts as a normal one."""
    add(setup.engine, "hotels", name="Hotel C, which is not in the file")
    _, output, _ = setup()
    for line in ("hotels: 3", "accounts: 3", "holidays: 2", "seasons: 2"):
        assert line in output
    assert "2027-06-12" in output
    assert "2027-08-31" in output


def test_accounts_belong_to_their_hotels(setup):
    setup()
    with setup.engine.connect() as connection:
        found = connection.execute(
            text(
                "SELECT email, role, hotels.name FROM users LEFT JOIN hotels"
                " ON hotels.id = hotel_id ORDER BY email"
            )
        )
        assert [tuple(row) for row in found] == [
            ("anna@example.test", "manager", "Hotel A"),
            ("boris@example.test", "manager", "Hotel B"),
            ("olga@example.test", "administrator", None),
        ]


def test_passwords_are_stored_only_as_argon2_hashes(setup, monkeypatch):
    """docs/10, "Rules"."""
    password = secrets.token_urlsafe(16)
    assert setup.engine
    monkeypatch.setenv("PASSWORD_ANNA", password)
    setup()
    with setup.engine.connect() as connection:
        hashes = connection.execute(text("SELECT password_hash FROM users")).scalars().all()
    assert all(value.startswith("$argon2id$") for value in hashes)
    assert password not in str(hashes)


def test_a_changed_password_replaces_the_old_one(setup, monkeypatch):
    """docs/10, "Sessions": whoever knows the old password must not stay signed in. The sessions
    of the other accounts go on, because this command runs at every start.
    """
    old, new = secrets.token_urlsafe(16), secrets.token_urlsafe(16)
    assert setup.engine
    monkeypatch.setenv("PASSWORD_ANNA", old)
    setup()
    for user, key in ((1, "anna"), (2, "boris")):
        row = {"token_hash": key, "user_id": user, "expires_at": "2099-01-01 00:00:00.000000"}
        add(setup.engine, "sessions", **row)
    monkeypatch.setenv("PASSWORD_ANNA", new)
    setup()
    with setup.engine.connect() as connection:
        stored = connection.execute(text("SELECT password_hash FROM users WHERE id = 1")).scalar()
    fits = PasswordHash.recommended().verify
    assert (fits(new, stored), fits(old, stored)) == (True, False)
    assert [key for key, *_ in rows(setup.engine, "sessions")] == ["boris"]


def test_holidays_and_seasons_are_replaced(setup):
    """docs/06, "Deleting": otherwise a renamed holiday would count twice."""
    setup()
    setup(
        holidays={2: "2027-01-07,Orthodox Christmas,large"},
        seasons={3: "2027-06-01,2027-08-31,Summer,normal"},
    )
    assert [tuple(map(str, row)) for row in rows(setup.engine, "holidays")] == [
        ("2027-01-07", "Orthodox Christmas", "large"),
        ("2027-06-12", "Russia Day", "small"),
    ]
    assert numbers(setup.engine)["seasons"] == 2


def test_hotels_and_accounts_are_never_removed(setup):
    """docs/06, "Deleting"."""
    setup()
    setup(accounts={3: None}, hotels={3: None})
    assert numbers(setup.engine) == {"hotels": 2, "users": 3, "holidays": 2, "seasons": 2}


@pytest.mark.parametrize(
    ("line", "content"),
    [
        (2, "anna@example.test,manager,Hotel B,PASSWORD_ANNA"),
        (2, "anna@example.test,administrator,,PASSWORD_ANNA"),
        (4, "olga@example.test,manager,Hotel A,PASSWORD_OLGA"),
    ],
    ids=["other hotel", "manager becomes administrator", "administrator becomes manager"],
)
def test_an_account_keeps_its_role_and_its_hotel(setup, line, content):
    """docs/06, "Deleting": otherwise a corrected hotel name would move the manager to a new and
    empty hotel.
    """
    setup()
    before = {table: rows(setup.engine, table) for table in TABLES}
    code, _, message = setup(hotels={3: "Hotel C"}, accounts={line: content, 3: None})
    assert code != 0
    assert "accounts.csv" in message
    assert content.split(",")[0] in message
    assert {table: rows(setup.engine, table) for table in TABLES} == before


def test_capital_letters_in_an_email_do_not_make_a_second_account(setup):
    setup()
    setup(accounts={2: "Anna@Example.TEST,manager,Hotel A,PASSWORD_ANNA"})
    assert numbers(setup.engine)["users"] == 3


def test_a_warning_when_the_calendar_shows_a_year_without_data(setup):
    """Without a holiday or a season, every day of that year silently counts as an ordinary one."""
    moscow_time = timezone(timedelta(hours=3))
    last_year = (datetime.now(moscow_time) + timedelta(days=364)).year
    for year, warned in ((last_year, False), (last_year - 1, True)):
        code, output, message = setup(
            holidays={2: f"{year}-01-07,Christmas,medium", 3: None},
            seasons={2: f"{year}-01-01,{year}-01-31,January,low", 3: None},
        )
        assert code == 0
        warnings = [line for line in (output + message).splitlines() if "warning" in line.lower()]
        if warned:
            assert all(str(last_year) in line for line in warnings)
            assert "holidays.csv" in " ".join(warnings)
            assert "seasons.csv" in " ".join(warnings)
        else:
            assert warnings == []


def test_the_real_files_can_be_loaded(setup, monkeypatch):
    """The website loads the files in data/ at every start. A mistake in them would stop it."""
    assert setup.engine
    example = (PROJECT / ".env.example").read_text().splitlines()
    with (PROJECT / "data" / "accounts.csv").open(encoding="utf-8-sig", newline="") as file:
        for account in csv.DictReader(file):
            assert f"{account['password_variable']}=" in example
            monkeypatch.setenv(account["password_variable"], secrets.token_urlsafe(16))
    assert main(["setup", "--data", str(PROJECT / "data")]) == 0
    assert all(numbers(setup.engine).values())


def test_the_command_says_what_is_missing(setup, monkeypatch, tmp_path):
    """An empty database and a missing setting are explained without a traceback."""
    setup()
    monkeypatch.setenv("DATABASE_PATH", str(tmp_path / "empty.db"))
    code, _, message = setup.run()
    assert code != 0
    assert "migrate" in message
    monkeypatch.delenv("DATABASE_PATH")
    code, _, message = setup.run()
    assert code != 0
    assert "DATABASE_PATH" in message


def test_a_file_saved_by_a_spreadsheet_program_is_accepted(setup):
    """Such programs may put an invisible mark at the beginning and other line ends."""
    setup()
    file = setup.files / "holidays.csv"
    content = "﻿" + file.read_text(encoding="utf-8").replace("\n", "\r\n") + "\r\n"
    file.write_bytes(content.encode())
    assert setup.run()[0] == 0
    assert numbers(setup.engine)["holidays"] == 2


WRONG = [
    ("overlapping seasons", "seasons", 3, "2027-01-31,2027-08-31,Summer,high", []),
    ("season that ends before it starts", "seasons", 3, "2027-06-02,2027-06-01,Summer,high", []),
    ("unknown level", "seasons", 3, "2027-06-01,2027-08-31,Summer,peak", ["peak"]),
    ("season without a name", "seasons", 3, "2027-06-01,2027-08-31,,high", ["name"]),
    ("date that does not exist", "holidays", 3, "2027-02-30,Holiday,small", ["2027-02-30"]),
    ("date written in another way", "holidays", 3, "12.06.2027,Holiday,small", ["12.06.2027"]),
    ("unknown impact", "holidays", 3, "2027-06-12,Holiday,huge", ["huge"]),
    ("same holiday twice", "holidays", 3, "2027-01-07,Christmas,small", ["Christmas"]),
    ("holiday without a name", "holidays", 3, "2027-06-12,,small", ["name"]),
    ("too few values", "holidays", 3, "2027-06-12,Holiday", ["impact"]),
    ("too many values", "holidays", 3, "2027-06-12,Holiday,small,extra", []),
    ("other columns", "holidays", 1, "day,name,impact", ["date"]),
    ("same hotel twice", "hotels", 3, "Hotel A", ["Hotel A"]),
    ("unknown role", "accounts", 3, "b@example.test,owner,Hotel B,PASSWORD_BORIS", ["owner"]),
    ("manager without a hotel", "accounts", 3, "b@example.test,manager,,PASSWORD_BORIS", []),
    (
        "unknown hotel",
        "accounts",
        3,
        "b@example.test,manager,Hotel X,PASSWORD_BORIS",
        ["Hotel X"],
    ),
    (
        "administrator with a hotel",
        "accounts",
        4,
        "olga@example.test,administrator,Hotel A,PASSWORD_OLGA",
        [],
    ),
    (
        "same email with other letters",
        "accounts",
        3,
        "ANNA@example.test,manager,Hotel B,PASSWORD_BORIS",
        ["anna@example.test"],
    ),
    (
        "email of 255 characters",
        "accounts",
        3,
        "x" * 242 + "@example.test,manager,Hotel B,PASSWORD_BORIS",
        ["email"],
    ),
    (
        "missing password",
        "accounts",
        3,
        "b@example.test,manager,Hotel B,PASSWORD_MISSING",
        ["PASSWORD_MISSING"],
    ),
    (
        "password instead of the name of its variable",
        "accounts",
        3,
        "b@example.test,manager,Hotel B,",
        ["password_variable"],
    ),
]


@pytest.mark.parametrize(
    ("file", "line", "content", "words"), [case[1:] for case in WRONG], ids=[c[0] for c in WRONG]
)
def test_a_file_with_a_mistake_is_refused_as_a_whole(setup, file, line, content, words):
    """The message names the file and the line, and the database stays as it was."""
    setup()
    before = {table: rows(setup.engine, table) for table in TABLES}
    good_change = {} if file == "holidays" else {"holidays": {2: "2027-01-08,Another day,large"}}
    code, _, message = setup(**good_change, **{file: {line: content}})
    assert code != 0
    assert f"{file}.csv" in message
    assert f"line {line}" in message
    assert all(word.lower() in message.lower() for word in words)
    assert {table: rows(setup.engine, table) for table in TABLES} == before


@pytest.mark.parametrize("length", [11, 129])
def test_a_password_outside_the_limits_is_refused(setup, monkeypatch, length):
    """docs/11, "Limits": 12 to 128 characters. The message must not show the password."""
    password = secrets.token_hex(100)[:length]
    assert setup.engine
    monkeypatch.setenv("PASSWORD_ANNA", password)
    code, output, message = setup()
    assert code != 0
    assert "PASSWORD_ANNA" in message
    assert password not in message + output
    assert numbers(setup.engine) == dict.fromkeys(TABLES, 0)


def test_a_missing_file_is_named(setup):
    setup()
    (setup.files / "seasons.csv").rename(setup.files / "other.csv")
    code, _, message = setup.run()
    assert code != 0
    assert "seasons.csv" in message
    assert numbers(setup.engine)["seasons"] == 2
