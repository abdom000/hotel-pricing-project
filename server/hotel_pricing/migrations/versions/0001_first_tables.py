"""The ten tables of docs/schema-draft.md with all their rules.

This file never changes again (docs/12, "Boundaries"). Another structure needs a new decision
record and a new file in this folder.

The rules about dates add 0 days, so that SQLite calculates the day. Then 30 February becomes
2 March and is refused. Without it, some versions of SQLite return 30 February unchanged.
"""

from alembic import op

revision = "0001"
down_revision = None

STATEMENTS = [
    """
    CREATE TABLE hotels (
        id INTEGER NOT NULL PRIMARY KEY,
        name TEXT NOT NULL UNIQUE,
        CONSTRAINT hotels_name CHECK (length(name) > 0)
    )
    """,
    """
    CREATE TABLE users (
        id INTEGER NOT NULL PRIMARY KEY,
        email TEXT NOT NULL UNIQUE,
        password_hash TEXT NOT NULL,
        role TEXT NOT NULL,
        hotel_id INTEGER REFERENCES hotels (id) ON DELETE RESTRICT,
        CONSTRAINT users_email CHECK (length(email) > 0 AND email = lower(email)),
        CONSTRAINT users_password_hash CHECK (length(password_hash) > 0),
        CONSTRAINT users_role CHECK (role IN ('manager', 'administrator')),
        CONSTRAINT users_hotel_fits_role CHECK ((role = 'manager') = (hotel_id IS NOT NULL))
    )
    """,
    """
    CREATE TABLE room_types (
        id INTEGER NOT NULL PRIMARY KEY,
        hotel_id INTEGER NOT NULL REFERENCES hotels (id) ON DELETE RESTRICT,
        name TEXT NOT NULL,
        base_price INTEGER NOT NULL,
        max_price INTEGER NOT NULL,
        UNIQUE (hotel_id, name),
        CONSTRAINT room_types_name CHECK (length(name) BETWEEN 1 AND 60),
        CONSTRAINT room_types_base_price
            CHECK (typeof(base_price) = 'integer' AND base_price >= 1),
        CONSTRAINT room_types_max_price
            CHECK (typeof(max_price) = 'integer' AND max_price <= 1000000),
        CONSTRAINT room_types_price_order CHECK (base_price <= max_price)
    )
    """,
    """
    CREATE TABLE events (
        id INTEGER NOT NULL PRIMARY KEY,
        announcement_text TEXT NOT NULL,
        name TEXT,
        name_key TEXT,
        start_date TEXT,
        end_date TEXT,
        city TEXT,
        venue TEXT,
        description TEXT,
        impact TEXT,
        status TEXT NOT NULL DEFAULT 'draft',
        CONSTRAINT events_announcement_text
            CHECK (length(announcement_text) BETWEEN 1 AND 10000),
        CONSTRAINT events_name CHECK (length(name) BETWEEN 1 AND 200),
        CONSTRAINT events_name_key CHECK (length(name_key) > 0),
        CONSTRAINT events_start_date CHECK (date(start_date, '+0 days') IS start_date),
        CONSTRAINT events_end_date CHECK (date(end_date, '+0 days') IS end_date),
        CONSTRAINT events_city CHECK (length(city) BETWEEN 1 AND 200),
        CONSTRAINT events_venue CHECK (length(venue) BETWEEN 1 AND 200),
        CONSTRAINT events_description CHECK (length(description) BETWEEN 1 AND 2000),
        CONSTRAINT events_impact CHECK (impact IN ('small', 'medium', 'large')),
        CONSTRAINT events_status CHECK (status IN ('draft', 'confirmed', 'rejected')),
        CONSTRAINT events_confirmed_is_complete CHECK (
            status <> 'confirmed' OR (
                name IS NOT NULL AND name_key IS NOT NULL AND impact IS NOT NULL
                AND start_date IS NOT NULL AND end_date IS NOT NULL AND start_date <= end_date
            )
        )
    )
    """,
    """
    CREATE UNIQUE INDEX events_confirmed_once ON events (name_key, start_date)
    WHERE status = 'confirmed'
    """,
    """
    CREATE TABLE holidays (
        date TEXT NOT NULL,
        name TEXT NOT NULL,
        impact TEXT NOT NULL,
        PRIMARY KEY (date, name),
        CONSTRAINT holidays_date CHECK (date(date, '+0 days') IS date),
        CONSTRAINT holidays_name CHECK (length(name) > 0),
        CONSTRAINT holidays_impact CHECK (impact IN ('small', 'medium', 'large'))
    )
    """,
    """
    CREATE TABLE seasons (
        start_date TEXT NOT NULL PRIMARY KEY,
        end_date TEXT NOT NULL,
        name TEXT NOT NULL,
        level TEXT NOT NULL,
        CONSTRAINT seasons_start_date CHECK (date(start_date, '+0 days') IS start_date),
        CONSTRAINT seasons_end_date CHECK (date(end_date, '+0 days') IS end_date),
        CONSTRAINT seasons_name CHECK (length(name) > 0),
        CONSTRAINT seasons_level CHECK (level IN ('low', 'normal', 'high')),
        CONSTRAINT seasons_date_order CHECK (start_date <= end_date)
    )
    """,
    """
    CREATE TABLE decisions (
        room_type_id INTEGER NOT NULL REFERENCES room_types (id) ON DELETE RESTRICT,
        date TEXT NOT NULL,
        action TEXT NOT NULL,
        final_price INTEGER NOT NULL,
        recommended_price INTEGER NOT NULL,
        decided_by INTEGER NOT NULL REFERENCES users (id) ON DELETE RESTRICT,
        PRIMARY KEY (room_type_id, date),
        CONSTRAINT decisions_date CHECK (date(date, '+0 days') IS date),
        CONSTRAINT decisions_action CHECK (action IN ('accepted', 'modified', 'rejected')),
        CONSTRAINT decisions_final_price
            CHECK (typeof(final_price) = 'integer' AND final_price BETWEEN 1 AND 1000000),
        CONSTRAINT decisions_recommended_price CHECK (
            typeof(recommended_price) = 'integer' AND recommended_price BETWEEN 1 AND 1000000
        ),
        CONSTRAINT decisions_accepted_price
            CHECK (action <> 'accepted' OR final_price = recommended_price)
    )
    """,
    """
    CREATE TABLE notifications (
        id INTEGER NOT NULL PRIMARY KEY,
        user_id INTEGER NOT NULL REFERENCES users (id) ON DELETE RESTRICT,
        event_id INTEGER NOT NULL REFERENCES events (id) ON DELETE RESTRICT,
        change TEXT NOT NULL,
        is_read INTEGER NOT NULL DEFAULT 0,
        UNIQUE (user_id, event_id, change),
        CONSTRAINT notifications_change CHECK (change IN ('added', 'cancelled')),
        CONSTRAINT notifications_is_read CHECK (is_read IN (0, 1))
    )
    """,
    """
    CREATE TABLE notification_dates (
        notification_id INTEGER NOT NULL REFERENCES notifications (id) ON DELETE RESTRICT,
        date TEXT NOT NULL,
        PRIMARY KEY (notification_id, date),
        CONSTRAINT notification_dates_date CHECK (date(date, '+0 days') IS date)
    )
    """,
    """
    CREATE TABLE sessions (
        token_hash TEXT NOT NULL PRIMARY KEY,
        user_id INTEGER NOT NULL REFERENCES users (id) ON DELETE RESTRICT,
        expires_at TEXT NOT NULL,
        CONSTRAINT sessions_expires_at CHECK (
            datetime(expires_at) IS substr(expires_at, 1, 19)
            AND date(substr(expires_at, 1, 10), '+0 days') IS substr(expires_at, 1, 10)
        )
    )
    """,
]


def upgrade() -> None:
    for statement in STATEMENTS:
        op.execute(statement)
