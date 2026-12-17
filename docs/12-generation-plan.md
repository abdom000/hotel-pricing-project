# Generation plan

## Status

The first slice is being built, one phase at a time. The ticked boxes in [plans/price-calendar.md](../plans/price-calendar.md) show how far it is. After each slice, list here the requirements that are true of the running application.

| Requirements | True of the running application |
|---|---|
| FR-1 to FR-16 | no |
| NFR-1 to NFR-7 | no |

## Order of work

1. Decide what version 1 is (Lesson 3). Done: ADR-001 to ADR-008.
2. Decide how it is built, and write the boundaries (Lesson 4). Done: ADR-009 to ADR-013, [schema-draft.md](schema-draft.md) and "Boundaries" below.
3. Choose the first slice and plan it (Lesson 5). Done: "First slice" below and [plans/price-calendar.md](../plans/price-calendar.md), checked by a reviewer who had not written it.
4. Write failing tests for each requirement of the slice and list them (Lesson 6). Done: [tests/TRACEABILITY.md](../tests/TRACEABILITY.md).
5. Write the code, one phase and one commit at a time, and log each phase in `docs/generation-log.md` (Lesson 7).
6. Check the slice against these documents, audit it and publish it (Lessons 8 to 10). The check and the audit are done: [validation-report.md](validation-report.md) and [audit-report.md](audit-report.md). Publishing is phase 12.
7. Build the other requirements of version 1 in the same way.

## First slice

Status: agreed on 2026-12-16.

**The price calendar.** A manager signs in and sees the next 365 days for one room type, with the level and the recommended price of every day (S2.1, S2.2).

It goes through every layer once: data, operations, permission checks, a screen with four states, and a published website. It shows the main idea of the project, because every price comes from seasons, holidays and events. It needs no YandexGPT key, so no phase has to wait for one.

| Part | In this slice |
|---|---|
| Scenario | S2.1, S2.2 |
| Requirements | FR-1, FR-2, FR-8, FR-9, FR-10, FR-12, FR-16, NFR-1, NFR-2, NFR-3, NFR-5, NFR-6, NFR-7 |
| Operations | OP-1, OP-2, OP-3, OP-5, OP-16, OP-17 |
| Screens | SCR-1, SCR-2 |

FR-2 and NFR-2 become true only for what exists in this slice: room types and these two screens. Every later slice has to prove them again for its own operations and screens.

### Not in this slice

- Opening a day and seeing the reasons for a price (S2.3, SCR-3, FR-11).
- Accepting, modifying or rejecting a price (FR-13, FR-14). The calendar shows only recommended prices, and no day is marked as decided or changed.
- Adding or changing room types (FR-3, SCR-4). They come from sample data. The empty calendar therefore says only "No room types yet", without the link and the invitation to add one (docs/08, SCR-2).
- Announcements and YandexGPT (FR-4, FR-5, NFR-4).
- Confirming and rejecting events (FR-6, FR-7). Events come from sample data.
- Notifications (FR-15, SCR-5).
- The screens of the administrator (SCR-6, SCR-7). An administrator can sign in and sees only a message that this part is not built yet.
- The menu entries of all these screens.
- Everything under "Later versions" in docs/02.

## Boundaries

These things change only with a new record in `docs/adr/`. An agent stops and asks me first, even when a task seems to need the change.

| What | Described in | What can go wrong |
|---|---|---|
| The structure of the database, after the first migration | [schema-draft.md](schema-draft.md) | Stored data is lost (NFR-7) |
| Sign-in, sessions and permission checks | ADR-011, ADR-013, ADR-014, docs/10 "Rules" | One hotel sees the data of another (FR-1, FR-2) |
| Secrets and the names of environment variables | docs/10 "Rules" | A secret gets into the repository, or the server does not start (NFR-3) |
| Publishing: the Dockerfile, the Amvera settings and the path `/data` | ADR-012, ADR-014 | The next deployment deletes the database (NFR-7) |
| Existing tests | [tests/TRACEABILITY.md](../tests/TRACEABILITY.md) | A test that was changed until it passes proves nothing. New tests may always be added |
| Everything under "Later versions" | docs/02 | Version 1 is not finished in time (docs/05, "Constraints") |

The correction of a wrong test needs my permission and an entry in generation-log.md, but no decision record (ADR-014).

## Later versions

The list is in docs/02, "Later versions". Nothing on it is built without a new decision record.
