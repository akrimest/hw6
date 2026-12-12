import os
import shutil
import time
from pathlib import Path
from subprocess import PIPE, STDOUT, Popen, TimeoutExpired
from uuid import uuid4

import pytest

from ru.hse.client.Client import Client


def _wait_ready(process, log):
    deadline = time.monotonic() + 30
    while time.monotonic() < deadline:
        if process.poll() is not None:
            break
        if b"Server is running on http://localhost:7000" in log.read_bytes():
            return
        time.sleep(0.1)
    details = log.read_text(encoding="utf-8", errors="replace")
    raise RuntimeError(f"Server did not become ready:\n{details[-3000:]}")


@pytest.fixture(scope="module", autouse=True)
def server_for_tests(tmp_path_factory):
    if os.getenv("SERVER_URL"):
        yield
        return
    server = Path(__file__).resolve().parents[4] / "server"
    directory = tmp_path_factory.mktemp("server")
    for jar in server.glob("*.jar"):
        shutil.copyfile(jar, directory / jar.name)
    java = shutil.which("java")
    if java is None:
        raise RuntimeError("Java 17+ is required")
    log = directory / "server.log"
    with log.open("wb") as stream, Popen(
        [java, "-jar", "HomeTask04Java.jar"],
        cwd=directory,
        stdin=PIPE,
        stdout=stream,
        stderr=STDOUT,
    ) as proc:
        try:
            _wait_ready(proc, log)
            yield
        finally:
            try:
                proc.communicate(b"stop\n", timeout=5)
            except TimeoutExpired:
                proc.kill()
                proc.wait()


class TestServerClientSystem:
    def setup_method(self):
        self.client = Client(os.getenv("SERVER_URL", "http://127.0.0.1:7000"), None)

    def test_client_register_success(self):
        account = self.client.register(f"register_{uuid4().hex}", "somePassword")
        assert account is not None
        assert type(account.active_session) is int
        assert self.client.logout(account)

    def test_client_login_success(self):
        login = f"relogin_{uuid4().hex}"
        account = self.client.register(login, "somePassword")
        assert self.client.logout(account)
        account = self.client.login(login, "somePassword")
        assert account is not None
        assert type(account.active_session) is int
        assert self.client.logout(account)

    def test_balance_after_relogin(self):
        login = f"balance_{uuid4().hex}"
        account = self.client.register(login, "somePassword")
        assert self.client.get_balance(account) == 0.0
        assert self.client.deposit(account, 100.0) == 100.0
        assert self.client.withdraw(account, 25.0) == 75.0
        assert self.client.logout(account)
        account = self.client.login(login, "somePassword")
        assert self.client.get_balance(account) == 75.0
        assert self.client.logout(account)
