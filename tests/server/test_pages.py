"""Phase 8: the server delivers the finished screens (docs/09, "Two applications"), and the types of
the screens are made from its description (ADR-010). Whether a browser can show the real screens is
tested in tests/screens.
"""

import json
import shutil

import pytest

from hotel_pricing.app import create_app
from hotel_pricing.description import description
from hotel_pricing.settings import Settings
from support import ADDRESS, PROJECT, Site, assert_refused, command, operations

pytestmark = pytest.mark.phase(8)

# What a browser sends when a person opens an address, and when a page needs another file.
PERSON = {"Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8"}
PAGE_ITSELF = {"Accept": "*/*"}

PAGE = "<!doctype html><title>Hotel pricing</title>"


def visitor_of_the_screens(folder):
    """A browser on a server with very small screens."""
    screens = folder / "dist"
    (screens / "assets").mkdir(parents=True)
    (screens / "index.html").write_text(PAGE)
    (screens / "assets" / "index-1.js").write_text("let first;")
    site = Site(folder)
    settings = Settings(database_path=site.file, public_address=ADDRESS)
    site.app = create_app(settings, screens=screens)
    return site.visitor()


@pytest.mark.parametrize("path", ["/", "/calendar", "/calendar/", "/no/such/page", "/apiary"])
def test_a_person_gets_the_page_at_every_address(tmp_path, path):
    """docs/08: "Every screen has its own address." An address that does not exist gets the page
    too, and the page says so.
    """
    answer = visitor_of_the_screens(tmp_path).get(path, headers=PERSON, follow_redirects=False)
    assert (answer.status_code, answer.text) == (200, PAGE)
    assert answer.headers["Content-Type"].startswith("text/html")


@pytest.mark.parametrize("path", ["/api", "/api/", "/api/unknown", "/api/room-types/1/unknown"])
@pytest.mark.parametrize("headers", [PERSON, PAGE_ITSELF], ids=["person", "page"])
def test_an_unknown_address_under_api_is_refused(tmp_path, path, headers):
    """docs/11: these addresses belong to the operations, also when a person opens one."""
    assert_refused(visitor_of_the_screens(tmp_path).get(path, headers=headers), "not_found")


def test_the_operations_come_before_the_pages(tmp_path):
    visitor = visitor_of_the_screens(tmp_path)
    assert visitor.get("/health", headers=PERSON).json() == {"status": "ok"}
    assert_refused(visitor.get("/api/session", headers=PERSON), "not_signed_in")


def test_a_missing_file_is_not_answered_with_the_page(tmp_path):
    """Otherwise the browser would try to run the page as a program."""
    visitor = visitor_of_the_screens(tmp_path)
    assert visitor.get("/assets/index-1.js", headers=PAGE_ITSELF).text == "let first;"
    assert_refused(visitor.get("/assets/index-0.js", headers=PAGE_ITSELF), "not_found")


@pytest.mark.parametrize("path", ["/", "/calendar", "/assets/index-1.js"])
def test_a_browser_asks_again_before_it_uses_a_file_that_it_has_kept(tmp_path, path):
    """After a new deployment, no browser may keep showing the old page."""
    visitor = visitor_of_the_screens(tmp_path)
    first = visitor.get(path, headers=PERSON)
    assert first.headers["Cache-Control"] == "no-cache"
    question = PERSON | {"If-None-Match": first.headers["ETag"]}
    unchanged = visitor.get(path, headers=question)
    assert (unchanged.status_code, unchanged.text) == (304, "")
    assert unchanged.headers["Cache-Control"] == "no-cache"
    for file in ("index.html", "assets/index-1.js"):
        (tmp_path / "dist" / file).write_text("the new version")
    assert visitor.get(path, headers=question).text == "the new version"


@pytest.mark.parametrize("headers", [PERSON, PAGE_ITSELF], ids=["person", "page"])
@pytest.mark.parametrize(
    "path",
    [
        "/../.env",
        "/%2e%2e/.env",
        "/..%2f.env",
        "/assets/%2e%2e/%2e%2e/.env",
        "/..%5c.env",
        "//.env",
        "/{folder}/.env",
        "//{folder}/.env",
    ],
)
def test_no_other_file_can_be_read(tmp_path, path, headers):
    """The file with the passwords stands next to the folder of the screens."""
    visitor = visitor_of_the_screens(tmp_path)
    (tmp_path / ".env").write_text("the passwords")
    answer = visitor.get(ADDRESS + path.format(folder=tmp_path), headers=headers)
    assert "passwords" not in answer.text


def test_a_very_long_accept_header_is_refused(tmp_path):
    """docs/11, "Limits". FastAPI takes this header apart while everybody else has to wait."""
    visitor = visitor_of_the_screens(tmp_path)
    for length, status in ((1000, 200), (1001, 422)):
        header = {"Accept": "text/html".ljust(length, ",")}
        assert visitor.get("/calendar", headers=header).status_code == status


def test_pages_have_their_own_name_in_the_log(tmp_path, capfd):
    visitor = visitor_of_the_screens(tmp_path)
    capfd.readouterr()
    for path in ("/calendar", "/assets/index-0.js", "/api/unknown", "/health"):
        visitor.get(path, headers=PERSON if path == "/calendar" else PAGE_ITSELF)
    lines = [json.loads(line) for line in "".join(capfd.readouterr()).splitlines()]
    assert [(line["operation"], line["result"]) for line in lines] == [
        ("page", "ok"),
        ("page", "not_found"),
        ("unknown", "not_found"),
        ("health", "ok"),
    ]


def test_the_server_does_not_start_without_the_screens(tmp_path):
    """Otherwise it would look healthy, and every page would say "Not found"."""
    shutil.copytree(PROJECT / "server", tmp_path / "server")
    settings = {"DATABASE_PATH": f"{tmp_path}/hotel.db", "PUBLIC_ADDRESS": ADDRESS}
    result = command("serve", folder=tmp_path, PYTHONPATH=f"{tmp_path}/server", **settings)
    assert result.returncode != 0
    assert "make build" in result.stderr
    assert "Traceback" not in result.stderr


def test_the_description_contains_every_operation(tmp_path):
    described = {
        (operation["operationId"], method.upper(), path)
        for path, methods in description()["paths"].items()
        for method, operation in methods.items()
    }
    assert described == set(operations(Site(tmp_path).app))


def test_every_operation_describes_its_refusals(tmp_path):
    """The screens decide by the code of a refusal what they show (docs/10, "Errors")."""
    for methods in description()["paths"].values():
        for operation in methods.values():
            refusal = operation["responses"]["default"]["content"]["application/json"]
            assert refusal == {"schema": {"$ref": "#/components/schemas/Refusal"}}
            assert "422" not in operation["responses"]  # the form of FastAPI, which we never send
