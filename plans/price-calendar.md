# Plan: the price calendar

Status: reviewed on 2026-12-16 by an agent that had not written it (Lesson 5, prompt K5.4). It had 48 findings. They are part of this version of the plan. Where the plan solves a problem in another way than the reviewer proposed, the reason is under "Rejected findings". The two protections of ADR-013 were decided later and added to phases 5 and 8.

What this slice contains and what it leaves out is in docs/12, "First slice". This plan contains no code.

## How every phase ends

1. `make check PHASE=N` passes. It builds the project, runs all checks, and runs the tests of phase N and of all earlier phases. The tests of later phases are left out, because their code does not exist yet. At the end of the slice, `make check` passes without a number.
2. I do the proof of the phase by hand. It takes less than five minutes. "Break" means: change the code for a moment, see the named check fail, and change it back.
3. One commit, "Phase N: title", and three lines in `docs/generation-log.md`.

Existing tests are never changed to make a phase pass (docs/12, "Boundaries").

## Before phase 1 (Lesson 6)

- [x] `.gitignore` keeps `.env`, database files and generated files out of the repository
- [x] `make check` runs the build, the type checks, the style checks and all tests. It fails if one of them fails, and it shows all problems in one run. `README.md` describes it under "Checks"
- [x] `make check` searches all files and the whole history for keys, passwords and the values in `.env`
- [x] Every requirement of the slice has a failing test, listed in `tests/TRACEABILITY.md`

**Covers:** NFR-3

## Phase 1. The database refuses wrong rows

- [x] One migration creates all ten tables of docs/schema-draft.md with all their rules
- [x] Relations between tables are checked on every connection
- [x] The path of the database file and our own address come from the settings `DATABASE_PATH` and `PUBLIC_ADDRESS`. `.env.example` lists them without real values
- [x] A command stops when a setting is missing or wrong, and names it (docs/11, "Commands")

**Proof:** `make check PHASE=1` compares the tables with docs/schema-draft.md, column by column. Then it tries wrong rows, and unusual rows that are correct, in the tables made by the migration. Every wrong row is a correct row with one change, and every rule of the database has to refuse at least one of them. By hand, start the server without `DATABASE_PATH` and then without `PUBLIC_ADDRESS`: it stops and names the missing one both times.

**Covers:** NFR-3, INV-2 (one decision for a day), INV-3

All ten tables are created now, although this slice uses seven. After the first migration the structure is frozen (docs/12, "Boundaries"), and the whole draft has been tested together.

## Phase 2. One command fills the database

- [x] The setup command reads the four files in `data/` (docs/11, "Setup files"). They contain two invented hotels and three accounts
- [x] Every run replaces all holidays and seasons, adds new hotels and accounts, and updates passwords. It never removes a hotel or an account and never moves an account to another hotel (docs/06, "Deleting")
- [x] Passwords come from environment variables and are stored only as hashes. One that is missing, too short or too long is refused. `.env.example` lists the variables
- [x] A file with a mistake is refused as a whole, and the message names the file and the line
- [x] The command counts the rows in the database, not in the files. It prints the numbers and the last covered day, and it warns when the calendar already shows a year without any holiday or season
- [x] The sample command adds three room types to the first hotel, none to the second, and about 20 invented events, including a draft and a rejected one. The large version has 10 room types, 300 confirmed events, a price of 1,000,000, and the longest text that each field allows. Both do nothing when the database already has room types or events
- [x] `make check` loads the real files of `data/` into an empty database

**Proof:** run the setup command twice: it prints the same numbers both times. Rename a holiday in the file and run it again: the numbers stay the same, and the old name is gone. Make two seasons overlap: the command names the line, and nothing changes. Look at one `password_hash`: it starts with `$argon2id$`. Run the sample command twice: the second time it adds nothing.

**Covers:** FR-16, NFR-7

## Phase 3. Every day gets the right score and price

- [x] Demand adds the points of the season, the holidays and the confirmed events of a day, up to 100
- [x] Pricing turns the level into a price, with the rounding and both limits of docs/06
- [x] "Today" is the date in Kazan, also when the clock of the server still shows the day before

**Proof:** `make check PHASE=3` shows the exact numbers of FR-8, FR-9 and FR-10. It also tries the edges: 30 points are Medium and 60 are High, 5,850 becomes 5,900, a price on a Low day is not rounded, a price never falls below the base price, and the last day of an event counts but the next one does not. Break the points of one factor and then the rounding: the test of that rule fails both times.

**Covers:** FR-8, FR-9, FR-10, NFR-5, INV-1, INV-3

## Phase 4. The server answers, refuses and logs in one form

- [x] OP-16 reads from one of our tables, so it answers "ok" only when the database and its tables are there
- [x] Every refusal has the form described in docs/11, also for an unknown address
- [x] Every operation writes one log line with the five fields of NFR-6, also when something fails that nobody expected. The text of an error contains no values (docs/10, "Rules")

**Proof:** ask for the health check: "ok". Start the server with an empty file as its database: `unavailable`. Ask for an address that does not exist: the refusal has a code, a message and a request id, and the same id is in the log.

