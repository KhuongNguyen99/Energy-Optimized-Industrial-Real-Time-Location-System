"""Smoke check the offline R04 viewer against the generated enclosure scene."""
from pathlib import Path

from playwright.sync_api import sync_playwright


ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "work" / "viewer"
OUT.mkdir(parents=True, exist_ok=True)

with sync_playwright() as pw:
    browser = pw.chromium.launch(headless=True, channel="chrome")
    page = browser.new_page(viewport={"width": 1440, "height": 900}, device_scale_factor=1)
    errors = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.goto((ROOT / "Preview.html").as_uri())
    page.locator("canvas").wait_for()
    assert "M3 R04" in page.title()
    assert page.locator("#badge").inner_text() == "ALL WIRING"
    page.screenshot(path=str(OUT / "desktop.png"))
    for variant in ("Tag-300", "Anchor-800", "Anchor-2200"):
        page.locator(f'[data-variant="{variant}"]').click()
        assert page.locator("#wires .wire").count() == 5
        assert page.evaluate("root.children.filter(m=>WIRE_IDS.includes(m.name)).length") == 5
        assert page.evaluate("!root.children.find(m=>m.name==='Lid').visible")
        assert page.evaluate("hookPairs('W4').length >= 2 && hookPairs('W5').length === 1")
        page.get_by_role("button", name="W4 C-hooks").click()
        assert page.locator("#badge").inner_text().startswith("W4 C-HOOKS · PAIR 1/")
        assert page.evaluate("root.children.filter(m=>m.visible).map(m=>m.name).join(',') === 'Deck'")
        assert page.evaluate("root.children.find(m=>m.name==='Deck').material.clippingPlanes.length === 6")
        assert page.locator("#hookNote").is_visible()
        assert "opposite openings" in page.locator("#hookNote").inner_text()
        assert page.evaluate("target.distanceTo(hookWindow(hookPairs('W4')[0]).center) < 0.001")
        if variant == "Tag-300":
            page.locator("#viewport").screenshot(path=str(OUT / "W4-hooks-uncluttered.png"))
        page.locator("#wiresToggle").click()
        assert page.evaluate("root.children.filter(m=>m.visible).map(m=>m.name).sort().join(',') === 'Deck,W4'")
        if variant == "Tag-300":
            page.locator("#viewport").screenshot(path=str(OUT / "W4-hooks-with-wire.png"))
        page.locator("#hookNext").click()
        assert "PAIR 2/" in page.locator("#badge").inner_text()
        assert page.evaluate("target.distanceTo(hookWindow(hookPairs('W4')[1]).center) < 0.001")
        if variant == "Tag-300":
            page.locator("#wiresToggle").click()
            page.locator("#viewport").screenshot(path=str(OUT / "W4-hooks-pair-2-uncluttered.png"))
        page.get_by_role("button", name="W5 C-hooks").click()
        assert page.locator("#badge").inner_text() == "W5 C-HOOKS · PAIR 1/1"
        assert page.evaluate("root.children.filter(m=>m.visible).map(m=>m.name).join(',') === 'Deck'")
        assert page.locator("#hookNext").is_disabled()
        if variant == "Tag-300":
            page.locator("#viewport").screenshot(path=str(OUT / "W5-hooks-uncluttered.png"))
        page.get_by_role("button", name="Deck · W4–5").click()
        assert page.evaluate("root.children.find(m=>m.name==='Deck').material.clippingPlanes === null")
        assert page.evaluate("root.children.find(m=>m.name==='W4').visible && root.children.find(m=>m.name==='W5').visible")
        page.get_by_role("button", name="Full model").click()
        assert page.evaluate("root.children.find(m=>m.name==='Lid').visible")
        page.get_by_role("button", name="All wiring").click()
        page.locator('[data-wire="W1"]').click()
        assert "FROM" in page.locator("#wireDetail").inner_text()
    page.set_viewport_size({"width": 390, "height": 844})
    page.get_by_role("button", name="W4 C-hooks").click()
    assert page.locator("#hookControls").is_visible()
    page.screenshot(path=str(OUT / "mobile-hooks.png"), full_page=True)
    assert not errors, errors
    browser.close()

print("R04 offline viewer smoke check passed")
