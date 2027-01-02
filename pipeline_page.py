from playwright.sync_api import Locator, Page  # 2027-01-01: added for types

class PipelinePage:
    """The Gulfline page: where things are, and what a user can do."""

    def __init__(self, page: Page) -> None:
        self.page = page

    def open(self) -> None:        
        self.page.goto("/")

    def row(self, pipe: str) -> Locator:        
        return self.page.get_by_test_id("segment").filter(has_text=pipe)

    def add_reading(self, pipe: str, date: str, thickness: str) -> None:
        self.page.get_by_label("Choose pipe").select_option(pipe)
        self.page.get_by_label("Date").fill(date)
        self.page.get_by_label("Thickness").fill(thickness)
        self.page.get_by_role("button", name="Save reading").click()