"""What is checked for every operation before its request is read (docs/10, "Rules")."""

from collections.abc import AsyncGenerator, Callable, Coroutine
from typing import Any

from fastapi import Request, Response
from fastapi.routing import APIRoute
from starlette.exceptions import HTTPException

from hotel_pricing.refusals import RefusedError

LARGEST_REQUEST = 100_000  # bytes (docs/11, "Limits")


class GuardedOperation(APIRoute):
    """FastAPI uses this class for every operation, so a new one cannot forget the checks."""

    def get_route_handler(self) -> Callable[[Request], Coroutine[Any, Any, Response]]:
        handle = super().get_route_handler()

        async def check_first(request: Request) -> Response:
            # Browsers name the website that starts a change, and no website can write another name
            # there (ADR-011).
            origin = request.headers.get("Origin")
            if request.method != "GET" and origin != request.app.state.public_address:
                raise RefusedError("not_allowed")
            if int(request.headers.get("Content-Length", 0)) > LARGEST_REQUEST:
                raise RefusedError("invalid_input")
            return await handle(LimitedRequest(request.scope, request.receive))

        return check_first


class LimitedRequest(Request):
    """A request can also come in pieces that do not say how many will follow."""

    async def stream(self) -> AsyncGenerator[bytes, None]:
        size = 0
        async for piece in super().stream():
            size += len(piece)
            if size > LARGEST_REQUEST:
                raise HTTPException(413)
            yield piece
