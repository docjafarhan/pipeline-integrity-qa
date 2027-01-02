"""Week 4: sensor message (MQTT) tests for the Gulfline pipeline system.

M00 is ready-made. M01 to M05 are yours to write.
In each one: read the steps, delete the pytest.skip line, and write your code there.

    sensor.send("PL-101", "2026-06-01", 0.470)                  sends one reading, in inches
    sensor.send("PL-101", "2026-06-01", 12.065, unit="mm")      sends one in millimeters
    sensor.send("PL-101", "2026-06-01", 0.470, message_id="A")  sends one with an id you choose
    sensor.send_raw("PL-101", "any text")                       sends a damaged message
    wait_until(lambda: saved(db) == 1)                          waits until one reading is saved
    db.value("SELECT thickness_in FROM sensor_readings")        one answer from the database
    listener.latest("PL-101")                                   the newest thickness for a pipe
"""
# import pytest  # 2027-01-01: not used

def saved(db):
    """How many sensor readings are in the database."""
    return db.value("SELECT COUNT(*) FROM sensor_readings")


def test_m00_reading_arrives(sensor, db, wait_until):
    sensor.send("PL-101", "2026-06-01", 0.470)
    wait_until(lambda: saved(db) == 1)
    assert db.value("SELECT thickness_in FROM sensor_readings") == 0.470


def test_m01_millimeters_become_inches(sensor, db, wait_until):
    # 1. Send 12.065 mm for PL-101 on 2026-06-01
    # 2. Wait until one reading is saved
    # 3. Check that the saved thickness is 0.475 inches (12.065 / 25.4)
    sensor.send("PL-101", "2026-06-01", 12.065, unit="mm")
    wait_until(lambda: saved(db) == 1)
    assert db.value("SELECT thickness_in FROM sensor_readings") == 0.475


def test_m02_late_reading_keeps_its_date(sensor, db, wait_until):
    # 1. Send a reading measured on 2026-03-01, which is only arriving now
    # 2. Wait until one reading is saved
    # 3. Check that the saved date is "2026-03-01"
    sensor.send("PL-101", "2026-03-01", 0.470)
    wait_until(lambda: saved(db) == 1)
    assert db.value("SELECT date FROM sensor_readings") == "2026-03-01"

def test_m03_repeated_message_is_saved_once(sensor, db, wait_until):
    # 1. Send the same reading twice, both with message_id="A"
    # 2. Send a different reading with message_id="B"
    # 3. Wait until "B" is saved. Messages arrive in order, so both copies of "A" have been handled by then
    # 4. Count the readings with message_id "A" and check that there is one
    sensor.send("PL-101", "2026-06-01", 0.470, message_id="A")
    sensor.send("PL-101", "2026-06-01", 0.470, message_id="A")
    sensor.send("PL-101", "2026-06-02", 0.469, message_id="B")
    wait_until(lambda: db.value("SELECT COUNT(*) FROM sensor_readings WHERE message_id = 'B'") == 1)
    assert db.value("SELECT COUNT(*) FROM sensor_readings WHERE message_id = 'A'") == 1

def test_m04_newest_measurement_wins(sensor, listener, db, wait_until):
    # 1. Send 0.460 measured on 2026-06-01
    # 2. Then send 0.480 measured on 2026-05-01, an older reading that arrives second
    # 3. Wait until two readings are saved
    # 4. Check that the latest thickness for PL-101 is 0.460
    sensor.send("PL-101", "2026-06-01", 0.460)
    sensor.send("PL-101", "2026-05-01", 0.480)
    wait_until(lambda: saved(db) == 2)
    assert listener.latest("PL-101") == 0.460

def test_m05_damaged_message_does_not_stop_the_rest(sensor, db, wait_until):
    # 1. Send a damaged message for PL-101
    # 2. Send a good reading after it
    # 3. Wait until one reading is saved
    sensor.send_raw("PL-101", "...")
    sensor.send("PL-101", "2026-06-01", 0.470)
    wait_until(lambda: saved(db) == 1)