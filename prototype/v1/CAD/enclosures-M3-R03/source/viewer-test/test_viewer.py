"""Run the offline R03 viewer smoke check with Playwright Chromium."""
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[2]
with sync_playwright() as pw:
    browser = pw.chromium.launch(headless=True, channel="chrome")
    page = browser.new_page(viewport={"width": 1440, "height": 900})
    errors = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.goto((ROOT / "Preview.html").as_uri())
    page.locator("canvas").wait_for()
    assert page.locator("#badge").inner_text() == "ALL WIRING"
    if page.evaluate("MODELS[variant].preview_only"):
        assert "TEST ROUTES" in page.locator(".wire-panel .intro").inner_text()
    for variant in ("Tag-300", "Anchor-800", "Anchor-2200"):
        page.locator(f'[data-variant="{variant}"]').click()
        assert page.locator("#wires .wire").count() == 5
        assert page.evaluate("root.children.filter(m=>WIRE_IDS.includes(m.name)).length") == 5
        assert page.evaluate("!root.children.find(m=>m.name==='Lid').visible")
        page.locator('[data-wire="W1"]').click()
        assert "retain" in page.locator("#wireDetail").inner_text().lower()
        assert "FROM" in page.locator("#wireDetail").inner_text()
        if variant == "Anchor-2200":
            assert "PIGTAIL" in page.locator("#wireDetail").inner_text()
            assert "mm cut" in page.locator("#wireDetail").inner_text()
        assert page.evaluate("root.children.find(m=>m.name==='W1').material.emissiveIntensity > root.children.find(m=>m.name==='W2').material.emissiveIntensity")
        page.locator('[data-wire="W3"]').click()
        assert "mm" in page.locator("#wireDetail").inner_text()
        page.get_by_role("button", name="Base · W1–3").click()
        assert page.evaluate("root.children.find(m=>m.name==='W3').visible && !root.children.find(m=>m.name==='W4').visible && !root.children.find(m=>m.name==='Deck').visible")
        page.get_by_role("button", name="Deck · W4–5").click()
        assert page.evaluate("root.children.find(m=>m.name==='W4').visible && !root.children.find(m=>m.name==='W3').visible && root.children.find(m=>m.name==='Deck').visible")
        page.get_by_role("button", name="Full model").click()
        assert page.evaluate("root.children.find(m=>m.name==='Lid').visible")
        page.get_by_role("button", name="Exploded").click()
        assert page.evaluate("root.children.find(m=>m.name==='Lid').position.z > 0")
        page.get_by_role("button", name="All wiring").click()
        for link in ("plate", "cad", "csv"):
            href = page.locator(f"#{link}").get_attribute("href")
            if href:
                assert (ROOT / href).is_file()
    page.locator('[data-wire="W3"]').click()
    page.screenshot(path=str(ROOT / "source/viewer-test/desktop.png"))
    page.get_by_role("button", name="Deck · W4–5").click()
    page.locator("#zoomIn").click()
    page.screenshot(path=str(ROOT / "source/viewer-test/deck-detail.png"))
    page.get_by_role("button", name="Base · W1–3").click()
    page.screenshot(path=str(ROOT / "source/viewer-test/base-detail.png"))
    page.get_by_role("button", name="All wiring").click()
    page.set_viewport_size({"width": 390, "height": 844})
    page.screenshot(path=str(ROOT / "source/viewer-test/mobile.png"), full_page=True)
    assert page.locator("#wires .wire").count() == 5
    assert not errors, errors
    browser.close()
print("R03 offline viewer smoke check passed")
