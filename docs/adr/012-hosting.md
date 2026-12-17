# ADR-012: Amvera

Status: accepted on 2026-12-16. ADR-014 adds a check of the path.

## Context

The website runs FastAPI (ADR-009) and keeps its data in one SQLite file that must survive every deployment (ADR-007, NFR-7). Render's free plan [deletes this file](https://render.com/docs/free), so it was not compared further.

| Question | Amvera | PythonAnywhere, free |
|---|---|---|
| Where do secrets live? | In [a separate store](https://docs.amvera.ru/applications/configuration/variables.html) that the project's settings point to | In a [`.env` file in the project folder](https://help.pythonanywhere.com/pages/EnvironmentVariables/) |
| What do we build ourselves? | A Dockerfile and a short settings file | A start command, with [experimental](https://help.pythonanywhere.com/pages/ASGICommandLine/) tools |
| Does it sleep? | [No](https://amvera.ru/fastapi) | [Sometimes](https://www.pythonanywhere.com/forums/topic/28181/). It wakes up on the next request. The website also [expires after a month](https://help.pythonanywhere.com/pages/FreeAccountsFeatures/) unless it is renewed |
| Do files survive a deployment? | [Only in `/data`](https://docs.amvera.ru/applications/storage.html) | Yes |
| How do we go back? | We publish the previous commit again | We check out the previous commit and reload |

## Options

- **A. Amvera, 290 RUB a month.**
- **B. PythonAnywhere, free.** Rejected: FastAPI is only experimental there, and the website expires after a month.
- **C. A virtual machine in Yandex Cloud.** Rejected: HTTPS, updates and security would be our own work.

## Decision

The website is published on Amvera as one container, on the plan with 0.5 GB of memory.

## Consequence

- It costs [290 RUB](https://amvera.ru/fastapi) for every month the website runs. The starting balance of 111 RUB lasts about 11 days.
- The database file must be in `/data`. With any other path everything works until the next deployment, and then all data is gone.
- Amvera can return to an older version with one click, but [not for projects with a Dockerfile](https://docs.amvera.ru/applications/version-control.html). We use a Dockerfile anyway, because the same container can be tried on a computer before it is published.
- The address is shared with other customers of Amvera, so the sign-in needs an extra check (ADR-011).
