# Pipeline Integrity Test Automation

API tests for a fictional oil and gas pipeline inspection system, in Python with Playwright and Pytest. The
system stores pipe wall measurements, works out how fast the wall is corroding, and estimates how many years are
left before it reaches its minimum safe thickness.

> Gulfline is fictional and all data is made up. The calculation is simplified for teaching. Do not use it for
> real pipelines.

![In the faulty copy, PL-104 is thinner than its minimum but is still marked Safe](docs/app.png)

In the faulty copy above, PL-104 is already thinner than its minimum (0.190 inches against 0.200), but the system
calls it Safe.

## Results

The same tests run on two copies of the system: one with the faults left in, and one with them repaired
(December 31, 2026).

| Copy | Result |
|---|---|
| Faulty | 7 failed, 1 passed: all five faults are caught |
| Fixed | 8 passed |

| ID | What the test checks | Fault it catches |
|---|---|---|
| P01 | Every pipe segment includes its minimum thickness | One segment is sent without it |
| P02 | An unknown segment gives 404 (not found) | An empty answer is marked as a success |
| P03 | Impossible readings are refused, such as a wall of -0.1 inches | They are saved |
| P04 | Adding a reading needs a valid key | Anyone can add readings |
| P05 | Remaining life matches a hand calculation | The minimum safe thickness is left out |

P03 runs three times, once for each impossible reading.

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
pytest -v --build faulty
pytest -v --build fixed
```

To open the system yourself, run `python app.py` (faulty) or `python app.py fixed`, then go to
http://127.0.0.1:5073.

## Next

Database checks with SQL, web page tests, and sensor messages (MQTT).

## About this project

I am building this as guided training in test automation. The practice system, the test setup and test P00 were
prepared with an AI assistant (Claude). I completed tests P01 to P05 with step-by-step guidance.

Jafar Al Sharab (Doc J)
