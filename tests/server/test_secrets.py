"""NFR-3: "The repository and its history contain no key or password ..." """

import re
import subprocess
from pathlib import Path

import pytest

PROJECT = Path(__file__).parents[2]

# A value in quotation marks, or a value in a file like .env.
SECRETS = re.compile(
    r"""
      AQVN[\w-]{30,}                          # an API key of Yandex Cloud
    | \bt1\.[\w-]{30,}                        # an access token of Yandex Cloud
    | \by[0-3]_[\w-]{30,}                     # a sign-in token of Yandex
    | -----BEGIN\ [A-Z ]*PRIVATE\ KEY-----
    | \$argon2(?:id|i|d)\$v=                  # the hash of a password
    | (?i:password|secret|token|api_?key)\w*["']?\s*[:=]\s*["'][^"'\s{}<>]{8,}["']
    | ^\+?[A-Z_]*(?:PASSWORD|SECRET|TOKEN|KEY)[A-Z_0-9]*=\S+
    """,
    re.VERBOSE | re.MULTILINE,
)


def git(folder: Path, *arguments: str) -> str:
    command = ["git", "-C", str(folder), *arguments]
    return subprocess.run(
        command, check=True, capture_output=True, text=True, errors="replace"
    ).stdout


def text_in_git(folder: Path) -> str:
    """Everything that was ever committed, and everything that the next commit could add."""
    names = git(folder, "ls-files", "--cached", "--others", "--exclude-standard", "-z").split("\0")
    files = [folder / name for name in names if name and (folder / name).is_file()]
    current = [file.read_text(errors="replace") for file in files]
    return "\n".join([git(folder, "log", "--all", "--patch", "--no-color"), *current])


def test_repository_and_history_contain_no_secret():
    assert SECRETS.findall(text_in_git(PROJECT)) == []


def test_no_value_from_env_file_is_in_the_repository():
    env_file = PROJECT / ".env"
    if not env_file.exists():
        pytest.skip("there is no .env file on this computer")
    settings = dict(line.split("=", 1) for line in env_file.read_text().splitlines() if "=" in line)
    secret = {
        name: value.strip().strip("\"'")
        for name, value in settings.items()
        if re.search("PASSWORD|SECRET|TOKEN|KEY", name) and value.strip()
    }
    text = text_in_git(PROJECT)
    assert [name for name, value in secret.items() if value in text] == []


@pytest.mark.parametrize(
    "name",
    [".env", ".env.local", ".env.bak", "hotel.db", "hotel.db.bak", "hotel.sqlite", "server.log"],
)
def test_git_does_not_take_private_files(name):
    """ "git add ." would put them into the repository (NFR-3, ADR-007)."""
    assert git(PROJECT, "check-ignore", "--no-index", name).strip() == name


@pytest.mark.parametrize(
    "line",
    [
        "AQVN" + "x" * 36,
        "t1." + "x" * 40,
        "-----BEGIN " + "PRIVATE KEY-----",
        "$argon2" + "id$v=19$m=65536",
        'password = "' + "hunter2hunter2" + '"',
        "MANAGER_PASSWORD=" + "hunter2hunter2",
    ],
)
def test_a_secret_is_found_even_after_it_was_removed(tmp_path, line):
    """Without this test, a broken pattern would look like a clean repository."""
    identity = ["-c", "user.name=Test", "-c", "user.email=test@example.invalid"]
    git(tmp_path, "init", "--quiet")
    for content in (line, "nothing"):
        (tmp_path / "settings.txt").write_text(content + "\n")
        git(tmp_path, "add", "settings.txt")
        git(tmp_path, *identity, "commit", "--quiet", "--message", "change")
    assert SECRETS.search(text_in_git(tmp_path))
