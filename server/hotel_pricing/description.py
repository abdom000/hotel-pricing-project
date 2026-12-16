"""Describes all operations in the OpenAPI format. "make types" turns this into types for the
screens, so a field that gets another name here is an error there at once (ADR-010).
"""

import json
from typing import Any

from fastapi.openapi.utils import get_openapi

from hotel_pricing.operations import operations


def description() -> dict[str, Any]:
    return get_openapi(title="Hotel pricing", version="1", routes=operations.routes)


if __name__ == "__main__":
    print(json.dumps(description(), indent=2))
