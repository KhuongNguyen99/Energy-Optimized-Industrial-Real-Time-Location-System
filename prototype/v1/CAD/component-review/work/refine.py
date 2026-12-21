from pathlib import Path
base=Path(__file__).parent
def edit(name,pairs):
 p=base/name; s=p.read_text(encoding='utf-8-sig')
 for a,b in pairs:
  assert a in s,a
  s=s.replace(a,b)
 p.write_text(s,encoding='utf-8')
edit('app.js',[("f.reset();","HTMLFormElement.prototype.reset.call(f);"),("const images=PHOTOS.map","const binary=b=>Uint8Array.from(atob(b),c=>c.charCodeAt(0));\nconst stepURLs=Object.fromEntries(Object.entries(FILES).map(([k,b])=>[k,URL.createObjectURL(new Blob([binary(b)],{type:'application/step'}))]));\nconst images=PHOTOS.map"),('FILES[k]+\'" download>Local STEP', 'stepURLs[k]+\'" download="\'+({uwb:"DWM3001CDK-C2-community",blue:"Adafruit-4410",black:"Adafruit-6091"}[k])+\'.step">Download STEP'),('let a=Math[trim?\'max\':\'min\'](W/w,H/h);a=Math.max(a,W/2252,H/4000);','let a=Math[trim?\'max\':\'min\'](W/w,H/h);'),('Math.max(W-2252*a,(W-w*a)/2-x*a)),top','Math.max(W-2252*a,(W-w*a)/2-x*a)),top'),('Object.assign(img.style,','if(2252*a<W)left=(W-2252*a)/2;if(4000*a<H)top=(H-4000*a)/2;Object.assign(img.style,')])
edit('build.py',[("files[k]=quote(next((base/'inputs').glob(pattern)).relative_to(base).as_posix())","files[k]=base64.b64encode(next((base/'inputs').glob(pattern)).read_bytes()).decode('ascii')")])
edit('draw.js',[
 ("T(x,blue?9.7:10.2,blue?'Micro-Lipo':'bq25185',blue?1.72:2.19","T(blue?x:x-1.1,blue?9.7:10.2,blue?'Micro-Lipo':'bq25185',blue?1.72:1.98"),
 ('x+2*s,y+2*s,x-20,y-20','x+3*s,y-.25*s,x-20,y-20'),
 ("hd(x+3.4*s,x+5.4*s,184,y+2.2*s,'2.0')","hd(x+3.4*s,x+5.4*s,87,y,'2.0')"),
 ("'transform=\"rotate(-90 180 164)\")'.slice(0,-1)","'transform=\"rotate(-90 180 164)\"'"),
 ("T(x+13.5*s,29,'10 mm clear on each side'","T(x+13.5*s,29,'Keep metal 10 mm away on each side'"),
 ("'S'+(i+1),1.53","'SW'+(i+1),1.44"),
 ("'≈8–9','end',amber","'≈8–9','end',amber")])
edit('layout.html',[('aspect-ratio:2.4','aspect-ratio:1.27'),('.group{display:grid;grid-template-columns:36% 1fr}.group .photo{aspect-ratio:auto;height:100%}', '.group{display:grid;grid-template-columns:1fr}.group .photo{aspect-ratio:1.28;height:auto}'),('2.57 mm per interval','2.57 mm per interval'),('No print clearance or recent form edits are included.','No fit allowance or form corrections are included.'),('.photo{overflow:hidden;position:relative;background:#172d31}', '.photo{overflow:hidden;position:relative;background:#e9edec}'),('.navhead{padding:0 11px;', '.navhead{padding:0 11px;')])
edit('data.js',[("part:'2 positions · 3 pins'","part:'2-way · 3 pin'"),("part:'4.2 V · 1 A marking'","part:'4.2 V · 1 A'"),(' solder pads rather than a matching battery socket.',' solder pads and no matching battery socket.'),('The tag’s battery plug may require an adapter.','The tag’s battery plug may require an adapter.'),("p2200:{nav:", "p2200:{nav:"),("[6,325,790,1580,1950","[6,325,760,1580,2180")])

