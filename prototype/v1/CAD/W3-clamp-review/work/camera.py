from playwright.sync_api import sync_playwright
from pathlib import Path
import math
with sync_playwright() as p:
 b=p.chromium.launch(channel="chrome",headless=True)
 page=b.new_page(viewport={'width':1400,'height':840},device_scale_factor=1)
 page.goto(Path('../enclosures-M3-R07/Preview.html').resolve().as_uri())
 page.locator('canvas').wait_for()
 for variant,x,v,z in [('Tag-300',40.6,30,9.8),('Anchor-800',40.6,26,10.4),('Anchor-2200',37.93,41.75,12.2)]:
  page.evaluate("""([k,x,v,z])=>{variant=k;mode='base';updateVariant();target.set(x,-v,z);az=-1.96;el=.78;radius=32;render()}""",[variant,x,v,z])
  page.locator('canvas').screenshot(path=f'work/{variant}.png')
 b.close()
