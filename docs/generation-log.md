# Generation log

Three lines for every phase of [plans/price-calendar.md](../plans/price-calendar.md), as Lesson 7 asks: what I asked for, what was produced, and what was changed, rejected or rolled back.

## Phase 1. The database refuses wrong rows

Commit `5a8271b`, 2026-12-16

- **Asked for:** "Build phase 1", with the rules of AGENTS.md and the plan.
- **Produced:** one migration with the ten tables of [schema-draft.md](schema-draft.md), the commands `migrate` and `serve`, the check of the two settings, and `.env.example`. `make check PHASE=1` passed with 255 tests.
- **Changed, rejected or rolled back:** nothing was rolled back, and no existing test was changed. Before the commit, the rules about dates were rewritten, because some versions of SQLite accept 30 February, and phase 11 now checks this in the container. Planted mistakes showed one rule without a test, so a new test was added, and one line without any effect, which was removed.

## Phase 2. One command fills the database

Commit `b3f1904`, 2026-12-16

- **Asked for:** "okay lets contunue the tasks", with the rules of AGENTS.md and the plan. I was told which files would change before the work began.
- **Produced:** the four files in `data/`, the commands `setup` and `sample`, and the first classes of the four modules of docs/09. `make check PHASE=2` passed with 329 tests.
- **Changed, rejected or rolled back:** nothing was rolled back, and no existing test was changed. The date in Kazan was planned for phase 3, but the warning about a year without data needs it already. 10 of 60 planted mistakes were not noticed at first, mostly rules that are too strict, so new tests were added and all 60 are noticed now. The days of the Tatarstan holidays were not guessed. They are a new open question.

## Phase 3. Every day gets the right score and price

Commit `2413a42`, 2026-12-16

- **Asked for:** the same message as for phase 2.
- **Produced:** the score and the level of a day in Demand, the confirmed events in Events, and the recommended price in Pricing. `make check PHASE=3` passed with 372 tests. A whole year with 300 events takes 7 milliseconds.
- **Changed, rejected or rolled back:** nothing was rolled back, and no existing test was changed. 3 of 40 planted mistakes were not noticed at first. One was a real gap, because the rounding hid 34% instead of 33%. New tests were added, and all 40 are noticed now.

## Phase 4. The server answers, refuses and logs in one form

Commit `1e30f72`, 2026-12-16

- **Asked for:** the same message as for phase 2.
- **Produced:** the health check, one form for every refusal, and one log line for every request, also when something fails that nobody expected. `make check PHASE=4` passed with 390 tests.
- **Changed, rejected or rolled back:** nothing was rolled back, and no existing test was changed. FastAPI usually sends the answer before the database stores the changes, so a change that cannot be stored would look like a success. This order was turned around, and a new test checks it. The log names only the kind and the place of an error, because the text of many errors repeats what a user has typed. One planted mistake was not noticed. It made no real difference, but it showed that no test covered an operation that fails halfway, so a new test was added.

## Phase 5. A user can sign in and out

Commit `5bb31b8`, 2026-12-16

- **Asked for:** "نعم، أضفهما" (yes, add both), my answer to the question about two more protections for the sign-in. They became ADR-013 before any code was written.
- **Produced:** signing in, signing out and the role of the user, with the cookie of ADR-011 and ADR-013. Every operation checks the Origin header and the size of a request before it reads it. `make check PHASE=5` passed with 443 tests.
- **Changed, rejected or rolled back:** nothing was rolled back, and no existing test was changed. The first version passed all tests, but an experiment with many people at once broke it: 17 of 20 simultaneous sign-outs failed because the database was locked, and with 150 people the server stopped answering. Now the operations take turns with the database, and two new tests check it. The size limit that FastAPI offers was rejected, because its refusal does not have the form of docs/11. 50 mistakes were planted. One was not noticed at first, so a test was added.

## Phase 6. The server gives the calendar

Commit `e990552`, 2026-12-16

