"""Smoke check the generated file page with local Playwright Chromium."""
from pathlib import Path
from playwright.sync_api import sync_playwright

page_path = Path(__file__).resolve().parents[2] / "Preview.html"
with sync_playwright() as p:
    browser = p.chromium.launch(headless=True, channel="chrome")
    page = browser.new_page(viewport={"width": 1440, "height": 900}, device_scale_factor=1)
    errors = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.goto(page_path.as_uri())
    page.locator("canvas").wait_for()
    assert page.locator("#title").inner_text() == "Tag · 300 mAh"
    assert "mm" in page.locator("#size").inner_text()
    page.get_by_role("button", name="Anchor · 2200 mAh").click()
    assert "mm" in page.locator("#size").inner_text()
    page.get_by_role("button", name="Exploded").click()
    assert page.locator("#badge").inner_text() == "EXPLODED"
    page.get_by_role("button", name="Base internals").click()
    assert page.locator("#badge").inner_text() == "BASE INTERNALS"
    page.get_by_role("button", name="Reset view").click()
    page.screenshot(path=str(page_path.parent / "source/viewer-test/desktop.png"))
    page.set_viewport_size({"width": 390, "height": 844})
    page.screenshot(path=str(page_path.parent / "source/viewer-test/mobile.png"), full_page=True)
    assert not errors, errors
    browser.close()
print("Viewer smoke test passed")
