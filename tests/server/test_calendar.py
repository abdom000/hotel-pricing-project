"""Phase 6: the room types and the calendar of a hotel (FR-8, FR-9, FR-10, FR-12, NFR-5, INV-3;
docs/11, OP-3 and OP-5).
"""

import re
import time
from datetime import UTC, date, datetime, timedelta
from statistics import median

import pytest

from support import ADDRESS, PROJECT, Site, add, assert_refused, command

pytestmark = pytest.mark.phase(6)

ANNA = "anna@example.test"


def calendar(browser, room_type):
    answer = browser.get(f"/api/room-types/{room_type}/calendar")
    assert answer.status_code == 200, answer.text
    return answer.json()


def add_event(site, day, impact="large", status="confirmed"):
    name = f"{status} {impact} {day}"
    row = {"name": name, "name_key": name, "start_date": day, "end_date": day}
    add(site.engine, "events", announcement_text="text", impact=impact, status=status, **row)


def test_room_types_come_in_alphabetical_order(tmp_path):
    """docs/11, "Answers": neither capital letters nor the letter "Ё" change the order."""
    site = Site(tmp_path)
    hotel = site.add_hotel("Hotel A")
    site.add_user(ANNA, hotel)
    for name in ("Эконом", "Standard", "люкс", "apartment", "Ёлка", "Комфорт"):
        site.add_room_type(hotel, name)
    site.add_room_type(site.add_hotel("Hotel B"), "Secret")
    answer = site.signed_in(ANNA).get("/api/room-types")
    assert answer.status_code == 200
    found = answer.json()
    assert [room_type["name"] for room_type in found] == [
        "apartment",
        "Standard",
        "Ёлка",
        "Комфорт",
        "люкс",
        "Эконом",
    ]
    assert all(isinstance(room_type["id"], int) for room_type in found)
    assert {(room["base_price"], room["max_price"]) for room in found} == {(3000, 5000)}


def test_a_hotel_without_room_types_gets_an_empty_list(tmp_path):
    site = Site(tmp_path)
    site.add_user(ANNA, site.add_hotel("Hotel A"))
    answer = site.signed_in(ANNA).get("/api/room-types")
    assert (answer.status_code, answer.json()) == (200, [])


def test_fr_12_the_calendar_shows_365_days(tmp_path):
    """FR-12: "The calendar shows 365 days in a row starting today, and every day shows a level
    and a price."
    """
    site = Site(tmp_path)
    hotel = site.add_hotel("Hotel A")
    site.add_user(ANNA, hotel)
    days = calendar(site.signed_in(ANNA), site.add_room_type(hotel))
    today = date(2026, 12, 16)
    assert [day["date"] for day in days] == [str(today + timedelta(days=n)) for n in range(365)]
    assert {(day["level"], day["price"]) for day in days} == {("low", 3000)}


def test_the_calendar_starts_with_today_in_kazan(tmp_path):
    """At 23:30 UTC it is already 02:30 of the next day in Kazan."""
    site = Site(tmp_path)
    hotel = site.add_hotel("Hotel A")
    site.add_user(ANNA, hotel)
    site.now = datetime(2026, 12, 31, 23, 30, tzinfo=UTC)
    days = calendar(site.signed_in(ANNA), site.add_room_type(hotel))
    assert (days[0]["date"], days[-1]["date"], len(days)) == ("2027-01-01", "2027-12-31", 365)


def test_fr_8_fr_9_fr_10_levels_and_prices_on_the_calendar(tmp_path):
    """FR-9: 3,000, 3,500 and 4,000 RUB. FR-10: never above the maximum, here 3,800 RUB."""
    site = Site(tmp_path)
    hotel = site.add_hotel("Hotel A")
    site.add_user(ANNA, hotel)
    wide = site.add_room_type(hotel, "Wide", base=3000, maximum=5000)
    narrow = site.add_room_type(hotel, "Narrow", base=3000, maximum=3800)
    add(site.engine, "holidays", date="2027-01-07", name="Christmas", impact="medium")
    add_event(site, "2027-01-20", "large")
    browser = site.signed_in(ANNA)
    expected = {
        "2027-01-06": ("low", 3000, 3000),
        "2027-01-07": ("medium", 3500, 3500),
        "2027-01-20": ("high", 4000, 3800),
        "2027-01-21": ("low", 3000, 3000),
    }
    first = {day["date"]: day for day in calendar(browser, wide)}
    second = {day["date"]: day for day in calendar(browser, narrow)}
    found = {day: (first[day]["level"], first[day]["price"], second[day]["price"]) for day in first}
    assert {day: found[day] for day in expected} == expected
    assert first["2027-01-20"]["level"] == second["2027-01-20"]["level"]


