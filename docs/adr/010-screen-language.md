# ADR-010: TypeScript for the screens

Status: accepted on 2026-12-16.

## Context

The screens are a React application, and React can be written in TypeScript or JavaScript. The screens and the server are two applications that have to agree on every field in docs/11 (ADR-009). One student reviews all the code.

## Options

- **A. TypeScript.**
- **B. JavaScript.** Rejected: there is less to read, but a wrong or renamed field is found only when someone opens the screen.

## Decision

The screens are written in TypeScript, and the types of the server's answers are generated from the server instead of being written by hand.

## Consequence

- There is more to read and to explain: every value also has a type.
- The generated types have to be created again after every change to an operation. If someone forgets, the check passes with old types, so the check command creates them itself.
- Types are checked only while the screens are built. They do not stop a wrong answer from a running server, so the tests still have to.
