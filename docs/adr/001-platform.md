# ADR-001: One website for phones and computers

Status: accepted on 2026-12-16. Still to confirm with the course teacher: does a website count as a cross-platform application?

## Context

The course is Cross-Platform Development, so the application must work on more than one kind of device (NFR-2). One student builds it by the end of December 2026. The project concept proposes Python for the backend.

## Options

- **A. One website that works on phones and computers.**
- **B. A mobile application and a website from one codebase, for example Flutter.** Rejected: it needs one more language to learn and review in the time that is left.

## Decision

Version 1 is one website with the same screens on phones and computers.

## Consequence

- The 12-month calendar has to fit a phone window 360 pixels wide. It is the hardest screen to build and must be checked at both widths.
- A manager who does not open the website does not learn about a new event. Version 1 cannot notify a phone while the website is closed.
- If the teacher does not accept a website, all screens are built again.
