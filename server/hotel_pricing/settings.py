"""The settings that the server reads from environment variables (docs/10, "Rules")."""

from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class Settings:
    database_path: Path
    public_address: str
