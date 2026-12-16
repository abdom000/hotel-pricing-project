"""The whole server as one FastAPI application (docs/09, "Two applications")."""

from collections.abc import Callable
from datetime import UTC, datetime

from fastapi import FastAPI, Request
from starlette.exceptions import HTTPException
from starlette.responses import Response

from hotel_pricing.database import open_database
from hotel_pricing.log import LogEveryRequest
from hotel_pricing.operations import operations
from hotel_pricing.refusals import refuse
from hotel_pricing.settings import Settings


def current_time() -> datetime:
    return datetime.now(UTC)


def create_app(settings: Settings, now: Callable[[], datetime] = current_time) -> FastAPI:
    # FastAPI's own pages would show every operation to everyone (docs/10, "Rules"). And it must not
    # send "/health/" on to "/health", because only the addresses of docs/11 exist.
    app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None, redirect_slashes=False)
    app.state.engine = open_database(settings.database_path)
    app.include_router(operations)
    app.add_exception_handler(HTTPException, unknown_address)
    app.add_middleware(LogEveryRequest)
    return app


async def unknown_address(request: Request, _: Exception) -> Response:
    """FastAPI has no operation for this address and method (docs/11)."""
    return refuse(request.scope, "not_found")
