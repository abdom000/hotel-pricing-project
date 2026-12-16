# ADR-002: An administrator pastes event announcements

Status: accepted on 2026-12-16.

## Context

The project concept says that the system collects information from external sources and finds new events by itself. No public source that covers Kazan has been confirmed. YandexGPT extracts the details from a text in the same way, however the text arrives.

## Options

- **A. An administrator pastes the text of an announcement.**
- **B. The application checks a website or an API every day.** Rejected for version 1: there is no confirmed source, and a daily job stops working when the source changes.

## Decision

In version 1 an administrator pastes the text of each announcement.

## Consequence

- An event that nobody pastes does not exist for the system. The prices for its dates stay too low, and nobody is warned.
- "Monitoring" is only partly true in version 1. The system reacts to a new event but does not look for one.
- Automatic collection can be added later in front of the same operation (OP-10).
