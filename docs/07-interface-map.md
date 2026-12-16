# Interface map

| ID | Screen | Who | Opened from | Leads to |
|---|---|---|---|---|
| SCR-1 | Sign in | Everyone | The address of the application | SCR-2 for a manager, SCR-6 for an administrator |
| SCR-2 | Calendar | Manager | Sign-in, menu | SCR-3 |
| SCR-3 | Day | Manager | A day on the calendar, a notification | SCR-2 |
| SCR-4 | Room types | Manager | Menu | SCR-2 |
| SCR-5 | Notifications | Manager | Menu, which shows the number of unread notifications | SCR-3, on the first affected date |
| SCR-6 | Events | Administrator | Sign-in, menu | SCR-7 |
| SCR-7 | Event | Administrator | The list of events, or adding an announcement | SCR-6 |

## Menu

- **Manager:** Calendar, Room types, Notifications, Sign out
- **Administrator:** Events, Sign out
