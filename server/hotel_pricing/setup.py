"""The setup command: hotels, accounts, holidays and seasons from four files (FR-16; docs/11,
"Setup files").
"""

import csv
import datetime as dt
import io
import re
from collections.abc import Callable, Mapping
from pathlib import Path
from typing import TypeVar, get_args

from sqlalchemy.orm import Session

from hotel_pricing import access, demand
from hotel_pricing.access import Account, Role
from hotel_pricing.clock import last_calendar_day
from hotel_pricing.demand import Holiday, Season, SeasonLevel
from hotel_pricing.events import Impact

Row = dict[str, str]
Item = TypeVar("Item")
Word = TypeVar("Word", bound=str)

VARIABLE = re.compile(r"[A-Z][A-Z0-9_]*")


class WrongFilesError(Exception):
    """Some files have mistakes. The text names every one of them."""


class MistakeError(Exception):
    """One line of a file is wrong. The text says why."""


def load_files(
    database: Session, folder: Path, environment: Mapping[str, str], today: dt.date
) -> str:
    """Read all four files first, and store them only when none of them has a mistake."""
    known = {account.email: account for account in access.stored_accounts(database)}
    files = SetupFiles(folder)
    hotels = files.read("hotels.csv", ["name"], read_hotel)
    accounts = files.read(
        "accounts.csv",
        ["email", "role", "hotel", "password_variable"],
        lambda row, earlier: read_account(row, earlier, hotels, known, environment),
    )
    holidays = files.read("holidays.csv", ["date", "name", "impact"], read_holiday)
    seasons = files.read("seasons.csv", ["start_date", "end_date", "name", "level"], read_season)
    if files.mistakes:
        raise WrongFilesError("\n".join([*files.mistakes, "Nothing was changed."]))

    access.add_hotels(database, hotels)
    for account, password in accounts:
        access.save_account(database, account, password)
    demand.replace_holidays_and_seasons(database, holidays, seasons)
    return report(database, today)


class SetupFiles:
    """Reads the files of one folder and collects the mistakes, so that one run shows them all."""

    def __init__(self, folder: Path) -> None:
        self.folder = folder
        self.mistakes: list[str] = []

    def read(
        self, name: str, columns: list[str], read_line: Callable[[Row, list[Item]], Item]
    ) -> list[Item]:
        """One item for every line. read_line also gets the items of the earlier lines."""
        file = self.folder / name
        items: list[Item] = []
        try:
            # Spreadsheet programs may put an invisible mark at the beginning. "-sig" removes it.
            text = file.read_bytes().decode("utf-8-sig")
        except OSError as problem:
            self.mistakes.append(f"{file}: {problem.strerror}")
            return items
        except UnicodeDecodeError:
            self.mistakes.append(f"{file}: the file is not saved as UTF-8")
            return items
        lines = csv.reader(io.StringIO(text, newline=""))
        if next(lines, []) != columns:
            self.mistakes.append(f"{file}, line 1: the columns must be {','.join(columns)}")
            return items
        number = 2
        for line in lines:
            values = [value.strip() for value in line]
            try:
                if not all(value.isprintable() for value in values):
                    # Two stray quotation marks turn all lines between them into one value.
                    raise MistakeError(
                        "a value contains a line break or another invisible character."
                        " Is there a quotation mark too many?"
                    )
                if any(values):
                    items.append(read_line(row_of(columns, values), items))
            except MistakeError as mistake:
                self.mistakes.append(f"{file}, line {number}: {mistake}")
            number = lines.line_num + 1
        return items


def row_of(columns: list[str], values: list[str]) -> Row:
    if len(values) != len(columns):
        raise MistakeError(f"{len(values)} values instead of {len(columns)}: {','.join(columns)}")
    return dict(zip(columns, values, strict=True))


def read_hotel(row: Row, earlier: list[str]) -> str:
    name = required(row, "name")
    if name in earlier:
        raise MistakeError(f'the hotel "{name}" is already in this file')
    return name


