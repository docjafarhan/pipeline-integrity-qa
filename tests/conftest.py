"""Week 4: starts the broker, the listener and a pretend sensor for the sensor tests."""
import socket
import time

import pytest


@pytest.fixture(scope="session")
def broker():
    from sensors import LocalBroker

    with socket.socket() as free:
        free.bind(("127.0.0.1", 0))
        port = free.getsockname()[1]
    local = LocalBroker(port)
    local.start()
    return local


@pytest.fixture
def listener(broker, request):
    from sensors import Listener, prepare_table

    prepare_table()
    listening = Listener(broker.port, request.config.getoption("--build"))
    listening.start()
    yield listening
    listening.stop()


@pytest.fixture
def sensor(broker, listener):
    from simulator import Sensor

    pretend = Sensor(broker.port)
    yield pretend
    pretend.close()


@pytest.fixture
def wait_until():
    """Asks again and again until the answer is yes, for up to 3 seconds. Better than a fixed pause."""

    def wait(check, seconds=3):
        end = time.monotonic() + seconds
        while time.monotonic() < end:
            if check():
                return
            time.sleep(0.05)
        raise AssertionError(f"Still not true after {seconds} seconds")

    return wait
