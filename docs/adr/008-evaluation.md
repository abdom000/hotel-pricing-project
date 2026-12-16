# ADR-008: How we show that it works

Status: accepted on 2026-12-16.

## Context

The project concept leaves the testing method and the metrics open. YandexGPT can make mistakes. The points and percentages in docs/06 are not proven.

## Options

- **A. 20 sample announcements with known answers, and a test for every pricing rule.**
- **B. The same, and a comparison of our High days with real hotel prices on past event dates.** Left for the diploma: past prices have to be collected by hand.

## Decision

20 sample announcements with known answers measure YandexGPT (FR-4). Every pricing rule has an automatic test.

## Consequence

- The tests prove that prices are calculated as written. They do not prove that the prices are good for a hotel.
- 20 samples are few. One more wrong answer changes the result by 5 percentage points.
- Someone has to collect 20 real announcements and write down the right answers before FR-4 can be measured.
- Measuring FR-4 needs a YandexGPT key and the internet, so it runs separately from the checks that run after every phase.
