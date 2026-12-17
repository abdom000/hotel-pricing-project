# Validation report of the price calendar

Lesson 8. On 2026-12-17, an agent that had not written the code compared the running website with docs/01 to docs/12. It worked on a copy of commit `e0bdcfd`, changed nothing in it, and did not read the generation log. Findings 1, 3 and 4 were repeated with a second script before anything was corrected.

## Verdict

**PASS for everything that is built (phases 1 to 11).** No acceptance criterion fails. Six rows contain a part that nobody could check yet, most of them because it is not built or not published. There were 29 findings about places where the documents and the product differed.

`make check` on this commit: 548 tests of the server and 240 of the screens passed.

## Every criterion

The criteria and the tests of every row are in [tests/TRACEABILITY.md](../tests/TRACEABILITY.md). All tests named there passed. The evidence below comes from other requests and calculations than the ones in the tests.

| Requirement | Verdict | Evidence | Not checked |
|---|---|---|---|
| FR-1 | PASS | Without a session, with an invented key, after signing out and after 12 hours, every operation answers 401 `not_signed_in` and contains no hotel data | Nothing |
| FR-2 | PASS | The manager of the second hotel asks for room types 1, 2 and 3 of the first one and for 999. The four answers are 404 and differ only in the request id. No table has changed | "day or notification" |
| FR-8 | PASS | 2027-04-05 with prices 3,000 and 5,000: Low 3,000, with a medium holiday Medium 3,500, with a large event High 4,000. A second calculation from docs/06 gives the same for 4,745 days | Nothing |
| FR-9 | PASS | 3,000, 3,500 and 4,000 on the same day | Nothing |
| FR-10 | PASS | With a maximum of 3,800, the High day costs 3,800 | Nothing |
| FR-12 | PASS | 365 days without a gap, each with a level and a price, in three engines and at two widths. The date changes at 21:00 UTC, also when the server is in another time zone | Nothing |
| FR-16 | PASS | Every run prints 2 hotels, 3 accounts, 28 holidays and 14 seasons | Nothing |
| NFR-1 | PASS | With 0.25 of a processor, 500 MB and the large sample, all 365 prices are visible after 0.1 seconds, and after 0.5 seconds at most (60 times) | The server on Amvera |
| NFR-2 | PASS | No state of the two screens is wider than the window, from 280 to 1920 pixels. Signing in works with the keyboard alone | The current Chrome, Safari and Firefox themselves. The tests use the engines of Playwright |
| NFR-3 | PASS | 241 versions of files in 31 commits contain no key and no password. All four commands name the missing settings and stop | Nothing |
| NFR-5 | PASS | The same answer twice and after a restart, byte for byte | Nothing |
| NFR-6 | PASS | 337 lines have exactly the five fields, and all request ids are different. 34 strange requests left no typed value in the log | "announcement text" |
| NFR-7 | PASS | After a restart and in a new container, no table differs, and the old session still works | "after a new deployment" on Amvera |
| INV-1 | PASS | 1,319,883 prices were compared with a second formula, and none differs | Nothing |
| INV-2 | PASS | The database refuses a second decision for the same day | "a manager of that hotel decided it" |
| INV-3 | PASS | A draft and a rejected event change nothing. A second confirmed event with the same name and date is refused | Nothing |

## Tests that would check the rest

They are not written into `tests/` yet. Most of them need operations of later slices.

| Not checked | The test |
|---|---|
| FR-2, "day or notification" | As a manager of another hotel, call OP-6, OP-7 and OP-9 with a foreign id and with 999. Both answers are 404 and differ only in the request id, and `decisions` and `notifications` stay as they were |
| INV-2, "a manager of that hotel decided it" | Call OP-7 as a manager of another hotel and as the administrator. `decisions` stays empty. Then decide as the right manager: `decided_by` names this manager |
| NFR-6, "announcement text" | Send OP-10 an announcement with one unusual word, once with a working and once with a failing YandexGPT. The word is in no line of the log |
| NFR-2, "the current Chrome, Safari and Firefox" | In the proof of phase 12: both screens by hand, on a phone and on a computer |
| NFR-1 and NFR-7 on Amvera | The test below, in phase 12. Run it, start a new deployment, and run it again with the cookie that it has printed |

```python
def test_the_published_website():
    """ADDRESS, PASSWORD and, the second time, COOKIE come from the environment."""
    address = os.environ["ADDRESS"]
    with Client(base_url=address, headers={"Origin": address}) as browser:
        if cookie := os.environ.get("COOKIE"):
            browser.headers["Cookie"] = cookie
            assert browser.get("/api/session").json() == {"role": "manager"}  # NFR-7
        else:
            answer = sign_in(browser, "manager.one@example.com", os.environ["PASSWORD"])
            browser.headers["Cookie"] = answer.headers["Set-Cookie"].split(";")[0]
            print(browser.headers["Cookie"])
        begin = time.perf_counter()
        room_types = browser.get("/api/room-types").json()
        calendar = browser.get(f"/api/room-types/{room_types[0]['id']}/calendar").json()
        assert len(calendar) == 365
        assert time.perf_counter() - begin < 2  # NFR-1
```

## Where the product and the documents differed

