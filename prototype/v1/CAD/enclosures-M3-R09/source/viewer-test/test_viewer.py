"""Check R09 offline filament colors and C-hook close-ups in all variants."""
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
    assert "M3 R09" in page.title()
    assert page.evaluate("mode") == "exploded"
    page.screenshot(path=str(OUT / "desktop.png"))

    assert "32 alternating C-hooks with soft bevels" in page.locator(".brand .sub").inner_text()
    assert page.evaluate("variantOrder.reduce((n,v)=>n+MODELS[v].retainers.length,0)") == 32
    for variant, expected_hooks in (("Tag-300", 10), ("Anchor-800", 12), ("Anchor-2200", 10)):
        page.locator(f'[data-variant="{variant}"]').click()
        page.locator('[data-mode="exploded"]').click()
        for element,file in (('plate', f'Print/{variant}/{variant}.3mf'), ('cad',f'CAD/{variant}-Wired.step'),('csv','Wire-lengths.csv')):
            target = page.locator('#'+element)
            assert target.is_visible() and target.get_attribute('href') == file and (ROOT/file).is_file()
        expected_deck = "#D62932" if variant == "Tag-300" else "#1565D8"
        expected = {"Base": "#202124", "Deck": expected_deck, "Lid": "#FAFAFA"}
        for part, hex_color in expected.items():
            assert page.evaluate("part => MODELS[variant].filaments[part].hex", part).lower() == hex_color.lower()
            assert page.evaluate("part => root.children.find(m => m.name === part).material.color.getHexString()", part) == hex_color[1:].lower()
            assert page.evaluate("part => root.children.find(m => m.name === part).visible", part)
            assert page.locator("#legend").inner_text().count(part) == 1
        assert "white" in page.locator("#finishNote").inner_text().lower()
        assert ("red" if variant == "Tag-300" else "blue") in page.locator("#finishNote").inner_text().lower()
        page.screenshot(path=str(OUT / f"{variant}-color-review.png"))
        assert page.evaluate("MODELS[variant].retainers.length") == expected_hooks
        assert page.locator("#wires .wire").count() == 5
        assert page.evaluate("root.children.filter(m=>WIRE_IDS.includes(m.name)).length === 5")
        for mode, label, part, wires in (
            ("hooksW12", "W1/W2 C-hooks", "Base", "W1,W2"),
            ("hooksW3", "W3 C-hooks", "Base", "W3"),
            ("hooksW4", "W4 C-hooks", "Deck", "W4"),
            ("hooksW5", "W5 C-hooks", "Deck", "W5"),
        ):
            assert page.evaluate(f"hookPairs(HOOK_VIEWS.{mode}).length >= 1")
            page.get_by_role("button", name=label).click()
            assert page.evaluate(f"mode === '{mode}'")
            assert page.evaluate("root.children.filter(m=>m.visible).map(m=>m.name).join(',')") == part
            assert page.evaluate(f"root.children.find(m=>m.name==='{part}').material.clippingPlanes.length === 6")
            assert page.evaluate("part => root.children.find(m=>m.name===part).material.color.getHexString()", part) == expected[part][1:].lower()
            assert page.evaluate("target.distanceTo(hookWindow(hookPairs(hookView())[0],hookView()).center) < 0.001")
            assert page.locator("#hookNote").is_visible()
            assert f"Actual {part} mesh" in page.locator("#hookNote").inner_text()
            assert "soft-beveled entries" in page.locator("#hookNote").inner_text()
            if variant == "Tag-300" and mode == "hooksW3":
                pair = page.evaluate("hookPairs(hookView())[0]")
                assert [round(r["length"], 2) for r in pair] == [2.75, 2.75]
                assert [round(r["gap"], 2) for r in pair] == [3.0, 3.0]
                assert [round(r["wall_mm"], 2) for r in pair] == [1.85, 1.85]
                assert all(r["flush"] for r in pair)
                assert "2.75 + 3.00 + 2.75 mm" in page.locator("#hookNote").inner_text()
                assert "1.85 mm flush uprights · tapered support" in page.locator("#hookNote").inner_text()
            else:
                assert "flush uprights" not in page.locator("#hookNote").inner_text()
            if variant == "Tag-300":
                page.locator("#viewport").screenshot(path=str(OUT / f"{mode}-uncluttered.png"))
            page.locator("#wiresToggle").click()
            visible = page.evaluate("root.children.filter(m=>m.visible).map(m=>m.name).sort().join(',')")
            assert visible == ",".join(sorted([part, *wires.split(",")]))
            if variant == "Tag-300":
                page.locator("#viewport").screenshot(path=str(OUT / f"{mode}-with-wire.png"))
                representative = {"hooksW12": "Hook-detail.png", "hooksW3": "Hook-W3.png", "hooksW4": "Hook-deck.png"}.get(mode)
                if representative:
                    page.screenshot(path=str(ROOT / representative))
            pairs = page.evaluate("hookPairs(hookView()).length")
            if pairs > 1:
                page.locator("#hookNext").click()
                assert "PAIR 2/" in page.locator("#badge").inner_text()
                assert page.evaluate("target.distanceTo(hookWindow(hookPairs(hookView())[1],hookView()).center) < 0.001")
            else:
                assert page.locator("#hookNext").is_disabled()
        page.get_by_role("button", name="Base · W1–3").click()
        assert page.evaluate("root.children.find(m=>m.name==='Base').material.clippingPlanes === null")
        assert page.evaluate("root.children.find(m=>m.name==='W1').visible")
        page.get_by_role("button", name="Deck · W4–5").click()
        assert page.evaluate("root.children.find(m=>m.name==='W4').visible")
        page.get_by_role("button", name="Full model").click()
        assert page.evaluate("root.children.find(m=>m.name==='Lid').visible")

    page.locator('[data-variant="Tag-300"]').click()
    page.set_viewport_size({"width": 390, "height": 844})
    page.get_by_role("button", name="W3 C-hooks").click()
    assert page.locator("#hookControls").is_visible()
    assert "1.85 mm flush uprights" in page.locator("#hookNote").inner_text()
    page.locator("#wiresToggle").click()
    page.screenshot(path=str(OUT / "mobile-W3-hooks-with-wire.png"), full_page=True)
    assert not errors, errors
    browser.close()

print("R09 offline viewer smoke check passed")
