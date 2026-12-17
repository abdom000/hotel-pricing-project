"""The settings that the server reads from environment variables (docs/11, "Commands")."""

import re
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path

# Exactly what a browser writes in the Origin header: small letters, no slash or path at the end,
# and no port when it is the usual one. A port never begins with 0.
PORT = "[1-9][0-9]{0,4}"
ADDRESS = re.compile(
    rf"https://[a-z0-9][a-z0-9.-]*(:(?!443$){PORT})?|http://localhost(:(?!80$){PORT})?"
)


class WrongSettingsError(Exception):
    """Some settings are missing or wrong. The text names every one of them."""


@dataclass(frozen=True)
class Settings:
    database_path: Path
    public_address: str


def read_settings(environment: Mapping[str, str]) -> Settings:
    path = environment.get("DATABASE_PATH", "").strip()
    address = environment.get("PUBLIC_ADDRESS", "").strip()
    problems = [
        problem for problem in (problem_of_path(path), problem_of_address(address)) if problem
    ]
    if problems:
        raise WrongSettingsError("\n".join(problems))
    return Settings(Path(path), address)


def problem_of_path(path: str) -> str | None:
    if not path:
        return "DATABASE_PATH is missing. The file .env.example explains it."
    file = Path(path)
    if not file.is_absolute():
        return f'DATABASE_PATH must be a full path that begins with "/". It is "{path}".'
    if not file.parent.is_dir():
        return f"DATABASE_PATH names a folder that does not exist: {file.parent}"
    if file.is_dir():
        return f"DATABASE_PATH must name a file, but this is a folder: {path}"
    return None


def problem_of_address(address: str) -> str | None:
    if not address:
        return "PUBLIC_ADDRESS is missing. The file .env.example explains it."
    if not ADDRESS.fullmatch(address):
        return (
            f'PUBLIC_ADDRESS must look like https://hotel.example. It is "{address}". Use small '
            'letters and no "/" at the end. http:// is only for localhost.'
        )
    return None
