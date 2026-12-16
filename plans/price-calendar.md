# Plan: the price calendar

Status: draft. Someone who did not write it still has to review it (Lesson 5, prompt K5.4).

What this slice contains and what it leaves out is in docs/12, "First slice". This plan contains no code.

## How every phase ends

1. `make check` runs. The tests of this phase pass, and all earlier tests still pass. Only tests of later phases may still fail.
2. I do the proof of the phase by hand. It takes less than five minutes.
3. One commit, "Phase N: title", and three lines in `docs/generation-log.md`.

## Before phase 1 (Lesson 6)

- [ ] `.gitignore` keeps `.env`, database files and generated files out of the repository
- [ ] `make check` runs the build, the type checks, the style checks and all tests, and fails if one of them fails. `README.md` describes it under "Checks"
- [ ] Every requirement of the slice has a failing test, listed in `tests/TRACEABILITY.md`

## Phase 1. The database refuses wrong rows

- [ ] One migration creates all ten tables of docs/schema-draft.md with all their rules
- [ ] Relations between tables are checked on every connection
- [ ] The path of the database file and our own address come from the environment variables `DATABASE_PATH` and `PUBLIC_ADDRESS`. `.env.example` lists them without real values
- [ ] The server does not start when one of them is missing, and names it

**Proof:** `make check` tries every kind of wrong row in docs/schema-draft.md, and each one is refused. The tests use the tables made by the migration, not tables made in another way. Then start the server without `DATABASE_PATH`: it stops and names the variable.

**Covers:** NFR-3, INV-2, INV-3

All ten tables are created now, although this slice uses seven. After the first migration the structure is frozen (docs/12, "Boundaries"), and the whole draft has been tested together.

## Phase 2. One command fills the database

- [ ] The setup command reads hotels, accounts, holidays and seasons from CSV files in `data/`
- [ ] The accounts file names the environment variable that holds each password. Passwords are stored as hashes
- [ ] A file with a mistake is refused as a whole, and the message names the file and the line
- [ ] The command counts the rows in the database, not in the files, and prints the numbers. It also prints the last day that the holidays and the seasons cover
- [ ] A second command adds sample data: two hotels, one of them without room types, a manager for each, an administrator, three room types, and about 20 invented events, including one draft and one rejected event. It does nothing when the database already has room types or events
- [ ] A large version of the sample data has 10 room types and 300 confirmed events

**Proof:** run the setup command twice. It prints the same numbers both times. Then make two seasons overlap in the file and run it again: it names the line, and the numbers do not change. Run the sample command twice: the second time it adds nothing.

**Covers:** FR-16

**Needs me:** the seasons of Kazan with their levels, and the impact of each public holiday. Until then the files contain example values.

## Phase 3. Every day gets the right score and price

- [ ] Demand adds the points of the season, the holidays and the confirmed events of a day, up to 100
- [ ] Pricing turns the level into a price, with the rounding and both limits of docs/06
- [ ] "Today" is the date in Kazan, also when the clock of the server still shows the day before

**Proof:** `make check` shows the exact numbers of FR-8, FR-9 and FR-10: scores 15, 50 and 75, and prices 3,000, 3,500, 4,000 and 3,800 RUB. A day with more than 100 points has a score of 100. A draft and a rejected event change nothing. When the clock of the server shows 23:30 UTC, the first day is already the next date. Then change one of the points in the code: a test fails. Change it back.

**Covers:** FR-8, FR-9, FR-10, NFR-5, INV-1, INV-3

## Phase 4. The server answers, refuses and logs in one form

- [ ] OP-16 reads from one of our tables, so it answers "ok" only when the database and its tables are there
- [ ] Every refusal has the form described in docs/11
- [ ] Every operation writes one log line with the five fields of NFR-6

**Proof:** ask for the health check: "ok". Start the server with an empty file as its database: `unavailable`. Ask for an address that does not exist: the refusal has a code, a message and a request id, and the same id is in the log.

**Covers:** NFR-6

## Phase 5. A user can sign in and out

- [ ] OP-1 starts a session and sets the cookie of ADR-011, OP-2 ends it, OP-17 gives the role
- [ ] Only one password is checked at a time, because each check needs about 64 MB of memory (ADR-011)

**Proof:** in the terminal, sign in as a sample manager, ask for the role, sign out, and ask again with the same cookie: `not_signed_in`. The log has one line for each of the four requests, and the password is in none of them.

**Covers:** FR-1, NFR-6

## Phase 6. The server gives the calendar

