"""Phase 1: the database has the tables of docs/schema-draft.md and refuses wrong rows (INV-2,
INV-3). The tables always come from the migration.

Every wrong row is a good row with one change. The good row is stored first, so a refusal can
only come from that change.
"""

import re

import pytest
from sqlalchemy import Connection, text
from sqlalchemy.exc import DatabaseError, IntegrityError

from hotel_pricing.database import open_database, update_tables
from support import PROJECT, add, new_database, rows

pytestmark = pytest.mark.phase(1)

# One row in every table. The order matters: a row may point only to rows above it.
FIRST = {
    "hotels": {"id": 1, "name": "Hotel A"},
    "users": {
        "id": 1,
        "email": "anna@example.test",
        "password_hash": "hash",
        "role": "manager",
        "hotel_id": 1,
    },
    "room_types": {
        "id": 1,
        "hotel_id": 1,
        "name": "Standard",
        "base_price": 3000,
        "max_price": 5000,
    },
    "events": {
        "id": 1,
        "announcement_text": "Фестиваль еды пройдёт 1 июня",
        "name": "Фестиваль еды",
        "name_key": "фестиваль еды",
        "start_date": "2027-06-01",
        "end_date": "2027-06-03",
        "city": "Казань",
        "venue": "Park",
        "description": "Food",
        "impact": "large",
        "status": "confirmed",
    },
    "holidays": {"date": "2027-01-07", "name": "Christmas", "impact": "medium"},
    "seasons": {
        "start_date": "2027-06-01",
        "end_date": "2027-08-31",
        "name": "Summer",
        "level": "high",
    },
    "decisions": {
        "room_type_id": 1,
        "date": "2027-06-01",
        "action": "accepted",
        "final_price": 4000,
        "recommended_price": 4000,
        "decided_by": 1,
    },
    "notifications": {"id": 1, "user_id": 1, "event_id": 1, "change": "added", "is_read": 0},
    "notification_dates": {"notification_id": 1, "date": "2027-06-01"},
    "sessions": {"token_hash": "first", "user_id": 1, "expires_at": "2027-01-01 00:00:00.000000"},
}

# A second good row for every table. It repeats nothing that may exist only once.
SECOND = {
    "hotels": {"id": 2, "name": "Hotel B"},
    "users": FIRST["users"] | {"id": 2, "email": "boris@example.test"},
    "room_types": FIRST["room_types"] | {"id": 2, "name": "Family"},
    "events": FIRST["events"] | {"id": 2, "start_date": "2027-06-02"},
    "holidays": FIRST["holidays"] | {"date": "2027-02-23"},
    "seasons": FIRST["seasons"] | {"start_date": "2027-09-01", "end_date": "2027-09-30"},
    "decisions": FIRST["decisions"] | {"date": "2027-06-02", "action": "modified"},
    "notifications": FIRST["notifications"] | {"id": 2, "change": "cancelled"},
    "notification_dates": FIRST["notification_dates"] | {"date": "2027-06-02"},
    "sessions": FIRST["sessions"] | {"token_hash": "second"},
}


def columns_of_the_draft():
    """Table, column and rule, exactly as docs/schema-draft.md describes them."""
    draft = (PROJECT / "docs" / "schema-draft.md").read_text()
    return [
        (section.split("\n")[0], column, rule)
        for section in draft.split("\n## ")[1:]
        for column, rule in re.findall(r"^\| `(\w+)` \| (.+?) \|", section, re.MULTILINE)
    ]


