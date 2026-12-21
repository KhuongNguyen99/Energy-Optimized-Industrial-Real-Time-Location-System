from playwright.sync_api import sync_playwright
from pathlib import Path
import fitz,sys,math,json
base=Path(__file__).resolve().parent.parent
def writeview(page,title,selector=None):
 if selector:page.locator(selector).screenshot(path=str(base/'work'/(title+'.png')))
 else:page.screenshot(path=str(base/'work'/(title+'.png')))
with sync_playwright() as pw:
 br=pw.chromium.launch(headless=True,channel='chrome',args=['--disable-extensions'])
 p=br.new_page(viewport={'width':1440,'height':950},accept_downloads=True)
 p.set_default_timeout(4500)
 errors=[]
 p.on('pageerror',lambda e: (errors.append(str(e)),print('ERROR',str(e))))
 p.goto((base/'UWB-component-review.html').as_uri(),wait_until='load')
 p.evaluate("async()=>{await Promise.all(Array.from(document.images).filter(i=>i.src).map(i=>i.decode()))}")
 writeview(p,'overview')
 print('Board',p.locator('#facts').inner_text()[:200])
 pdf=base/'UWB-1-to-1-check.pdf'
 p.pdf(path=str(pdf),format='Letter',print_background=True,prefer_css_page_size=True,display_header_footer=False)
 doc=fitz.open(pdf); print('pages',len(doc))
 page=doc[0];page.get_pixmap(matrix=fitz.Matrix(1.25,1.25)).save(str(base/'work/print.png'))
 dims=[(d['rect'].width*25.4/72,d['rect'].height*25.4/72) for d in page.get_drawings()]
 for exp in [(100,0),(0,50),(43,54),(19.05,22.86),(31.75,25.4),(20,26),(25,35),(34,50),(8.8,3.9)]:
  a=min(dims,key=lambda z:math.dist(exp,z));print(exp,'->',tuple(round(x,4) for x in a));assert math.dist(exp,a)<.07
 assert len(doc)==1
 if len(sys.argv)>1:sys.exit(0)
 writeview(p,'bundles','#groups')
 writeview(p,'form','#form')
 for k in ['uwb','sw','blue','black','mini','p300','p800','p2200']:
  p.locator('[data-part="'+k+'"]').click()
  assert p.locator('#stage svg').count()==1
  writeview(p,k+'-drawing','#stage')
  if k in ['uwb','blue','black']:
   with p.expect_download() as dl:p.locator('#facts a[download]').click()
   source={'uwb':'qorvo/unofficial_Q*.step','black':'adafruit/6091*.step','blue':'adafruit/4410*.step'}[k]
   assert next((base/'inputs').glob(source)).read_bytes()==dl.value.path().read_bytes()
   p.locator('[data-mode=step]').click()
   p.wait_for_function('()=>document.querySelector("canvas").width>300')
   p.wait_for_timeout(180);writeview(p,k+'-3d','#stage')
   S=p.locator('#model').bounding_box()
   x,y=S['x']+S['width']/2,S['y']+S['height']/2
   first=p.evaluate('()=>document.querySelector("canvas").toDataURL().length')
   p.mouse.move(x,y);p.mouse.down();p.mouse.move(x+56,y-100,steps=6);p.mouse.up();p.wait_for_timeout(170)
   assert first!=p.evaluate('()=>document.querySelector("canvas").toDataURL().length')
   p.locator('#flat').click();p.wait_for_timeout(100)
   assert p.evaluate('''()=>{let c=document.querySelector('canvas'),ctx=c.getContext("2d");return ctx.getImageData(c.width/2, c.height/2, 1,1).data[3]>0}''')
   p.locator('#plus').click();p.locator('#resetView').click()
  p.locator('[data-mode=photos]').click()
  for i in range(p.evaluate('()=>info[current].photos.length')):
   p.evaluate('()=>document.querySelector("#imageBox img").decode()')
   assert p.evaluate('()=>document.querySelector("#imageBox img").naturalWidth===2252')
   writeview(p,k+'-photo'+str(i),'#stage')
   p.locator('#next').click()
  p.locator('#fullButton').click();assert p.locator('#modal').is_visible();p.locator('#close').click()
 p.locator('#overview').click(); assert p.locator('#modal').is_visible();p.keyboard.press('Escape')
 p.fill('[name=d0]','43.01');p.fill('[name=d13]','26.5');p.fill('#notes','Port access checked.')
 p.select_option('[name=sets]',index=1);p.select_option('#decision',index=1)
 with p.expect_download() as dl:p.locator('#download').click()
 text=dl.value.path().read_text(encoding='utf-8');print(text);assert '43.01' in text and '26.5' in text and 'I approve' in text
 p.reload();assert p.input_value('[name=d0]')=='43.01'
 p.on('dialog',lambda d:d.accept());p.locator('#reset').click();assert not p.input_value('[name=d0]')
 for width in [1280,1024,860,768,640,390,320]:
  p.set_viewport_size({'width':width,'height':910})
  p.evaluate('window.scrollTo(0,0)')
  for k in ['uwb','sw','blue','black','mini','p300','p800','p2200']:
   p.evaluate('k=>choose(k)',k)
   assert p.locator('#stage').bounding_box()['height']>265,(width,k)
   assert p.evaluate('()=>document.documentElement.scrollWidth<=innerWidth+1'),(width,k)
   if width in [390,1024] and k=='uwb':writeview(p,'width'+str(width))
  if width==390:
   p.evaluate("()=>choose('blue','step')");p.wait_for_timeout(250);writeview(p,'mobile-model','.middle')
   p.evaluate("()=>choose('sw','photos')");p.wait_for_timeout(150);writeview(p,'mobile-photo','.middle')
  print('width',width,'ok')
 assert not errors,errors
 br.close()

