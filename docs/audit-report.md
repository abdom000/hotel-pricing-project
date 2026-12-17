# Audit report of the price calendar

Lesson 9. On 2026-12-17, an agent that had not written the code searched for missing permission checks, for things that nobody asked for, and for secrets. It worked on a copy of commit `e0bdcfd`. Line numbers belong to this commit. Findings 1, 2, 3, 5, 6, 9 and 12 were repeated with other programs before anything about them was changed.

## Judgement

Nobody can read or change data without a session, with the wrong role, or of another hotel. No key and no password is in the files or in the history. The weak side was different: one person without an account could stop the website, and no document said so (findings 1 and 2). Both are corrected. Such a person can still make everybody else wait for the sign-in (docs/10, "Not protected in version 1").

## Where every permission is checked

Every check is on the server. The screens only hide what the server refuses anyway.

| Operation | Checked in | What was sent | Answer |
|---|---|---|---|
| `sign_in` | `Origin`: `guard.py:24`. Password: `operations.py:77`, `access.py:96` | 28 kinds of `Origin` | 25 refused with 403 and no new session. Only our own address is accepted |
| `sign_out` | `Origin`: `guard.py:24`. Session: `operations.py:86`, `access.py:119` | The same, and the cookies below | 403 or 401, and the session survives a refused request |
| `get_session` | Session: `operations.py:86` | The cookies below | 401 |
| `list_room_types` | Session: `operations.py:86`. Role: `operations.py:101`. Hotel: `pricing.py:39` | The cookies below, and an administrator | 401, and 403 for the administrator |
| `get_calendar` | The same. Hotel: `operations.py:178`, `pricing.py:50` | The same, and about 60 ways to write a foreign id | 401, 403, and 404 for a foreign id, exactly as for an unknown one |
| `health` | Open to everyone (FR-1) | Other methods | 404 |

**Cookies:** none, invented, empty, very long, shortened, with other letters, the stored hash instead of the key, a similar name, two cookies, SQL, the key in the address, a session after signing out, and one that had ended a second ago.

## Findings

### Corrected

Every correction is one commit, and [generation-log.md](generation-log.md) lists them.

| No. | Finding | Correction |
|---|---|---|
| 2 | One request for a page with a very long `Accept` header stopped everybody else: 0.17 seconds for 60,000 commas on a fast computer | Longer than 1,000 characters is refused: 0.001 seconds (docs/10, docs/11, `pages.py`) |
| 4 | An account that is removed from `accounts.csv` still works, and no document said how to close one | docs/10, "Not protected in version 1" |
| 6 | When a text in the database is damaged, Python repeats it, so the log could show the hash of a password | Only errors of SQLite itself keep their text (`log.py`) |
| 9 | A neighbour under the shared address of Amvera can sign a visitor out, or lock them out, with many cookies. It can read nothing | docs/10, "Not protected in version 1". Only an address of our own would prevent it |
| 16 | `git add .` would have taken `.env.local`, `hotel.db.bak` or `server.log` | `.gitignore` |
| 10, 11, 12, 14 | Invisible characters and stray quotation marks in the setup files, a port such as `:08000`, and answers that our code does not write | Already corrected in Lesson 8 (findings 1, 11, 14 and 25 in [validation-report.md](validation-report.md)) |

### Corrected with my permission

AGENTS.md reserves these changes for me. I agreed to all four on 2026-12-17, and [ADR-014](adr/014-corrections-after-the-audit.md) is their record.

| No. | Finding | Correction |
|---|---|---|
| 1 | Many sign-ins at once, each with 100,000 bytes, fill the memory, without an account. docs/10 promised that this cannot happen. In the container with the limits of Amvera, 150 of them filled the 500 MB, and 300 stopped the website after six seconds | A smaller limit only for the sign-in: 5,000 bytes. The longest correct one has about 4,600. Now 300 at once need 180 MB, and the website keeps running. One existing test changed, because it sent a sign-in of 100,000 bytes |
| 3 | When the password changed while somebody signed in with the old one, this session survived (12 of 12 tries). docs/10 promises that all sessions end | The sign-in reads the stored hash once more, together with starting the session |
| 5 | After signing out, Chrome and Firefox still had the room types with their prices in the cache | `Cache-Control: no-store` for every operation. Now nothing is left there |
| 12 | The container started with a database outside `/data`, and the next deployment would have deleted it | `start.sh` refuses such a path |

### Not corrected