- [ ] OP-3 gives the room types of the manager's hotel in alphabetical order
- [ ] OP-5 gives 365 days in a row, starting today, each with a level and a price

**Proof:** `make check` counts the days and measures the time with the large sample data. Then take three days from the answer, one of each level, and calculate them on paper with the tables in docs/06.

**Covers:** FR-12, NFR-1

## Phase 7. Nobody gets data that is not theirs

- [ ] Every operation except OP-1 and OP-16 refuses without a session and with a session that has ended
- [ ] OP-3 and OP-5 refuse an administrator
- [ ] OP-5 answers for a room type of another hotel exactly as for an id that does not exist
- [ ] A change without our own address in its `Origin` header is refused
- [ ] One test goes through all operations that the server really has. A new operation without a check makes it fail

**Proof:** in the terminal, as the manager of the second hotel, ask for a room type of the first one: `not_found`. Then remove the hotel check in the code: a test fails. Put it back.

**Covers:** FR-1, FR-2

## Phase 8. The sign-in screen

- [ ] SCR-1 in its normal, loading and error state, as in docs/08
- [ ] A manager continues to the calendar page, which is still empty in this phase. An administrator sees that their part is not built yet
- [ ] The menu has only Calendar and Sign out
- [ ] After a reload the user is still signed in and sees the same screen
- [ ] `make check` creates the types of the server's answers again (ADR-010)
- [ ] `make check` opens the screen in the engines of Chrome, Safari and Firefox, at 360 and at 1280 pixels

**Proof:** in the browser, a wrong password shows the message and keeps the email, the right one opens the calendar page, a reload stays there, and Sign out returns to the sign-in. Then rename a field on the server: `make check` fails. Change it back.

**Covers:** FR-1, NFR-2

## Phase 9. The calendar in four states

- [ ] SCR-2 in its four states, as in docs/08, without the parts that docs/12 leaves out
- [ ] Normal: 12 months for one room type, with the level as a word and the price on every day, and a way to choose another room type
- [ ] Empty: "No room types yet", without a link
- [ ] Loading: an empty calendar grid
- [ ] Error: "The calendar could not be loaded", with "Try again"
- [ ] `make check` opens all four states in the three engines and at both widths, and nothing scrolls sideways

**Proof:** in the browser, the manager of the first sample hotel sees the normal state, and the manager of the second one the empty state. With a slow connection, set in the browser's developer tools, the loading state appears. For the error state, leave the calendar open, stop the server and choose another room type. Start the server and press "Try again": the calendar comes back.

**Covers:** FR-12, NFR-1, NFR-2

## Phase 10. The website is published

This phase comes after the check and the audit of Lessons 8 and 9.

- [ ] The container runs on this computer with the limits of the Amvera plan: 0.25 of a processor and 0.5 GB of memory. With the large sample data the calendar still appears in under 2 seconds
- [ ] On Amvera the database file is in `/data`
- [ ] Every start runs the migration, then the setup command, then the server
- [ ] With `SAMPLE_DATA=yes` the start also adds the sample data, because managers cannot add room types yet
- [ ] The passwords are long, random and stored as secrets in Amvera
- [ ] FastAPI's own pages are switched off (docs/10, "Rules")

**Proof:** open the public address on a phone and sign in. Publish the same version again and reload the page: the manager is still signed in. Only the session can show that the file survived, because the start would create everything else again. Then open `/docs`: it is not found.

**Covers:** FR-1, NFR-1, NFR-3, NFR-7

**Needs me:** the Amvera account, the payment, the secret values, and Docker running on this computer.

## Risks

| Risk | What the plan does |
|---|---|
| A test passes although the rule is missing | In phases 3, 7 and 8 I break one rule on purpose, and a test must fail |
| The database is stored in the wrong place and disappears later | The session in the proof of phase 10 shows it at once |
| SQLite creates a new, empty file when the real one is missing | The health check reads from one of our tables (phase 4) |
| The server's clock is not in Kazan's time zone | A test in phase 3 sets the clock to 23:30 UTC |
| After the last day in the files, every day silently counts as a normal day without holidays | The setup command prints the last covered day (phase 2) |
| This computer is much faster than the server on Amvera | Phase 10 measures the speed with the limits of the plan |
| Many sign-ins at once use up the memory | One password check at a time (phase 5). The other sign-ins wait |
| Safari may treat the cookie differently on this computer, where there is no HTTPS | Phase 8 tests the sign-in in all three engines |
| The account on Amvera is not ready in time | Phases 1 to 9 do not need it |

## Rejected findings

None yet. After the review, every finding that I reject is listed here with my reason.