**Covers:** NFR-6

## Phase 5. A user can sign in and out

- [x] OP-1 starts a session and sets the cookie of ADR-011, OP-2 ends it, OP-17 gives the role
- [x] No other website can replace the cookie, and browsers show none of our answers inside another website (ADR-013)
- [x] The server refuses a session 12 hours after its sign-in. Every sign-in removes the sessions that have ended
- [x] A missing or wrong value is refused with the name of its field. No refusal repeats what was typed
- [x] A request of more than 100,000 bytes is refused before it is read
- [x] Only one password is checked at a time. While 100 sign-ins wait, the health check still answers in under half a second

**Proof:** in the terminal, sign in with a wrong password (`wrong_credentials`), without an email (`invalid_input`, and the answer does not contain the password), and then correctly, with a capital letter in the email. The cookie is called `__Host-session` and has `HttpOnly`, `Secure` and `SameSite=Lax`, and its value is not in the database. Ask for the role, sign out, and ask again with the same cookie: `not_signed_in`. The log has one line for each request, and the password is in none of them.

**Covers:** FR-1, NFR-6

## Phase 6. The server gives the calendar

- [x] OP-3 gives the room types of the manager's hotel in alphabetical order
- [x] OP-5 gives 365 days in a row, starting with today in Kazan, each with a level and a price

**Proof:** `make check PHASE=6` counts the days, also at 23:30 UTC, and measures the time with the large sample data. Take three days from the answer, one of each level, and calculate them on paper with the tables in docs/06. Then ask for the room type `abc`: `not_found`.

**Covers:** FR-12, NFR-1

## Phase 7. Nobody gets data that is not theirs

- [x] Every operation except OP-1 and OP-16 refuses without a session and with a session that has ended
- [x] OP-3 and OP-5 refuse an administrator
- [x] OP-5 answers for a room type of another hotel exactly as for an id that does not exist
- [x] A change without our own address in its `Origin` header is refused
- [x] A cookie whose name only looks like ours is ignored (ADR-013)
- [x] One test goes through all operations that the server really has and compares them with docs/11. A new operation without a check makes it fail

**Proof:** in the terminal, as the manager of the second hotel, ask for a room type of the first one and for one that does not exist. Both answers are `not_found` and differ only in the request id. Sign out with a foreign `Origin` and without one: `not_allowed` both times. Break the hotel check, and then add an operation without any check: the permission tests fail both times.

**Covers:** FR-1, FR-2

## Phase 8. The server delivers the screens

- [ ] The server delivers the built screens (docs/09, "Two applications"). Every address of a screen can be reloaded, and an unknown address under `/api` is still refused
- [ ] After a new deployment, no browser keeps showing the old page
- [ ] Another website that tries to show the page inside its own gets nothing, in all three engines (ADR-013)
- [ ] `make check` creates the types of the server's answers from the server itself (ADR-010)
- [ ] `make check` opens the page in the engines of Chrome, Safari and Firefox, at 360 and at 1280 pixels. The tests use HTTPS, as the real website does

The page is almost empty in this phase. It asks OP-17 who is signed in and shows only the name of the application.

**Proof:** open the server's address in Chrome: the page appears, also after a reload of `/calendar`. Rename the field `role` on the server: the type check of the screens fails. Change it back.

**Covers:** NFR-2

## Phase 9. The sign-in screen

- [ ] SCR-1 in its normal, loading and error state, as in docs/08. When the server does not answer, it says "Something went wrong. Try again", not "Wrong email or password"
- [ ] Without a session, every address opens SCR-1. With one, an address that does not exist says so
- [ ] A manager continues to the calendar page, which is still empty in this phase. An administrator sees that their part is not built yet, and at the address of the calendar "You are not allowed to see this page"
- [ ] The menu has Calendar and Sign out for a manager, and only Sign out for an administrator
- [ ] After a reload the user is still signed in and sees the same screen

**Proof:** in Chrome or Firefox, a wrong password shows the message and keeps the email, the right one opens the calendar page, a reload stays there, and Sign out returns to the sign-in. Sign in as the administrator and open the address of the calendar. Sign out, stop the server and try to sign in: the message does not say that the password is wrong.

**Covers:** FR-1, NFR-2

## Phase 10. The calendar in four states

- [ ] SCR-2 in its four states, as in docs/08, without the parts that docs/12 leaves out
- [ ] Normal: all 365 days for one room type, with the level as a word and the price on every day. They touch 13 calendar months. Another room type can be chosen, and a late answer never puts the prices of one room type under the name of another
- [ ] Empty: "No room types yet", without a link
- [ ] Loading: an empty calendar grid
- [ ] Error: "The calendar could not be loaded", with "Try again", also when only the list of room types is missing
- [ ] `make check` opens all four states in the three engines and at both widths. Nothing scrolls sideways, and nothing is cut off, also with a price of 1,000,000

**Proof:** in the browser, the manager of the first hotel chooses another room type, and the prices change. The manager of the second hotel sees the empty state. With a slow connection, set in the browser's developer tools, the loading state appears. For the error state, leave the calendar open, stop the server and choose another room type. Start the server and press "Try again": the calendar comes back. Then sign out in a second tab and choose another room type in the first one: the sign-in opens.

