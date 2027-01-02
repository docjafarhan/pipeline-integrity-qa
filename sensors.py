"""Week 4: wall-thickness sensors that report by MQTT. All data is made up.

A sensor PUBLISHES a message on a TOPIC, such as gulfline/PL-101/thickness.
A BROKER passes it on to everyone who SUBSCRIBED to that topic.
The Listener below subscribes, and saves each reading in the database.

A message looks like this:
    {"id": "m-1", "date": "2026-06-01", "thickness": 0.47, "unit": "in"}

To watch it work, run this in one Terminal:   python sensors.py fixed
and send a reading from another:              python simulator.py --pipe PL-101 --thickness 0.47
"""
import asyncio
import json
import sys
import threading
import time
from datetime import date
from typing import Any

import paho.mqtt.client as mqtt
from amqtt.broker import Broker  # type: ignore[import-untyped]
from amqtt.errors import BrokerError  # type: ignore[import-untyped]

import app as practice

TOPIC = "gulfline/+/thickness"  # the + means "any pipe"


def prepare_table() -> None:
    db = practice.connect()
    db.executescript("""
        DROP TABLE IF EXISTS sensor_readings;
        CREATE TABLE sensor_readings (number INTEGER PRIMARY KEY, message_id TEXT, segment_id TEXT,
                                      date TEXT, thickness_in REAL);
    """)
    db.commit()
    db.close()


class LocalBroker:
    """A small MQTT broker that runs inside this program, and ends with it."""

    def __init__(self, port: int) -> None:
        self.port = port
        self.loop = asyncio.new_event_loop()
        self.broker: Any = None
        self.ready = threading.Event()
        self.problem: Exception | None = None

    def _run(self) -> None:
        asyncio.set_event_loop(self.loop)
        try:
            self.loop.run_until_complete(self._start())
        except (OSError, BrokerError) as error:
            self.problem = error
            self.ready.set()
            return
        self.ready.set()
        self.loop.run_forever()

    async def _start(self) -> None:
        self.broker = Broker({
            "listeners": {"default": {"type": "tcp", "bind": f"127.0.0.1:{self.port}"}},
            "plugins": {"amqtt.plugins.authentication.AnonymousAuthPlugin": {"allow_anonymous": True}},
        })
        await self.broker.start()

    def start(self) -> None:
        threading.Thread(target=self._run, daemon=True).start()
        if not self.ready.wait(10) or self.problem:
            raise RuntimeError(f"The broker did not start: {self.problem}")


class Listener:
    """Receives sensor messages and saves them."""

    def __init__(self, port: int, build: str = "faulty", show: bool = False) -> None:
        self.fixed = build == "fixed"
        self.show = show
        self.stopped = False
        self.subscribed = threading.Event()
        self.client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
        self.client.on_connect = lambda client, *rest: client.subscribe(TOPIC, qos=1)
        self.client.on_subscribe = lambda *rest: self.subscribed.set()
        self.client.on_message = self.receive
        self.client.connect("127.0.0.1", port)

    def start(self) -> None:
        self.client.loop_start()
        if not self.subscribed.wait(10):
            raise RuntimeError("The listener could not subscribe")

    def stop(self) -> None:
        self.client.disconnect()
        self.client.loop_stop()

    def receive(self, client: Any, userdata: Any, message: Any) -> None:
        if self.stopped:
            return
        pipe = message.topic.split("/")[1]
        try:
            data = json.loads(message.payload)
            result = self.save(pipe, data)
        except (ValueError, KeyError, TypeError):
            # FAULT 5: one damaged message stops the listener, and every later reading is lost.
            self.stopped = not self.fixed
            result = "damaged message" + (", listener stopped" if self.stopped else ", ignored")
        if self.show:
            print(f"{message.topic}  {message.payload!r}  ->  {result}", flush=True)

    def save(self, pipe: str, data: dict[str, Any]) -> str:
        thickness = float(data["thickness"])
        # FAULT 1: millimeters are saved as if they were inches.
        if self.fixed and data["unit"] == "mm":
            thickness = round(thickness / 25.4, 3)
        # FAULT 2: a late reading gets the day it arrived, not the day it was measured.
        measured = date.fromisoformat(data["date"])
        day = measured if self.fixed else date.today()
        db = practice.connect()
        seen = db.execute("SELECT 1 FROM sensor_readings WHERE message_id = ?", (data["id"],)).fetchone()
        # FAULT 3: a message that is delivered twice is saved twice.
        if self.fixed and seen:
            db.close()
            return "repeated message, ignored"
        db.execute("INSERT INTO sensor_readings (message_id, segment_id, date, thickness_in) VALUES (?, ?, ?, ?)",
                   (data["id"], pipe, day.isoformat(), thickness))
        db.commit()
        db.close()
        return f"saved {thickness} in for {day}"

    def latest(self, pipe: str) -> float | None:
        """The newest thickness for a pipe."""
        # FAULT 4: the last message to ARRIVE wins, even when it is an older measurement.
        order = "date DESC, number DESC" if self.fixed else "number DESC"
        db = practice.connect()
        row = db.execute(f"SELECT thickness_in FROM sensor_readings WHERE segment_id = ? ORDER BY {order}",
                         (pipe,)).fetchone()
        db.close()
        return row["thickness_in"] if row else None


if __name__ == "__main__":
    build = "fixed" if "fixed" in sys.argv else "faulty"
    prepare_table()
    LocalBroker(1883).start()
    Listener(1883, build, show=True).start()
    print(f"Listening on port 1883 ({build} copy). Press Control-C to stop.", flush=True)
    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        print("Stopped.")
