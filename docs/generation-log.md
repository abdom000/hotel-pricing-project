# Generation log

Three lines for every phase of [plans/price-calendar.md](../plans/price-calendar.md), as Lesson 7 asks: what I asked for, what was produced, and what was changed, rejected or rolled back.

## Phase 1. The database refuses wrong rows

Commit `5a8271b`, 2026-12-16

- **Asked for:** "Build phase 1", with the rules of AGENTS.md and the plan.
- **Produced:** one migration with the ten tables of [schema-draft.md](schema-draft.md), the commands `migrate` and `serve`, the check of the two settings, and `.env.example`. `make check PHASE=1` passed with 255 tests.
- **Changed, rejected or rolled back:** nothing was rolled back, and no existing test was changed. Before the commit, the rules about dates were rewritten, because some versions of SQLite accept 30 February, and phase 11 now checks this in the container. Planted mistakes showed one rule without a test, so a new test was added, and one line without any effect, which was removed.
