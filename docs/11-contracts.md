# Contracts

## Rules for every operation

Except for OP-1 and OP-16, every operation refuses with `not_signed_in` when there is no session, with `not_allowed` when the role is wrong, and with `not_found` when an id is unknown, belongs to another hotel, or is the notification of another manager. A request that changes something, including OP-1, is also refused with `not_allowed` when it does not name our own address in its `Origin` header (ADR-011). The table lists only the other reasons to refuse. The codes are described in docs/10.

## Operations

| ID | Operation | Who | Input | Result | Also refuses when | Requirements |
|---|---|---|---|---|---|---|
| OP-1 | `sign_in` | Everyone | email, password | A session and the role | `wrong_credentials`: wrong email or password. `invalid_input`: one of them is missing or too long | FR-1 |
| OP-2 | `sign_out` | Manager, administrator | none | The session ends | never | FR-1 |
| OP-3 | `list_room_types` | Manager | none | The room types of the manager's hotel, in alphabetical order | never | FR-2, FR-3 |
| OP-4 | `save_room_type` | Manager | id (only to change one), name, base price, maximum price | The saved room type | `invalid_input`: a rule of FR-3 is broken. `conflict`: the hotel already has a room type with this name | FR-2, FR-3 |
| OP-5 | `get_calendar` | Manager | room type id | 365 days: date, level, price, decided or not, changed or not | never | FR-2, FR-8, FR-9, FR-10, FR-12, FR-14 |
| OP-6 | `get_day` | Manager | room type id, date | Score, level, factors with points, recommended price, decision if there is one | `invalid_input`: the date is not on the calendar | FR-2, FR-8, FR-11, FR-14 |
| OP-7 | `decide` | Manager | room type id, date, action (accept, modify or reject), price (only for modify) | The decision with the final price | `invalid_input`: unknown action, wrong price, or a date that is not on the calendar | FR-2, FR-13 |
| OP-8 | `list_notifications` | Manager | none | The manager's notifications, newest first | never | FR-2, FR-15 |
| OP-9 | `mark_notification_read` | Manager | notification id | The notification, marked as read | never | FR-2, FR-15 |
| OP-10 | `submit_announcement` | Administrator | announcement text | A draft event with the extracted fields and its problems | `invalid_input`: the text is empty or too long | FR-4, FR-5 |
| OP-11 | `list_events` | Administrator | status (optional) | Events, newest first | `invalid_input`: unknown status | FR-6 |
| OP-12 | `get_event` | Administrator | event id | The event with its announcement text and problems | never | FR-5, FR-6 |
| OP-13 | `update_draft` | Administrator | event id, changed fields | The draft with its remaining problems | `invalid_input`: a value is too long or not a date. `conflict`: the event is not a draft | FR-5 |
| OP-14 | `confirm_event` | Administrator | event id, impact (small, medium or large) | The confirmed event | `invalid_input`: no impact, or problems remain. `conflict`: the event is not a draft, or the same event is already confirmed | FR-5, FR-6, FR-7, FR-15 |
| OP-15 | `reject_event` | Administrator | event id | The rejected event | `conflict`: the event is already rejected | FR-6, FR-15 |
| OP-16 | `health` | Everyone | none | "ok", only when one of our tables can be read | `unavailable`: the database does not answer or has no tables | FR-1 |
| OP-17 | `get_session` | Manager, administrator | none | The role of the signed-in user | never | FR-1 |

The setup command (FR-16) is not an operation that users can call. The container runs it at every start, and the developer can also run it by hand. See "Commands" below.

## How the screens call the operations

The React application and the server agree on these addresses (ADR-009). A `GET` request never changes anything. Dates are written as `2026-12-31`, and prices are whole numbers of roubles.

| ID | Request |
|---|---|
| OP-1 | `POST /api/session` |
| OP-2 | `DELETE /api/session` |
| OP-3 | `GET /api/room-types` |
| OP-4 | `POST /api/room-types` to add, `PUT /api/room-types/{id}` to change |
| OP-5 | `GET /api/room-types/{id}/calendar` |
| OP-6 | `GET /api/room-types/{id}/days/{date}` |
| OP-7 | `PUT /api/room-types/{id}/days/{date}/decision` |
| OP-8 | `GET /api/notifications` |
| OP-9 | `POST /api/notifications/{id}/read` |
| OP-10 | `POST /api/events` |
| OP-11 | `GET /api/events` |
| OP-12 | `GET /api/events/{id}` |
| OP-13 | `PATCH /api/events/{id}` |
| OP-14 | `POST /api/events/{id}/confirm` |
| OP-15 | `POST /api/events/{id}/reject` |
| OP-16 | `GET /health` |
| OP-17 | `GET /api/session` |

Every refusal has the same form: `code`, `message`, `request_id`, and `fields`, a list with the name and the message of each wrong field.

| Code | HTTP status |
|---|---|
| `wrong_credentials` | 401 |
| `not_signed_in` | 401 |
| `not_allowed` | 403 |
| `not_found` | 404 |
| `conflict` | 409 |
| `invalid_input` | 422 |
| `unavailable` | 503 |

An address under `/api` that is not in this table is refused with `not_found`. So is an id that is not a number, such as `abc`, and another method on one of these addresses. Spaces around the email and unknown fields are ignored. All other addresses belong to the screens: whoever opens one in a browser gets the page, and the page says when the address does not exist (docs/08, "Rules for all screens"). Every operation can also be refused with `unavailable`, when something fails that nobody expected (docs/10, "Errors").

