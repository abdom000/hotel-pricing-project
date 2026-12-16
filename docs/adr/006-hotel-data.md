# ADR-006: The hotel enters only a base price and a maximum price

Status: accepted on 2026-12-16.

## Context

The project concept leaves open which hotel data is needed and whether competitor prices are collected. Nobody supplies occupancy or competitor prices yet.

## Options

- **A. A base price and a maximum price for each room type.**
- **B. Also how full the hotel is.** Rejected for version 1: someone must enter it for every date, or the application must connect to hotel software.
- **C. Also competitor prices.** Rejected for version 1: someone must collect them, and no source is agreed.

## Decision

For each room type the hotel enters a base price and a maximum price. Nothing else about the hotel affects a recommendation.

## Consequence

- The system can recommend a high price to a hotel that is half empty, because it does not know how full the hotel is.
- Recommended prices never go below the base price, so quiet days get no discount.
- Adding occupancy later needs a new entity and a new factor in the score.
