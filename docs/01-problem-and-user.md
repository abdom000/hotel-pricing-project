# Problem and user

Decisions are recorded in [adr/](adr/). What is still open is in [open-questions.md](open-questions.md).

## Problem

Demand for hotel rooms in Kazan is not the same all year. Conferences, exhibitions, public holidays, local festivals and tourist seasons all affect it.

A hotel that does not follow these factors can miss the chance to improve its prices, or set prices that do not fit the expected demand. Some hotels use advanced revenue management systems for this. Not every hotel has the same means or tools.

## Primary user

**The manager of one hotel in Kazan** (ADR-004), who sets the room prices.

- **Goal:** see early which dates need a different price, and why.
- **Keeps:** the final decision on every price.

## Second user

**The administrator** (ADR-003), who checks each event before it can affect prices. One administrator serves all hotels in the system.

## The product in three sentences

A website (ADR-001) gathers information about events, public holidays and seasons in Kazan. It turns this into a demand score for each day and recommends a price for each room type, with the reasons. The manager accepts, modifies or rejects each recommendation on a 12-month calendar.

## What is not known yet

- How managers of small hotels in Kazan set their prices today. A short interview with one manager would answer this.
- Whether the recommended prices are good in practice. Version 1 does not prove this (ADR-008).
