import json, math
from pathlib import Path
from shapely.geometry import shape,Point,box,LineString
from shapely.ops import transform
from pyproj import Transformer
folder=Path(__file__).resolve().parent
root=folder.parent
tr=Transformer.from_crs("EPSG:4326","+proj=aeqd +lat_0=32.3215631970024 +lon_0=-97.2972790290025 +datum=WGS84 +units=m", always_xy=True)
def items(name):
 return [(transform(tr.transform,shape(x['geometry'])),x['properties']) for x in json.loads((folder/(name+'.geojson')).read_text())['features']]
parcels={pr['GIS'][-5:]:g for g,pr in items('jcad') if pr['GIS'] in ('126.0830.00200','126.0830.00250')}
buildings=sorted([g for g,pr in items('buildings') if parcels['00200'].contains(g.centroid)],key=lambda g:-g.area)
def lengths(g):
 coords=list(g.minimum_rotated_rectangle.exterior.coords)
 return sorted([math.dist(a,b) for a,b in zip(coords,coords[1:3])],reverse=True)
from reportlab.pdfgen.canvas import Canvas
from reportlab.lib.pagesizes import A3,landscape
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.colors import HexColor
from reportlab.lib.units import mm
from reportlab.lib.utils import simpleSplit
import ezdxf
from pypdf import PdfReader
for key,fn in [('reg','segoeui'),('bold','segoeuib'),('semi','seguisb'),('mono','consola')]:
 pdfmetrics.registerFont(TTFont(key,'C:/Windows/Fonts/'+fn+'.ttf'))
ink='#142C3C'; teal='#006D70'; line='#B4CAD0'; bg='#F2F7F7'; tint='#D6EFEC'; muted='#446273'; amber='#9D4E1B'; white='#FFFFFF'
file=root/'CR312B-site-reference.pdf'
c=Canvas(str(file),pagesize=landscape(A3))
c.setTitle('County Road 312B | Cleburne, TX | Exterior building reference')
def T(x,y,s,z=10,font='reg',col=ink,align='l'):
 c.setFillColor(HexColor(col));c.setFont(font,z)
 w=pdfmetrics.stringWidth(s,font,z)/mm
 xx={'l':x,'c':x-w/2,'r':x-w}[align]
 c.drawString(xx*mm,(297-y)*mm,s)
 
def box2(x,y,w,h,fill=None,stroke=None,lw=.5):
 c.setLineWidth(lw)
 if stroke: c.setStrokeColor(HexColor(stroke))
 if fill:c.setFillColor(HexColor(fill))
 c.rect(x*mm,(297-y-h)*mm,w*mm,h*mm,stroke=int(bool(stroke)),fill=int(bool(fill)))
def L(x1,y1,x2,y2,col=line,lw=.65):
 c.setStrokeColor(HexColor(col));c.setLineWidth(lw);c.line(x1*mm,(297-y1)*mm,x2*mm,(297-y2)*mm)
def txt(x,y,w,s,z=10.5,lead=5,col=muted):
 for a in simpleSplit(s,'reg',z,w*mm):
  T(x,y,a,z,'reg',col);y+=lead
 return y
def link(x,y,s,url,z=10):
 T(x,y,s,z,'semi',teal);w=pdfmetrics.stringWidth(s,'semi',z)/mm
 c.linkURL(url,(x*mm,(297-y-1)*mm,(x+w)*mm,(297-y+4)*mm),relative=0)
 L(x,y+1,x+w,y+1,teal,.45)
def header(n,title,sub):
 box2(0,0,420,3,teal)
 T(14,13,'CLEBURNE, TEXAS    /    COUNTY ROAD 312B                                      SITE REFERENCE     0'+str(n)+' / 02',10,'mono',teal)
 T(406,13,'4501  +  4505    /    FIELD VERIFICATION REQUIRED',10,'mono',amber,'r')
 T(14,26,title,23,'bold');T(14,34,sub,11.3,'reg',muted)
 L(14,278,406,278)
 T(14,285,'EXTERIOR ONLY    /    Distances are approximate. Verify walls, entrances and equipment on site before placing UWB anchors.',10,'semi',ink)
 T(406,285,'A3   /   PRINT AT 100%   /   0'+str(n),9,'mono',muted,'r')
def section(x,y,s):
 T(x,y,s,10,'bold',teal)
def north(x,y):
 T(x,y,'N',10,'bold',ink,'c')
 L(x,y+3,x,y+13,ink,1.2)
 L(x-1.8,y+7,x,y+3,ink,1.2);L(x+1.8,y+7,x,y+3,ink,1.2)
def bar(x,y,k,d):
 for a in range(2):
  box2(x+a*k*d/2,y,k*d/2,1.6,ink if a==0 else white,ink,.6)
 T(x,y-1.5,'0',8.3,'mono',ink);T(x+k*d,y-1.5,str(d)+' m',8.3,'mono',ink,'r')
def sym(x,y):
 L(x-2,y,x+2,y,amber,1.6);L(x,y-2,x,y+2,amber,1.6)
