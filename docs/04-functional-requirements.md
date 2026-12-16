# Functional requirements

Each requirement has one acceptance criterion in quotation marks. Tests quote it word for word.

| ID | Requirement | Acceptance criterion |
|---|---|---|
| FR-1 | **Sign-in.** Only signed-in users can use the application. | "Every operation except sign-in and the health check is refused without a session, and the refusal contains no hotel data." |
| FR-2 | **Own hotel only.** A manager sees and changes only the data of their own hotel (ADR-004). | "A manager who asks for another hotel's room type, day or notification by its id gets 'not found', and nothing changes." |
| FR-3 | **Room types.** A manager can add and change room types: name, base price and maximum price (ADR-006). | "A room type is saved only when it has a name and 0 < base price ≤ maximum price; otherwise nothing is saved and the message names the wrong field." |
| FR-4 | **Extraction.** YandexGPT reads a pasted announcement (ADR-002) and extracts the event name, start date, end date, city, venue and description. | "For at least 16 of the 20 sample announcements, the name, start date and end date match the expected values." |
| FR-5 | **Checks.** The system checks a draft event before it can be confirmed. | "A draft cannot be confirmed while it has no name or no start date, ends before it starts, has already ended, or is not in Kazan, and each problem is named." |
| FR-6 | **Confirmation.** Only an administrator can confirm or reject an event, and must choose its impact to confirm it (ADR-003). | "A confirm or reject request from a manager is refused and the event does not change; a confirmation without an impact is also refused." |
| FR-7 | **No duplicates.** Two confirmed events are never the same event. | "After two drafts with the same name and start date are both sent for confirmation, exactly one event is confirmed." |
| FR-8 | **Demand score.** Every day of the next 12 months has a score from 0 to 100 and a level: Low, Medium or High (ADR-005). | "With the points in docs/06, a normal-season day scores 15 (Low), the same day with a medium holiday scores 50 (Medium), and with a large event scores 75 (High)." |
| FR-9 | **Recommended price.** Every room type has a recommended price for each of these days. | "With a base price of 3,000 RUB and a maximum of 5,000 RUB, the recommended price is 3,000 on a Low day, 3,500 on a Medium day and 4,000 on a High day." |
| FR-10 | **Maximum price.** A recommendation never goes above the limit the manager set. | "With a base price of 3,000 RUB and a maximum of 3,800 RUB, the recommended price on a High day is 3,800." |
| FR-11 | **Reasons.** The manager can see why a price is recommended. | "The day screen lists every factor with its points, and the points add up to the score, or to more than 100 when the score is limited to 100." |
| FR-12 | **Calendar.** The manager sees the whole year for one room type at a time. | "The calendar shows 365 days in a row starting today, and every day shows a level and a price." |
| FR-13 | **Decision.** The manager can accept, modify or reject the recommendation for any day on the calendar, and can change the decision later. | "After accept, the final price is the recommended price; after modify, it is the price the manager entered; after reject, it is the base price." |
| FR-14 | **Decisions are kept.** An event never changes a price the manager has decided. | "When an event changes the recommendation for a decided day, the final price stays the same and the day is marked 'changed since your decision'." |
| FR-15 | **Notifications.** Managers are told when an event changes their recommendations. | "When confirming or rejecting an event changes at least one recommendation of a hotel, each manager of that hotel gets exactly one new unread notification with the event name and the affected dates." |
| FR-16 | **Setup.** A command loads hotels, accounts, public holidays and seasons from files. | "Running the setup command twice leaves the same number of hotels, accounts, holidays and seasons as running it once." |

The numbers in these criteria (16 of 20, the points and the prices) are starting values chosen for version 1. They are not test results (ADR-008).