def read_account(
    row: Row,
    earlier: list[tuple[Account, str]],
    hotels: list[str],
    known: Mapping[str, Account],
    environment: Mapping[str, str],
) -> tuple[Account, str]:
    """An account and its password."""
    email = required(row, "email").lower()
    if len(email) > access.LONGEST_EMAIL:
        raise MistakeError(f"the email has more than {access.LONGEST_EMAIL} characters")
    if any(email == other.email for other, _ in earlier):
        raise MistakeError(f"{email} is already in this file")
    account = Account(email, one_of(row, "role", get_args(Role)), row["hotel"] or None)
    if (account.role == "manager") != (account.hotel is not None):
        raise MistakeError("a manager needs a hotel, and an administrator has none")
    if (stored := known.get(email, account)) != account:
        is_now = f'the manager of "{stored.hotel}"' if stored.hotel else "an administrator"
        raise MistakeError(f"{email} is {is_now}, and an account keeps its role and its hotel")
    if account.hotel and account.hotel not in hotels:
        raise MistakeError(f'the hotel "{account.hotel}" is not in hotels.csv')
    return account, read_password(row, environment)


def read_password(row: Row, environment: Mapping[str, str]) -> str:
    variable = row["password_variable"]
    if not VARIABLE.fullmatch(variable):
        # The value is not repeated here, because it could be the password itself.
        raise MistakeError("password_variable must be the name of a variable in capital letters")
    password = environment.get(variable, "")
    if not password:
        raise MistakeError(f"the environment variable {variable} is missing")
    shortest, longest = access.SHORTEST_PASSWORD, access.LONGEST_PASSWORD
    if not shortest <= len(password) <= longest:
        raise MistakeError(
            f"the password in {variable} must have {shortest} to {longest} characters"
        )
    return password


def read_holiday(row: Row, earlier: list[Holiday]) -> Holiday:
    holiday = Holiday(
        date=day(row, "date"),
        name=required(row, "name"),
        impact=one_of(row, "impact", get_args(Impact)),
    )
    if any((holiday.date, holiday.name) == (other.date, other.name) for other in earlier):
        raise MistakeError(f"{holiday.name} on {holiday.date} is already in this file")
    return holiday


def read_season(row: Row, earlier: list[Season]) -> Season:
    season = Season(
        start_date=day(row, "start_date"),
        end_date=day(row, "end_date"),
        name=required(row, "name"),
        level=one_of(row, "level", get_args(SeasonLevel)),
    )
    if season.end_date < season.start_date:
        raise MistakeError("the season ends before it starts")
    for other in earlier:
        if season.start_date <= other.end_date and other.start_date <= season.end_date:
            raise MistakeError(f"the season overlaps with {other.name} from {other.start_date}")
    return season


def required(row: Row, column: str) -> str:
    if not row[column]:
        raise MistakeError(f"{column} is empty")
    return row[column]


def one_of(row: Row, column: str, words: tuple[Word, ...]) -> Word:
    for word in words:
        if row[column] == word:
            return word
    raise MistakeError(f'{column} must be {", ".join(words)}. It is "{row[column]}"')


def day(row: Row, column: str) -> dt.date:
    try:
        value = dt.date.fromisoformat(row[column])
    except ValueError:
        value = None
    # Python also accepts 20271231, but docs/schema-draft.md allows only one way of writing a date.
    if value is None or value.isoformat() != row[column]:
        raise MistakeError(f'{column} must be a day such as 2027-12-31. It is "{row[column]}"')
    return value


def report(database: Session, today: dt.date) -> str:
    """What is in the database now, not what is in the files. Without a holiday or a season, every
    day of a year silently counts as an ordinary one, so the last year on the calendar is checked.
    """
    holidays, seasons = demand.stored_holidays(database), demand.stored_seasons(database)
    last_holiday = max((holiday.date for holiday in holidays), default="none")
    last_season = max((season.end_date for season in seasons), default="none")
    lines = [
        f"hotels: {len(access.stored_hotels(database))}",
        f"accounts: {len(access.stored_accounts(database))}",
        f"holidays: {len(holidays)} (last day: {last_holiday})",
        f"seasons: {len(seasons)} (last day: {last_season})",
    ]
    year = last_calendar_day(today).year
    warning = f"Warning: the calendar already shows {year}, but there is nothing for this year in"
    if not any(holiday.date.year == year for holiday in holidays):
        lines.append(f"{warning} holidays.csv")
    if not any(season.start_date.year <= year <= season.end_date.year for season in seasons):
        lines.append(f"{warning} seasons.csv")
    return "\n".join(lines)
