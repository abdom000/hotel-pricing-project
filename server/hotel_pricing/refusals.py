"""The one form of every refusal (docs/11, "How the screens call the operations")."""

from collections.abc import Iterable
from typing import Literal

from pydantic import BaseModel
from starlette.responses import JSONResponse
from starlette.types import Scope

Code = Literal[
    "wrong_credentials",
    "not_signed_in",
    "not_allowed",
    "not_found",
    "invalid_input",
    "unavailable",
]

# The HTTP status of docs/11 and the message of docs/10, "Errors"
ANSWERS: dict[Code, tuple[int, str]] = {
    "wrong_credentials": (401, "Wrong email or password"),
    "not_signed_in": (401, "Sign in first"),
    "not_allowed": (403, "You are not allowed to do this"),
    "not_found": (404, "Not found"),
    "invalid_input": (422, "Some values are missing or wrong"),
    "unavailable": (503, "Something went wrong. Try again"),
}


# For every answer of an operation too (guard.py). Otherwise the last prices would still be in the
# cache of the browser after signing out (ADR-014).
NOT_KEPT = {"Cache-Control": "no-store"}


class RefusedError(Exception):
    """An operation raises this to refuse. Everything that it has already changed is undone."""

    def __init__(self, code: Code) -> None:
        super().__init__(code)
        self.code = code


class WrongField(BaseModel):
    name: str
    message: str


class Refusal(BaseModel):
    code: Code
    message: str
    request_id: str
    fields: list[WrongField]


def refuse(scope: Scope, code: Code, fields: Iterable[WrongField] = ()) -> JSONResponse:
    """The answer to this request. The code is also its result in the log (log.py)."""
    state = scope["state"]
    state["result"] = code
    status, message = ANSWERS[code]
    refusal = Refusal(
        code=code, message=message, request_id=state["request_id"], fields=list(fields)
    )
    return JSONResponse(refusal.model_dump(), status, NOT_KEPT)
