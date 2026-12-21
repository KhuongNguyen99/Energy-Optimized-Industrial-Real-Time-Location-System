"""Face-on print proof. White geometry from Studio's exported meshes, black from layer one paths."""
from verify import *
from PIL import Image,ImageDraw,ImageFont,ImageFilter
from math import sqrt
job=next(iter(jobs))
items=read3mf(out/(job+'.3mf'),jobs[job])
with zipfile.ZipFile(here/job/'sliced.3mf') as z:
 paths=toolpaths(z.read('Metadata/plate_1.gcode').decode(),items)
S=3
W,H=1560,890
bg='#e4eaf0'
img=Image.new('RGB',(W*S,H*S),bg)
d=ImageDraw.Draw(img)
def text(x,y,s,sz,color='#182D42',bold=False,anchor='lm'):
 font=ImageFont.truetype('C:/Windows/Fonts/'+('segoeuib.ttf' if bold else 'segoeui.ttf'),sz*S)
 d.text((x*S,y*S),s,font=font,fill=color,anchor=anchor)
text(60,51,'R11   /   UWB ENCLOSURES',17,'#375671',True)
text(60,102,'White lids with black markings',40,bold=True)
text(1500,100,'H2D    /    Exterior view',22,'#395570',False,'rm')
d.line((60*S,151*S,1500*S,151*S),fill='#b5c3ce',width=S)
scale=6.7
for i,(info,volumes) in enumerate(items):
 mesh=volumes[0]
 wid,ht,dep=mesh.extents
 cx=285+495*i
 cy=474
 x0,y0=cx-wid*scale/2,cy-ht*scale/2
 def xy(pt):return round((x0+pt[0]*scale)*S),round((y0+pt[1]*scale)*S)
 shadow=Image.new('L',img.size)
 dark=ImageDraw.Draw(shadow)
 dark.rounded_rectangle(((x0+2)*S,(y0+10)*S,(x0+wid*scale+2)*S,(y0+ht*scale+10)*S),radius=4.6*scale*S,fill=75)
 shadow=shadow.filter(ImageFilter.GaussianBlur(11*S))
 img.paste('#1D3448',(0,0,*img.size),shadow)
 tri=mesh.triangles
 norms=mesh.face_normals
 # Only faces visible from the lid exterior. Draw the deeper faces first.
 d.rounded_rectangle((xy((0,0)),xy((wid,ht))),radius=round(4.6*scale*S),fill='#74869a',outline='#acb7c3',width=1*S)
 for j in np.argsort(-tri[:,:,2].mean(axis=1)):
  a=tri[j]
  n=norms[j]
  if n[2]>-0.0001: continue
  z=a[:,2].mean()
  if z<.0001:
   color='#fdfdfd'
  elif z>1:
   color='#b8c4cf'
  else:
   lum=int(np.clip(204 + 65*n.dot(np.array([-.5,-.63,-.15])),145,246))
   color=(lum,lum+3,lum+7)
  d.polygon([xy(v) for v in a],fill=color)
 for left,right,w in paths[(i,1)]:
  x,y=xy(left);a,b=xy(right);q=w*scale*S
  color='#101419'
  d.line((x,y,a,b),width=round(q),fill=color)
  r=q/2
  for u,v in ((x,y),(a,b)):d.ellipse((u-r,v-r,u+r,v+r),fill=color)
 text(cx,800,names[i],26,bold=True,anchor='mm')
 text(cx,838,f'{wid:.1f} × {ht:.1f} mm',19,'#3d576c',anchor='mm')
img.resize((W,H),Image.Resampling.LANCZOS).save(out/'R11-H2D-Preview.png')
