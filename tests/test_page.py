"""Week 3: web page tests for the Gulfline pipeline system.

W00 is ready-made. W01 to W05 are yours to write.

    page.goto("/")                                    opens the page
    page.get_by_test_id("segment")                    the table rows, one for each pipe
    ....filter(has_text="PL-104")                     only the row for that pipe
    page.get_by_label("Date").fill("2026-06-01")      fills in a box
    page.get_by_label("Choose pipe").select_option("PL-102")   chooses from a list
    page.get_by_role("button", name="Save reading").click()
    expect(...).to_contain_text("...")                checks the words, and waits for them
"""
# import pytest  # 2027-01-01: not used
from playwright.sync_api import expect

from pipeline_page import PipelinePage  # added 2026-12-31


def test_w00_page_shows_four_pipes(page):
    page.goto("/")
    expect(page.get_by_role("heading", name="Gulfline pipeline integrity")).to_be_visible()
    expect(page.get_by_test_id("segment")).to_have_count(4)


def test_w01_thin_pipe_says_repair(page):
    # 1. Open the page
    # 2. Find the row for PL-104
    # 3. Check that it says "Repair"
    page.goto("/")
    row = page.get_by_test_id("segment").filter(has_text="PL-104")
    expect(row).to_contain_text("Repair")

def test_w02_minimum_is_shown(page):
    # 1. Open the page
    # 2. Find the row for PL-103
    # 3. Check that it shows its minimum, 0.200
    page.goto("/")
    row = page.get_by_test_id("segment").filter(has_text="PL-103")
    expect(row).to_contain_text("0.200")

def test_w03_form_updates_the_right_pipe(page):
    # 1. Open the page
    # 2. Choose PL-102, fill in 2026-06-01 and 0.390, and save
    # 3. Check that the PL-102 row shows 0.390
    # 2026-12-31: changed to use the page object. Original lines kept below:
    # page.goto("/")
    # page.get_by_label("Choose pipe").select_option("PL-102")
    # page.get_by_label("Date").fill("2026-06-01")
    # page.get_by_label("Thickness").fill("0.390")
    # page.get_by_role("button", name="Save reading").click()
    # row = page.get_by_test_id("segment").filter(has_text="PL-102")
    # expect(row).to_contain_text("0.390")
    pipeline = PipelinePage(page)
    pipeline.open()
    pipeline.add_reading("PL-102", "2026-06-01", "0.390")
    expect(pipeline.row("PL-102")).to_contain_text("0.390")

def test_w04_impossible_reading_shows_an_error(page):
    # 1. Open the page
    # 2. Choose PL-101, fill in 2026-06-01 and -0.1, and save
    # 3. Check that the page shows an alert with "not possible"
    # 2026-12-31: changed to use the page object. Original lines kept below:
    # page.goto("/")
    # page.get_by_label("Choose pipe").select_option("PL-101")
    # page.get_by_label("Date").fill("2026-06-01")
    # page.get_by_label("Thickness").fill("-0.10")
    # page.get_by_role("button", name="Save reading").click()
    pipeline = PipelinePage(page)
    pipeline.open()
    pipeline.add_reading("PL-101", "2026-06-01", "-0.10")
    expect(page.get_by_role("alert")).to_contain_text("not possible")

def test_w05_page_api_and_database_agree(page, api, db):
    # 1. On the page, save 0.395 for PL-102 on 2026-06-01
    # 2. Ask the API for PL-102 and check that "latest_in" is 0.395
    # 3. With SQL, check that one reading for PL-102 on that date was saved
    # 2026-12-31: changed to use the page object. Original lines kept below:
    # page.goto("/")
    # page.get_by_label("Choose pipe").select_option("PL-102")
    # page.get_by_label("Date").fill("2026-06-01")
    # page.get_by_label("Thickness").fill("0.395")
    # page.get_by_role("button", name="Save reading").click()
    pipeline = PipelinePage(page)
    pipeline.open()
    pipeline.add_reading("PL-102", "2026-06-01", "0.395")
    expect(page.get_by_role("status")).to_contain_text("Reading saved")

    segment = api.get("/api/segments/PL-102").json()
    assert segment["latest_in"] == 0.395

    count = db.value("SELECT COUNT(*) FROM readings WHERE segment_id = 'PL-102' AND date = '2026-06-01'")
    assert count == 1