def forbidden_values(column, rule, good):
    """What the words of a rule forbid. The beginning of the draft explains these words."""
    if "required" in rule or "primary key" in rule:
        yield "missing", None
    if isinstance(good, str) and "primary key" not in rule:
        yield "empty", ""
    if "a date" in rule:
        # These days would be in the right order, so only their own rule can refuse them.
        year = 2028 if column == "end_date" else 2027
        yield "30 February", f"{year}-02-30"
        yield "other order", f"30.11.{year}"
    if "a date" in rule and "with a time" not in rule:
        yield "with a time", "2027-06-02 10:00"
        yield "without zeros", "2027-6-2"
    if "a price" in rule:
        yield "half a rouble", 3000.5
        yield "text", "abc"
    if "at least 1" in rule or "from 1 to" in rule:
        yield "0", 0
    if "to 1,000,000" in rule:
        yield "1,000,001", 1_000_001
    if length := longest(rule):
        yield f"{length + 1} characters", "x" * (length + 1)
    if "` or `" in rule:
        yield "unknown word", "other"
    if "0 or 1" in rule:
        yield "2", 2
    if "small letters only" in rule:
        yield "capital letter", "Boris@example.test"


def allowed_values(column, rule, good):
    """The edges of what a rule allows. The tables are frozen after phase 1 (docs/12, "Boundaries"),
    so a rule that is too strict would be as bad as a missing one.
    """
    words = re.findall(r"`(\w+)`", rule.split(";")[0]) if "` or `" in rule else []
    if column != "role":  # an administrator has no hotel, so this word needs a row of its own
        yield from words
    if isinstance(good, str) and not words and "a date" not in rule and "primary key" not in rule:
        yield "x"
    if length := longest(rule):
        yield "я" * length
    if "at least 1" in rule or "from 1 to" in rule:
        yield 1
    if "to 1,000,000" in rule:
        yield 1_000_000
    if "0 or 1" in rule:
        yield from (0, 1)


def longest(rule):
    found = re.search(r"1 to ([\d,]+) characters", rule)
    return int(found[1].replace(",", "")) if found else None


def wrong_rows():
    """Table, change, and the rule that has to refuse it: everything that concerns one column."""
    for table, column, rule in columns_of_the_draft():
        if column == "id":
            continue  # SQLite numbers the rows itself
        for name, value in forbidden_values(column, rule, SECOND[table][column]):
            refusal = f"NOT NULL {table}.{column}" if value is None else f"CHECK {table}_{column}"
            yield pytest.param(table, {column: value}, refusal, id=f"{table}.{column}: {name}")


def allowed_rows():
    """Table, name and change: every value at the edge of a rule that concerns one column."""
    for table, column, rule in columns_of_the_draft():
        good = SECOND[table][column]
        for value in allowed_values(column, rule, good):
            if value not in (FIRST[table][column], good):
                name = value if len(str(value)) <= 20 else f"{len(value)} characters"
                yield table, f"{column} {name}", {column: value}


