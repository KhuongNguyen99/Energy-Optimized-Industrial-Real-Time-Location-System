from pathlib import Path
from playwright.sync_api import sync_playwright
root=Path(__file__).resolve().parents[1]
with sync_playwright() as p:
    b=p.chromium.launch(channel="chrome",headless=True)
    page=b.new_page(viewport={"width":1312,"height":955})
    errors=[]
    page.on('pageerror',lambda e:errors.append(str(e)))
    page.goto((root/'Review.html').as_uri())
    page.wait_for_timeout(300)
    assert not errors,errors
    for n in ('A','B','R03','test'):
        page.locator('[data-id="'+n+'"]').click()
        page.wait_for_timeout(180)
        assert page.locator('canvas').count()==1
        assert page.evaluate('group.children.length')>1
        page.screenshot(path=root/'work'/(n+'.png'),full_page=True)
        if n!='R03':
            page.locator('[data-pos="up"]').click()
            assert page.evaluate('cables[0].position.z')>2.6
        page.locator('[data-pos="off"]').click()
        assert not page.evaluate('cables[0].visible')
        page.locator('[data-pos="in"]').click()
    page.locator('[data-id="A"]').click()
    page.set_viewport_size({'width':390,'height':844})
    page.wait_for_timeout(150)
    assert page.evaluate('document.documentElement.scrollWidth')==390
    assert not errors,errors
    b.close()
    print("3D review passed")
