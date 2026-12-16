# Scope and non-scope

These documents describe **version 1**. Nothing in the "Later versions" list is part of the product yet, and no other document may describe it as if it were.

## Who version 1 is for

In the long term the product is meant for hotels of every size in Kazan. Version 1 is for single hotels that do not need a connection to other hotel software. Hotel chains come later (ADR-004).

## In version 1

| # | What | Requirements |
|---|---|---|
| 1 | Sign-in for two roles: manager and administrator (ADR-003) | FR-1, FR-2 |
| 2 | One hotel per manager (ADR-004), with its room types and price limits (ADR-006) | FR-3 |
| 3 | Event announcements pasted as text (ADR-002); YandexGPT extracts the details | FR-4, FR-5 |
| 4 | An administrator confirms each event and chooses its impact (ADR-003) | FR-6, FR-7 |
| 5 | A demand score for every day of the next 12 months (ADR-005) | FR-8 |
| 6 | A recommended price for every room type and day, with the reasons | FR-9, FR-10, FR-11 |
| 7 | A 12-month calendar | FR-12 |
| 8 | Accept, modify or reject each recommendation | FR-13, FR-14 |
| 9 | Notifications inside the application when an event changes prices | FR-15 |
| 10 | Hotels, accounts, holidays and seasons loaded by a setup command | FR-16 |

## What "monitoring" means in version 1

Every newly confirmed event updates the affected dates and notifies the managers. The application does not search the internet for events by itself (ADR-002).

## Later versions

- Finding events automatically on websites or through an API (ADR-002)
- Several hotels per manager, and hotel chains (ADR-004)
- A demand model trained on booking history (ADR-005)
- Using occupancy (how full the hotel is) and competitor prices (ADR-006)
- Connections to hotel management systems and booking sites
- Notifications by email, SMS or messenger
- Mobile applications from an app store (ADR-001)
- Cities other than Kazan

## Never

- Changing a hotel's price without a manager's decision.