# Table, change, and the rule that has to refuse it: everything that concerns more than one column,
# more than one row or more than one table.
WRONG = [
    ("hotels", {"name": "Hotel A"}, "UNIQUE hotels.name"),
    ("users", {"email": "anna@example.test"}, "UNIQUE users.email"),
    ("users", {"hotel_id": None}, "CHECK users_hotel_fits_role"),
    ("users", {"role": "administrator"}, "CHECK users_hotel_fits_role"),
    ("users", {"hotel_id": 99}, "FOREIGN KEY users.hotel_id"),
    ("room_types", {"hotel_id": 99}, "FOREIGN KEY room_types.hotel_id"),
    ("room_types", {"name": "Standard"}, "UNIQUE room_types.hotel_id, room_types.name"),
    ("room_types", {"max_price": 2999}, "CHECK room_types_price_order"),
    ("events", {"name": None}, "CHECK events_confirmed_is_complete"),
    ("events", {"name_key": None}, "CHECK events_confirmed_is_complete"),
    ("events", {"start_date": None}, "CHECK events_confirmed_is_complete"),
    ("events", {"end_date": None}, "CHECK events_confirmed_is_complete"),
    ("events", {"impact": None}, "CHECK events_confirmed_is_complete"),
    ("events", {"end_date": "2027-06-01"}, "CHECK events_confirmed_is_complete"),
    ("events", {"start_date": "2027-06-01"}, "UNIQUE events.name_key, events.start_date"),
    ("holidays", {"date": "2027-01-07"}, "UNIQUE holidays.date, holidays.name"),
    ("seasons", {"start_date": "2027-06-01"}, "UNIQUE seasons.start_date"),
    ("seasons", {"end_date": "2027-08-31"}, "CHECK seasons_date_order"),
    ("decisions", {"room_type_id": 99}, "FOREIGN KEY decisions.room_type_id"),
    ("decisions", {"date": "2027-06-01"}, "UNIQUE decisions.room_type_id, decisions.date"),
    ("decisions", {"action": "accepted", "final_price": 3900}, "CHECK decisions_accepted_price"),
    ("decisions", {"decided_by": 99}, "FOREIGN KEY decisions.decided_by"),
    ("notifications", {"user_id": 99}, "FOREIGN KEY notifications.user_id"),
    ("notifications", {"event_id": 99}, "FOREIGN KEY notifications.event_id"),
    (
        "notifications",
        {"change": "added"},
        "UNIQUE notifications.user_id, notifications.event_id, notifications.change",
    ),
    (
        "notification_dates",
        {"notification_id": 99},
        "FOREIGN KEY notification_dates.notification_id",
    ),
    (
        "notification_dates",
        {"date": "2027-06-01"},
        "UNIQUE notification_dates.notification_id, notification_dates.date",
    ),
    ("sessions", {"token_hash": "first"}, "UNIQUE sessions.token_hash"),
    ("sessions", {"user_id": 99}, "FOREIGN KEY sessions.user_id"),
]
WRONG = [*wrong_rows(), *[pytest.param(*case, id=f"{case[0]}: {case[1]}") for case in WRONG]]

# These rows look unusual, but docs/ allow them.
UNUSUAL = [
    ("users", "second manager of a hotel", {}),
    ("users", "administrator", {"role": "administrator", "hotel_id": None}),
    ("room_types", "base price equal to the maximum", {"base_price": 5000}),
    ("room_types", "lowest price", {"base_price": 1, "max_price": 1}),
    ("room_types", "highest price", {"base_price": 1_000_000, "max_price": 1_000_000}),
    ("events", "event of one day", {"end_date": "2027-06-02"}),
    ("events", "draft of a confirmed event", {"status": "draft", "start_date": "2027-06-01"}),
    ("events", "rejected copy", {"status": "rejected", "start_date": "2027-06-01"}),
    ("events", "draft that ends before it starts", {"status": "draft", "end_date": "2027-05-01"}),
    ("events", "29 February", {"start_date": "2028-02-29", "end_date": "2028-02-29"}),
    ("holidays", "second holiday on a day", {"date": "2027-01-07", "name": "Other"}),
    ("seasons", "season of one day", {"end_date": "2027-09-01"}),
    ("decisions", "price above the maximum", {"final_price": 9000}),
    ("decisions", "price below the base price", {"final_price": 1}),
    ("decisions", "rejected", {"action": "rejected", "final_price": 3000}),
    *allowed_rows(),
]


def store(connection: Connection, table: str, row: dict) -> None:
    columns, values = ", ".join(row), ", ".join(f":{column}" for column in row)
    connection.execute(text(f"INSERT INTO {table} ({columns}) VALUES ({values})"), row)


def database_with_one_row_in_every_table(folder):
    engine = new_database(folder)
    for table, row in FIRST.items():
        add(engine, table, **row)
    return engine


def rules_of_the_database(engine):
    """Every rule in the tables that really exist, in the same words as in WRONG."""
    rules = []
    with engine.connect() as connection:

        def ask(question):
            return connection.execute(text(question)).mappings().all()

        for table in FIRST:
            for column in ask(f"PRAGMA table_info({table})"):
                if column["notnull"] and column["name"] != "id":
                    rules.append(f"NOT NULL {table}.{column['name']}")
            for index in ask(f"PRAGMA index_list({table})"):
                parts = ask(f"PRAGMA index_info({index['name']})")
                if index["unique"]:
                    names = [f"{table}.{part['name']}" for part in parts]
                    rules.append(f"UNIQUE {', '.join(names)}")
            for relation in ask(f"PRAGMA foreign_key_list({table})"):
                rules.append(f"FOREIGN KEY {table}.{relation['from']}")
            [created] = ask(f"SELECT sql FROM sqlite_master WHERE name = '{table}'")
            checks = re.findall(r"(?:CONSTRAINT\s+(\w+)\s+)?CHECK", created["sql"])
            rules += [f"CHECK {name}" for name in checks]
    return sorted(rules)


