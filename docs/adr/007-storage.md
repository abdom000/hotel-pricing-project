# ADR-007: SQLite

Status: accepted on 2026-12-16. The host is chosen in ADR-012.

## Context

The project concept proposes SQLite. Version 1 is small: up to 5 hotels and 300 events a year (docs/05, "Constraints"). The data must survive a new deployment (NFR-7).

## Options

- **A. SQLite, on a host that keeps files between deployments.**
- **B. PostgreSQL as a hosted service.** Rejected: the tests need a database server, free plans limit connections, and version 1 does not need more than one file.

## Decision

The data is stored in one SQLite file, on a host that keeps files between deployments.

## Consequence

- On a host that deletes files, every deployment erases all events and decisions. Each host must be checked for this before it is chosen, and some free hosts drop out.
- SQLite allows one write at a time. When two people save at the same moment, one of them waits, and fails with "database is locked" if the wait is too long.
- The database file must never be committed, and it needs its own backup.
