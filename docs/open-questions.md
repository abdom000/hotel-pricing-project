# Open questions

Answered questions are in [adr/](adr/): ADR-001 to ADR-012, all accepted on 2026-12-16.

## Waiting for me

| Question | Needed for | Until then |
|---|---|---|
| Which months are low, normal and high season for hotels in Kazan? | Phase 12 of the [price calendar](../plans/price-calendar.md) | The files in `data/` contain example values |
| How strongly does each public holiday change the demand in Kazan: small, medium or large? | The same | The same |
| Which holidays of Tatarstan belong in the file, and on which days? The days of Uraza Bayram and Kurban Bayram are [set again every year](https://www.evening-kazan.ru/obshhestvo/news/minnihanov-utverdil-daty-prazdnovaniya-uraza-bayrama-i-kurban-bayrama-v-2026-godu) | The same | `data/holidays.csv` contains only the holidays of the whole country ([Labour Code, article 112](https://legalacts.ru/kodeks/TK-RF/chast-iii/razdel-v/glava-18/statja-112/)) |
| May the sign-in get two more protections? The cookie gets the name `__Host-session`, so another customer of Amvera cannot replace it. And our pages can no longer be shown inside another website | Phase 5. After it, the sign-in changes only with a new decision record (docs/12, "Boundaries") | Nothing is built |

## Waiting for other people

| Question | Who answers | What depends on it |
|---|---|---|
| Does a website count as a cross-platform application in this course? | Course teacher | If not, ADR-001 is replaced and the screens are written again. The server stays (ADR-009) |
| Are fixed points acceptable for the demand score, or is machine learning expected? | Diploma supervisor | If not, ADR-005 is replaced and the project needs booking history |

## Small defaults

These are cheap to change. They need a quick look, not a decision record.

Prices and events:

- Recommended prices never go below the base price, so quiet days get no discount.
- Rejecting a recommendation keeps the base price for that day.
- A manager may enter any price, also outside the range from base price to maximum price.
- An event counts from its first day to its last day, not on the night before.
- An event with only one known date lasts one day.
- An event is in Kazan only when its city is written as Kazan or Казань.
- Several events on one day add up, to 100 points at most.

Notifications and screens:

- Managers are notified when a recommended price changes, not when only the score changes.
- A notification says whether the event was added or cancelled.
- Notifications appear only inside the application.
- When no room type has been chosen yet, the first one in alphabetical order is shown.
- The interface is in English.

Data and tools:

- Accounts are created by the setup command. There is no registration page.
- An account keeps its role and its hotel. The setup command cannot rename a hotel.
- A session lasts 12 hours, and passwords have 12 to 128 characters.
- The system stores who made a decision, but not when.
- Nothing that a user has entered is deleted in version 1.
- The setup command replaces all holidays and seasons with the ones in its files.
- When a password is changed, all sessions of this account end.
- A request may have up to 100,000 bytes.
- The server uses SQLAlchemy and Alembic for the database. The screens are built with Vite.