def test_the_tables_are_those_of_the_draft(tmp_path):
    """The same tables, the same columns, and the same columns that may be missing."""
    draft = {}
    for table, column, rule in columns_of_the_draft():
        draft.setdefault(table, {})[column] = "may be missing" not in rule
    assert draft.keys() == FIRST.keys()
    with new_database(tmp_path).connect() as connection:
        question = "SELECT name FROM sqlite_master WHERE type = 'table' AND name != :own"
        tables = connection.execute(text(question), {"own": "alembic_version"}).scalars().all()
        found = {
            table: {
                column.name: bool(column.notnull)
                for column in connection.execute(text(f"PRAGMA table_info({table})"))
            }
            for table in tables
        }
    assert found == draft


@pytest.mark.parametrize(("table", "change", "rule"), WRONG)
def test_a_wrong_row_is_refused(tmp_path, table, change, rule):
    engine = database_with_one_row_in_every_table(tmp_path)
    before = rows(engine, table)
    with engine.connect() as connection:
        store(connection, table, SECOND[table])  # accepted without the change
        connection.rollback()
    with pytest.raises(IntegrityError) as refusal, engine.begin() as connection:
        store(connection, table, SECOND[table] | change)
    kind, _, name = str(refusal.value.orig).partition(" constraint failed")
    if kind == "FOREIGN KEY":  # SQLite does not say which relation is wrong
        name = f"{table}.{next(iter(change))}"
    assert f"{kind} {name.removeprefix(': ')}" == rule
    assert rows(engine, table) == before


def test_every_rule_of_the_database_is_tried(tmp_path):
    """A rule without a wrong row above could be wrong, and no test would notice it."""
    tried = {case.values[2] for case in WRONG}
    assert rules_of_the_database(new_database(tmp_path)) == sorted(tried)


@pytest.mark.parametrize(
    ("table", "name", "change"), UNUSUAL, ids=[f"{table}: {name}" for table, name, _ in UNUSUAL]
)
def test_an_unusual_row_is_accepted(tmp_path, table, name, change):
    engine = database_with_one_row_in_every_table(tmp_path)
    add(engine, table, **SECOND[table] | change)
    assert len(rows(engine, table)) == 2


def test_a_new_event_needs_only_its_announcement(tmp_path):
    """YandexGPT may return nothing (NFR-4), and a useless text is rejected as it is (docs/06)."""
    engine = new_database(tmp_path)
    for _ in range(2):  # docs/11, "The same request sent twice": there are two drafts
        add(engine, "events", announcement_text="text")
    add(engine, "events", announcement_text="text", status="rejected")
    with engine.connect() as connection:
        found = connection.execute(text("SELECT status, name, start_date, impact FROM events"))
        assert [tuple(row) for row in found] == [
            ("draft", None, None, None),
            ("draft", None, None, None),
            ("rejected", None, None, None),
        ]


def test_a_new_notification_is_unread(tmp_path):
    engine = database_with_one_row_in_every_table(tmp_path)
    add(engine, "notifications", user_id=1, event_id=1, change="cancelled")
    with engine.connect() as connection:
        found = connection.execute(text("SELECT is_read FROM notifications WHERE id = 2"))
        assert found.scalar() == 0


