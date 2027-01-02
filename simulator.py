"""A pretend wall-thickness sensor. Start "python sensors.py fixed" in another Terminal first.

    python simulator.py --pipe PL-101 --thickness 0.47
    python simulator.py --pipe PL-101 --thickness 12.065 --unit mm
    python simulator.py --pipe PL-101 --thickness 0.47 --copies 2      sends the same message twice
    python simulator.py --pipe PL-101 --damaged                        sends a broken message
"""
import argparse
import itertools
import json
import uuid
from datetime import date

import paho.mqtt.client as mqtt


class Sensor:
    """Connects to the broker and sends readings, in order."""

    def __init__(self, port: int = 1883) -> None:
        self.numbers = itertools.count(1)
        self.name = uuid.uuid4().hex[:6]
        self.client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
        self.client.connect("127.0.0.1", port)
        self.client.loop_start()

    def send_raw(self, pipe: str, text: str) -> None:
        """Sends any text at all, even a broken message."""
        self.client.publish(f"gulfline/{pipe}/thickness", text, qos=1).wait_for_publish(10)

    def send(self, pipe: str, date: str, thickness: float, unit: str = "in", message_id: str | None = None) -> None:
        """Sends one reading. Each gets its own id, unless you give one."""
        message_id = message_id or f"{self.name}-{next(self.numbers)}"
        self.send_raw(pipe, json.dumps({"id": message_id, "date": date, "thickness": thickness, "unit": unit}))

    def close(self) -> None:
        self.client.disconnect()
        self.client.loop_stop()


def main() -> None:
    options = argparse.ArgumentParser(description="Sends a made-up sensor reading.")
    options.add_argument("--pipe", default="PL-101")
    options.add_argument("--thickness", type=float, default=0.47)
    options.add_argument("--unit", choices=["in", "mm"], default="in")
    options.add_argument("--date", default=date.today().isoformat())
    options.add_argument("--copies", type=int, default=1)
    options.add_argument("--damaged", action="store_true")
    chosen = options.parse_args()

    try:
        sensor = Sensor()
    except ConnectionRefusedError:
        raise SystemExit("No broker found. Start it first in another Terminal: python sensors.py fixed") from None
    if chosen.damaged:
        sensor.send_raw(chosen.pipe, '{"id": "broken", "thick')
    else:
        message_id = uuid.uuid4().hex[:6]
        for _ in range(chosen.copies):
            sensor.send(chosen.pipe, chosen.date, chosen.thickness, chosen.unit, message_id)
    sensor.close()
    print("Sent.")


if __name__ == "__main__":
    main()
