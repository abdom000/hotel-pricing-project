# ADR-011: A session in the database and a cookie

Status: accepted on 2026-12-16. ADR-013 adds two protections, and ADR-014 adds three.

## Context

FastAPI has no ready sign-in (ADR-009). There are two roles and a small number of accounts, which the setup command creates (FR-16). OP-2 promises that signing out ends the session. A session gives access to the prices of a hotel, so a stolen one is a real loss.

## Options

- **A. A session in the database and a cookie.**
- **B. A signed token (JWT), as in the [FastAPI tutorial](https://fastapi.tiangolo.com/tutorial/security/oauth2-jwt/).** Rejected: a copied token works until it expires, even after the user signs out, and the screens keep it where any JavaScript on the page can read it.
- **C. Sign in with Yandex.** Rejected: every user needs a Yandex account, the application has to be registered with Yandex, and the tests need a stand-in for Yandex.

## Decision

Signing in creates a session in the database, and the browser keeps its key in a cookie that JavaScript cannot read.

The details are part of this decision:

- The key is random. The database stores only its hash, so a copy of the database does not let anyone in.
- A session ends at sign-out or after 12 hours.
- The cookie is sent only over HTTPS, and not with changes that start on another website (`HttpOnly`, `Secure`, `SameSite=Lax`).
- Every request that changes something must also name our own address in its `Origin` header. The cookie setting is not enough on Amvera, because browsers treat all websites under its shared address as one site.
- Passwords are stored as Argon2 hashes.

## Consequence

- The sign-in is our own code. A mistake in it opens the data of every hotel, so it has more tests than any other part.
- Every request reads the session from the database first.
- Checking one password uses about 64 MB of memory for a moment ([Argon2 defaults](https://argon2-cffi.readthedocs.io/en/stable/api.html)). On a host with 0.1 GB the server could stop.
- A mobile application would need another way to send the key, because the cookie belongs to the browser.
