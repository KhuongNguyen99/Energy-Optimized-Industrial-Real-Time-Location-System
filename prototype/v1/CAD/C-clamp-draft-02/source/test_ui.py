from pathlib import Path
from playwright.sync_api import sync_playwright
root=Path(__file__).resolve().parents[1]; work=root/'work'
with sync_playwright() as runner:
    browser=runner.chromium.launch(channel='chrome',headless=True)
    page=browser.new_page(viewport={'width':1340,'height':932})
    errors=[]
    page.on('pageerror',lambda e:errors.append(str(e)))
    page.goto((root/'Review.html').as_uri())
    page.wait_for_timeout(280)
    assert not errors,errors
    def capture(s):
        page.wait_for_timeout(90)
        page.screenshot(path=work/(s+'.png'),full_page=True)
    capture('draft')
    page.locator('[data-set=ref]').click();capture('input')
    assert page.evaluate('parts.refs.visible && parts.refw.visible && !parts.news.visible')
    page.locator('[data-set=new]').click()
    page.locator('#toggle').click();capture('empty')
    assert page.evaluate('!parts.neww.visible')
    page.locator('#reset').click()
    page.locator('[data-t="0"]').click();capture('start')
    page.locator('[data-t="100"]').click()
    assert page.evaluate('Math.abs(parts.neww.position.z-.2)<1e-6')
    page.locator('#top').click();capture('diagonal')
    page.locator('#play').click()
    page.wait_for_function("t===3&&!running",timeout=12000)
    assert page.evaluate('parts.neww.visible && parts.neww.position.z===0 && parts.neww.rotation.z===0')
    page.locator('#reset').click()
    page.set_viewport_size({'width':390,'height':844})
    capture('mobile')
    assert page.evaluate('document.documentElement.scrollWidth')<=390
    assert all((root/q).exists() for q in page.locator('a').evaluate_all('(a)=>a.map(e=>e.getAttribute("href"))'))
    assert not errors,errors
    browser.close()
print("Reference and proposed solids, wire visibility, motion, downloads and mobile layout OK")
