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

The setup command (FR-16) runs every time the server starts, and the developer can also run it by hand. It is not an operation that users can call.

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
