"""The operations of docs/11, as a FastAPI application."""

from collections.abc import Callable
from datetime import UTC, datetime

from fastapi import FastAPI

from hotel_pricing.settings import Settings


def current_time() -> datetime:
    return datetime.now(UTC)


def create_app(settings: Settings, now: Callable[[], datetime] = current_time) -> FastAPI:
    """The application without any operation. Phases 4 to 7 add them."""
    return FastAPI()
