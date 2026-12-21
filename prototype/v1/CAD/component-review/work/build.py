"""Create the self-contained review, preserving original camera pixels without GPS or device metadata."""
from pathlib import Path
import base64, json, struct, hashlib
from urllib.parse import quote
from PIL import Image
import io
base=Path(__file__).resolve().parent.parent
work=base/'work'
def read(f):return (work/f).read_text('utf-8-sig')
def dumps(v):return json.dumps(v,separators=(',',':'),ensure_ascii=False)
def jpeg_private(f):
 raw=f.read_bytes()
 assert raw[:2]==b'\xff\xd8' and Image.open(f).getexif().get(274)==6
 # Exchange only the original EXIF header for a minimal orientation record.
 extra=bytes.fromhex('4578696600004d4d002a00000008000101120003000000010006000000000000')
 output=b'\xff\xd8\xff\xe1'+struct.pack('>H',len(extra)+2)+extra
 n=2
 while n<len(raw):
  assert raw[n]==255
  tag=raw[n+1]
  if tag==218:
   output+=raw[n:];break
  size=2+struct.unpack('>H',raw[n+2:n+4])[0]
  if tag not in (225,237,254):output+=raw[n:n+size]
  n+=size
 image=Image.open(io.BytesIO(output))
 assert list(image.getexif())==[274] and image.getexif()[274]==6 and image.size==(4000,2252)
 assert raw[n:]==output[-len(raw[n:]):]
 return base64.b64encode(output).decode('ascii')
photos=[None];manifest=[]
for part in '4c3d8b94 8c5d2a75 970ab97f 6eb366c5 511f9ae3 5d961e60 94aef560 887fb1b8 175300'.split():
 f=next((base/'inputs/photos').glob('*'+part+'*.jpg'));photos.append(jpeg_private(f))
 manifest.append({'photo':len(photos)-1,'file':f.name,'sha256':hashlib.sha256(f.read_bytes()).hexdigest()})
(base/'inputs/photos/manifest.json').write_text(json.dumps(manifest,indent=2))
meshes={};files={}
for k,pattern in [('uwb','qorvo/unofficial_Q*.step'),('black','adafruit/6091*.step'),('blue','adafruit/4410*.step')]:
 meshes[k]=[[m['pos'],m['tri']] for m in json.loads(read(k+'.json'))]
 files[k]=base64.b64encode(next((base/'inputs').glob(pattern)).read_bytes()).decode('ascii')
markup=read('layout.html').replace('__DATA__',read('data.js')).replace('__DRAW__',read('draw.js')+'\n'+read('viewer.js')).replace('__APP__',read('app.js')).replace('__FILES__',dumps(files)).replace('__MESH__',dumps(meshes)).replace('__PHOTOS__',dumps(photos))
out=base/'UWB-component-review.html'
out.write_text(markup,encoding='utf-8')
print(out.name,out.stat().st_size)

