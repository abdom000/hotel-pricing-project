# Traceability: scenarios to requirements, entities and screens

One row for each step in docs/03. MISSING would mean that nothing in the documents covers the step.

| Scenario | Step | Requirement | Entity | Screen |
|---|---|---|---|---|
| S1 | S1.1 Finds an announcement | none, outside the application (ADR-002) | none | none |
| S1 | S1.2 Pastes the text | FR-4 | Event | SCR-6 |
| S1 | S1.3 Extraction | FR-4, NFR-4 | Event | SCR-7 |
| S1 | S1.4 Checks | FR-5 | Event | SCR-7 |
| S1 | S1.5 Corrects and confirms | FR-5, FR-6, FR-7 | Event, User | SCR-7 |
| S1 | S1.6 Updates scores and prices | FR-8, FR-9, FR-10, NFR-5 | Event, Holiday, Season, RoomType, Recommendation | none, happens on the server |
| S1 | S1.7 Notifies managers | FR-15 | Notification, Hotel, User | SCR-5 |
| S1 | S1.8 Opens a date | FR-2, FR-11 | Recommendation | SCR-3 |
| S1 | S1.9 Decides | FR-13 | Decision | SCR-3 |
| S2 | S2.1 Signs in, sees the calendar | FR-1, FR-12, NFR-1 | User, Recommendation | SCR-1, SCR-2 |
| S2 | S2.2 Switches the room type | FR-12 | RoomType | SCR-2 |
| S2 | S2.3 Opens one day | FR-11 | Recommendation | SCR-3 |
| S3 | S3.1 Opens the room types | FR-2, FR-3 | RoomType | SCR-4 |
| S3 | S3.2 Adds a room type | FR-3 | RoomType | SCR-4 |
| S3 | S3.3 Sees recommendations | FR-9, FR-10, FR-12 | Recommendation | SCR-2 |
| S4 | S4.1 Confirms an event on a decided date | FR-6 | Event | SCR-7 |
| S4 | S4.2 Keeps the price, marks the day | FR-14 | Decision | SCR-2 |
| S4 | S4.3 Decides again or leaves it | FR-13, FR-14 | Decision, Recommendation | SCR-3 |
| S5 | S5.1 Runs the setup command | FR-16 | Hotel, User, Holiday, Season | none, command line |

## MISSING cells

| Column | Count |
|---|---|
| Requirement | 0 |
| Entity | 0 |
| Screen | 0 |

The first version of this table had one gap, step S1.1: the documents did not say how anyone learns about a new event. ADR-002 closed it. The administrator finds announcements outside the application.

## Not in any row

- Requirements: NFR-2, NFR-3, NFR-6 and NFR-7. They apply to the whole application, not to one step.
- Entities: none.
- Screens: none.
