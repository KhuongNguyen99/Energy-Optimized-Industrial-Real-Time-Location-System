from pathlib import Path
from playwright.sync_api import sync_playwright

page_path = Path(__file__).resolve().parents[1] / "Review.html"
with sync_playwright() as p:
    browser = p.chromium.launch(channel="chrome", headless=True)
    page = browser.new_page(viewport={"width": 1440, "height": 900}, device_scale_factor=1)
    errors = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.goto(page_path.as_uri(), wait_until="load")
    page.wait_for_timeout(800)
    page.screenshot(path=str(page_path.parent / "work" / "default.png"), full_page=True)
    page.get_by_role("button", name="Side by side").click()
    page.wait_for_timeout(400)
    page.screenshot(path=str(page_path.parent / "work" / "compare.png"), full_page=True)
    page.get_by_role("button", name="End-on").click()
    page.wait_for_timeout(350)
    page.screenshot(path=str(page_path.parent / "work" / "end-on.png"), full_page=True)
    print({"errors": errors, "title": page.title(), "canvases": page.locator("canvas").count(), "selected": page.locator("#selected-title").inner_text()})
    page.get_by_role("button", name="3D view").click()
    page.set_viewport_size({"width": 390, "height": 844})
    page.wait_for_timeout(350)
    page.screenshot(path=str(page_path.parent / "work" / "mobile.png"), full_page=True)
    browser.close()
