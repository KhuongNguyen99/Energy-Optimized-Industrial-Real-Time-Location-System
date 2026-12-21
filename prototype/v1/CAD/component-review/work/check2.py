from playwright.sync_api import sync_playwright
from pathlib import Path
photos=Path("inputs/photos").absolute()
with sync_playwright() as p:
 b=p.chromium.launch(channel="chrome",headless=True)
 page=b.new_page()
 page.goto(photos.as_uri()+'/')
 for name,start,x,y,w,h,s in [('detail','6eb366c',870,1580,710,1010,1.2),('one','175300',1100,2260,1030,780,1.1),('two','175300',1100,1230,970,777,1.15),('three','175300',1200,500,870,610,1.28),('back','4c3d8b',365,465,1660,2440,.45)]:
  f=next(photos.glob('*'+start+'*.jpg'))
  page.set_viewport_size(dict(width=int(w*s),height=int(h*s)))
  page.set_content(f'<body style="margin:0;overflow:hidden"><div style="transform-origin:0 0;transform:scale({s}) translate({-x}px,{-y}px);position:relative"><img style="position:absolute" src="{f.as_uri()}"><svg style="position:absolute;width:2252px;height:4000px">'+''.join(f'<path d="M{a} 0V4000 M0 {a}H2252" stroke="#37f5c3" stroke-opacity="0.4"/><text x="{a}" y="{y+21}" fill="#ff6" >{a}</text><text x="{x+4}" y="{a}" fill="#ff6" >{a}</text>' for a in range(0,4000,100))+'</svg></div></body>')
  page.screenshot(path='work/view-'+name+'.jpg',quality=93)
 b.close()


