# Screens and states

Every screen has four states: normal, empty, loading and error.

| Screen | Normal | Empty | Loading | Error |
|---|---|---|---|---|
| SCR-1 Sign in | Email, password and a button | Not possible | The button is disabled while the system checks | "Wrong email or password", without saying which one |
| SCR-2 Calendar | 12 months for one room type. Each day shows the level and a price: the final price if the manager decided, otherwise the recommended price. Decided days and changed days are marked | No room types yet: "Add your first room type", with a link to SCR-4 | An empty calendar grid | "The calendar could not be loaded", with "Try again" |
| SCR-3 Day | Date, room type, score, level, the factors with their points, the recommended price, the three decision buttons and the earlier decision if there is one | No event or holiday: only the season is listed as a factor | Empty boxes in place of the numbers | "The decision was not saved". The price the manager typed stays in the field |
| SCR-4 Room types | A list with name, base price and maximum price, and a form to add or change one | "No room types yet", with the form open | An empty list | The message stands next to the wrong field. The typed values stay |
| SCR-5 Notifications | A list, newest first, with unread ones marked. Each one names the event, says whether it was added or cancelled, and lists the affected dates | "No notifications yet" | An empty list | "Notifications could not be loaded", with "Try again" |
| SCR-6 Events | A field for pasting an announcement, and a list of events with their status, newest first | "No events yet. Paste the first announcement" | "Reading the announcement", for up to 20 seconds | YandexGPT did not answer: a draft with empty fields opens, to fill in by hand (NFR-4) |
| SCR-7 Event | The announcement text next to the extracted fields, each problem next to its field, the choice of impact, and the buttons Confirm and Reject | A field that YandexGPT did not find is marked "Not found in the text" | The buttons are disabled while saving | "The event was not saved". The typed values stay |

## Rules for all screens

- The level is always written as a word, not only shown as a colour.
- Every screen except the sign-in has its own address. The one of the calendar also contains the chosen room type, such as `/calendar?room_type=2`. After a reload the user is still signed in and sees the same screen (OP-17).
- Without a session, or when the session has ended, the sign-in screen opens instead of every other screen (docs/10, "Errors"). An open page notices the end of the session when it asks the server the next time.
- With the button Back, a page asks again who is signed in. After a session has ended, the next sign-in leads back to the same room type. When signing out fails, the user stays signed in and sees an error.
- An address that does not exist shows "This page does not exist".
- When something fails that this page does not describe, the user sees "Something went wrong. Try again" (docs/10, "Errors").
- When a text had no details at all, SCR-7 says "No details were found. Fill them in by hand". The message is the same when YandexGPT found nothing and when it did not answer.
- While the calendar loads, the screen says "Loading the calendar". Above the months stands "Demand level and recommended price in roubles". After a wrong value, the cursor moves to its field.
- When no room type has been chosen yet, or the hotel does not have the one in the address, the calendar and the day show the first one in the list.
- A user who opens a screen of the other role sees "You are not allowed to see this page" and no data. The same happens on an open screen when somebody with the other role has signed in in another tab.
- The interface is in English. Announcements may be in Russian.
