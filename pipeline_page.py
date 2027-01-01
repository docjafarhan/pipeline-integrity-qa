class PipelinePage:
    """The Gulfline page: where things are, and what a user can do."""

    def __init__(self, page):
        self.page = page

    def open(self):
        self.page.goto("/")

    def row(self, pipe):
        return self.page.get_by_test_id("segment").filter(has_text=pipe)

    def add_reading(self, pipe, date, thickness):
        self.page.get_by_label("Choose pipe").select_option(pipe)
        self.page.get_by_label("Date").fill(date)
        self.page.get_by_label("Thickness").fill(thickness)
        self.page.get_by_role("button", name="Save reading").click()
