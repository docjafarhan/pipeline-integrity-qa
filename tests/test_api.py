"""API tests for the Gulfline pipeline system. P01 to P05 each target one fault in the faulty copy.

Result codes: 200 OK, 201 created, 400 bad data, 401 no access, 404 not found.
"""
import pytest

KEY = {"X-API-Key": "demo-only-key"}


def test_p00_api_is_running(api):
    reply = api.get("/api/health")
    assert reply.status == 200
    assert reply.json() == {"status": "ok"}


def test_p01_every_segment_has_its_minimum(api):
    # 1. Get "/api/segments"
    # 2. Check that the status is 200
    # 3. Check that 4 segments came back
    # 4. For each segment, check that "minimum_in" is there
    reply = api.get("/api/segments")
    assert reply.status == 200
    segments = reply.json()
    assert len(segments) == 4
    for segment in segments:
        assert "minimum_in" in segment, f"{segment['id']} has no minimum thickness"


def test_p02_unknown_segment_is_not_found(api):
    # 1. Get "/api/segments/PL-999", which does not exist
    # 2. Check that the status is 404
    reply = api.get("/api/segments/PL-999")
    assert reply.status == 404


@pytest.mark.parametrize("thickness", [-0.1, 0, 9.0])
def test_p03_impossible_reading_is_refused(api, thickness):
    # This runs 3 times: a negative wall, no wall, and a wall thicker than when the pipe was new.
    # 1. Post to "/api/readings" with the key, for segment PL-101 on 2026-06-01
    # 2. Check that the status is 400
    reading = {"segment_id": "PL-101", "date": "2026-06-01", "thickness_in": thickness}
    reply = api.post("/api/readings", headers=KEY, data=reading)
    assert reply.status == 400


def test_p04_reading_needs_a_key(api):
    # 1. Post a good reading (0.470) for PL-101 WITHOUT the key
    # 2. Check that the status is 401
    # 3. Post the same reading WITH the key
    # 4. Check that the status is 201
    reading = {"segment_id": "PL-101", "date": "2026-06-01", "thickness_in": 0.470}

    # Without the key: must be refused
    reply = api.post("/api/readings", data=reading)
    assert reply.status == 401

    # With the key: must be accepted
    reply = api.post("/api/readings", headers=KEY, data=reading)
    assert reply.status == 201


def test_p05_remaining_life_is_right(api):
    # PL-102 went from 0.500 to 0.400 inches in 10 years. Its minimum is 0.300.
    # 1. Work out the remaining life by hand
    # 2. Get "/api/segments/PL-102"
    # 3. Check "remaining_life_years" against your own number
    # 4. Check that the status word is "Watch"
    segment = api.get("/api/segments/PL-102").json()
    assert segment["remaining_life_years"] == 10
    assert segment["status"] == "Watch"
