# Hotel pricing

A website that recommends room prices to hotels in Kazan. It looks at events, public holidays and seasons, and the manager of the hotel always keeps the final decision.

What it must do is written in [docs/](docs/01-problem-and-user.md). The first part is built: a manager signs in and sees the demand level and the recommended price of the next 365 days. It is not published yet. The next parts are in [docs/12-generation-plan.md](docs/12-generation-plan.md).

## Install

You need Python 3.11 or newer and Node 22.12 or newer. Everything is installed inside this folder, about 1 GB with the three test browsers.

```bash
make install
```

## Start

The server needs some settings. Copy `.env.example` to `.env` and write the values behind the names. The file explains them.

Then run these commands, one after the other:

| Command | What it does |
|---|---|
| `make migrate` | Creates the database. After an update of the project it brings the tables up to date, and it never removes data |
| `make setup` | Loads the hotels, accounts, public holidays and seasons from the files in `data/`. Run it again after every change of these files |
| `make sample` | Adds invented room types to the first hotel, and invented events for the whole city, for trying the website. `make sample SIZE=large` adds many more |
| `make serve` | Builds the screens and starts the server. Open http://localhost:8000 in Chrome or Firefox. Safari cannot sign in there, because it refuses the cookie without HTTPS. Press Ctrl+C to stop the server |

To sign in, use an email from `data/accounts.csv` and the password that you wrote in `.env` for this account.

The hotels and accounts in `data/` are invented. The seasons and the impact of every holiday are example values ([docs/open-questions.md](docs/open-questions.md)).

## The container

The website is published as one container (ADR-012). With Docker running, the same container can be tried on this computer, with the limits of the server on Amvera:

```bash
make container
```

It needs the file `.env`, and it has the same address as `make serve`, so stop that one first. After about 15 seconds the website answers.

The container has its own database. The first start adds the small sample data, or the large one with `make container SIZE=large`. The database stays in Docker when the container stops, and `docker volume rm hotel-pricing-data` deletes it.

## Checks

One command builds the project and checks everything. It fails if a single check fails.

```bash
make check
```

| Part | What it checks | Tools |
|---|---|---|
| `make style` | The code follows one style and has no common mistakes | Ruff, Biome |
| `make types` | Every value has the type that the code expects. The types of the server's answers are made from the server itself | mypy, openapi-typescript, TypeScript |
| `make build` | The screens can be built | Vite |
| `make test-server` | The tests in `tests/server`. The ones for the container are skipped when Docker is not running | pytest |
| `make test-screens` | The tests in `tests/screens`, in the engines of Chrome, Safari and Firefox | Playwright |

The tests are written before the code. While a plan is being built, the tests of later phases therefore fail. With a number, the command leaves them out. Every phase has to pass it with its own number before it is committed, for example phase 5:

```bash
make check PHASE=5
```

`make format` corrects the style. It changes files.
# hotel-pricing-project