def panel(x,y,w,h,cx,cy,den,grid,labels=False,origin=False,full=False):
 k=1000/den
 def xy(p):
  return (x+w/2+(p[0]-cx)*k,y+h/2-(p[1]-cy)*k)
 box2(x,y,w,h,bg)
 c.saveState()
 clip=c.beginPath();clip.rect(x*mm,(297-y-h)*mm,w*mm,h*mm);c.clipPath(clip,stroke=0,fill=0)
 def path(g,fill,border,width):
  p=c.beginPath()
  for j,point in enumerate(g.exterior.coords):
   xx,yy=xy(point)
   (p.lineTo if j else p.moveTo)(xx*mm,(297-yy)*mm)
  p.close()
  c.setFillColor(HexColor(fill));c.setStrokeColor(HexColor(border));c.setLineWidth(width)
  c.drawPath(p,fill=1,stroke=1)
 path(parcels['00250'],'#E5EDEE','#A1B9BF',.8)
 path(parcels['00200'],white,muted,1.1)
 for i in range(-500,500,grid):
  u,v=xy((i,i));L(u,y,u,y+h,'#CADDDD',.32);L(x,v,x+w,v,'#CADDDD',.32)
 for j,b in enumerate(buildings,1):
  path(b,tint if j<5 else '#E6ECEE',teal if j<5 else '#748D98',1.15 if j<5 else .65)
 if labels:
  for j,b in enumerate(buildings[:4],1):
   u,v=xy(b.centroid.coords[0])
   if not (x<u<x+w and y<v<y+h): continue
   if j==4 and origin:v+=6
   if j==3:c.saveState();c.translate(u*mm,(297-v)*mm);c.rotate(25.2);T(0,298.25,'03',11,'bold',teal,'c');c.restoreState()
   else:T(u,v+1.5,'0'+str(j),11,'bold',teal,'c')
 if origin:sym(*xy((0,0)))
 c.restoreState();box2(x,y,w,h,None,line)
 return xy
def leader(start,end,label):
 u,v=start;ex,ey=end;L(u,v,ex-3,ey,muted,.7);L(ex-3,ey,ex+1,ey,muted,.7);T(ex+2.5,ey+1.3,label,9.6,'bold',ink)
jcad='https://johnsoncad.com/property-search/?parcel=126.0830.00'
gis='https://jcadgis.johnsoncad.com/arcgis/rest/services/Parcels/MapServer/2'
addr='https://services7.arcgis.com/gVohhGAlfFScDJGs/ArcGIS/rest/services/Site_Structure_Address_Points/FeatureServer/0'
ms='https://github.com/microsoft/GlobalMLBuildingFootprints'
header(1,'Building locations along County Road 312B','The public records place 4501 on this site. The building associated with 4505 still needs confirmation.')
xy=panel(14,43,173,226,-40,-22,1500,25,origin=True)
north(24,52);bar(23,259,2/3,50)
T(179,264,'1:1,500   /   25 m grid',9,'mono',muted,'r')
for i,b in enumerate(buildings[:4],1):
 pt=list(b.centroid.coords[0]);pt[1]+=3 if i==4 else 0
 leader(xy(pt),[(139,235),(148,87),(70,85),(144,146)][i-1],['01  South','02  North','03  West','04  Center'][i-1])
T(26,134,'00250',10,'mono',muted)
T(146,178,'00250',10,'mono',muted)
T(114,197,'00200',9,'mono',muted)
section(200,48,'01    /    ADDRESS CHECK')
T(200,59,'4501 County Road 312B',15,'bold')
txt(200,66,111,'The Johnson County appraisal district lists the same address for both parcels. The commercial record gives 29,404 sq ft of heated building area across the property. It does not give room dimensions.',10.8,5.1)
link(200,93,'126.0830.00200  /  commercial',jcad+'200')
link(200,101,'126.0830.00250  /  land',jcad+'250')
mini=panel(317,55,89,64,-117,-67,7800,100,full=True)
T(317,125,'Both parcels   /   1:7,800',9,'mono',muted)
T(200,116,'4505 County Road 312B',15,'bold')
txt(200,123,110,'Jeevy lists this business address. The public address layer did not show a separate 4505 point. Confirm the shop number on site.',10.8,5.1)
link(200,144,'Jeevy Fabrication','https://www.jeevyfabrication.com/')
link(246,144,'Address point layer',addr)
L(200,152,406,152)
section(200,161,'02    /    FOUR LARGEST MAPPED OUTLINES')
for xx,lab in [(200,'REF'),(219,'LOCATION'),(266,'ENVELOPE  /  m'),(320,'ENVELOPE  /  ft'),(373,'AREA  /  m²')]:T(xx,171,lab,9,'mono',muted)
for i,g in enumerate(buildings[:4]):
 y=182+i*10;L(200,y-7,406,y-7)
 a,b=lengths(g)
 for xx,lab in [(200,'0'+str(i+1)),(219,['South','North','West','Center'][i]),(266,f'{a:.1f} x {b:.1f}'),(320,f'{a/0.3048:.0f} x {b/0.3048:.0f}'),(373,f'{g.area:,.0f}')]:T(xx,y,lab,11,'semi',teal if xx==200 else ink)