**Covers:** FR-12, NFR-1, NFR-2

## Phase 11. The container runs on this computer

- [ ] One container contains the server and the built screens
- [ ] Every start runs the migration, then the setup command, then the server. When one of the first two fails, the server does not start
- [ ] `SAMPLE_DATA=small` or `SAMPLE_DATA=large` also adds the sample data, because managers cannot add room types yet
- [ ] The tests of phase 1 also pass inside the container, because its version of SQLite can be older than the one on this computer. Some versions accept 30 February when a rule does not expect it
- [ ] The container runs with the limits of the Amvera plan: 0.25 of a processor and 0.5 GB of memory. With the large sample data the calendar still appears in under 2 seconds

**Proof:** start the container with these limits and the large sample data, open the calendar, and read the time in the developer tools. Ask for `/docs`, `/redoc` and `/openapi.json` with `curl -i`: 404 each time. Replace the container by a new one with the same data folder: the manager is still signed in. Make a mistake in a season file and start again: the container stops, and its log names the line.

**Covers:** NFR-1, NFR-3, NFR-7

**Needs me:** Docker running on this computer.

## Phase 12. The website is published

This phase comes after the check and the audit of Lessons 8 and 9.

- [ ] `amvera.yaml` names the port and the folder `/data` (ADR-012). The database file is in `/data`, and SQLite keeps its usual journal mode, because Amvera advises against WAL there
- [ ] The passwords are long and random, contain only letters and digits, and are stored as secrets in Amvera
- [ ] The files in `data/` contain my seasons and holidays, not example values, at least until the end of January 2028
- [ ] A copy of the database can be downloaded and opened on this computer. `README.md` says how and when to do it (ADR-007)
- [ ] `README.md` says what to do before the first real hotel: switch `SAMPLE_DATA` off and delete the database file. Version 1 cannot remove the invented events, and they would change real prices
- [ ] docs/12, "Status", lists what is true of the running application

**Proof:** open the public address on a phone and sign in. In Amvera, start a new build and wait until the log shows the new start with the setup command. Reload the page: the manager is still signed in. Only the session can show that the file survived, because the start would create everything else again.

**Covers:** FR-1, NFR-2, NFR-3, NFR-7

**Needs me:** the Amvera account, the payment, the secret values, the seasons of Kazan with their levels, and the impact of each public holiday.

## Risks

| Risk | What the plan does |
|---|---|
| The deadline is the end of December 2026, and this slice is not all of version 1 | Phase 12 is finished by 23 December. Other requirements of version 1 come after it and are left out first. docs/12, "Status", says what is not built |
| A test passes although the rule is missing | In phases 3, 7 and 8 I break a rule on purpose, and the named check must fail |
| The database is stored in the wrong place and disappears later | The server does not start with a path that does not begin with `/` (phase 1), and the session in the proofs of phases 11 and 12 shows whether the file survived |
| SQLite creates a new, empty file when the real one is missing | The health check reads from one of our tables (phase 4) |
| The server's clock is not in Kazan's time zone | Tests in phases 3 and 6 set the clock to 23:30 UTC |
| After the last day in the files, every day silently counts as an ordinary one | The setup command prints the last covered day and warns (phase 2) |
| This computer is much faster than the server on Amvera | Phase 11 measures the speed with the limits of the plan |
| Many sign-ins at once use up the memory or stop everyone else | One password check at a time, and a test with 100 sign-ins (phase 5) |
| Safari refuses the cookie on this computer, where there is no HTTPS. Chrome and Firefox accept it | The cookie stays as ADR-011 and ADR-013 describe it. The tests run over HTTPS in all three engines, and by hand I use Chrome or Firefox |
| A wrong `PUBLIC_ADDRESS` makes the server refuse every sign-in | The server does not start with an address that no browser would send (phase 1) |
| The account on Amvera is not ready in time | Phases 1 to 11 do not need it |

## Rejected findings

No finding was rejected completely. For five of them the plan solves the problem in another way.

| Finding | Proposed by the reviewer | What the plan does instead, and why |
|---|---|---|
| 3. `make check` fails until the last phase | Mark the tests of later phases as "expected to fail" | `make check PHASE=N` leaves them out. With marks, every phase would have to change existing tests |
| 4. Safari refuses the cookie without HTTPS | Use HTTPS on this computer also for the proofs by hand | Only the tests use HTTPS. By hand, a certificate made on this computer would cause a warning in every browser |
| 7. A renamed hotel becomes a second hotel | A new column with a code for every hotel | The setup command refuses to move an account. No requirement needs to rename a hotel |
| 8. Nobody can check about 100 rules by eye | One line for every rule, to tick off by hand | A test compares the tables with docs/schema-draft.md, and every rule must refuse at least one row. A person would overlook a missing one |
| 45. "Not found in the text" is not true when YandexGPT did not answer | A new column that says whether it answered | One message that is true in both cases (docs/08) |
