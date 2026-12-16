# Domain model

## Entities

| Entity | What it is | Main data |
|---|---|---|
| Hotel | A hotel in Kazan that uses the system | name |
| User | A person who signs in | email, password (stored only as a hash), role, hotel (managers only) |
| RoomType | A kind of room that one hotel sells | name, base price, maximum price (ADR-006) |
| Event | Something in Kazan that may change demand | announcement text, name, start date, end date, city, venue, description, impact, status |
| Holiday | A public holiday | date, name, impact |
| Season | A part of the year | name, start date, end date, level (low, normal or high) |
| Recommendation | The suggested price for one room type on one day. It is calculated, never typed in | date, score, level, factors with points, price |
| Decision | What the manager chose for one room type on one day | date, action, final price, the recommended price at that moment, who |
| Notification | A message to one manager about one event | event, whether it was added or cancelled, affected dates, read or unread |

Prices are whole roubles. Dates are calendar days in Kazan (Moscow time).

## Relations

- A hotel has many room types. A room type belongs to one hotel.
- A manager belongs to exactly one hotel (ADR-004). An administrator belongs to none.
- An email address belongs to one user only. Capital letters make no difference.
- Events, holidays and seasons belong to the city and are shared by all hotels (ADR-003).
- A room type has at most one decision per day.
- A notification belongs to one manager and one event.
- Seasons do not overlap. A day outside every season counts as normal season.

## Invariants

1. **INV-1. Price limits.** A recommended price is never below the base price or above the maximum price of its room type.
2. **INV-2. The manager decides.** A final price exists only because a manager of that hotel decided it, and a room type has at most one decision per day.
3. **INV-3. Only confirmed events count.** A draft or rejected event never changes a score, and two confirmed events are never the same event.

Two events are the same when they have the same start date and the same name, ignoring capital letters and extra spaces.

An event is in Kazan when its city is "Kazan" or "Казань", ignoring capital letters and extra spaces. An event without a city does not count as being in Kazan.

## Demand score

The method is decided in ADR-005.

Score of a day = season points + points of every holiday on that day + points of every confirmed event on that day, limited to 100.

An event counts on every day from its start date to its end date, including both. When only the start date is known, the end date is the same day.

| Factor | Points |
|---|---|
| Low season | 0 |
| Normal season | 15 |
| High season | 30 |
| Event or holiday with small impact | 15 |
| Event or holiday with medium impact | 35 |
| Event or holiday with large impact | 60 |

## Recommended price

| Score | Level | Change to the base price |
|---|---|---|
| 0 to 29 | Low | none |
| 30 to 59 | Medium | +17% |
| 60 to 100 | High | +33% |

On a Medium or High day the result is rounded to the nearest 100 roubles, and a result exactly in the middle is rounded up (5,850 becomes 5,900). Then it is limited to the range from the base price to the maximum price.

A recommendation has changed when its price is different. A new factor that leaves the price the same is not a change (FR-14, FR-15).

These numbers are starting values, not measured results. The two percentages were chosen so that the example in the project concept comes out exactly: 3,000, 3,500 and 4,000 RUB. They must be tested before anyone relies on them (ADR-008).

## State transitions

### Event

| From | To | Who | When |
|---|---|---|---|
| new | draft | Administrator | An announcement is pasted (FR-4) |
| draft | confirmed | Administrator | All checks pass and an impact is chosen (FR-5, FR-6, FR-7) |
| draft | rejected | Administrator | The text is not a useful event (FR-6) |
| confirmed | rejected | Administrator | The event was cancelled or entered by mistake (FR-6) |

No other change is allowed. If the dates of a confirmed event change, the administrator rejects it and adds it again.

### Decision

| From | To | Who | When |
|---|---|---|---|
| undecided | accepted, modified or rejected | Manager of that hotel | FR-13 |
| accepted, modified or rejected | any of the three | Manager of that hotel | The manager changes the decision (FR-13) |

A manager may enter a price below the base price or above the maximum price. INV-1 limits only the recommendations.

"Changed since your decision" is not a status. The day is marked this way when the current recommended price differs from the one stored in the decision (FR-14).

### Notification

| From | To | Who | When |
|---|---|---|---|
| unread | read | The manager it belongs to | The manager marks it as read (FR-15) |

A notification never becomes unread again.

## Deleting

Version 1 deletes nothing that a user has entered. Events are rejected, not deleted. Room types can be changed but not deleted.

The setup command is different. Every time it runs, it replaces all holidays and seasons with the ones in its files (FR-16). Otherwise a renamed holiday would count twice. It adds new hotels and accounts and updates the passwords of the accounts, but it never removes a hotel or an account.

An account keeps its role and its hotel. The setup command refuses a file that would change one of them, for two reasons:

- A hotel is found by its name. With a corrected name in the files, the command would add a second hotel, and the manager would move to it and see an empty calendar.
- A final price exists only because a manager of that hotel decided it (INV-2). After a move, this would no longer be true for the earlier decisions.

So version 1 has no way to rename a hotel. A manager who changes to another hotel gets a new account.
