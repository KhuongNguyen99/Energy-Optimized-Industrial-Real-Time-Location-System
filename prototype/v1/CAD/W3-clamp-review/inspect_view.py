from playwright.sync_api import sync_playwright
from pathlib import Path
with sync_playwright() as p:
    browser=p.chromium.launch(headless=True,channel='chrome')
    page=browser.new_page(viewport={'width':1240,'height':855})
    errors=[]
    page.on('pageerror',lambda e:errors.append(str(e)))
    page.goto(Path('Compare.html').resolve().as_uri())
    assert page.locator('canvas').count()==2,errors
    for key,file in [('detail','W3-comparison.png'),('assembly','W3-installed.png'),('plan','work/top.png'),('end','work/end.png')]:
        page.locator('[data-view="'+key+'"]').click()
        page.locator('#comparison').screenshot(path=file)
    page.locator('#wire').click()
    assert page.evaluate("views.every(v=>v.meshes.filter(m=>m.visible).length===1)")
    page.locator('[data-view="detail"]').click()
    page.locator('#comparison').screenshot(path='work/hide.png')
    page.locator('#wire').click()
    page.set_viewport_size({'width':390,'height':844})
    page.screenshot(path='work/mobile.png',full_page=True)
    assert page.evaluate("document.documentElement.scrollWidth<=window.innerWidth")
    assert not errors,errors
    browser.close()
    print('Pass')

