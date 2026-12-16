# Hotel pricing

A website that recommends room prices to hotels in Kazan. It looks at events, public holidays and seasons, and the manager of the hotel always keeps the final decision.

What it must do is written in [docs/](docs/01-problem-and-user.md). What is already built is listed in [docs/12-generation-plan.md](docs/12-generation-plan.md), under "Status".

## Install

You need Python 3.11 or newer and Node 22.12 or newer. Everything is installed inside this folder, about 1 GB with the three test browsers.

```bash
make install
```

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

The tests are written before the code. While a plan is being built, the tests of later phases therefore fail. This command leaves them out, and it has to pass before phase 1 is committed:

```bash
make check PHASE=1
```

`make format` corrects the style. It changes files.
