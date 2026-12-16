# Scenarios

## S1. A new event changes prices (main scenario)

Before it starts, the hotel has at least one room type and both users have accounts.

| Step | Who | What happens |
|---|---|---|
| S1.1 | Administrator | Finds an announcement of an event in Kazan, outside the application (ADR-002) |
| S1.2 | Administrator | Pastes the announcement text into the application |
| S1.3 | System | Sends the text to YandexGPT and shows a draft event: name, dates, city, venue, description |
| S1.4 | System | Checks the draft and names every problem it finds |
| S1.5 | Administrator | Corrects the draft, chooses the impact (small, medium or large) and confirms the event (ADR-003) |
| S1.6 | System | Updates the demand score and the recommended prices for the dates of the event |
| S1.7 | System | Notifies every manager whose recommendations changed |
| S1.8 | Manager | Opens a date and sees the score, the reasons and the recommended price |
| S1.9 | Manager | Accepts, modifies or rejects the recommendation |

## S2. The manager looks at the year

| Step | Who | What happens |
|---|---|---|
| S2.1 | Manager | Signs in and sees the calendar: 12 months from today, for one room type |
| S2.2 | Manager | Switches to another room type |
| S2.3 | Manager | Opens one day |

## S3. The manager sets up the room types

| Step | Who | What happens |
|---|---|---|
| S3.1 | Manager | Opens the room types |
| S3.2 | Manager | Adds a room type with a name, a base price and a maximum price |
| S3.3 | System | Shows the recommendations for this room type on the calendar |

## S4. A recommendation changes after the manager decided

| Step | Who | What happens |
|---|---|---|
| S4.1 | Administrator | Confirms an event on a date the manager has already decided |
| S4.2 | System | Keeps the manager's price and marks the day "changed since your decision" |
| S4.3 | Manager | Opens the day, sees the old decision next to the new recommendation, and decides again or leaves it |

## S5. The system is prepared for use

| Step | Who | What happens |
|---|---|---|
| S5.1 | Developer | Runs the setup command, which loads hotels, accounts, holidays and seasons from files |