@pytest.mark.parametrize(
    "value",
    ["2027-01-01", "2027-01-01 later", "2027-01-01 00:00:00.000000+03:00"],
    ids=["no time", "not a time", "another time zone"],
)
def test_the_end_of_a_session_is_a_time_in_utc(tmp_path, value):
    """The server compares it with the time now. Written in another way, it would be compared
    wrongly, and the session could last longer than 12 hours.
    """
    engine = database_with_one_row_in_every_table(tmp_path)
    with pytest.raises(IntegrityError, match="sessions_expires_at"):
        add(engine, "sessions", **SECOND["sessions"] | {"expires_at": value})


def test_two_hotels_may_use_the_same_room_type_name(tmp_path):
    engine = database_with_one_row_in_every_table(tmp_path)
    add(engine, "hotels", **SECOND["hotels"])
    add(engine, "room_types", **SECOND["room_types"] | {"hotel_id": 2, "name": "Standard"})
    assert len(rows(engine, "room_types")) == 2


def test_a_rejected_event_can_be_replaced_by_a_corrected_copy(tmp_path):
    """docs/06, "State transitions": to change dates, reject the event and add it again."""
    engine = database_with_one_row_in_every_table(tmp_path)
    with engine.begin() as connection:
        connection.execute(text("UPDATE events SET status = 'rejected' WHERE id = 1"))
    add(engine, "events", **SECOND["events"] | {"start_date": "2027-06-01"})
    assert len(rows(engine, "events")) == 2


@pytest.mark.parametrize("table", ["hotels", "users", "room_types", "events", "notifications"])
def test_a_row_in_use_cannot_be_deleted(tmp_path, table):
    """docs/schema-draft.md, "Deleting"."""
    engine = database_with_one_row_in_every_table(tmp_path)
    with pytest.raises(IntegrityError), engine.begin() as connection:
        connection.execute(text(f"DELETE FROM {table}"))
    assert len(rows(engine, table)) == 1


def test_no_relation_deletes_rows_by_itself(tmp_path):
    """Two tables point to a hotel. If only one of them deleted its rows, the other one would
    refuse, and the test above would not notice it.
    """
    with new_database(tmp_path).connect() as connection:
        for table in FIRST:
            question = text(f"PRAGMA foreign_key_list({table})")
            for relation in connection.execute(question).mappings():
                assert relation["on_delete"] in ("RESTRICT", "NO ACTION"), table


def test_every_connection_checks_relations(tmp_path):
    """SQLite forgets this setting for every new connection."""
    engine = new_database(tmp_path)
    with engine.connect() as one, engine.connect() as two, engine.connect() as three:
        for connection in (one, two, three):
            with pytest.raises(IntegrityError):
                store(connection, "room_types", FIRST["room_types"] | {"hotel_id": 99})
            connection.rollback()


def test_updating_the_tables_again_keeps_the_rows(tmp_path):
    """Every start of the website updates the tables (phase 11)."""
    engine = database_with_one_row_in_every_table(tmp_path)
    before = {table: rows(engine, table) for table in FIRST}
    update_tables(engine)
    assert {table: rows(engine, table) for table in FIRST} == before


def test_a_failed_update_changes_nothing(tmp_path):
    """Otherwise the next start would find half of the tables and could never continue."""
    engine = open_database(tmp_path / "hotel.db")
    with engine.begin() as connection:
        connection.execute(text("CREATE TABLE sessions (something_else TEXT)"))
    with pytest.raises(DatabaseError):
        update_tables(engine)
    with engine.connect() as connection:
        found = connection.execute(text("SELECT name FROM sqlite_master")).scalars().all()
    assert found == ["sessions"]


def test_the_text_of_an_error_contains_no_values(tmp_path):
    """docs/10, "Rules". The commands show this text when something fails that nobody expected, and
    the host keeps everything that they write.
    """
    with pytest.raises(IntegrityError) as error, new_database(tmp_path).begin() as connection:
        same = text("INSERT INTO hotels (name) VALUES (:name), (:name)")
        connection.execute(same, {"name": "Grand Hotel"})
    assert "hotels.name" in str(error.value)
    assert "Grand Hotel" not in str(error.value)
