"""The commands of the server: python -m hotel_pricing <command> (docs/11, "Commands")."""

import argparse
import os
import sys
from datetime import UTC, datetime
from pathlib import Path
from typing import get_args

import uvicorn
from sqlalchemy import Engine
from sqlalchemy.orm import Session

from hotel_pricing.app import create_app
from hotel_pricing.clock import kazan_date
from hotel_pricing.database import NotReadyError, check_tables, open_database, update_tables
from hotel_pricing.pages import BUILT_SCREENS
from hotel_pricing.sample import Size, add_sample
from hotel_pricing.settings import WrongSettingsError, read_settings
from hotel_pricing.setup import WrongFilesError, load_files


def main(arguments: list[str]) -> int:
    parser = argparse.ArgumentParser(prog="python -m hotel_pricing")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("migrate", help="create the tables, or bring them up to date")
    setup = commands.add_parser("setup", help="load hotels, accounts, holidays and seasons")
    setup.add_argument("--data", type=Path, default=Path("data"), help="the folder with the files")
    sample = commands.add_parser("sample", help="add invented room types and events")
    sample.add_argument("size", choices=get_args(Size))
    serve = commands.add_parser("serve", help="start the server")
    serve.add_argument("--host", default="127.0.0.1")
    serve.add_argument("--port", type=int, default=8000)
    chosen = parser.parse_args(arguments)
    try:
        settings = read_settings(os.environ)
        if chosen.command == "serve":
            if not (BUILT_SCREENS / "index.html").is_file():
                raise NotReadyError("The screens are not built yet. Run make build first.")
            app = create_app(settings, screens=BUILT_SCREENS)
            # The server writes its own log (log.py). The one of uvicorn would contain addresses.
            uvicorn.run(
                app,
                host=chosen.host,
                port=chosen.port,
                access_log=False,
                server_header=False,
                # No other website can show our answers inside its own pages (ADR-013).
                headers=[("Content-Security-Policy", "frame-ancestors 'none'")],
            )
        else:
            print(change_database(open_database(settings.database_path), chosen))
    except (WrongSettingsError, NotReadyError, WrongFilesError) as problem:
        print(problem, file=sys.stderr)
        return 1
    return 0


def change_database(engine: Engine, chosen: argparse.Namespace) -> str:
    """Run the chosen command, completely or not at all. The text says what it has done."""
    if chosen.command == "migrate":
        update_tables(engine)
        return f"The tables are up to date: {engine.url.database}"
    check_tables(engine)
    today = kazan_date(datetime.now(UTC))
    with Session(engine) as database, database.begin():
        if chosen.command == "setup":
            return load_files(database, chosen.data, os.environ, today)
        return add_sample(database, chosen.size, today)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
