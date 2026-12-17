# ADR-014: Corrections after the audit

Status: accepted on 2026-12-17. It adds to ADR-011, ADR-012 and ADR-013 and replaces nothing in them.

## Context

The audit of Lesson 9 ([audit-report.md](../audit-report.md)) found four places where the website did not keep what these documents promise. They belong to the sign-in, the sessions and the path `/data`, so they change only with a decision record (docs/12, "Boundaries"):

- 300 sign-ins at once, each with 100,000 bytes and sent by somebody without an account, stopped the container after six seconds, because they needed more than its 500 MB.
- When a password was changed while somebody signed in with the old one, this session stayed open.
- After signing out, the room types with their prices were still in the cache of the browser.
- The container started with a database outside of `/data`, and the next deployment would have deleted it (ADR-012).

## Options

- **A. Correct all four.**
- **B. Only name them under "Not protected in version 1" (docs/10).** Rejected: every correction is small, and the published website is open to everyone.
- **C. Limit the number of sign-ins instead of their size.** Rejected: a limit for every account would let a stranger lock out its manager.

## Decision

All four are corrected.

- A sign-in may have up to 5,000 bytes. The longest correct one has 4,613, when a program writes every character as twelve bytes. All other requests may still have up to 100,000 bytes.
- The sign-in reads the stored hash of the password once more, in the same transaction in which it starts the session. When the hash has changed, the sign-in is refused like one with a wrong password.
- Every answer of an operation and every refusal has the header `Cache-Control: no-store`.
- The container refuses a `DATABASE_PATH` outside of `/data`.

Two rules for the tests change with them:

- Python 3.13 and newer warn when a program leaves a database open, as the tests do. The tests ignore this one warning. Every other warning is still a failure.
- The correction of a wrong test needs my permission and an entry in the [generation log](../generation-log.md), but no decision record.

## Consequence

- One existing test changes. It proves that a request with 100,000 bytes is accepted, and it used a sign-in for this.
- 300 of the largest sign-ins at once now need 180 of the 500 MB, and the website keeps running. They still keep everybody else from signing in for some minutes, because only one password is checked at a time (docs/10, "Not protected in version 1").
- The browser asks the server for the calendar every time, because it has no copy of its own.
- A database in another folder would need a change of `start.sh`.
