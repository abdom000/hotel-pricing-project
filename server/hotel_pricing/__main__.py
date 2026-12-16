"""The commands of the server: python -m hotel_pricing <command> (docs/11, "Commands")."""

import argparse
import os
import sys

import uvicorn

from hotel_pricing.app import create_app
from hotel_pricing.database import open_database, update_tables
from hotel_pricing.settings import WrongSettingsError, read_settings


def main(arguments: list[str]) -> int:
    parser = argparse.ArgumentParser(prog="python -m hotel_pricing")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("migrate", help="create the tables, or bring them up to date")
    serve = commands.add_parser("serve", help="start the server")
    serve.add_argument("--host", default="127.0.0.1")
    serve.add_argument("--port", type=int, default=8000)
    chosen = parser.parse_args(arguments)
    try:
        settings = read_settings(os.environ)
    except WrongSettingsError as problems:
        print(problems, file=sys.stderr)
        return 1
    if chosen.command == "migrate":
        update_tables(open_database(settings.database_path))
        print(f"The tables are up to date: {settings.database_path}")
    else:
        uvicorn.run(create_app(settings), host=chosen.host, port=chosen.port)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