def test_inv_3_drafts_and_rejected_events_are_not_on_the_calendar(tmp_path):
    site = Site(tmp_path)
    hotel = site.add_hotel("Hotel A")
    site.add_user(ANNA, hotel)
    room_type = site.add_room_type(hotel)
    add_event(site, "2027-01-20", status="draft")
    add_event(site, "2027-01-21", status="rejected")
    add_event(site, "2027-01-22", status="confirmed")
    changed = [day for day in calendar(site.signed_in(ANNA), room_type) if day["level"] != "low"]
    assert [day["date"] for day in changed] == ["2027-01-22"]


def test_nfr_5_the_same_data_gives_the_same_calendar(tmp_path):
    """NFR-5: "Calculating the same day twice from the same data gives the same score and the same
    price."
    """
    site = Site(tmp_path)
    hotel = site.add_hotel("Hotel A")
    site.add_user(ANNA, hotel)
    room_type = site.add_room_type(hotel)
    for number in range(1, 29):
        add_event(site, f"2027-02-{number:02}", ["small", "medium", "large"][number % 3])
    browser = site.signed_in(ANNA)
    first = calendar(browser, room_type)
    assert calendar(browser, room_type) == first
    assert len({day["price"] for day in first}) == 3


def test_nfr_1_the_answer_comes_quickly(tmp_path):
    """NFR-1: "With 10 room types in the hotel and 300 confirmed events, the 12-month calendar for
    one room type is shown in under 2 seconds." The server on Amvera has a quarter of a processor,
    and the browser needs time too. So a quarter of a second is the most that is left here.
    """
    site = Site(tmp_path)
    site.add_user(ANNA, site.add_hotel("Hotel A"))
    settings = {"DATABASE_PATH": str(site.file), "PUBLIC_ADDRESS": ADDRESS}
    assert command("sample", "large", folder=tmp_path, **settings).returncode == 0
    browser = site.signed_in(ANNA)
    room_types = browser.get("/api/room-types").json()
    assert len(room_types) == 10
    seconds = []
    for room_type in room_types:
        start = time.perf_counter()
        assert len(calendar(browser, room_type["id"])) == 365
        seconds.append(time.perf_counter() - start)
    assert median(seconds) < 0.25


@pytest.mark.parametrize("room_type", ["999", "0", "-1", "abc", "1.5", "9" * 30, "%20", "1%00"])
def test_an_unknown_room_type_is_not_found(tmp_path, room_type):
    site = Site(tmp_path)
    hotel = site.add_hotel("Hotel A")
    site.add_user(ANNA, hotel)
    site.add_room_type(hotel)
    answer = site.signed_in(ANNA).get(f"/api/room-types/{room_type}/calendar")
    assert_refused(answer, "not_found")


def test_the_answers_have_the_fields_of_docs_11(tmp_path):
    """docs/11, "Answers". The screens are built from this description."""
    text = (PROJECT / "docs" / "11-contracts.md").read_text()
    lists = dict(re.findall(r"^\| (OP-\d+) \| A list of (?:\d+ )?`{([^}]+)}`", text, re.MULTILINE))
    site = Site(tmp_path)
    hotel = site.add_hotel("Hotel A")
    site.add_user(ANNA, hotel)
    room_type = site.add_room_type(hotel)
    browser = site.signed_in(ANNA)
    [room] = browser.get("/api/room-types").json()
    assert list(room) == re.findall(r'"(\w+)"', lists["OP-3"])
    assert list(calendar(browser, room_type)[0]) == re.findall(r'"(\w+)"', lists["OP-5"])


@pytest.mark.parametrize("room_type", [2**63 - 1, 2**63, -(10**30)])
def test_a_number_that_the_database_cannot_store_is_not_found(tmp_path, room_type):
    """SQLite would fail, and the user would read "Something went wrong"."""
    site = Site(tmp_path)
    site.add_user(ANNA, site.add_hotel("Hotel A"))
    answer = site.signed_in(ANNA).get(f"/api/room-types/{room_type}/calendar")
    assert_refused(answer, "not_found")


def test_the_calendar_follows_seasons_and_the_price_of_its_own_room_type(tmp_path):
    """docs/06: a high season alone is already Medium, and a Low day keeps the exact base price."""
    site = Site(tmp_path)
    hotel = site.add_hotel("Hotel A")
    site.add_user(ANNA, hotel)
    season = {"start_date": "2027-06-01", "end_date": "2027-08-31", "name": "Summer"}
    add(site.engine, "seasons", level="high", **season)
    cheap = site.add_room_type(hotel, "Cheap", base=2550, maximum=2900)
    other = site.add_room_type(hotel, "Other", base=5000, maximum=9000)
    browser = site.signed_in(ANNA)
    for room_type, low, medium in ((cheap, 2550, 2900), (other, 5000, 5900)):
        price = {day["date"]: (day["level"], day["price"]) for day in calendar(browser, room_type)}
        assert price["2027-05-31"] == price["2027-09-01"] == ("low", low)
        assert price["2027-06-01"] == price["2027-08-31"] == ("medium", medium)
