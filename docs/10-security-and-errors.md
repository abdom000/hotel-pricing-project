# Security and errors

## Who may do what

| Operations | Not signed in | Manager | Administrator |
|---|---|---|---|
| Sign in, health check | yes | yes | yes |
| Sign out, see your own role | no | yes | yes |
| Room types, calendar, day, decisions, notifications | no | own hotel only (ADR-004) | no |
| Announcements, drafts, confirming and rejecting events | no | no | yes (ADR-003) |

A manager sees confirmed events only as factors on the day screen and by name in notifications.

## Rules

- **Wrong role:** the server refuses with "not allowed" and changes nothing.
- **Someone else's data:** for another hotel's room type, or another manager's notification, the server answers "not found", the same as for data that does not exist. The answer does not reveal that the id belongs to someone else.
- **Sessions** end at sign-out or after 12 hours. The browser keeps the key in a cookie that JavaScript cannot read (ADR-011).
- **Other websites:** a request that changes something must name our own address in its `Origin` header. Otherwise the server refuses with "not allowed" (ADR-011).
- **Announcement text is not trusted.** It may contain mistakes or instructions aimed at the AI. The answer of YandexGPT is used only if it has the expected fields. Then it goes through the checks of FR-5, and an administrator must confirm it. The text is always shown as plain text.
- **FastAPI's own pages** (`/docs`, `/redoc` and `/openapi.json`) are switched off on the published website. They would be open to everyone, and FR-1 allows only sign-in and the health check without a session.
- **Passwords** are stored only as an Argon2 hash (ADR-011). The setup files contain no passwords, only the names of the environment variables that hold them.
- **Keys** are read only from environment variables. The file `.env` is never committed. `.env.example` lists the names without real values.

## Errors

| Situation | Code | What the user sees | What the system does |
|---|---|---|---|
| Wrong email or password | `wrong_credentials` | "Wrong email or password", without saying which one | Starts no session |
| No session | `not_signed_in` | The sign-in screen | Refuses |
| Wrong role, or a change that starts on another website | `not_allowed` | "You are not allowed to do this" | Refuses, changes nothing |
| Unknown id, or an id that belongs to someone else | `not_found` | "Not found" | Refuses, changes nothing |
| Wrong or missing value | `invalid_input` | A message that names the field. The typed values stay | Saves nothing |
| The action does not fit the current state, or a duplicate | `conflict` | A message that says why | Saves nothing |
| YandexGPT is slow, unavailable or returns something unusable | none | A draft with empty fields | Logs the failure without the announcement text |
| The database is unavailable | `unavailable` | "Something went wrong. Try again", with the request id | Logs the failure. The health check fails |

## Not protected in version 1

- The number of sign-in attempts is not limited. For this reason passwords have at least 12 characters (docs/11, "Limits"). Many attempts at once make all other sign-ins wait.
- A forgotten password can be changed only by the developer.