A **generation error** means that the document is right and the product was wrong. A **description error** means that the document was wrong, unclear or silent. Every correction is one commit, and [generation-log.md](generation-log.md) lists them. The corrected sentence is in the commit.

### Corrected

| No. | What the document said | What really happened | Kind |
|---|---|---|---|
| 1 | docs/11, "Setup files": a file with a mistake is refused, and nothing changes | Two stray quotation marks hid all lines between them without a message: 14 of 28 holidays, or 6 of 14 seasons. Prices changed on up to 91 days | Generation error |
| 6 | docs/08, "Rules for all screens": a user who opens a screen of the other role sees "You are not allowed to see this page" | When the administrator signed in in a second tab, the open calendar said "Try again", and this never helped. docs/10 also promised other texts than docs/08 | Generation error, and one unclear sentence |
| 11 | docs/11, "Commands": our address exactly as a browser writes it | `http://localhost:08000` was accepted, and then every sign-in was refused | Generation error |
| 13 | README, "The container": the limits of the server on Amvera | `make container` allowed 500 MB more on the disk (swap) | Generation error |
| 2 | docs/11, "Operations": the setup command runs every time the server starts | Only the container runs it. With `serve` alone nobody can sign in | Description error |
| 3 | docs/11, "Setup files": a warning when the calendar shows a year without holidays or seasons | Only the year in which the calendar ends is checked | Description error |
| 4 | docs/10, "Errors": without the database, the health check fails | A running server keeps the file open. When somebody deletes it, the health check still says "ok" | Description error |
| 5 | docs/09, "Known risks": nothing keeps the database while it checks a password | The setup command does, for about 0.1 seconds with three accounts and for some seconds in the container | Description error |
| 7 | docs/10, "Rules": logs never contain values of the database | The setup command writes an email and a hotel into the log of the container, so that the mistake can be found | Description error |
| 8 | README: docs/12 lists what is already built | The list is filled only at the end of a slice, so it says that nothing is built | Description error |
| 9 | schema-draft, "sessions": a row exists for 12 hours at most | The row of an ended session stays until the next successful sign-in. It opens nothing | Description error |
| 12 | `.env.example`: without `SAMPLE_DATA` nothing is added | `make container` always sets it | Description error |
| 14 | docs/11: every refusal has the same form, and every answer has the header | A request that is not correct HTTP gets a plain text with status 400, before it reaches our code | Description error |
| 15 | docs/11, "Limits": a whole request up to 100,000 bytes | Only the body counts, not the headers | Description error |
| 16 | docs/10, "Errors": `invalid_input` names the field | A body that is not JSON has no field to name | Description error |
| 17 | schema-draft: Demand checks that only confirmed events count | Events checks it, and Demand never sees the others | Description error |
| 18 | docs/08: every screen has its own address | The sign-in has none. It opens at every address | Description error |
| 19 | docs/08: the sign-in opens when the session has ended | It opens at the next request of the page | Description error |
| 22 | README and docs/11: the sample adds events to the first hotel | Events belong to the city and change the calendar of every hotel | Description error |
| 24 | docs/11, "Commands": `python -m hotel_pricing <command>` | It works only with `PYTHONPATH=server` | Description error |
| 25 | docs/11, "The container": it does not start without `/data` | This is true only when `DATABASE_PATH` is inside `/data` | Description error |
| 26 | tests/TRACEABILITY.md: two parts cannot be tested here | There are six | Description error |

### Not corrected

| No. | Finding | Why |
|---|---|---|
| 10 | The README says that the tools need about 1 GB, and the agent measured almost 2 GB | The finding was wrong. The agent had counted linked files twice. A new installation needs 1.2 GB |
| 20 | ADR-011 says that every request reads the session first. The sign-in, the health check and the files of the screens do not | A decision is not rewritten afterwards. The exact rule is in docs/11, "Rules for every operation" |
| 21 | docs/01 speaks of one administrator, and the setup command accepts two | A question for me, see below |
| 23 | The plan says that 365 days touch 13 months. On the first day of a month they touch 12 | The plan describes a finished phase, and the calendar shows both correctly |
| 27 | Two comments in tests quote docs/10 and docs/11 not quite correctly | They are in existing tests, and the tests themselves are right (docs/12, "Boundaries") |
| 28 | The database itself accepts the year -2026 and an email with Cyrillic capital letters | The server never writes them, and the structure is frozen (docs/12, "Boundaries") |
| 29 | docs/12 wants a decision record for every change of an existing test. The correction of 2026-12-17 has only my permission and a log entry | A question for me, see below |

## Is the coverage real?

The table names 38 of the 203 test functions. The other 165 check rules of docs/06 to docs/12 and of the decisions, and 28 of them check behaviour that no document mentions, such as the equal time for an unknown email. The sentences for this behaviour are in [audit-report.md](audit-report.md), "What no document mentions", and since 2026-12-17 also in the documents. Nobody checks the column "Status" automatically.

## Questions for me

I answered both on 2026-12-17.

- **21:** should the documents allow a second administrator? No. docs/11, "Setup files", says that the setup command does not check it.
- **29:** does the correction of a wrong test need a decision record? No. My permission and an entry in the generation log are enough (ADR-014; docs/12, "Boundaries").
