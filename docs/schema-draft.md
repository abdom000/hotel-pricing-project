# Database draft

This is the design of the SQLite database (ADR-007). The tables themselves are in `server/hotel_pricing/migrations/versions/0001_first_tables.py`. A test compares both, column by column, and tries the values that the rules below forbid (`tests/server/test_database.py`).

Every column and rule names what needs it. These words mean the same in every table:

- **Required:** the value is there, and a text is not empty. A column that is not a key and not required says when its value may be missing. A missing value is always stored as `NULL`, never as an empty text.
- **A date:** a text such as `2026-12-31` that is a real day of the calendar. `2026-02-30`, `2026-1-5` and `31.12.2026` are refused. SQLite compares dates as text, so a date written in another way would be sorted wrongly, and an event would silently not count.
- **A price:** a whole number of roubles. 3000.5 and "abc" are refused. SQLite stores both unless a rule forbids it.

## hotels

| Column | Rule | Needed by |
|---|---|---|
| `id` | primary key | FR-2 |
| `name` | required, unique | FR-16: the setup command finds a hotel by its name, so a second run adds nothing (docs/06, "Deleting") |

## users

| Column | Rule | Needed by |
|---|---|---|
| `id` | primary key | FR-1 |
| `email` | required, unique, small letters only | FR-1, FR-16, docs/06 "Relations" |
| `password_hash` | required | FR-1, docs/10 "Rules" |
| `role` | required, `manager` or `administrator` | FR-6, docs/10 "Who may do what" |
| `hotel_id` | a hotel; may be missing only for an administrator, who never has one | FR-2, ADR-004 |

## room_types

| Column | Rule | Needed by |
|---|---|---|
| `id` | primary key | FR-2 |
| `hotel_id` | required, a hotel | FR-2 |
| `name` | required, 1 to 60 characters, unique in the hotel | FR-3, OP-4, docs/11 "Limits" |
| `base_price` | required, a price, at least 1 | FR-3, FR-9 |
| `max_price` | required, a price, from the base price to 1,000,000 | FR-3, FR-10, docs/11 "Limits" |

## events

| Column | Rule | Needed by |
|---|---|---|
| `id` | primary key; a higher number is a newer event | OP-11, OP-12 |
| `announcement_text` | required, 1 to 10,000 characters | FR-4, SCR-7, docs/11 "Limits" |
| `name` | 1 to 200 characters; may be missing unless the event is confirmed | FR-4, FR-5 |
| `name_key` | the name in small letters, without extra spaces; may be missing unless the event is confirmed | FR-7 |
| `start_date` | a date; may be missing unless the event is confirmed | FR-4, FR-5, FR-8 |
| `end_date` | a date; may be missing unless the event is confirmed | FR-4, FR-5, FR-8 |
| `city` | 1 to 200 characters; may be missing | FR-4, FR-5 |
| `venue` | 1 to 200 characters; may be missing | FR-4 |
| `description` | 1 to 2,000 characters; may be missing | FR-4 |
| `impact` | `small`, `medium` or `large`; may be missing unless the event is confirmed | FR-6, FR-8 |
| `status` | required, `draft`, `confirmed` or `rejected`; a new event is a draft | FR-6, INV-3 |

Rules for a whole row:

- A confirmed event has a name, a `name_key`, a start date, an end date that is not before the start date, and an impact (FR-5, FR-6).
- Two confirmed events never have the same `name_key` and `start_date` (FR-7, INV-3). Drafts and rejected events may.

A draft and a rejected event need only the announcement text. YandexGPT may find nothing (NFR-4), and a text that is not a useful event is rejected as it is (docs/06, "State transitions").

The server writes `name_key` itself. SQLite changes only Latin letters, so for SQLite "ФЕСТИВАЛЬ" and "фестиваль" are two different names. Without the key, SQLite would treat two equal events as different, so a confirmed event must have one.

## holidays

| Column | Rule | Needed by |
|---|---|---|
| `date` | a date; primary key together with `name` | FR-8, FR-16 |
| `name` | required | FR-11, FR-16 |
| `impact` | required, `small`, `medium` or `large` | FR-8 |

## seasons

