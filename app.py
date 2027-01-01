"""Fictional pipeline inspection system: web page, API and database. All data is made up.

Pipe walls get thinner as they corrode. Inspectors measure the wall, and the system works out how fast it is
thinning and how many years are left before it reaches the minimum safe thickness:

    corrosion rate = (first reading - latest reading) / years between them
    remaining life = (latest reading - minimum thickness) / corrosion rate

A simplified teaching model. Do not use it for real pipelines.
"""
import sqlite3
import sys
import tempfile
from datetime import date
from pathlib import Path

from flask import Flask, jsonify, render_template, request

app = Flask(__name__)
DATABASE = Path(tempfile.mkdtemp()) / "pipeline.db"
API_KEY = "demo-only-key"
state = {"build": "faulty"}

# id, name, thickness when new, minimum safe thickness (inches)
SEGMENTS = [
    ("PL-101", "Tank farm to pump station", 0.500, 0.300),
    ("PL-102", "River crossing", 0.500, 0.300),
    ("PL-103", "Compressor inlet", 0.375, 0.200),
    ("PL-104", "Terminal header", 0.375, 0.200),
]
# segment, date, measured thickness (inches)
READINGS = [
    ("PL-101", "2016-01-01", 0.500), ("PL-101", "2026-01-01", 0.480),
    ("PL-102", "2016-01-01", 0.500), ("PL-102", "2026-01-01", 0.400),
    ("PL-103", "2016-01-01", 0.375), ("PL-103", "2026-01-01", 0.355),
    ("PL-104", "2016-01-01", 0.375), ("PL-104", "2026-01-01", 0.190),
]


def connect():
    db = sqlite3.connect(DATABASE)
    db.row_factory = sqlite3.Row
    return db


def reset(build="faulty"):
    state["build"] = build
    db = connect()
    db.executescript("""
        DROP TABLE IF EXISTS readings;
        DROP TABLE IF EXISTS segments;
        CREATE TABLE segments (id TEXT PRIMARY KEY, name TEXT, new_in REAL, minimum_in REAL);
        CREATE TABLE readings (number INTEGER PRIMARY KEY, segment_id TEXT, date TEXT, thickness_in REAL);
    """)
    db.executemany("INSERT INTO segments VALUES (?, ?, ?, ?)", SEGMENTS)
    db.executemany("INSERT INTO readings (segment_id, date, thickness_in) VALUES (?, ?, ?)", READINGS)
    db.commit()
    db.close()


def fixed():
    return state["build"] == "fixed"


def describe(segment, readings):
    first, last = readings[0], readings[-1]
    days = (date.fromisoformat(last["date"]) - date.fromisoformat(first["date"])).days
    lost = first["thickness_in"] - last["thickness_in"]
    rate = lost / (days / 365.25) if days > 0 else 0
    # FAULT 5: the minimum safe thickness is left out, so the pipe seems to last much longer.
    spare = last["thickness_in"] - segment["minimum_in"] if fixed() else last["thickness_in"]
    life = round(max(spare, 0) / rate, 1) if rate > 0 else None
    result = {
        "id": segment["id"], "name": segment["name"], "new_in": segment["new_in"],
        "minimum_in": segment["minimum_in"], "latest_in": last["thickness_in"],
        "remaining_life_years": life,
        "status": "Repair" if spare <= 0 else "Watch" if life is not None and life <= 10 else "Safe",
    }
    # FAULT 1: one segment is sent without its minimum thickness.
    if not fixed() and segment["id"] == "PL-103":
        del result["minimum_in"]
    return result


def load(segment_id=None):
    db = connect()
    results = []
    for segment in db.execute("SELECT * FROM segments ORDER BY id").fetchall():
        if segment_id in (None, segment["id"]):
            readings = db.execute("SELECT * FROM readings WHERE segment_id = ? ORDER BY date, number",
                                  (segment["id"],)).fetchall()
            results.append(describe(segment, readings))
    db.close()
    return results


