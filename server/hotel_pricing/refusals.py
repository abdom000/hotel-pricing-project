"""The one form of every refusal (docs/11, "How the screens call the operations")."""

from typing import Literal

from pydantic import BaseModel
from starlette.responses import JSONResponse
from starlette.types import Scope

Code = Literal["not_found", "unavailable"]

# The HTTP status of docs/11 and the message of docs/10, "Errors"
ANSWERS: dict[Code, tuple[int, str]] = {
    "not_found": (404, "Not found"),
    "unavailable": (503, "Something went wrong. Try again"),
}


class WrongField(BaseModel):
    name: str
    message: str


class Refusal(BaseModel):
    code: Code
    message: str
    request_id: str
    fields: list[WrongField]


def refuse(scope: Scope, code: Code) -> JSONResponse:
    """The answer to this request. The code is also its result in the log (log.py)."""
    state = scope["state"]
    state["result"] = code
    status, message = ANSWERS[code]
    refusal = Refusal(code=code, message=message, request_id=state["request_id"], fields=[])
    return JSONResponse(refusal.model_dump(), status)
