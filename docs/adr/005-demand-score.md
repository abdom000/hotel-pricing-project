# ADR-005: Fixed points for the demand score

Status: accepted on 2026-12-16. Still to confirm with the diploma supervisor: are fixed points acceptable in the first version, or is machine learning expected?

## Context

The project concept asks for a demand score from a model that is defined and tested during the project. There is no booking history from a hotel. Every recommendation must show its reasons (FR-11).

## Options

- **A. Fixed points for the season, holidays and events.**
- **B. A model trained on booking history.** Rejected for version 1: there is no data to train on, and the reasons behind one price are harder to show.

## Decision

The score is the sum of fixed points for the season, the holidays and the confirmed events of a day, limited to 100. The points are in docs/06, "Demand score".

## Consequence

- The points are guesses until they are tested. One wrong number makes many prices wrong in the same direction.
- Small events add up. Three small events on a normal-season day give 60 points, which is High, although none of them is big.
- The score does not learn. If managers reject every recommendation, the points stay the same until someone changes them.