@app.route("/")
def home():
    return render_template("home.html", segments=load(), build=state["build"])


@app.get("/api/health")
def health():
    return jsonify(status="ok")


@app.get("/api/segments")
def segments():
    return jsonify(load())


@app.get("/api/segments/<segment_id>")
def segment(segment_id):
    found = load(segment_id)
    if found:
        return jsonify(found[0])
    # FAULT 2: an unknown segment gets an empty answer marked as a success.
    return (jsonify(error="Segment not found"), 404) if fixed() else jsonify({})


@app.get("/api/summary")
def summary():
    db = connect()
    readings = db.execute("SELECT COUNT(*) FROM readings").fetchone()[0]
    db.close()
    pipes = load()
    # FAULT 5 shows up here too: with the minimum left out, no pipe ever needs repair.
    return jsonify(segments=len(pipes), readings=readings,
                   needs_repair=sum(pipe["status"] == "Repair" for pipe in pipes))


def save(segment_id, day, thickness):
    db = connect()
    db.execute("INSERT INTO readings (segment_id, date, thickness_in) VALUES (?, ?, ?)", (segment_id, day, thickness))
    db.commit()
    db.close()


def already_saved(segment_id, day):
    db = connect()
    found = db.execute("SELECT COUNT(*) FROM readings WHERE segment_id = ? AND date = ?", (segment_id, day)).fetchone()[0]
    db.close()
    return found > 0


@app.post("/api/readings")
def add_reading():
    # FAULT 4: nobody checks the key, so anyone can add readings.
    if fixed() and request.headers.get("X-API-Key") != API_KEY:
        return jsonify(error="Missing or wrong API key"), 401
    return check_and_save(request.get_json(silent=True) or {})


# 2026-12-31 (week 3): split from add_reading, so the web page form uses the same checks as the API.
def check_and_save(data):
    found = load(data.get("segment_id")) if data.get("segment_id") else []
    if not found:
        # FAULT 6: the answer says "refused", but the reading is saved anyway.
        if not fixed():
            save(data.get("segment_id"), data.get("date"), data.get("thickness_in"))
        return jsonify(error="Unknown segment"), 400
    thickness = data.get("thickness_in")
    if isinstance(thickness, bool) or not isinstance(thickness, (int, float)):
        return jsonify(error="Thickness must be a number"), 400
    try:
        day = date.fromisoformat(data.get("date", "")).isoformat()
    except (TypeError, ValueError):
        return jsonify(error="Date must look like 2026-01-31"), 400
    # FAULT 3: impossible measurements are accepted.
    if fixed() and not 0 < thickness <= found[0]["new_in"]:
        return jsonify(error="Thickness is not possible for this pipe"), 400
    # FAULT 7: sending the same reading twice saves it twice.
    if fixed() and already_saved(data["segment_id"], day):
        return jsonify(error="This reading is already saved"), 409
    # FAULT 8: the thickness is rounded before it is saved, but the answer shows the exact number.
    save(data["segment_id"], day, thickness if fixed() else round(thickness, 1))
    return jsonify(segment_id=data["segment_id"], date=day, thickness_in=thickness), 201


# 2026-12-31 (week 3): the form on the web page.
@app.post("/")
def add_from_page():
    segment_id = request.form.get("segment_id")
    # FAULT 9: the page ignores the chosen pipe and always saves to the first one.
    if not fixed():
        segment_id = "PL-101"
    try:
        thickness = float(request.form.get("thickness_in", ""))
    except ValueError:
        thickness = None
    answer = app.make_response(check_and_save(
        {"segment_id": segment_id, "date": request.form.get("date"), "thickness_in": thickness}))
    saved = answer.status_code == 201
    message = "Reading saved" if saved else answer.get_json()["error"]
    return render_template("home.html", segments=load(), build=state["build"], message=message, saved=saved)


reset()

if __name__ == "__main__":
    reset("fixed" if "fixed" in sys.argv else "faulty")
    app.run(port=5073)
