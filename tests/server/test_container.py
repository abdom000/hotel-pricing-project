"""Phase 11: the website as one container, with the limits of our plan on Amvera (ADR-012).

The tests of the container need Docker. Without it they are skipped.
"""

import json
import re
import secrets
import subprocess
import sysconfig
import time
from contextlib import contextmanager
from statistics import median

import pytest
from httpx2 import Client, TransportError

from support import PROJECT, assert_refused, free_port, sign_in

pytestmark = pytest.mark.phase(11)

SERVE = "serve --host 0.0.0.0 --port 8000"

IMAGE = "hotel-pricing"
LIMITS = ("--cpus=0.25", "--memory=500m", "--memory-swap=500m")
ADDRESS = "https://hotel.example"
PASSWORD = secrets.token_hex(16)
SETTINGS = {
    "DATABASE_PATH": "/data/hotel.db",
    "PUBLIC_ADDRESS": ADDRESS,
    "PASSWORD_MANAGER_ONE": PASSWORD,
    "PASSWORD_MANAGER_TWO": secrets.token_hex(16),
    "PASSWORD_ADMINISTRATOR": secrets.token_hex(16),
}


@pytest.fixture(scope="module")
def recorder(tmp_path_factory):
    """A folder with a small program in place of Python. It only writes down its arguments, and it
    fails when it gets the command $FAILING.
    """
    folder = tmp_path_factory.mktemp("recorder")
    python = folder / "python"
    python.write_text('#!/bin/sh\necho "$@" >> started\n[ "$3" != "$FAILING" ]\n')
    python.chmod(0o755)
    return folder


def start(folder, recorder, **settings):
    """Run start.sh. Return its exit code, its message and the programs that it has started."""
    result = subprocess.run(
        ["sh", str(PROJECT / "start.sh")],
        cwd=folder,
        env={"PATH": f"{recorder}:/usr/bin:/bin", **settings},
        capture_output=True,
        text=True,
        timeout=20,
        check=False,
    )
    written = folder / "started"
    started = written.read_text().splitlines() if written.exists() else []
    return result.returncode, result.stderr, started


@pytest.mark.parametrize(
    ("settings", "expected"),
    [
        ({}, ["migrate", "setup", SERVE]),
        ({"SAMPLE_DATA": ""}, ["migrate", "setup", SERVE]),
        ({"SAMPLE_DATA": "small"}, ["migrate", "setup", "sample small", SERVE]),
        ({"SAMPLE_DATA": "large"}, ["migrate", "setup", "sample large", SERVE]),
        ({"FAILING": "migrate"}, ["migrate"]),
        ({"FAILING": "setup"}, ["migrate", "setup"]),
        ({"FAILING": "sample", "SAMPLE_DATA": "small"}, ["migrate", "setup", "sample small"]),
        ({"FAILING": "serve"}, ["migrate", "setup", SERVE]),
    ],
)
def test_every_start_runs_these_commands(tmp_path, recorder, settings, expected):
    """When one of them fails, the next one does not run, and the start itself has failed."""
    code, message, started = start(tmp_path, recorder, **settings)
    assert started == [f"-m hotel_pricing {command}" for command in expected], message
    assert (code != 0) == ("FAILING" in settings)


@pytest.mark.parametrize("size", ["Small", "yes", "0", "small large", "small;", "*", " "])
def test_a_wrong_size_of_the_sample_data_is_named(tmp_path, recorder, size):
    """Otherwise somebody would look in vain for the room types."""
    code, message, started = start(tmp_path, recorder, SAMPLE_DATA=size)
    assert (code != 0, started) == (True, [])
    assert "SAMPLE_DATA" in message


@pytest.mark.parametrize("path", ["/app/hotel.db", "/database/hotel.db", "/data", "hotel.db"])
def test_a_database_outside_of_data_is_refused(tmp_path, recorder, path):
    """ADR-014. Everything would work until the next deployment, and then all data would be gone."""
    code, message, started = start(tmp_path, recorder, DATABASE_PATH=path)
    assert (code != 0, started) == (True, [])
    assert "DATABASE_PATH" in message


