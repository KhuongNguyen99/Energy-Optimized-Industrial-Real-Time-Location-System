import xml.etree.ElementTree as ET, math,json
from pathlib import Path
import cadquery as cq
root=Path('component-review/inputs/adafruit')
out=[]
for name in ['Adafruit USB C microlipo charger.brd','Adafruit bq25185 Breakout rev B1.brd']:
 tree=ET.parse(root/name)
 packs={(l.get('name'),p.get('name')):p for l in tree.findall('.//library') for p in l.findall('./packages/package')}
 nets={(c.get('element'),c.get('pad')):s.get('name') for s in tree.findall('.//signals/signal') for c in s.findall('contactref')}
 print('\nFILE',name)
 for el in tree.findall('.//elements/element'):
  if el.get('name') not in ['CN2','JP4','VBAT','VSYS','JP1']:continue
  ex,ey=float(el.get('x')),float(el.get('y'));a=math.radians(float(el.get('rot','R0').replace('R','')))
  print('element',el.attrib)
  pack=packs[(el.get('library'),el.get('package'))]
  for p in list(pack):
   if p.tag not in ['smd','pad']: continue
   x,y=float(p.get('x')),float(p.get('y'));wx=ex+x*math.cos(a)-y*math.sin(a);wy=ey+x*math.sin(a)+y*math.cos(a)
   print(p.tag,p.attrib, 'world',round(wx,5),round(wy,5),'net',nets.get((el.get('name'),p.get('name'))))
for p in root.glob('*.step'):
 print('\nSTEP',p.name)
 for i,s in enumerate(cq.importers.importStep(str(p)).solids().vals()):
  b=s.BoundingBox()
  print(i,'bbox',*[round(t,4) for t in (b.xmin,b.ymin,b.zmin,b.xmax,b.ymax,b.zmax)], 'vol',round(s.Volume(),4))