## Answers

The answers are JSON. Every answer, also a refusal, has the header `Content-Security-Policy: frame-ancestors 'none'` (ADR-013). Every answer of an operation and every refusal also has the header `Cache-Control: no-store` (ADR-014). Browsers must ask whether a file of the screens has changed before they use their own copy (`no-cache`). No answer names the program that runs the server. Only a request that is not correct HTTP gets another answer, a plain text with status 400, because it never reaches our code. No browser sends such a request. This table grows with every slice (docs/12). The operations that are missing here are not built yet.

| ID | Answer |
|---|---|
| OP-1, OP-17 | `{"role": "manager"}` or `{"role": "administrator"}`. OP-1 also sets the cookie `__Host-session` (ADR-011, ADR-013) |
| OP-2 | Nothing (status 204) |
| OP-3 | A list of `{"id", "name", "base_price", "max_price"}`. For the alphabetical order, capital letters make no difference and "Ё" counts as "Е" |
| OP-5 | A list of 365 `{"date", "level", "price"}`. The first one is today in Kazan. The level is `low`, `medium` or `high` |
| OP-16 | `{"status": "ok"}` |

## The same request sent twice

- `sign_in`: there are two sessions, and each one works until it ends.
- `sign_out`: the second request is refused with `not_signed_in`.
- `save_room_type` for a new room type: the second request is refused with `conflict`. There is still one room type.
- `decide`: the second decision replaces the first. There is still one decision for the day.
- `submit_announcement`: there are two drafts. FR-7 allows only one of them to be confirmed.
- `confirm_event` and `reject_event`: the second request is refused with `conflict`, and nobody is notified again.
- `mark_notification_read`: nothing changes.

## Limits

| Value | Limit |
|---|---|
| Email | up to 254 characters |
| Password | 12 to 128 characters |
| Name of a room type | 1 to 60 characters |
| Event name, city and venue | up to 200 characters each |
| Event description | up to 2,000 characters |
| Announcement text | 1 to 10,000 characters |
| Any price | a whole number from 1 to 1,000,000 roubles |
| The body of a request | up to 100,000 bytes. A larger one is refused with `invalid_input`, as soon as its size is known |
| The body of a sign-in | up to 5,000 bytes. A larger one is refused in the same way (ADR-014) |
| The `Accept` header of a request for a page | up to 1,000 characters. A longer one is refused with `invalid_input` |

## Commands

The developer runs them on the server, as `python -m hotel_pricing <command>`. Python finds them only with `PYTHONPATH=server`, which the Makefile and the container set themselves.

| Command | What it does |
|---|---|
| `migrate` | Creates the tables, or brings them up to date. Running it again changes nothing |
| `setup` | Loads the setup files from the folder `data` (FR-16). `--data` names another folder |
| `sample small`, `sample large` | Adds invented room types to the first hotel, and invented events for the whole city, for trying the website. It does nothing when the database already has room types or events |
| `serve` | Starts the server. `--host` and `--port` change where it listens. It does not start when the screens are not built yet |

`python -m hotel_pricing.description` prints the description of all operations. Only `make types` uses it (ADR-010).

All commands need two settings. A command that misses one, or finds a wrong one, names it and stops (NFR-3).

| Setting | Value |
|---|---|
| `DATABASE_PATH` | The file of the database as a full path, such as `/data/hotel.db`. Its folder must exist. A path without the first `/` is refused: on Amvera it would work until the next deployment, and then all data would be gone (ADR-012) |
| `PUBLIC_ADDRESS` | Our own address, exactly as a browser writes it in the `Origin` header (ADR-011), such as `https://hotel.example`: small letters, and no slash or path at the end. `http://` is accepted only for `localhost`, because everywhere else the cookie of ADR-011 needs HTTPS |

### The container

The website is published as one container (ADR-012). At every start it runs `migrate`, `setup` and `serve`, one after the other. When one of them fails, the container stops, and its log names the reason. The server listens on port 8000. `DATABASE_PATH` has to name a file in the folder `/data`, which comes from outside the container. With another path, or without this folder, it does not start. Otherwise the next deployment would delete the database (ADR-012, ADR-014).

One more setting exists only for the container:

| Setting | Value |
|---|---|
| `SAMPLE_DATA` | `small` or `large` also runs the command `sample` at every start, because managers cannot add room types yet. Without a value nothing is added. Any other value is refused |

## Setup files

| File | Columns |
|---|---|
| `hotels.csv` | `name` |
| `accounts.csv` | `email`, `role`, `hotel` (empty for an administrator), `password_variable`: the name of the environment variable with the password |
| `holidays.csv` | `date`, `name`, `impact` |
| `seasons.csv` | `start_date`, `end_date`, `name`, `level` |

The values follow the rules of [schema-draft.md](schema-draft.md). The command reads all four files first. When one of them has a mistake, the command names the file and the line and changes nothing. A line break or another invisible character inside a value is also a mistake. Otherwise two stray quotation marks would hide all lines between them. The command names all mistakes of the four files in one run. It accepts files of spreadsheet programs, empty lines and spaces around a value.

There is one administrator (docs/01, "Second user"). The command does not check this.

At the end the command counts the hotels, accounts, holidays and seasons in the database. It also prints the last day that the holidays and the seasons cover, and it warns when the files have no holiday or no season for the year in which the calendar ends. Without them, every day of that year would silently count as an ordinary one.
