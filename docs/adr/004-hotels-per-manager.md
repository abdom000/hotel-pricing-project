# ADR-004: One hotel per manager

Status: accepted on 2026-12-16.

## Context

The project concept includes hotel chains in the possible market but leaves them for later. The number of hotels per manager affects the database and every permission check.

## Options

- **A. A manager has one hotel.**
- **B. A manager can have several hotels.** Rejected: it needs a separate table and a way to switch hotels on every screen, and nobody needs it in version 1.

## Decision

A manager belongs to exactly one hotel. A hotel can have more than one manager.

## Consequence

- A person who runs two hotels needs two accounts with two email addresses.
- Supporting chains later changes the database and the permission check in every manager operation.