def docker(*arguments, seconds=None):
    """Run one command of Docker. Return everything that it prints."""
    result = subprocess.run(
        ["docker", *arguments],
        cwd=PROJECT,
        capture_output=True,
        text=True,
        timeout=seconds,
        check=False,
    )
    output = result.stdout + result.stderr
    assert result.returncode == 0, output[-3000:]
    return output.strip()


def test_make_container_has_the_same_limits():
    """README, "The container". Docker allows as much swap again, unless somebody forbids it."""
    makefile = (PROJECT / "Makefile").read_text()
    assert all(limit.replace("=", " ") in makefile for limit in LIMITS)


@pytest.fixture(scope="module")
def image():
    """The image of the container, built from the files of this project."""
    try:
        docker("info")
    except (FileNotFoundError, AssertionError):
        pytest.skip("Docker is not running on this computer")
    docker("build", "--tag", IMAGE, ".")
    return IMAGE


@contextmanager
def container(*options, **settings):
    """A new container. Whatever happens, it is removed at the end."""
    name = f"hotel-pricing-test-{secrets.token_hex(4)}"
    values = [f"--env={key}={value}" for key, value in settings.items()]
    docker("run", "--detach", f"--name={name}", *values, *options, IMAGE)
    try:
        yield name
    finally:
        docker("rm", "--force", "--volumes", name)


def log_of_a_failed_start(*options, **settings):
    """The container has to stop by itself, with an error."""
    with container(*options, **settings) as name:
        assert docker("wait", name, seconds=60) == "1"
        return docker("logs", name)


@contextmanager
def website(*options, **settings):
    """A browser for a new container. It begins as soon as the website answers."""
    port = free_port()
    publish = f"--publish=127.0.0.1:{port}:8000"
    with container(publish, *options, **SETTINGS, **settings) as name:
        address = f"http://127.0.0.1:{port}"
        with Client(base_url=address, headers={"Origin": ADDRESS}, timeout=20) as browser:
            wait_until_it_answers(browser, name)
            yield browser
        docker("stop", name)
        # Docker has to kill a server that does not hear that it should stop.
        assert docker("inspect", "--format={{.State.ExitCode}}", name) != "137"


def wait_until_it_answers(browser, name):
    deadline = time.monotonic() + 90
    while time.monotonic() < deadline:
        running = docker("inspect", "--format={{.State.Running}}", name)
        assert running == "true", f"the container stopped by itself: {docker('logs', name)}"
        try:
            if browser.get("/health").status_code == 200:
                return
        except TransportError:
            time.sleep(0.2)
    raise AssertionError(f"no answer after 90 seconds: {docker('logs', name)}")


def key_of(browser):
    """Sign in as the manager with the room types. The browser would keep the cookie only with HTTPS
    (ADR-011), so the tests send it themselves.
    """
    answer = sign_in(browser, "manager.one@example.com", PASSWORD)
    assert answer.status_code == 200, answer.text
    return {"Cookie": answer.headers["Set-Cookie"].split(";")[0]}


def test_the_container_has_only_what_the_website_needs(image):
    """Above all no .env and no database (NFR-3), and no setting that somebody forgot in it."""
    inside = docker("run", "--rm", image, "find", "/app", "-maxdepth", "1").split()
    parts = ["constraints.txt", "data", "dist", "requirements.txt", "server", "start.sh"]
    assert sorted(inside) == ["/app", *(f"/app/{part}" for part in parts)]
    [description] = json.loads(docker("inspect", image))
    names = {line.split("=")[0] for line in description["Config"]["Env"]}
    assert names.isdisjoint({*SETTINGS, "SAMPLE_DATA"})


def test_a_container_without_settings_names_them(image):
    """NFR-3: "... the application refuses to start and names the missing variable ..." """
    log = log_of_a_failed_start()
    assert "DATABASE_PATH is missing" in log
    assert "PUBLIC_ADDRESS is missing" in log


def test_a_container_without_the_folder_data_does_not_start(image):
    """Otherwise the database would be inside the container, and the next deployment deletes it."""
    assert "a folder that does not exist: /data" in log_of_a_failed_start(**SETTINGS)


