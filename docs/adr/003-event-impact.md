# ADR-003: An administrator confirms each event and sets its impact

Status: accepted on 2026-12-16.

## Context

The demand score needs to know how big an event is. The details that the project concept extracts (name, date, location, description) do not say this. An event in Kazan is the same for every hotel.

## Options

- **A. An administrator confirms each event once for all hotels and chooses its impact.**
- **B. Each manager does this for their own hotel.** Rejected: the same work is repeated in every hotel, and every hotel keeps its own copy of the event.
- **C. YandexGPT estimates the impact and nobody checks it.** Rejected: a wrong guess goes straight into the prices.

## Decision

An administrator confirms each event once for all hotels and chooses a small, medium or large impact.

## Consequence

- One wrong choice changes the recommendations of every hotel.
- A hotel next to the venue and a hotel on the other side of the city get the same points for the same event.
- A draft waits until the administrator opens it. Until then it affects no price, and nobody is reminded.
- There are two roles, so every operation that belongs to one role needs a test with the other role.
