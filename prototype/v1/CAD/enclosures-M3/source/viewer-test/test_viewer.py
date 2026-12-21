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
    assert "M3 edition" in page.locator(".eyebrow").text_content()
    assert "no washers" in page.locator(".brand .sub").inner_text()
    for variant in ("Tag-300", "Anchor-800", "Anchor-2200"):
        page.locator(f'[data-variant="{variant}"]').click()
        assert "mm" in page.locator("#size").inner_text()
        page.get_by_role("button", name="Underside").click()
        assert page.locator("#badge").inner_text() == "UNDERSIDE"
        assert page.evaluate("root.children.find(m=>m.name==='Nuts').visible")
        page.get_by_role("button", name="Lid off").click()
        assert page.evaluate("root.children.filter(m=>['Lid','Bolts'].includes(m.name)).every(m=>!m.visible)")
        page.get_by_role("button", name="Base internals").click()
        assert page.evaluate("root.children.find(m=>m.name==='Nuts').visible && !root.children.find(m=>m.name==='Bolts').visible")
        page.get_by_role("button", name="Exploded").click()
        assert page.locator("#badge").inner_text() == "EXPLODED"
        assert page.evaluate("""() => {let ms=Object.fromEntries(root.children.map(m=>[m.name,m]));
            let box=n=>new THREE.Box3().setFromObject(ms[n]);
            return box('Bolts').min.z>box('Lid').max.z && box('Nuts').max.z<box('Base').min.z
              && ['Bolts','Lid','Nuts','Base'].every(n=>ms[n].position.x===0 && ms[n].position.y===0);
        }""")
        page.get_by_role("button", name="Reset view").click()
        assert page.locator("#badge").inner_text() == "EXPLODED"
    page.screenshot(path=str(page_path.parent / "source/viewer-test/exploded-desktop.png"))
    page.get_by_role("button", name="Underside").click()
    page.screenshot(path=str(page_path.parent / "source/viewer-test/underside-desktop.png"))
    page.set_viewport_size({"width": 390, "height": 844})
    assert page.locator("#plate").is_visible()
    page.screenshot(path=str(page_path.parent / "source/viewer-test/underside-mobile.png"), full_page=True)
    page.get_by_role("button", name="Exploded").click()
    page.screenshot(path=str(page_path.parent / "source/viewer-test/exploded-mobile.png"), full_page=True)
    assert not errors, errors
    browser.close()
print("Viewer smoke test passed")
