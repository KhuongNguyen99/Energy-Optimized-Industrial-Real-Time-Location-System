from pathlib import Path
from playwright.sync_api import sync_playwright

page_file = Path(__file__).with_name("viewer-preview.html")
with sync_playwright() as pw:
    browser = pw.chromium.launch(headless=True, channel="chrome")
    page = browser.new_page(viewport={"width": 1440, "height": 900})
    errors = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.goto(page_file.as_uri())
    page.locator("canvas").wait_for()
    page.get_by_role("button", name="W3 C-hooks").click()
    assert page.locator("#hookNote").is_visible()
    assert not errors, errors
    browser.close()
print("Viewer runtime smoke check passed with R07 geometry")