| No. | Finding | Why |
|---|---|---|
| 7 | Every commit contains my name and my email address | This is normal for git, but the repository is public. Only a new history could change it, and I decide that |
| 8 | A password in a wrong column of `accounts.csv` would appear in the message of the setup command | Only the developer writes this file. The message has to name the wrong value, and existing tests check it. docs/10 now says so |
| 10 | A database file that is damaged or locked ends a command with a Python traceback | Its last line names the reason, and nothing is changed |
| 11 | The setup command accepts an email without "@", weak passwords and any name of a variable | Only the developer writes this file, and no document forbids it |
| 13 | While another program keeps the database for more than five seconds, reading is refused too | Harmless with up to 5 hotels (docs/05, "Constraints") |
| 15 | Some usual headers are missing, for example `Strict-Transport-Security` | No document asks for them. The cookie is never sent without HTTPS (ADR-013) |

## What no document mentions

There is no operation, no screen, no setting and no column that nobody asked for. But the documents were silent about the following. On 2026-12-17 I accepted every line: the sentences are now in the documents, and the last two things are removed.

| No. | What | Proposal |
|---|---|---|
| 1 | An unknown email takes as long as a wrong password | docs/10, "Rules": "An unknown email takes as long as a wrong password, so the time does not reveal who has an account." |
| 2 | FastAPI contains a telemetry part | docs/10, "Rules": "The telemetry of FastAPI stays off, and nothing is sent." |
| 3 | The texts of two refusals and of wrong fields | docs/10, "Errors": "`not_signed_in` says 'Sign in first', and `invalid_input` says 'Some values are missing or wrong'. Next to a field stands 'Fill in this field', 'This text is too long' or 'This value is wrong'." |
| 4 | More fields in the log | docs/10, "Errors": "The log has one JSON object in every line. After an unexpected failure it also names the kind of the error and the places in the code. A request that is no operation is called `page` or `unknown`." |
| 5 | What happens around the session | docs/08, "Rules for all screens": "With the button Back, a page asks again who is signed in. After a session has ended, the next sign-in leads back to the same room type. When signing out fails, the user stays signed in and sees an error." |
| 6 | Two texts of the calendar, and the cursor in a wrong field | docs/08: "While the calendar loads, the screen says 'Loading the calendar'. Above the months stands 'Demand level and recommended price in roubles'. After a wrong value, the cursor moves to its field." |
| 7 | What the server ignores | docs/11, "How the screens call the operations": "Another method on one of these addresses is refused with `not_found`. Spaces around the email and unknown fields are ignored." |
| 8 | `Cache-Control: no-cache` for the files of the screens | docs/11, "Answers": "Browsers must ask whether a file of the screens has changed before they use their own copy." |
| 9 | The setup command is more patient than described | docs/11, "Setup files": "The command names all mistakes of the four files in one run. It accepts files of spreadsheet programs, empty lines and spaces around a value." |
| 10 | Only one administrator (finding 21 of Lesson 8) | docs/11, "Setup files": "There is one administrator (docs/01, 'Second user'). The command does not check this." |
| 11 | The command `python -m hotel_pricing.description` | docs/11, "Commands": "`python -m hotel_pricing.description` prints the description of all operations. Only `make types` uses it (ADR-010)." |
| 12 | Files of the server outside the four modules | docs/09, "Modules": "Besides the four modules there are files without rules of the business. They start the server, check and answer requests, write the log, open the database and run the commands." |
| 13 | Packages that docs/09 does not name | docs/09, "Technology": "uvicorn runs the server, pwdlib makes the Argon2 hashes, and tzdata contains the time zones. httpx2 sends the requests of the tests, and python-dotenv reads `.env` on this computer." |
| 14 | How long an operation waits for the database | docs/09, "Known risks": "An operation waits up to five seconds for the database. Then it is refused with `unavailable`." |
| 15 | The table `alembic_version` | schema-draft, "What has no table": "Alembic adds a table of its own, `alembic_version`, with the number of the last migration." |
| 16 | The correction of a wrong test (finding 29 of Lesson 8) | docs/12, "Boundaries": "The correction of a wrong test needs my permission and an entry in generation-log.md, but no decision record." |
| 17 | The header `server: uvicorn` in every answer | Remove it. It only tells strangers which program runs |
| 18 | The package `certifi` in `constraints.txt` | Remove it. Nothing needs it |

## Secrets and the log

All 241 versions of files and all 31 commits were searched for keys, tokens, passwords, hashes, connection strings and random-looking values. There are none. All accounts and hotels are invented. The built screens contain no setting.

These are all places that write something:

| Place | Writes | Private values |
|---|---|---|
| `log.py:47` | One line for every request | No, since finding 6 is corrected |
| `__main__.py:51` | What a command has done: numbers, last days, the path of the database | No |
| `__main__.py:53` | Mistakes in settings and setup files | The wrong value (docs/10, "Rules") |
| `start.sh:9` | A wrong value of `SAMPLE_DATA` | No |
| `description.py:18` | The description of the operations, on this computer only | No |
| uvicorn | Start, stop, and broken requests without their content | No |
