# Hotel pricing

A website that recommends room prices to hotels in Kazan. It looks at events, public holidays and seasons, and the manager of the hotel always keeps the final decision.

What it must do is written in [docs/](docs/01-problem-and-user.md). The first part is built: a manager signs in and sees the demand level and the recommended price of the next 365 days. The next parts are in [docs/12-generation-plan.md](docs/12-generation-plan.md).

The website has no public address yet. That is phase 12 of [the plan](plans/price-calendar.md).

## From a clean computer to the running website

You need a Mac or a Linux computer with these programs. The steps were tried on a Mac only.

| Program | Version | This shows the version |
|---|---|---|
| Git | any | `git --version` |
| Make | any | `make --version` |
| Python | 3.11 or newer | `python3 --version` |
| Node | 22.12 or newer | `node --version` |

All checks pass with Python 3.11 and with 3.14. When `python3` is older, as on many Macs, Homebrew can give this terminal the version 3.11:

```bash
brew install python@3.11
export PATH="$(brew --prefix python@3.11)/libexec/bin:$PATH"
```

Do the steps one after the other, all in the same terminal.

**1. Get the project** and open its folder:

```bash
git clone https://github.com/abdom000/hotel-pricing-project.git
cd hotel-pricing-project
```

**2. Install the tools.** They stay inside this folder and need about 1.2 GB, mostly for the three test browsers.

```bash
make install
```

**3. Write the settings.** Copy the example, open the new file `.env` in an editor, and fill it in as the table says. The file stays on this computer, because it contains passwords.

```bash
cp .env.example .env
```

| Setting | Value on this computer |
|---|---|
| `DATABASE_PATH` | The full path of the database. The command `echo "$PWD/hotel.db"` prints a good one. Step 4 creates the file |
| `PUBLIC_ADDRESS` | `http://localhost:8000` |
| `SAMPLE_DATA` | Nothing. Only the published website needs it |
| `PASSWORD_MANAGER_ONE`, `PASSWORD_MANAGER_TWO`, `PASSWORD_ADMINISTRATOR` | Three passwords that you invent, 12 to 128 letters and digits each. `openssl rand -hex 16` prints a good one |

**4. Create the database** with its tables:

```bash
make migrate
```

**5. Load the hotels, accounts, public holidays and seasons** from the files in `data/`:

```bash
make setup
```

**6. Add invented room types** to the first hotel, and invented events for the whole city. Managers cannot add room types yet, so without this step the calendar stays empty. `make sample SIZE=large` adds many more.

```bash
make sample
```

**7. Build the screens and start the server.** Ctrl+C stops it.

```bash
make serve
```

**8. Sign in.** Open http://localhost:8000 in Chrome or Firefox. Safari cannot sign in there, because it refuses the cookie without HTTPS. Use one of these emails and the password that you wrote into `.env` for it:

| Email | Password | What you see |
|---|---|---|
| `manager.one@example.com` | `PASSWORD_MANAGER_ONE` | The calendar with the invented room types |
| `manager.two@example.com` | `PASSWORD_MANAGER_TWO` | A hotel without room types |
| `administrator@example.com` | `PASSWORD_ADMINISTRATOR` | "This part is not built yet" |

The hotels and accounts in `data/` are invented. The seasons and the impact of every holiday are example values ([docs/open-questions.md](docs/open-questions.md)).

## Later changes

Stop the server before you change something, and start it again with `make serve`.

| What | How |
|---|---|
| Another hotel, holiday or season | Change the file in `data/` and run `make setup` |
| Another password | Change it in `.env` and run `make setup`. Everybody who uses this account has to sign in again |
| Close an account | Give it a new random password in the same way. Its line stays in `data/accounts.csv`, because an account without a line still works (docs/10, "Not protected in version 1") |
| A newer version of the project | `git pull`, and then steps 2, 4, 5 and 7. They never remove what a user has entered |
| An empty database | Delete `hotel.db` and begin again with step 4 |
| Another version of a Python package | Change it in `requirements.txt` and run `make versions`. It writes all exact versions into `constraints.txt` |

## Does the website work?

This asks the running server from another terminal. The answer is `{"status":"ok"}`, but only when the server can read the database:

```bash
curl http://localhost:8000/health
```

The server writes one line for every request (NFR-6), for example after a sign-in and after a wrong password:

```
{"operation": "sign_in", "role": "manager", "result": "ok", "duration_ms": 55.2, "request_id": "7ef4a493ade4"}
{"operation": "sign_in", "role": "none", "result": "wrong_credentials", "duration_ms": 37.6, "request_id": "1e33025bde1b"}
```

When the server reports a failure that nobody expected, the screen shows the request id. The line with the same id names the reason.

After the website is published, a service such as UptimeRobot can ask for `/health` every few minutes and send a message when the answer is missing. It has to be a "keyword" monitor with the word `ok`, because only this kind [uses `GET` on every plan](https://uptimerobot.com/knowledge-hub/monitoring/what-is-http-monitoring/), and the server refuses `HEAD`.

## The container

The website is published as one container (ADR-012). With Docker running, the same container can be tried on this computer, with the limits of the server on Amvera:

```bash
make container
```

It needs the file `.env`, and it has the same address as `make serve`, so stop that one first. After about 15 seconds the website answers.

The container has its own database. The first start adds the small sample data, or the large one with `make container SIZE=large`. The database stays in Docker when the container stops, and `docker volume rm hotel-pricing-data` deletes it.

## Checks

One command builds the project and checks everything. It needs about three minutes, and it fails if a single check fails.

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

On Linux, the test browsers may need more packages of the system. `npx playwright install-deps` installs them and asks for the password of the administrator.

The tests are written before the code. While a plan is being built, the tests of later phases therefore fail. With a number, the command leaves them out. Every phase has to pass it with its own number before it is committed, for example phase 5:

```bash
make check PHASE=5
```

`make format` corrects the style. It changes files.

## What is where

| Folder or file | Contains |
|---|---|
| `docs/` | The specification, from 01 to 12, and the decisions in `docs/adr/` |
| `docs/validation-report.md`, `docs/audit-report.md` | What two independent checks of the website have found |
| `docs/generation-log.md` | How every part was made and corrected |
| `plans/` | The plan of the first part, phase by phase |
| `server/` | The server: Python and FastAPI |
| `screens/` | The screens: React and TypeScript |
| `data/` | The hotels, accounts, public holidays and seasons |
| `tests/` | The tests. `tests/TRACEABILITY.md` names the tests of every requirement |
| `AGENTS.md` | The rules for AI agents in this project |
| `Dockerfile`, `start.sh` | The container, and what it does at every start |
| `Makefile` | All commands. `make` alone prints the list. It also sets `PYTHONPATH` and `PLAYWRIGHT_BROWSERS_PATH`, so they do not belong in `.env` |
| The other files | The settings of the tools: versions of the packages, style, types and tests |
