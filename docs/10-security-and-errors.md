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
- **Sessions** end at sign-out or after 12 hours. The server checks the time itself, because a copied cookie does not expire. When the password of an account is changed, all its sessions end. A sign-in with the old password that is not finished at this moment is refused (ADR-014). The browser keeps the key in a cookie that JavaScript cannot read (ADR-011) and that no other website can replace (ADR-013). The server ignores a cookie whose name only looks like ours.
- **Unknown emails:** an unknown email takes as long as a wrong password, so the time does not reveal who has an account.
- **Many sign-ins at once:** only one password is checked at a time, because each check needs about 64 MB of memory (ADR-011). The other sign-ins wait, and everything else keeps working meanwhile.
- **Large requests** are refused as soon as their size is known (docs/11, "Limits"). Otherwise anyone could fill the memory of the server without signing in. A sign-in has a much smaller limit, because many of them can wait at the same time (ADR-014).
- **A very long `Accept` header** is refused when somebody opens a page (docs/11, "Limits"). The server takes this header apart, and nobody else gets an answer meanwhile.
- **Other websites:** a request that changes something must name our own address in its `Origin` header. Otherwise the server refuses with "not allowed" (ADR-011). No other website can show our pages inside its own (ADR-013).
- **After signing out,** no prices stay in the cache of the browser, because it may not keep an answer of an operation (docs/11, "Answers").
- **Announcement text is not trusted.** It may contain mistakes or instructions aimed at the AI. The answer of YandexGPT is used only if it has the expected fields. Then it goes through the checks of FR-5, and an administrator must confirm it. The text is always shown as plain text.
- **FastAPI's own pages** (`/docs`, `/redoc` and `/openapi.json`) are switched off. They would be open to everyone, and FR-1 allows only sign-in and the health check without a session. The telemetry of FastAPI stays off, and nothing is sent.
- **The files of the screens** are open to everyone, because nobody could sign in without them. They contain no data. Everything that a screen shows comes from an operation.
- **Passwords** are stored only as an Argon2 hash (ADR-011). The setup files contain no passwords, only the names of the environment variables that hold them. The setup command refuses a password that is missing, too short or too long, and names its variable.
- **Keys** are read only from environment variables. The file `.env` is never committed. `.env.example` lists the names without real values.
- **Logs** never contain the values of a request or of a database row, also not inside the text of an error (NFR-6). Only the messages of the setup command repeat a wrong value of its files, or the hotel of an account, so that the developer finds the mistake. This is one more reason to write no password into these files.

## Errors

| Situation | Code | What the user sees | What the system does |
|---|---|---|---|
| Wrong email or password | `wrong_credentials` | "Wrong email or password", without saying which one | Starts no session |
| No session | `not_signed_in` | The sign-in screen | Refuses |
| Wrong role, or a change that starts on another website | `not_allowed` | "You are not allowed to do this" | Refuses, changes nothing |
| Unknown id, or an id that belongs to someone else | `not_found` | "Not found" | Refuses, changes nothing |
| Wrong or missing value | `invalid_input` | A message that names the field. The typed values stay. A request that is not JSON has no field to name | Saves nothing |
| The action does not fit the current state, or a duplicate | `conflict` | A message that says why | Saves nothing |
| YandexGPT is slow, unavailable or returns something unusable | none | A draft with empty fields | Logs the failure without the announcement text |
| The database is unavailable, or something else fails that nobody expected | `unavailable` | "Something went wrong. Try again", with the request id | Logs the failure with the same request id. When our tables cannot be read, the health check fails too. A running server keeps the file open, so it does not notice that somebody has deleted it |

When docs/08 gives a screen its own words for a failure, such as "The calendar could not be loaded", they replace the text of this table.

`not_signed_in` says "Sign in first", and `invalid_input` says "Some values are missing or wrong". Next to a field stands "Fill in this field", "This text is too long" or "This value is wrong".

The log has one JSON object in every line. After an unexpected failure it also names the kind of the error and the places in the code. A request that is no operation is called `page` or `unknown`.

## Not protected in version 1

- The number of sign-in attempts is not limited. For this reason passwords have at least 12 characters (docs/11, "Limits"). Many attempts at once make all other sign-ins wait. With the limits of Amvera every attempt takes about 1.4 seconds, so 150 at once block the sign-in for more than three minutes. Everything else keeps working meanwhile.
- A forgotten password can be changed only by the developer.
- An account that is removed from `accounts.csv` still works, because the setup command never removes one (docs/06, "Deleting"). To close an account, the developer keeps its line, gives its variable a new random password and runs the setup command. This also ends its sessions.
- Another website under the shared address of Amvera can sign a visitor out, or lock them out until they delete their cookies. It needs only many cookies of its own, and it can read nothing. Only an address of our own would prevent this (ADR-013, option C).
- Inside its container the server has all rights (the user `root`), because Amvera's documentation does not say whether another user may write into `/data`.
