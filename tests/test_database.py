"""Week 2: database tests for the Gulfline pipeline system.

D00 is ready-made. D01 to D04 are yours to write.
The API says what it did. These tests look in the database to see what really happened.

    db.value("SELECT COUNT(*) ...")      one answer, such as a number
    db.rows("SELECT ... FROM ...")       a list of rows
"""
#import pytest # 2027-01-01: not used

KEY = {"X-API-Key": "demo-only-key"}


def test_d00_database_has_four_pipes(db):
    assert db.value("SELECT COUNT(*) FROM segments") == 4


def test_d01_reading_is_saved_exactly(api, db):
    # 1. Post a reading of 0.467 for PL-101 on 2026-06-01, with the key
    # 2. Check that the status is 201
    # 3. Ask the database for the thickness of that reading
    # 4. Check that it is exactly 0.467
    reading = {"segment_id": "PL-101", "date": "2026-06-01", "thickness_in": 0.467}
    reply = api.post("/api/readings", headers=KEY, data=reading)
    assert reply.status == 201

    saved = db.value("SELECT thickness_in FROM readings WHERE segment_id = 'PL-101' AND date = '2026-06-01'")
    assert saved == 0.467


def test_d02_refused_reading_is_not_saved(api, db):
    # 1. Post a reading for PL-999, a pipe that does not exist
    # 2. Check that the status is 400
    # 3. Count the readings for PL-999 in the database
    # 4. Check that there are none
    reading = {"segment_id": "PL-999", "date": "2026-06-01", "thickness_in": 0.467}
    reply = api.post("/api/readings", headers=KEY, data=reading)
    assert reply.status == 400

    count = db.value("SELECT COUNT(*) FROM readings WHERE segment_id = 'PL-999'")
    assert count == 0


def test_d03_same_reading_is_saved_once(api, db):
    # 1. Post the same reading twice
    # 2. Count the readings for that pipe on that date
    # 3. Check that there is only one
    reading = {"segment_id": "PL-101", "date": "2026-06-01", "thickness_in": 0.467}
    api.post("/api/readings", headers=KEY, data=reading)
    api.post("/api/readings", headers=KEY, data=reading)
    count = db.value("SELECT COUNT(*) FROM readings WHERE segment_id = 'PL-101' AND date = '2026-06-01'")
    assert count == 1


def test_d04_repair_count_matches_the_data(api, db):
    # 1. Get "/api/summary" and read "needs_repair"
    # 2. With a JOIN, count the walls that are thinner than their minimum
    # 3. Check that the two numbers are the same
    reported = api.get("/api/summary").json()["needs_repair"]
    actual = db.value("SELECT COUNT(*) FROM readings JOIN segments ON segment_id = id WHERE thickness_in < minimum_in")
    assert reported == actual
