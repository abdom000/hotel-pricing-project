"""One log line for every request, also when something fails that nobody expected (NFR-6; docs/10,
"Errors").
"""

import json
import secrets
import sqlite3
import time
import traceback
from pathlib import Path

from starlette.types import ASGIApp, Receive, Scope, Send

from hotel_pricing.refusals import refuse

OUR_CODE = Path(__file__).parent


class LogEveryRequest:
    """Stands around the whole application, so no request can pass it."""

    def __init__(self, app: ASGIApp) -> None:
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return
        start = time.perf_counter()
        # What happens inside the application changes these values.
        state = scope.setdefault("state", {})
        state.update(request_id=secrets.token_hex(6), operation="unknown", role="none", result="ok")
        failure = {}
        try:
            await self.app(scope, receive, send)
        except Exception as error:
            failure = describe(error)
            await refuse(scope, "unavailable")(scope, receive, send)
        route = scope.get("route")
        line = {
            "operation": route.name if route else state["operation"],
            "role": state["role"],
            "result": state["result"],
            "duration_ms": round((time.perf_counter() - start) * 1000, 1),
            "request_id": state["request_id"],
        }
        print(json.dumps(line | failure), flush=True)


def describe(error: Exception) -> dict[str, object]:
    """What failed, and where. The text of an error may repeat a value that somebody has typed, so
    it is left out (docs/10, "Rules"). Only SQLite names nothing but tables, columns and rules. An
    error without its code comes from Python, which repeats a text that it cannot read.
    """
    cause = getattr(error, "orig", None) or error
    name = type(cause).__name__
    from_sqlite = isinstance(cause, sqlite3.Error) and hasattr(cause, "sqlite_errorcode")
    frames = traceback.extract_tb(error.__traceback__)
    places = [
        f"{Path(frame.filename).name}:{frame.lineno}"
        for frame in frames
        if OUR_CODE in Path(frame.filename).parents or frame is frames[-1]
    ]
    return {
        "error": f"{name}: {cause}" if from_sqlite else name,
        "places": places,
    }
