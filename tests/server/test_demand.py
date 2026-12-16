"""Phase 3: the demand score of a day (FR-8, NFR-5, INV-3; docs/06, "Demand score")."""

from datetime import date

import pytest
from sqlalchemy.orm import Session

from hotel_pricing.demand import level_of, scores
from support import add, new_database

pytestmark = pytest.mark.phase(3)

DAY = date(2027, 3, 10)


def season(level):
    return "seasons", {
        "start_date": "2027-03-01",
        "end_date": "2027-03-31",
        "name": "March",
        "level": level,
    }


def holiday(impact, name="Holiday"):
    return "holidays", {"date": "2027-03-10", "name": name, "impact": impact}


def event(impact, name="event", status="confirmed", start="2027-03-10", end="2027-03-10"):
    return "events", {
        "announcement_text": "text",
        "name": name,
        "name_key": name,
        "start_date": start,
        "end_date": end,
        "impact": impact,
        "status": status,
    }


def score_of(folder, *stored, day=DAY):
    engine = new_database(folder)
    for table, row in stored:
        add(engine, table, **row)
    with Session(engine) as database:
        [result] = scores(database, day, day)
    assert result.date == day
    return result.score, result.level


def test_fr_8_the_three_examples(tmp_path):
    """FR-8: "With the points in docs/06, a normal-season day scores 15 (Low), the same day with a
    medium holiday scores 50 (Medium), and with a large event scores 75 (High)."
    """
    assert score_of(tmp_path, season("normal")) == (15, "low")
    assert score_of(tmp_path, season("normal"), holiday("medium")) == (50, "medium")
    assert score_of(tmp_path, season("normal"), event("large")) == (75, "high")


@pytest.mark.parametrize(
    ("stored", "expected"),
    [
        ([season("low")], (0, "low")),
        ([season("normal")], (15, "low")),
        ([season("high")], (30, "medium")),
        ([season("low"), holiday("small")], (15, "low")),
        ([season("low"), holiday("medium")], (35, "medium")),
        ([season("low"), holiday("large")], (60, "high")),
        ([season("low"), event("small")], (15, "low")),
        ([season("low"), event("medium")], (35, "medium")),
        ([season("low"), event("large")], (60, "high")),
    ],
)
def test_every_factor_has_its_points(tmp_path, stored, expected):
    """The two tables in docs/06. 30 and 60 are also the first scores of the next level."""
    assert score_of(tmp_path, *stored) == expected


def test_a_day_outside_every_season_is_a_normal_day(tmp_path):
    assert score_of(tmp_path) == (15, "low")


def test_factors_of_one_day_add_up(tmp_path):
    """ADR-005: "Three small events on a normal-season day give 60 points, which is High"."""
    three = [event("small", name) for name in ("one", "two", "three")]
    assert score_of(tmp_path, season("normal"), *three) == (60, "high")
    two = [holiday("small", "one"), holiday("small", "two")]
    assert score_of(tmp_path, season("low"), *two) == (30, "medium")


def test_the_score_never_passes_100(tmp_path):
    stored = [season("high"), holiday("large"), event("large")]
    assert score_of(tmp_path, *stored) == (100, "high")


@pytest.mark.parametrize("status", ["draft", "rejected"])
def test_inv_3_only_confirmed_events_count(tmp_path, status):
    """INV-3: "A draft or rejected event never changes a score ..." """
    assert score_of(tmp_path, season("normal"), event("large", status=status)) == (15, "low")


def test_an_event_counts_from_its_first_day_to_its_last_day(tmp_path):
    engine = new_database(tmp_path)
    table, row = event("large", start="2027-03-10", end="2027-03-12")
    add(engine, table, **row)
    with Session(engine) as database:
        days = scores(database, date(2027, 3, 9), date(2027, 3, 13))
    assert [(day.date.day, day.score) for day in days] == [
        (9, 15),
        (10, 75),
        (11, 75),
        (12, 75),
        (13, 15),
    ]


def test_a_season_counts_from_its_first_day_to_its_last_day(tmp_path):
    engine = new_database(tmp_path)
    table, row = season("high")
    add(engine, table, **row)
    with Session(engine) as database:
        days = scores(database, date(2027, 2, 28), date(2027, 4, 1))
    assert [day.score for day in days] == [15, *[30] * 31, 15]


def test_an_event_that_started_before_the_first_day_still_counts(tmp_path):
    long_event = event("large", start="2027-01-01", end="2027-12-31")
    assert score_of(tmp_path, long_event) == (75, "high")


def test_nfr_5_the_same_data_gives_the_same_score(tmp_path):
    """NFR-5: "Calculating the same day twice from the same data gives the same score ..."
    Also when the data was stored in another order.
    """
    stored = [season("high"), holiday("small"), event("small", "one"), event("medium", "two")]
    forwards, backwards = tmp_path / "forwards", tmp_path / "backwards"
    forwards.mkdir()
    backwards.mkdir()
    assert score_of(forwards, *stored) == score_of(backwards, *reversed(stored)) == (95, "high")
    with Session(new_database(tmp_path)) as database:
        assert scores(database, DAY, DAY) == scores(database, DAY, DAY)


@pytest.mark.parametrize(
    ("score", "level"),
    [(0, "low"), (29, "low"), (30, "medium"), (59, "medium"), (60, "high"), (100, "high")],
)
def test_the_borders_of_the_levels(score, level):
    """The table in docs/06, "Recommended price". With the points of today, no day scores 29 or 59,
    but the points are starting values and may change.
    """
    assert level_of(score) == level
