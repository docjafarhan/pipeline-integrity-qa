"""Web page tests for the Gulfline pipeline system. W01 to W05 each target one fault in the faulty copy."""
from playwright.sync_api import expect

from pipeline_page import PipelinePage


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
    pipeline = PipelinePage(page)
    pipeline.open()
    pipeline.add_reading("PL-102", "2026-06-01", "0.390")
    expect(pipeline.row("PL-102")).to_contain_text("0.390")


def test_w04_impossible_reading_shows_an_error(page):
    # 1. Open the page
    # 2. Choose PL-101, fill in 2026-06-01 and -0.1, and save
    # 3. Check that the page shows an alert with "not possible"
    pipeline = PipelinePage(page)
    pipeline.open()
    pipeline.add_reading("PL-101", "2026-06-01", "-0.10")
    expect(page.get_by_role("alert")).to_contain_text("not possible")


def test_w05_page_api_and_database_agree(page, api, db):
    # 1. On the page, save 0.395 for PL-102 on 2026-06-01
    # 2. Ask the API for PL-102 and check that "latest_in" is 0.395
    # 3. With SQL, check that one reading for PL-102 on that date was saved
    pipeline = PipelinePage(page)
    pipeline.open()
    pipeline.add_reading("PL-102", "2026-06-01", "0.395")
    expect(page.get_by_role("status")).to_contain_text("Reading saved")

    segment = api.get("/api/segments/PL-102").json()
    assert segment["latest_in"] == 0.395

    count = db.value("SELECT COUNT(*) FROM readings WHERE segment_id = 'PL-102' AND date = '2026-06-01'")
    assert count == 1