- **Asked for:** "okay lets contunue the tasks" and the answer of phase 5. I was told at the start that phases 5 to 7 would be built.
- **Produced:** the list of room types and the calendar of one room type. `make check PHASE=6` passed with 464 tests. With the large sample data a calendar takes 6 milliseconds, and 100 at the same moment take less than a second.
- **Changed, rejected or rolled back:** nothing was rolled back, and no existing test was changed. The checks of the role and of the hotel were planned for phase 7. They were written here together with the two operations, because otherwise this commit would show every calendar to every user. The order "Ё counts as Е" needed our own rule, because SQLite sorts only Latin letters. All 19 planted mistakes were noticed. A new test compares the fields of the answers with docs/11.

## Phase 7. Nobody gets data that is not theirs

Commit `d1a51c9`, 2026-12-16

- **Asked for:** the same messages as for phase 6.
- **Produced:** the proof that every operation checks the session, the role and the hotel. The checks themselves were already written in phases 5 and 6, so this phase added mostly tests. `make check PHASE=7` passed with 484 tests.
- **Changed, rejected or rolled back:** nothing was rolled back, and no existing test was changed. The proof found a hole in phase 5: in Chrome and Firefox, a website next to ours could still put its own cookie in the place of ours. It only had to begin the name with an invisible space, which a library function of the server removes. The first experiment had missed this, because it sent the space in a wrong form. Now the server compares the whole name itself, and a new test checks it. All 32 planted mistakes were noticed.

## Phase 8. The server delivers the screens

Commit `dfa2f87`, 2026-12-16

- **Asked for:** "نعم، ابنِهما" (yes, build them), my answer to the question whether the sign-in screen and the calendar screen should be built now. This covers phases 8 to 10. I was told which files would change before the work began.
- **Produced:** the server delivers the built page at every address outside `/api`, and `make types` makes the types of its answers from the server itself. `make check PHASE=8` passed with 522 tests of the server and 24 in the three browser engines.
- **Changed, rejected or rolled back:** nothing was rolled back, and no existing test was changed. FastAPI would also show the page for an unknown address under `/api` when a person opens it. docs/11 did not say what happens there, so now it does, and such an address is always refused. An icon was added, because without one every visit left a "not found" in the log. All 23 planted mistakes were noticed. One of them was the proof of the plan: with another name for the field `role` on the server, the type check of the screens fails.

## Phase 9. The sign-in screen

Commit `a5f527f`, 2026-12-16

- **Asked for:** the same message as for phase 8.
- **Produced:** the sign-in screen, the menu, and the decision which screen an address shows to whom. `make check PHASE=9` passed with 522 tests of the server and 126 in the three browser engines. The proof of the plan was also done by hand in a browser, with a wrong password, both roles and a stopped server.
- **Changed, rejected or rolled back:** nothing was rolled back, and no existing test was changed. Seven new tests came first, for rules of docs/08 and docs/10 that had none: for example the message next to a wrong field, and the button Back after signing out. Reading docs/10 again showed that a failed start did not give the request id, so this was corrected. All 36 planted mistakes were noticed, one of them only after a test became stricter.

## Phase 10. The calendar in four states

Commit `5cbee0d`, 2026-12-16

- **Asked for:** the same message as for phase 8.
- **Produced:** the calendar with its normal, empty, loading and error state, and a general message for failures that nobody expected. `make check PHASE=10` passed with 522 tests of the server and 240 in the three browser engines. With the large sample the calendar appears in less than 0.1 seconds on this computer. The proof of the plan was also done by hand in a browser.
- **Changed, rejected or rolled back:** nothing was rolled back, and no existing test was changed. Ten new tests were added, for example that every day stands under its weekday also when the browser is in another time zone. docs/08 now says that the address of the calendar contains the chosen room type. 1,000,000 fits into a day on a phone only with very small text, so the size of the text follows the longest price. All 41 planted mistakes were noticed, one of them only after a test became stricter.

## Correction after phase 10. A test passed only on 16 December

Commit `f656103`, 2026-12-17

- **Asked for:** "نعم، أصلحه" (yes, correct it), my answer to the question whether this existing test may be changed. AGENTS.md asks for my permission before such a change.
- **Produced:** one new line in `test_many_people_at_once_get_an_answer`, a test of phase 5. `make check PHASE=10` passed with 523 tests of the server and 240 in the three browser engines.
- **Changed, rejected or rolled back:** the website itself was right and did not change. The test created its sessions with the fixed date 2026-12-16 and then asked a server with the real clock, so it failed from the next day on. Nobody could notice this while all phases were built on one day. Afterwards all other tests were run in copies of the project as if it were another day, for more than 20 days until August 2028, and no other test depended on the date. The corrected test still notices the mistake that it was written for.

