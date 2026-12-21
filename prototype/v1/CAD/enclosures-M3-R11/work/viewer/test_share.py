from pathlib import Path
from playwright.sync_api import sync_playwright
from tempfile import TemporaryDirectory
from shutil import copyfile
import hashlib, sys
base=Path(__file__).resolve().parents[2]
work=Path(__file__).resolve().parent
share=base.parent/'UWB-R11-Share'/'UWB-Enclosures-R11.html'
if '--stage' in sys.argv:
    share=work/'UWB-Enclosures-R11.stage.html'

marks={'Tag-300':['Plug','Plug','BAT','GND'],'Anchor-800':['BATT','BATT','LOAD','LOAD'],
       'Anchor-2200':['B+','B−','OUT+','OUT−']}
def check_hardware(page):
    panel=page.locator('.case-hardware')
    assert panel.is_visible()
    assert panel.locator('strong').inner_text()=='M3 × 20 mm'
    details=panel.inner_text()
    for text in ('4 screws per case','hex socket head cap screws','4 plain M3 hex nuts','No washers'):
        assert text in details, details
    assert panel.evaluate('e=>e.scrollWidth<=e.clientWidth && e.getBoundingClientRect().right<=innerWidth')

def diagram(page,v):
    def pick(i):
        return page.locator(f'[data-line="W{i}"]')
    page.locator('#showCircuit').click()
    assert page.locator('#circuitPanel').is_visible() and not page.locator('canvas').is_visible()
    assert page.locator('#circuitDrawing').get_attribute('data-case')==v
    assert page.locator('#cellSize').text_content()==v.split('-')[1]+' mAh'
    assert page.locator('.part-name').all_text_contents()==['Battery','Charger','UWB board','On/off switch']
    assert 'main board' not in page.locator('body').inner_text().lower()
    assert page.locator('#circuitLines > g').count()==5
    assert page.locator('#circuitLines .port').count()==10
    assert page.locator('[data-part="charger"] .board-marks text').all_text_contents()==marks[v]
    assert not page.locator('#chargerModel').is_visible()
    assert not page.locator('.board-marks').first.is_visible()
    page.screenshot(path=str(work/('circuit-'+v+'.png')))
    page.locator('#boardLabels').check()
    assert page.locator('#chargerModel').is_visible()
    assert page.locator('.board-marks').first.is_visible()
    page.locator('#boardLabels').uncheck()
    for i,pair in enumerate([('Battery','Charger'),('Battery','Charger'),('Charger','On/off switch'),
                             ('UWB board','On/off switch'),('Charger','UWB board')],1):
        pick(i).locator('text').click()
        assert page.locator('.part.linked .part-name').all_text_contents()==list(pair)
        assert pick(i).get_attribute('aria-pressed')=='true'
        assert page.locator('#wires .wire.active').get_attribute('data-wire')==f'W{i}'
        assert f'W{i}' in page.locator('#wireTitle').inner_text()
        if i>3: assert 'UWB board' in page.locator('#wireTitle').inner_text()
        if v=='Anchor-2200' and i<=2:
            assert 'Cut adapter wire only' in page.locator('#wireDetail').inner_text()
        page.locator(f'#wires [data-wire="W{i}"]').click()
        assert pick(i).get_attribute('aria-pressed')=='false'
    pick(4).focus()
    page.keyboard.press("Enter")
    page.locator('#findIn3D').click()
    assert page.locator('canvas').is_visible() and not page.locator('#circuitPanel').is_visible()
    assert page.locator('[data-mode="wiring"]').get_attribute('aria-pressed')=='true'
    assert page.locator('#wires .wire.active').get_attribute('data-wire')=='W4'
    page.locator('#showCircuit').click()
    assert pick(4).get_attribute('aria-pressed')=='true'
    page.locator('#showModel').click()
    page.locator('[data-mode="exploded"]').click()
    print('Diagram and 3D wire selection OK',v,flush=True)
