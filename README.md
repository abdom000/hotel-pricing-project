# Hotel pricing

A website that recommends room prices to hotels in Kazan. It looks at events, public holidays and seasons, and the manager of the hotel always keeps the final decision.

What it must do is written in [docs/](docs/01-problem-and-user.md). What is already built is listed in [docs/12-generation-plan.md](docs/12-generation-plan.md), under "Status".

## Install

You need Python 3.11 or newer and Node 22.12 or newer. Everything is installed inside this folder, about 1 GB with the three test browsers.

```bash
make install
```

## Start

The server needs some settings. Copy `.env.example` to `.env` and write a value behind every name. The file explains them.

Then run these commands, one after the other:

| Command | What it does |
|---|---|
| `make migrate` | Creates the database. After an update of the project it brings the tables up to date, and it never removes data |
| `make setup` | Loads the hotels, accounts, public holidays and seasons from the files in `data/`. Run it again after every change of these files |
| `make sample` | Adds invented room types and events to the first hotel, for trying the website. `make sample SIZE=large` adds many more |
| `make serve` | Starts the server. Press Ctrl+C to stop it. It has no pages yet, because the first one comes in phase 8 of [the plan](plans/price-calendar.md). http://localhost:8000/health answers `ok` when the server can read its database |

The hotels and accounts in `data/` are invented. The seasons and the impact of every holiday are example values ([docs/open-questions.md](docs/open-questions.md)).

## Checks

One command builds the project and checks everything. It fails if a single check fails.

```bash
make check
```

| Part | What it checks | Tools |
|---|---|---|
| `make style` | The code follows one style and has no common mistakes | Ruff, Biome |
| `make types` | Every value has the type that the code expects | mypy, TypeScript |
| `make build` | The screens can be built | Vite |
| `make test-server` | The tests in `tests/server` | pytest |
| `make test-screens` | The tests in `tests/screens`, in the engines of Chrome, Safari and Firefox | Playwright |

The tests are written before the code. While a plan is being built, the tests of later phases therefore fail. With a number, the command leaves them out. Every phase has to pass it with its own number before it is committed, for example phase 5:

```bash
make check PHASE=5
```

`make format` corrects the style. It changes files.
