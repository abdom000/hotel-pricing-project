# Non-functional requirements

| ID | Requirement | Acceptance criterion |
|---|---|---|
| NFR-1 | **Speed.** The calendar opens quickly. | "With 10 room types in the hotel and 300 confirmed events, the 12-month calendar for one room type is shown in under 2 seconds." |
| NFR-2 | **Devices.** The application works on phones and computers (ADR-001). | "Every screen can be used in the current Chrome, Safari and Firefox at a window width of 1280 pixels and of 360 pixels, without scrolling sideways." |
| NFR-3 | **Secrets.** Keys and passwords stay outside the code. | "The repository and its history contain no key or password, and the application refuses to start and names the missing variable when a required setting is absent." |
| NFR-4 | **YandexGPT can fail.** The rest of the application does not depend on it. | "When YandexGPT does not answer within 20 seconds, the administrator gets a draft with empty fields to fill in by hand, and all other screens keep working." |
| NFR-5 | **Same data, same price.** Scores and prices are calculated by fixed rules. | "Calculating the same day twice from the same data gives the same score and the same price." |
| NFR-6 | **Logs.** Logs help to find errors without exposing data. | "Every operation writes one log line with its name, role, result, duration and request id, and no log line contains announcement text, passwords, keys or request bodies." |
| NFR-7 | **Data survives.** Restarting or updating the application loses nothing (ADR-007). | "After a restart and after a new deployment, all events, room types and decisions are still there." |

## Constraints

| Constraint | Value | Where it comes from |
|---|---|---|
| Deadline | End of December 2026 | Course announcement |
| City | Kazan only | Project concept |
| Server language | Python | Project concept, ADR-009 |
| AI service | YandexGPT through Yandex Cloud. It needs an API key and a folder ID | Project concept, Yandex Cloud documentation |
| Programming languages I review | Python and TypeScript | ADR-009, ADR-010 |
| Hosting budget | 290 RUB a month | ADR-012 |
| Size | Up to 5 hotels, 10 room types per hotel and 300 events a year | Proposed for version 1 |
