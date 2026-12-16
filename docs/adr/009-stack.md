# ADR-009: FastAPI and React

Status: accepted on 2026-12-16.

## Context

One student builds and reviews version 1 by the end of December 2026 (docs/05, "Constraints"). The project concept proposes Python for the backend. The application is one website for phones and computers (ADR-001) and keeps its data in SQLite (ADR-007). Reading an announcement can take up to 20 seconds, and other users must not wait during that time (NFR-4).

## Options

- **A. Django with HTML pages.** Rejected: the screens and the server are one application. If a mobile application is needed later, the screens are replaced and the server needs a new API as well.
- **B. FastAPI with HTML pages.** Rejected: it needs the same hand-written sign-in as C, but its screens cannot be replaced separately.
- **C. FastAPI with React.**

## Decision

The server is a FastAPI application in Python, and the screens are a React application that calls it over HTTP.

## Consequence

- There are two applications to write, test and review, in two languages. This is the most work of the three options, and the deadline stays the same.
- FastAPI has no ready sign-in, sessions or form protection. This project writes and tests them itself (FR-1, FR-2). Django includes them.
- A change to an operation is made twice: on the server and on the screen that calls it. docs/11 is the agreement between the two.
- Anyone can call the server directly, without the screens. Every rule and permission is checked on the server, even when a screen checks it too.
- If a mobile application is needed later, the server stays and only the screens are written again.