## Phase 11. The container runs on this computer

Commit `17ac311`, 2026-12-17

- **Asked for:** "نعم، ابدأ" (yes, start), my answer to the question whether the website should now run inside Docker. Before it I was told that Docker would be opened, that the official images of Python and Node would be downloaded, and that a `Dockerfile` would be written.
- **Produced:** a container with the server and the built screens, its start in `start.sh`, and the command `make container`. `make check PHASE=11` passed with 548 tests of the server and 240 in the three browser engines. With the limits of Amvera the website answers 14 seconds after its start, a sign-in takes 1.3 seconds, the calendar appears in about 0.2 seconds, and the memory stays below 130 of 500 MB. The proof of the plan was also done by hand in a browser.
- **Changed, rejected or rolled back:** nothing was rolled back, and no existing test was changed. Some of the new tests first waited without an end when a mistake was planted, so every container now gets a limited time. `package.json` now separates the packages that build the screens from the tools that check them, so the container downloads 21 packages instead of about 60. The server runs as `root` inside the container, and docs/10 says why. All 25 planted mistakes were noticed.

## Lesson 8. The website compared with the documents

2026-12-17. [validation-report.md](validation-report.md) explains every finding.

- **Asked for:** "نعم، ابدأ" (yes, start), my answer to the question whether the website should now be compared with the documents, and later "come on finish everything !!".
- **Produced:** the report of an agent that had not written the code. No acceptance criterion failed, and there were 29 findings.
- **Corrected:** one commit for every finding in the table. The document was corrected first, then came the test, then the code. No existing test was changed.

| Finding | Kind | What was corrected |
|---|---|---|
| 1 | generation error | A line break or another invisible character inside a value of a setup file is refused, with the file and the line (docs/11, `setup.py`) |
| 6 | generation error | The calendar asks again who is signed in when somebody else has signed in in another tab. docs/10 now says that docs/08 may replace its texts (docs/08, docs/10, `Calendar.tsx`, `App.tsx`) |
| 11 | generation error | `PUBLIC_ADDRESS` with a port such as `08000` is refused (`settings.py`) |
| 13 | generation error | `make container` allows no swap, like the tests (`Makefile`) |
| 2 | description error | docs/11: the container runs the setup command at every start, and `serve` alone does not |
| 3 | description error | docs/11: the warning is about the year in which the calendar ends |
| 4 | description error | docs/10: when the health check fails, and that a running server does not notice a deleted file |
| 5 | description error | docs/09: the setup command keeps the database while it checks the passwords, so the container runs it before the server |
| 7 | description error | docs/10: the messages of the setup command repeat the wrong value |
| 8 | description error | README: the price calendar is built, and it is not published yet |
| 9 | description error | schema-draft: the next successful sign-in removes the rows of ended sessions |
| 12 | description error | `.env.example`: `make container` sets `SAMPLE_DATA` itself |
| 14 | description error | docs/11: a request that is not correct HTTP gets another answer |
| 15 | description error | docs/11, docs/10: the limit of 100,000 bytes is about the body of a request |
| 16 | description error | docs/10: a body that is not JSON has no field to name |
| 17 | description error | schema-draft: Events leaves out drafts and rejected events, not Demand |
| 18, 19 | description error | docs/08: the sign-in has no address of its own, and it opens at the next request after the session has ended |
| 22 | description error | README, docs/11: the sample events belong to the city, not to the first hotel |
| 24 | description error | docs/11: the commands need `PYTHONPATH=server` |
| 25 | description error | docs/11: `DATABASE_PATH` has to be inside `/data`, and the container does not notice another path |
| 26 | description error | tests/TRACEABILITY.md: the parts that no test checks |

## Lesson 9. The audit

2026-12-17. [audit-report.md](audit-report.md) explains every finding.

