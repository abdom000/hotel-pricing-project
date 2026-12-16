# ADR-013: Two more protections for the sign-in

Status: accepted on 2026-12-16. It adds to ADR-011 and replaces nothing in it.

## Context

Our website shares the address of Amvera with the websites of its other customers (ADR-012). Amvera is not in the [public list](https://publicsuffix.org/list/public_suffix_list.dat) of shared addresses that browsers keep apart, so browsers treat all these websites as one. ADR-011 already refuses changes that start on another website. Two attacks are left:

- Another customer replaces our cookie with one of their own. The manager then works in a foreign account without noticing it.
- Another customer shows our page invisibly inside their own. The manager clicks on one of our buttons without seeing it.

Both were tried on 2026-12-16 with two invented websites under one address, in the engines of Chrome, Safari and Firefox. Both worked in all three.

## Options

- **A. A protected name for the cookie, and no display inside other websites.**
- **B. Only the rules of ADR-011.** Rejected: both attacks work.
- **C. An address of our own.** Rejected: it would also stop both attacks, but it has to be paid every year, and A costs nothing.

## Decision

The cookie is called `__Host-session`, and every answer of the server forbids browsers to show it inside another website.

The details are part of this decision:

- Browsers accept a cookie whose name begins with `__Host-` only over HTTPS, for one exact address and for all of its paths ([MDN](https://developer.mozilla.org/en-US/docs/Web/HTTP/Reference/Headers/Set-Cookie)). So a website with another address can neither set it nor replace it.
- The header is `Content-Security-Policy: frame-ancestors 'none'`. All browsers [understand it since 2018](https://developer.mozilla.org/en-US/docs/Web/HTTP/Reference/Headers/Content-Security-Policy/frame-ancestors).
- The server accepts a cookie only when its whole name is the same. Chrome and Firefox let another website set a name that begins with an invisible space, and the library that usually reads cookies removes this space. So the first attack worked again on our own server, until the server compared the name itself.

With these three details, both attacks failed in all three engines.

## Consequence

- No other website can show our pages, also not for a good reason, such as a page of the hotel itself.
- When the name of the cookie changes one day, everybody has to sign in again.
- Safari refuses the cookie where there is no HTTPS, as it did before. Chrome and Firefox accept it on this computer.
