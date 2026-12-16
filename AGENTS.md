# Rules for agents working in this repository

- The specification is docs/01 to docs/12. Read it in numerical order.
- Decisions live in docs/adr/. Never delete one; supersede it with a new record.
- Questions that are still open are in docs/open-questions.md. Do not decide them for me.
- Do not write or change code unless I ask for it in that message.
- Work on one phase of plans/ at a time. It ends when `make check PHASE=N` passes (README.md, "Checks").
- Every claim about the project must cite a file and heading in docs/.
- Secrets never enter the repository. Only .env.example is committed.
- Before deleting files, installing packages globally or rewriting git history, stop and ask me.

Stop and ask me before you change any of these (docs/12, "Boundaries"):

- the structure of the database, after the first migration
- sign-in, sessions and permission checks
- secrets and the names of environment variables
- the Dockerfile, the Amvera settings and the path /data
- existing tests, also when one of them fails (new tests may be added)
- anything under "Later versions" in docs/02
