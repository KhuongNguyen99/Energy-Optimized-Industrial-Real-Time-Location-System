from playwright.sync_api import sync_playwright
from pathlib import Path
root=Path(__file__).resolve().parents[2]
with sync_playwright() as pw:
 b=pw.chromium.launch(channel='chrome',headless=True)
 p=b.new_page(viewport={'width':1366,'height':820},accept_downloads=True)
 errors=[]
 p.on('pageerror',lambda e:errors.append(str(e)))
 p.goto((root/'Preview.html').as_uri())
 p.wait_for_selector('canvas')
 def dl(id,filepath):
  with p.expect_download(timeout=8000) as take:p.locator('#'+id).click()
  d=take.value
  assert filepath.name==d.suggested_filename and filepath.read_bytes()==d.path().read_bytes()
  print('verified',filepath.name,flush=True)
 dl('coupon',root/'Print'/'Optional-fit-sample.stl')
 dl('sheet',root/'Assembly.pdf')
 for key in ['Tag-300','Anchor-800','Anchor-2200']:
  p.locator('[data-variant="'+key+'"]').click()
  dl('plate',root/'Print'/key/(key+'.3mf'))
  for mode in ['lid','internals','exploded','assembled']:
   p.locator('[data-mode="'+mode+'"]').click()
   assert p.locator('[data-mode="'+mode+'"]').get_attribute('aria-pressed')=='true'
   p.locator('#reset').click()
  p.screenshot(path=str(root/'source'/'viewer-test'/(key+'-final.png')))
 assert not errors,errors
 b.close()

