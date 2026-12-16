"""The whole server as one FastAPI application (docs/09, "Two applications")."""

from collections.abc import Callable
from datetime import UTC, datetime
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from starlette.exceptions import HTTPException
from starlette.responses import Response

from hotel_pricing.database import open_database
from hotel_pricing.log import LogEveryRequest
from hotel_pricing.operations import operations
from hotel_pricing.pages import pages
from hotel_pricing.refusals import RefusedError, WrongField, refuse
from hotel_pricing.settings import Settings

# The kinds of mistakes that FastAPI finds in a value. Its own texts are written for programmers.
MESSAGES = {
    "missing": "Fill in this field",
    "string_too_short": "Fill in this field",
    "string_too_long": "This text is too long",
}


def current_time() -> datetime:
    return datetime.now(UTC)


def create_app(
    settings: Settings,
    now: Callable[[], datetime] = current_time,
    screens: Path | None = None,
) -> FastAPI:
    """Without a folder with screens, the server has only its operations."""
    # FastAPI's own pages would show every operation to everyone (docs/10, "Rules"). And it must not
    # send "/health/" on to "/health", because only the addresses of docs/11 exist.
    app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None, redirect_slashes=False)
    app.state.engine = open_database(settings.database_path)
    app.state.public_address = settings.public_address
    app.state.now = now
    app.include_router(operations)
    if screens:
        app.include_router(pages(screens))
    app.exception_handler(RefusedError)(refused)
    app.exception_handler(RequestValidationError)(wrong_values)
    app.exception_handler(HTTPException)(refused_by_fastapi)
    app.add_middleware(LogEveryRequest)
    return app


async def refused(request: Request, error: RefusedError) -> Response:
    return refuse(request.scope, error.code)


async def wrong_values(request: Request, error: RequestValidationError) -> Response:
    """Name the wrong fields, but never repeat their values (docs/10, "Errors")."""
    if any(mistake["loc"][0] == "path" for mistake in error.errors()):
        return refuse(request.scope, "not_found")  # an id that nothing can have (docs/11)
    fields = [
        WrongField(name=place[1], message=MESSAGES.get(mistake["type"], "This value is wrong"))
        for mistake in error.errors()
        # A body that is not JSON, or that is only a list or a text, has no fields.
        if len(place := mistake["loc"]) > 1 and isinstance(place[1], str)
    ]
    return refuse(request.scope, "invalid_input", fields)


async def refused_by_fastapi(request: Request, error: HTTPException) -> Response:
    """There is no operation for this address and method, or FastAPI cannot read the body."""
    unknown = error.status_code in (404, 405)
    return refuse(request.scope, "not_found" if unknown else "invalid_input")
