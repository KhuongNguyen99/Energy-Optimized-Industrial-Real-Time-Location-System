from pathlib import Path
import re,math
for p in Path('work/slice').glob('*-stencil.stl.gcode'):
 paths=[]
 x=y=e=0
 for l in p.read_text().splitlines():
    if l.startswith(';TYPE:'):tp=l[6:]
    if l.startswith(';Z:'):z=float(l[3:])
    if l.startswith('G92 E'):e=float(l.split()[1][1:]);continue
    if not l.startswith('G1 '):continue
    vals={k:float(v) for k,v in re.findall(r'([XYE])([-.\d]+)',l.split(';')[0])}
    a=vals.get('X',x);b=vals.get('Y',y);f=vals.get('E',e)
    if f>e and 'ridge' in tp:paths.append((round(math.hypot(a-x,b-y),2),z,x,y,a,b))
    x,y,e=a,b,f
 print(p, sorted(paths,reverse=True)[:5],set(t[1] for t in paths))

