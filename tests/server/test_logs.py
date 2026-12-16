"""Phase 7: the log of the real server after every operation was used (NFR-6)."""

import json
import re

import pytest
from httpx2 import Client

from support import PASSWORD, Site, free_port, operations, running_server

pytestmark = pytest.mark.phase(7)


def test_nfr_6_every_operation_writes_one_line_without_secrets(tmp_path):
    """NFR-6: "Every operation writes one log line with its name, role, result, duration and
    request id, and no log line contains announcement text, passwords, keys or request bodies."
    """
    site = Site(tmp_path)
    hotel = site.add_hotel("Hotel A")
    email = site.add_user("anna@example.test", hotel)
    room_type = site.add_room_type(hotel)
    port = free_port()
    address = f"http://localhost:{port}"
    log = tmp_path / "server.log"
    sent = []
    settings = {"DATABASE_PATH": str(site.file), "PUBLIC_ADDRESS": address}
    with (
        running_server(tmp_path, port, log, **settings),
        Client(base_url=address, headers={"Origin": address}) as browser,
    ):

        def send(method, path, name, role, result, **body):
            answer = browser.request(method, path, **body)
            sent.append((name, role, result))
            return answer

        def sign_in(password):
            return {"json": {"email": email, "password": password}}

        send("GET", "/health", "health", "none", "ok")
        send("GET", "/api/session", "get_session", "none", "not_signed_in")
        wrong = "wrong-" + PASSWORD
        send("POST", "/api/session", "sign_in", "none", "wrong_credentials", **sign_in(wrong))
        answer = send("POST", "/api/session", "sign_in", "manager", "ok", **sign_in(PASSWORD))
        key = re.search(r"=([^;]+)", answer.headers["set-cookie"]).group(1)
        browser.headers["Cookie"] = answer.headers["set-cookie"].split(";")[0]
        send("GET", "/api/session", "get_session", "manager", "ok")
        send("GET", "/api/room-types", "list_room_types", "manager", "ok")
        calendar = f"/api/room-types/{room_type}/calendar"
        send("GET", calendar, "get_calendar", "manager", "ok")
        other = "/api/room-types/999/calendar"
        send("GET", other, "get_calendar", "manager", "not_found")
        send("DELETE", "/api/session", "sign_out", "manager", "ok")

    written = log.read_text()
    lines = [json.loads(line) for line in written.splitlines() if line.startswith("{")]
    assert [(line["operation"], line["role"], line["result"]) for line in lines] == sent
    other_lines = [line for line in written.splitlines() if not line.startswith("{")]
    assert not [line for line in other_lines if "/api/" in line or "/health" in line]
    assert len({line["request_id"] for line in lines}) == len(sent)
    assert all(line["duration_ms"] >= 0 for line in lines)
    for secret in (PASSWORD, key, email, "password"):
        assert secret not in written
    used = {name for name, _, _ in sent}
    assert used == {name for name, _, _ in operations(site.app)}