def test_a_mistake_in_a_setup_file_stops_the_container(image, tmp_path):
    """The log names the file and the line."""
    lines = (PROJECT / "data" / "seasons.csv").read_text().splitlines()
    lines[2] = lines[2].rsplit(",", 1)[0] + ",hot"
    (tmp_path / "seasons.csv").write_text("\n".join(lines))
    wrong_file = f"--volume={tmp_path}/seasons.csv:/app/data/seasons.csv:ro"
    log = log_of_a_failed_start("--volume=/data", wrong_file, **SETTINGS)
    assert "seasons.csv, line 3" in log


def test_the_tests_of_phase_1_pass_inside_the_container(image):
    """Its version of SQLite is older than the one on this computer. Some versions accept 30
    February when a rule does not expect it.

    pytest is not in the container. It consists only of Python code, so the one of this computer
    works there too. Every package that is in the container comes first.
    """
    parts = ["tests", "docs", "pyproject.toml", ".env.example"]
    mounts = [f"--volume={PROJECT / part}:/app/{part}:ro" for part in parts]
    mounts.append(f"--volume={sysconfig.get_path('purelib')}:/packages:ro")
    program = "import sys; sys.path.append('/packages'); import pytest; sys.exit(pytest.main())"
    tests = ["tests/server/test_database.py", "tests/server/test_start.py"]
    options = ["--phase=1", "-p", "no:cacheprovider"]
    result = docker("run", "--rm", *mounts, image, "python", "-c", program, *options, *tests)
    assert "phase  1: " in result


def test_nfr_7_a_new_container_keeps_the_session(image):
    """NFR-7: "After a restart and after a new deployment, all events, room types and decisions are
    still there." Every start would create the sample data again. Only the session shows that the
    file has survived.
    """
    folder = f"hotel-pricing-test-{secrets.token_hex(4)}"
    docker("volume", "create", folder)
    try:
        with website(f"--volume={folder}:/data", SAMPLE_DATA="small") as browser:
            key = key_of(browser)
            room_types = browser.get("/api/room-types", headers=key).json()
            assert len(room_types) == 3
        with website(f"--volume={folder}:/data", SAMPLE_DATA="small") as browser:
            assert browser.get("/api/session", headers=key).json() == {"role": "manager"}
            assert browser.get("/api/room-types", headers=key).json() == room_types
    finally:
        docker("volume", "rm", folder)


@pytest.fixture(scope="module")
def slow_website(image):
    """With the limits of Amvera, 10 room types in the hotel and 300 confirmed events (NFR-1)."""
    with website(*LIMITS, "--volume=/data", SAMPLE_DATA="large") as browser:
        yield browser


def test_nfr_1_the_calendar_comes_quickly_with_the_limits_of_amvera(slow_website):
    """NFR-1: "... the 12-month calendar for one room type is shown in under 2 seconds." This is
    everything that the browser asks for when a manager opens the calendar. The server on Amvera can
    be slower than this computer, and the browser needs time too. So half a second has to be enough.
    """
    key = key_of(slow_website)
    seconds = []
    for number in range(10):
        begin = time.perf_counter()
        page = slow_website.get("/calendar", headers=key | {"Accept": "text/html"}).text
        files = re.findall(r'(?:src|href)="(/[^"]+)"', page)
        assert len(files) >= 2
        for address in [*files, "/api/session", "/api/room-types"]:
            answer = slow_website.get(address, headers=key)
            assert answer.status_code == 200
        room_types = answer.json()
        assert len(room_types) == 10
        address = f"/api/room-types/{room_types[number]['id']}/calendar"
        assert len(slow_website.get(address, headers=key).json()) == 365
        seconds.append(time.perf_counter() - begin)
    assert median(seconds) < 0.5, seconds


@pytest.mark.parametrize("path", ["/docs", "/redoc", "/openapi.json"])
def test_the_container_does_not_show_the_pages_of_fastapi(slow_website, path):
    """docs/10, "Rules": they would show every operation to everyone."""
    assert_refused(slow_website.get(path), "not_found")