| Column | Rule | Needed by |
|---|---|---|
| `start_date` | a date; primary key | FR-8, FR-16 |
| `end_date` | required, a date, not before the start date | FR-8 |
| `name` | required | FR-11 |
| `level` | required, `low`, `normal` or `high` | FR-8 |

## decisions

| Column | Rule | Needed by |
|---|---|---|
| `room_type_id` | a room type; primary key together with `date` | FR-13, INV-2 |
| `date` | a date; primary key together with `room_type_id` | FR-13, INV-2 |
| `action` | required, `accepted`, `modified` or `rejected` | FR-13 |
| `final_price` | required, a price from 1 to 1,000,000; equal to the recommended price when accepted | FR-13, FR-14, docs/11 "Limits" |
| `recommended_price` | required, a price from 1 to 1,000,000: the recommendation at that moment | FR-14 |
| `decided_by` | required, a user | INV-2 |

## notifications

| Column | Rule | Needed by |
|---|---|---|
| `id` | primary key; a higher number is newer | OP-8, OP-9 |
| `user_id` | required, a user; unique together with `event_id` and `change` | FR-2, FR-15 |
| `event_id` | required, an event | FR-15 |
| `change` | required, `added` or `cancelled` | FR-15, SCR-5 |
| `is_read` | required, 0 or 1; a new notification is unread | FR-15, OP-9 |

## notification_dates

| Column | Rule | Needed by |
|---|---|---|
| `notification_id` | a notification; primary key together with `date` | FR-15 |
| `date` | a date; primary key together with `notification_id` | FR-15, SCR-5 |

The affected dates may have gaps, for example when one day of an event already had the highest score. A first and a last date would not be enough.

## sessions

A row exists from sign-in until sign-out. After 12 hours the session has ended (ADR-011), and the next successful sign-in removes its row.

| Column | Rule | Needed by |
|---|---|---|
| `token_hash` | primary key; the hash of the key in the cookie, never the key itself | FR-1, OP-1, ADR-011 |
| `user_id` | required, a user | FR-1, OP-17 |
| `expires_at` | required, a date with a time, in UTC | FR-1, ADR-011 |

## What has no table

- **Recommendation.** It is calculated from the room type, the season, the holidays and the confirmed events every time it is needed (docs/06, "Entities"). A stored copy could be out of date.
- **An undecided day.** It is a day without a row in `decisions` (docs/06, "State transitions").

Alembic adds a table of its own, `alembic_version`, with the number of the last migration.

## Rules the server must check

SQLite accepts a row that breaks one of these rules.

| Rule | Why the database does not check it | Where it is checked |
|---|---|---|
| A recommended price stays within the limits (INV-1) | Recommendations are not stored | Pricing, when it calculates a price |
| Only a manager of that hotel decides (INV-2) | The rule needs three tables | OP-7 |
| Only confirmed events count (INV-3) | It is about reading, not storing | Events, which gives only confirmed events to Demand |
| A rejected event never becomes a draft or confirmed again (docs/06, "State transitions") | The database sees only the new status | Events, in OP-13, OP-14 and OP-15 |
| A confirmed event is in Kazan and has not ended (FR-5) | It depends on today's date and on spelling | OP-14 |
| After reject, the final price is the base price (FR-13) | The base price is in another table | OP-7 |
| Seasons do not overlap (docs/06, "Relations") | SQLite has no such rule | The setup command |

## Deleting

Version 1 deletes nothing that a user has entered (docs/06, "Deleting"). All relations refuse to delete a row that another row points to:

- `users` and `room_types` point to `hotels`
- `decisions` point to `room_types` and `users`
- `notifications` point to `users` and `events`
- `notification_dates` point to `notifications`

Two kinds of rows are removed. A session points to a user, and its row is removed at sign-out or when the password of the user changes. Every successful sign-in also removes all sessions that have ended. Holidays and seasons are replaced by the setup command, and no other row points to them.

SQLite checks relations only after `PRAGMA foreign_keys = ON`, and this has to be repeated for every new connection.

## Columns that no requirement needs

These were considered and left out.

- **The time of a decision.** No requirement and no screen uses it.
- **The time an event or a notification was created.** "Newest first" works with `id`.
- **Who confirmed an event.** There is only one administrator (docs/01, "Second user").
