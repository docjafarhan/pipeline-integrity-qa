# Pipeline Integrity Test Automation

Web page, API, database and sensor message (MQTT) tests for a fictional oil and gas pipeline inspection system, in
Python with Playwright, Pytest and SQL. The system stores pipe wall measurements, works out how fast the wall is corroding, and estimates how many years are
left before it reaches its minimum safe thickness.

> Gulfline is fictional and all data is made up. The calculation is simplified for teaching. Do not use it for
> real pipelines.

![In the faulty copy, PL-104 is thinner than its minimum but is still marked Safe](docs/app.png)

In the faulty copy above, PL-104 is already thinner than its minimum (0.190 inches against 0.200), but the system
calls it Safe.

## Results

The same tests run on two copies of the system: one with the faults left in, and one with them repaired
(January 1, 2027).

| Copy | Result |
|---|---|
| Faulty | 21 failed, 4 passed: every test written for a fault catches it |
| Fixed | 25 passed |

### API tests

| ID | What the test checks | Fault it catches |
|---|---|---|
| P01 | Every pipe segment includes its minimum thickness | One segment is sent without it |
| P02 | An unknown segment gives 404 (not found) | An empty answer is marked as a success |
| P03 | Impossible readings are refused, such as a wall of -0.1 inches | They are saved |
| P04 | Adding a reading needs a valid key | Anyone can add readings |
| P05 | Remaining life matches a hand calculation | The minimum safe thickness is left out |

P03 runs three times, once for each impossible reading.

### Database tests

The API can give the right answer and still save the wrong data. These tests use SQL to check what was really saved.

| ID | What the test checks | Fault it catches |
|---|---|---|
| D01 | A reading is saved exactly as it was sent | 0.467 inches is saved as 0.5 |
| D02 | A refused reading is not saved | The system refuses it but saves it anyway |
| D03 | The same reading sent twice is saved once | It is saved twice |
| D04 | The repair count matches the measurements | The report says 0 pipes need repair; the data shows 1 |

D04 shows the P05 fault again, in the summary report.

### Web page tests

These tests use the page in a browser, as an inspector would.

| ID | What the test checks | Fault it catches |
|---|---|---|
| W01 | A pipe thinner than its minimum is marked Repair | The page says Safe |
| W02 | PL-103 shows its minimum thickness | The box is empty |
| W03 | The form updates the pipe that was chosen | The reading always goes to the first pipe |
| W04 | An impossible reading shows an error | The page says it was saved |
| W05 | The page, the API and the database agree | The page says it was saved, but the chosen pipe never changes |

W03 to W05 use a page object (`pipeline_page.py`), so the form steps are written in one place.

### Sensor message tests (MQTT)

A pretend sensor publishes wall-thickness readings. A small broker passes them to a listener, which saves them.

| ID | What the test checks | Fault it catches |
|---|---|---|
| M01 | A reading in millimeters is saved in inches | 12.065 mm is saved as 12.065 inches |
| M02 | A late reading keeps the date it was measured | It gets the date it arrived |
| M03 | A message delivered twice is saved once | It is saved twice |
| M04 | The newest measurement is the latest one | The last message to arrive wins, even when it is older |
| M05 | A damaged message does not stop the rest | The listener stops, and later readings are lost |

The tests wait for a result instead of pausing for a fixed time. They passed ten times in a row on the fixed copy.

### Postman

I also sent requests by hand in Postman to the fixed copy: a segment lookup (200), a reading without the key (401) and
the same reading twice (409). A short Postman test checks the 409 automatically.

## The calculation behind P05

| | |
|---|---|
| Corrosion rate | (0.500 − 0.400) ÷ 10 years = 0.010 inches a year |
| Remaining life | (0.400 − 0.300) ÷ 0.010 = **10 years** |
| Faulty system's answer | 0.400 ÷ 0.010 = 40 years |

## Run it

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
playwright install chromium
pytest -v --build faulty
pytest -v --build fixed
```

To open the system yourself, run `python app.py` (faulty) or `python app.py fixed`, then go to
http://127.0.0.1:5073.

To watch sensor messages arrive, run `python sensors.py fixed` in one terminal, then send a reading from another:

```bash
python simulator.py --pipe PL-101 --thickness 0.47
```

## Next

Docker, and a pipeline file I write myself.

## About this project

I am building this as guided training in test automation. The practice system, the test setup, the page
object, the sensor simulator and listener, and tests P00, D00, W00 and M00 were prepared with an AI assistant (Claude).
I completed tests P01 to P05, D01 to D04, W01 to W05 and M01 to M05 with step-by-step guidance. I also cleaned the
tests with ruff and added the types to the page object, which passes mypy's strict check.

Jafar Al Sharab (Doc J)
