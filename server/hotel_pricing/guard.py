"""What is checked for every operation before its request is read (docs/10, "Rules")."""

from collections.abc import AsyncGenerator, Callable, Coroutine
from typing import Any

from fastapi import Request, Response
from fastapi.routing import APIRoute
from starlette.exceptions import HTTPException
from starlette.types import Receive, Scope

from hotel_pricing.refusals import NOT_KEPT, RefusedError

LARGEST_REQUEST, LARGEST_SIGN_IN = 100_000, 5_000  # bytes (docs/11, "Limits")


class GuardedOperation(APIRoute):
    """FastAPI uses this class for every operation, so a new one cannot forget the checks."""

    def get_route_handler(self) -> Callable[[Request], Coroutine[Any, Any, Response]]:
        handle = super().get_route_handler()
        # Everyone can send a sign-in, and many of them wait at the same time (ADR-014).
        limit = LARGEST_SIGN_IN if self.name == "sign_in" else LARGEST_REQUEST

        async def check_first(request: Request) -> Response:
            # Browsers name the website that starts a change, and no website can write another name
            # there (ADR-011).
            origin = request.headers.get("Origin")
            if request.method != "GET" and origin != request.app.state.public_address:
                raise RefusedError("not_allowed")
            if int(request.headers.get("Content-Length", 0)) > limit:
                raise RefusedError("invalid_input")
            answer = await handle(LimitedRequest(request.scope, request.receive, limit))
            answer.headers.update(NOT_KEPT)
            return answer

        return check_first


class LimitedRequest(Request):
    """A request can also come in pieces that do not say how many will follow."""

    def __init__(self, scope: Scope, receive: Receive, limit: int) -> None:
        super().__init__(scope, receive)
        self.limit = limit

    async def stream(self) -> AsyncGenerator[bytes, None]:
        size = 0
        async for piece in super().stream():
            size += len(piece)
            if size > self.limit:
                raise HTTPException(413)
            yield piece
