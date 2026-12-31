"""Starts the practice system on a free port and resets it before every test.

--build faulty  the system with the faults left in (this is the default)
--build fixed   the same system with the faults repaired
"""
import threading

import pytest
from werkzeug.serving import make_server

import app as practice


def pytest_addoption(parser):
    parser.addoption("--build", choices=["faulty", "fixed"], default="faulty")


def pytest_report_header(config):
    return f"practice system build: {config.getoption('--build')}"


@pytest.fixture(scope="session")
def base_url():
    server = make_server("127.0.0.1", 0, practice.app, threaded=True)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{server.server_port}"
    server.shutdown()


@pytest.fixture(autouse=True)
def clean_start(request):
    practice.reset(request.config.getoption("--build"))


@pytest.fixture
def api(playwright, base_url):
    """Talks to the API directly, with no browser window."""
    context = playwright.request.new_context(base_url=base_url)
    yield context
    context.dispose()


class Database:
    """Reads the system's database directly, so a test can check what was really saved."""

    def rows(self, sql):
        connection = practice.connect()
        found = [dict(row) for row in connection.execute(sql).fetchall()]
        connection.close()
        return found

    def value(self, sql):
        """For a question with a single answer, such as SELECT COUNT(*)."""
        return next(iter(self.rows(sql)[0].values()))


@pytest.fixture
def db():
    return Database()
