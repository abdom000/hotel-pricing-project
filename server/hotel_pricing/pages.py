"""Delivers the finished files of the screens (docs/09, "Two applications")."""

from pathlib import Path

from fastapi import APIRouter, Depends, Request, Response

from hotel_pricing.refusals import RefusedError

BUILT_SCREENS = Path(__file__).parents[2] / "dist"  # written by "make build"


def pages(folder: Path) -> APIRouter:
    """Answers every address that is not an operation. A person who opens one gets the same page
    everywhere, and the screens decide what they show there (docs/08, "Rules for all screens").
    """
    router = APIRouter(dependencies=[Depends(prepare)])
    router.frontend("/", directory=folder, fallback="index.html")
    return router


async def prepare(request: Request, response: Response) -> None:
    # Everything under /api belongs to the operations (docs/11), also when a person opens it.
    if f"{request.url.path}/".startswith("/api/"):
        raise RefusedError("not_found")
    request.state.operation = "page"
    # The browser may keep a file, but it has to ask every time whether the file has changed.
    # Otherwise it could show an old page after a new deployment.
    response.headers["Cache-Control"] = "no-cache"
