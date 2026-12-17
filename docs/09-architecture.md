# Architecture

## Two applications

| Application | Does | Never does |
|---|---|---|
| Screens: React, in the browser | Shows the screens in docs/07 and docs/08, and calls the operations in docs/11 | Calculates a score or a price, or decides what a user may do |
| Server: FastAPI | Checks permissions, applies every rule, stores the data, calls YandexGPT | Trusts a value because a screen has already checked it |

The server also delivers the finished files of the screens ([FastAPI documentation](https://fastapi.tiangolo.com/tutorial/frontend/)). Both have the same address, and there is one website to publish, not two.

## Flow

1. The administrator pastes an announcement (ADR-002).
2. YandexGPT returns the details of the event as structured data (JSON).
3. The server checks the data and stores a draft.
4. After the administrator confirms the event, the server calculates scores and prices.
5. The manager sees them on the calendar and decides.

YandexGPT only turns text into fields. It never chooses a score or a price, so the same data always gives the same price (NFR-5).

## Modules

The server has four modules. Their tables are described in [schema-draft.md](schema-draft.md).

| Module | Responsible for | Its tables | May use | Never does |
|---|---|---|---|---|
| Access | Sign-in, roles, and which hotel a manager belongs to | `hotels`, `users`, `sessions` | none | Contains pricing rules |
| Events | Announcements, YandexGPT, checks, the status of an event | `events` | none | Calculates scores or prices |
| Demand | Points for seasons, holidays and events; score and level | `holidays`, `seasons` | Events | Knows about hotels or prices |
| Pricing | Room types, recommended prices, limits, decisions, notifications | `room_types`, `decisions`, `notifications`, `notification_dates` | Demand, Events | Calls YandexGPT |

- Only the module that owns a table reads or changes it. The others ask that module.
- No two modules use each other.
- Besides the four modules there are files without rules of the business. They start the server, check and answer requests, write the log, open the database and run the commands.
- Confirming or rejecting an event (OP-14, OP-15) starts in Pricing. It calculates the prices of the affected days, asks Events to change the status, calculates the prices again and writes the notifications. This is one database transaction: if any step fails, nothing changes.

Two modules can be replaced without changing the others. A different demand method (ADR-005) changes only Demand. A different AI service changes only Events.

## Where permissions are checked

On the server, inside every operation in docs/11, before anything is read or changed. Access says who the user is, their role and their hotel. Pricing looks only at the room types of that hotel and the notifications of that manager, so everything else is "not found" (FR-2). A hidden button protects nothing.

## Technology

| Choice | Status |
|---|---|
| Python and FastAPI for the server | Decided (ADR-009) |
| React with TypeScript for the screens | Decided (ADR-009, ADR-010) |
| SQLite for the data | Decided (ADR-007) |
| SQLAlchemy to use the database, Alembic to change its structure, Vite to build the screens | Usual choices with FastAPI and React, listed under "Small defaults" in [open-questions.md](open-questions.md) |
| YandexGPT for extraction | Proposed in the project concept. It can return data in a given JSON format ([Yandex documentation](https://yandex.cloud/en/docs/ai-studio/concepts/generation/structured-output)). It needs two settings: `YANDEX_API_KEY` and `YANDEX_FOLDER_ID` |
| One website for phones and computers | Decided (ADR-001) |
| Sign-in with a session in the database and a cookie | Decided (ADR-011, ADR-013) |
| Amvera for hosting, as one container | Decided (ADR-012) |

uvicorn runs the server, pwdlib makes the Argon2 hashes, and tzdata contains the time zones. httpx2 sends the requests of the tests, and python-dotenv reads `.env` on this computer.

## Known risks

**Lost data.** SQLite keeps all data in one file. Some free hosting plans delete files on every deployment. On such a host the whole database would disappear and NFR-7 would fail. ADR-007 rules out these hosts. Amvera keeps files, but only those in `/data` (ADR-012).

**A blocked server.** Reading an announcement can take up to 20 seconds. FastAPI serves other users during that time only if the call to YandexGPT is written so that it does not block the server. One wrong line stops everyone, so NFR-4 needs a test with a slow answer. The operations also take turns with the database, because SQLite makes one change at a time. So no operation may keep the database while it waits for YandexGPT or checks a password. The setup command does keep it while it checks the passwords, so the container runs it before the server starts (docs/11, "The container"). An operation waits up to five seconds for the database. Then it is refused with `unavailable`.