- **Asked for:** "come on finish everything !!", after I had been told that the audit comes after the comparison of Lesson 8.
- **Produced:** the report of a second agent that had not written the code: where every permission is checked, 16 findings, and 18 things that no document mentions.
- **Corrected:** one commit for every finding in the table. No existing test was changed. Four findings need my permission, because AGENTS.md reserves them for me.

| Finding | What was corrected |
|---|---|
| 2 | An `Accept` header of more than 1,000 characters is refused when somebody opens a page (docs/10, docs/11, `pages.py`) |
| 6 | The log repeats only the text of errors that SQLite itself has written (`log.py`) |
| 16 | Git also ignores copies such as `.env.local` and `hotel.db.bak` (`.gitignore`) |
| 4 | docs/10: an account that is removed from `accounts.csv` still works, and how to close it |
| 9 | docs/10: a neighbour under the shared address can sign a visitor out or lock them out |

## Lesson 10. The instructions

2026-12-17. This is the part that is possible before the website is published.

- **Asked for:** "come on finish everything !!". Later I refused that the agent adds the file for Amvera or uploads anything, because I want to do this myself.
- **Produced:** README.md with numbered steps from an empty computer to the running website, all settings, later changes, the health check and the lines of the log.
- **Tried:** a program followed the steps literally in an empty folder, with a new installation and with nothing from this project except the copy of step 1.

| Step | Result |
|---|---|
| 1. Get the project | WORKED with a copy on this computer, because the repository on GitHub was still empty |
| 2. Install the tools | WORKED in 7 minutes. One download broke off, and the command repeated it by itself |
| 3. Write the settings | WORKED |
| 4. Create the database | WORKED |
| 5. Load the hotels, accounts, public holidays and seasons | WORKED |
| 6. Add invented room types | WORKED |
| 7. Build the screens and start the server | WORKED |
| 8. Sign in | WORKED with all three accounts. Each of them got what the table promises |

- **Corrected because of it:** the README now says 1.2 GB instead of 1 GB. It also asked for "Python 3.11 or newer", but with Python 3.14 about 150 of the 554 tests of the server failed. The website itself worked. This version warns when a program leaves a database open, as the tests do, and pytest counts every warning as a failure. One setting in `pyproject.toml` would ignore this warning, and then all tests pass with 3.14 too. It makes the existing tests less strict, so it needs my permission. Until then the README asks for 3.11.
- **Not done yet:** publishing (phase 12), and a classmate who follows the README on another computer.

## After the audit. What I decided

2026-12-17. [ADR-014](adr/014-corrections-after-the-audit.md) is the record of the corrections.

- **Asked for:** "نعم، طبّقها" (yes, apply them), my answer to the question whether the recommendations of the audit should be applied. Before it I was told what this means: four corrections, a newer Python, 16 sentences for the documents, and two things to remove.
- **Produced:** one commit for every row of the table. `make check` passed with 574 tests of the server and 246 in the three browser engines, and also with Python 3.14.
- **Changed, rejected or rolled back:** one existing test changed, `test_the_largest_request_is_accepted`. It used a sign-in with 100,000 bytes, and the server now refuses such a sign-in. The test sends the same size to an operation of its own, so it still proves the same limit. All new tests failed before the corrections.
- **What I had been told wrongly:** that the limit for the sign-in also ends the long wait. It does not. The measurement in the container showed that the wait comes from the passwords, which are checked one after the other. The limit protects the memory, and docs/10 now says how long the wait can be.

| What | Where |
|---|---|
| Finding 1: a sign-in has up to 5,000 bytes | docs/10, docs/11, `guard.py` |
| Finding 3: a sign-in is refused when its password changes meanwhile | docs/10, `access.py`, `operations.py` |
| Finding 5: the browser keeps no answer of an operation | docs/10, docs/11, `guard.py`, `refusals.py` |
| Finding 12: the container refuses a database outside `/data` | docs/11, `start.sh` |
| The checks also pass with Python 3.14 | README, `pyproject.toml` |
| Line 17: no answer names the program of the server | docs/11, `__main__.py` |
| Line 18: `certifi` is removed | `constraints.txt` |
| Lines 1 to 15: what the website already did is described | docs/08, docs/09, docs/10, docs/11, schema-draft |
| Line 16: the correction of a wrong test needs no decision record | docs/12, ADR-014 |