with sync_playwright() as pw, TemporaryDirectory() as tmp:
    browser=pw.chromium.launch(headless=True,channel="chrome")
    sources=(share,) if '--stage' in sys.argv else (base/'work'/'Model-source.html',share)
    for source in sources:
        copied=Path(tmp)/source.name
        copyfile(source,copied)
        assert list(Path(tmp).iterdir())==[copied]
        ctx=browser.new_context(offline=True,viewport={"width":1440,"height":900})
        page=ctx.new_page()
        page.set_default_timeout(5000)
        requests=[]
        errors=[]
        page.on("request",lambda r: requests.append(r.url))
        page.on("pageerror",lambda e:errors.append(str(e)))
        page.goto(copied.as_uri())
        page.locator("#loading").wait_for(state="detached",timeout=10000)
        page.locator("canvas").wait_for()
        page.locator("button[data-variant]").first.wait_for()
        print(source.name,page.locator("a[href]").count(),"external file links",flush=True)
        if source==share:
            assert page.locator("a[href],script[src],iframe,link[href],img[src]").count()==0
        for v in ("Tag-300","Anchor-800","Anchor-2200"):
            page.locator('[data-variant="'+v+'"]').click()
            page.locator('[data-mode="exploded"]').click()
            check_hardware(page)
            assert page.locator("#wires .wire").count()==5
            expected=22 if source==share else 20
            assert page.evaluate("MODELS["+repr(v)+"].meshes.length")==expected
            if expected==22:
                assert page.evaluate("MODELS["+repr(v)+"].meshes.slice(-2).map(m=>m.name)")==['Upper','Keeper']
            if source==share:
                page.screenshot(path=str(work/('share-'+v+'.png')))
                modes=['wiring','base','deck','deckUnderside','assembled','underside','lid','exploded']
                assert page.locator('[data-mode]').evaluate_all("nodes=>nodes.map(n=>n.dataset.mode)")==modes
                assert page.locator('[data-mode="deck"]').inner_text()=='Deck · W4–5'
                assert page.locator('[data-mode="deckUnderside"]').inner_text()=='Deck underside'
                assert page.locator('#hookControls,#hookPrev,#hookNext,#hookNote').count()==0
                assert 'hook' not in page.locator('aside').inner_text().lower()
                for view in modes:
                    page.locator('[data-mode="'+view+'"]').click()
                    assert page.locator('[data-mode="'+view+'"]').get_attribute('aria-pressed')=='true'
                    assert page.locator('#badge').inner_text().upper()==page.locator('[data-mode="'+view+'"]').inner_text().upper()
                    if view=='deckUnderside':
                        page.screenshot(path=str(work/('deck-underside-'+v+'.png')))
                    if view=='deck':
                        page.screenshot(path=str(work/('deck-wires-'+v+'.png')))
                page.locator("#wiresToggle").click()
                assert page.locator("#wiresToggle").get_attribute('aria-pressed')=="false"
                page.locator("#wiresToggle").click()
                assert page.locator("#wiresToggle").get_attribute('aria-pressed')=="true"
                page.locator('[data-wire="W3"]').click()
                assert 'W3' in page.locator('#wireDetail').inner_text()
                page.locator('[data-wire="W3"]').click()
                for key in ('zoomIn','zoomOut','reset'):page.locator('#'+key).click()
                diagram(page,v)
            print('OK',v,flush=True)
        if source==share:
            page.set_viewport_size({'width':390,'height':844})
            page.locator('[data-mode="deck"]').click()
            assert page.locator('[data-mode]').count()==8
            assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
            page.screenshot(path=str(work/'share-mobile.png'),full_page=True)
            page.locator('#showCircuit').click()
            for v in marks:
                page.locator('[data-variant="'+v+'"]').click()
                assert page.locator('#circuitPanel').is_visible()
                assert page.locator('#circuitDrawing').get_attribute('data-case')==v
                assert page.locator('.part.linked').count()==0
            page.locator('#boardLabels').check()
            page.locator('[data-line="W5"] text').click()
            page.screenshot(path=str(work/'circuit-mobile.png'),full_page=True)
            for width,height in [(320,700),(390,844),(768,1024),(901,700),(1024,768),(1366,768)]:
                page.set_viewport_size(dict(width=width,height=height))
                check_hardware(page)
                assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
                assert page.locator('#circuitPanel').evaluate('p=>p.scrollWidth<=p.clientWidth')
                assert page.locator('#circuitDrawing').evaluate('''svg=>{
                    const r=svg.getBoundingClientRect()
                    return [...svg.querySelectorAll('text')].every(t=>{
                        const b=t.getBoundingClientRect()
                        return b.left>=r.left && b.right<=r.right && b.top>=r.top && b.bottom<=r.bottom
                    })
                }''')
            page.locator('[data-mode="deck"]').click()
            assert page.locator('canvas').is_visible() and not page.locator('#circuitPanel').is_visible()
        assert requests==[copied.as_uri()] and not errors,(requests,errors)
        print('Only the local HTML requested and no page errors.',flush=True)
        ctx.close()
        copied.unlink()
    browser.close()
print('Validated',hashlib.sha256(share.read_bytes()).hexdigest())