txt(200,222,203,'Envelope dimensions use the smallest rotated rectangle around each roof outline. Areas use the mapped polygons. Roof overhangs and imagery errors affect both measurements.',10.3,5)
box2(200,236,206,33,bg)
sym(207,244);T(213,245,'Local drawing origin',10.7,'bold')
T(399,245,'32.3215632 N   /   97.2972790 W',9,'mono',muted,'r')
txt(206,253,194,'The cross marks the published 4501 address point. CAD coordinates are meters east and north from this point. Use a measured floor reference for the actual UWB installation.',10.4,5)
c.showPage()
header(2,'Shop outlines for field measurements','All three views use the same scale. Mark door locations, internal walls and major obstructions during the site walk.')
section(14,46,'NORTH CLUSTER    /    02 + 03')
section(227,46,'SOUTH    /    01')
s=panel(14,51,205,138,-31,75,600,10,True)
north(23,60);bar(164,181,1000/600,20)
s=panel(227,51,179,138,-66,-131,600,10,True)
north(236,60);bar(356,181,1000/600,20)
section(14,201,'CENTER    /    04')
s=panel(14,206,94,63,-1,1,600,10,True,True)
north(22,224);bar(25,263,1000/600,10)
section(117,201,'READING THE DRAWINGS')
for i,(a,b,lab) in enumerate([(tint,teal,'Four largest mapped roofs'),('#E6ECEE','#748D98','Other detected roofs'),(white,muted,'Parcel 126.0830.00200'),('#E5EDEE','#A1B9BF','Parcel 126.0830.00250')]):
 y=211+i*8;box2(117,y-3.4,7,4,a,b,.75);T(127,y,lab,10.2,'reg',ink)
T(117,246,'1:600   /   10 m grid',10,'mono',teal)
txt(117,255,98,'Overlapping small outlines may reflect image segmentation. Confirm every footprint before tracing walls.',9.9,4.6)
section(227,201,'DRAWING SOURCES    /    CLICK TO OPEN')
link(227,211,'Microsoft Global ML Building Footprints',ms)
link(319,211,'CDLA Permissive 2.0','https://cdla.dev/permissive-2-0/')
T(227,218,'US tile 023112323   /   February 2026 release   /   Imagery dates vary.',9.4,'reg',muted)
link(227,227,'Johnson CAD parcel map',gis)
link(288,227,'North Central Texas address points',addr)
L(227,234,406,234)
section(227,242,'OBTAINING THE INTERIOR PLANS')
txt(227,250,174,'Request dimensioned improvement sketches from the appraisal district. Ask county Development Services for any permit drawings or site plans on file for both addresses and parcel IDs.',10,4.7)
link(227,268,'Appraisal district    (817) 648-3000','https://johnsoncad.com/contact-us/',9.6)
link(308,268,'Development Services    (817) 556-6380','https://www.johnsoncountytx.org/departments/development-services',9.6)
c.showPage();c.save()
assert len(PdfReader(str(file)).pages)==2
doc=ezdxf.new("R2010",units=6)
m=doc.modelspace()
for name,color in [('MAIN_ROOFS',4),('OTHER_ROOFS',8),('PARCEL_00200',5),('PARCEL_00250',9),('LABELS',7),('ADDRESS_POINT',30),('REFERENCE',7)]:
 doc.layers.add(name,color=color)
for pid,g in parcels.items():m.add_lwpolyline(list(g.exterior.coords)[:-1],close=True,dxfattribs={'layer':'PARCEL_'+pid})
for i,b in enumerate(buildings,1):
 m.add_lwpolyline(list(b.exterior.coords)[:-1],close=True,dxfattribs={'layer':'MAIN_ROOFS' if i<=4 else 'OTHER_ROOFS'})
 if i<=4:
  u,v=b.centroid.coords[0]
  m.add_text('0'+str(i),height=2.6,dxfattribs={'layer':'LABELS'}).set_placement((u,v+3 if i==4 else v),align=ezdxf.enums.TextEntityAlignment.MIDDLE_CENTER)
for a,b in [((-1.5,0),(1.5,0)),((0,-1.5),(0,1.5))]:m.add_line(a,b,dxfattribs={'layer':'ADDRESS_POINT'})
for i,txt in enumerate(['CR 312B  /  CLEBURNE, TX  /  EXTERIOR ESTIMATES','4501 address point = 0,0.  X east, Y north.  Units = meters.','4505 building assignment unconfirmed.  Verify on site.','Microsoft Global ML Building Footprints / CDLA Permissive 2.0','Johnson CAD parcels / NCT address point. See companion PDF.']):
 m.add_text(txt,height=2.9 if i==0 else 2,dxfattribs={'layer':'REFERENCE'}).set_placement((67,125-i*6))
doc.set_modelspace_vport(height=385,center=(12,-25))
doc.saveas(root/'CR312B-footprints-meters.dxf')
chk=ezdxf.readfile(root/'CR312B-footprints-meters.dxf')
assert chk.units==6 and not chk.audit().errors and len(chk.modelspace().query('LWPOLYLINE'))==12
print('PDF and DXF checked.')

