"""Inspect downloaded community STEP without modifying its geometry.

Extracts vertex ranges (not curved-surface extrema) and cylindrical surfaces.
This is an evidence extractor, not a replacement STEP geometry kernel.
"""
import re, json
from pathlib import Path
import numpy as np

root=Path(__file__).parent
src=(root/'unofficial_Qorvo_DWM3001CDK_C2_v1.step').read_text()
entities={int(i):v for i,v in re.findall(r'#(\d+)=(.*?);',src,re.S)}
def refs(v): return [int(x) for x in re.findall(r'#(\d+)',v)]
def descendants(i):
    found=set(); stack=[i]
    while stack:
        n=stack.pop()
        if n in found: continue
        found.add(n); stack.extend(refs(entities[n]))
    return found
def point(i):
    return [float(x) for x in re.search(r',\(([^)]+)\)\)',entities[i]).group(1).split(',')]
def vertex_points(ids):
    return np.array([point(refs(entities[i])[0]) for i in ids if entities[i].startswith('VERTEX_POINT')])
def cylinders(ids):
    result=[]
    for i in ids:
        if not entities[i].startswith('CYLINDRICAL_SURFACE'): continue
        axis=entities[refs(entities[i])[0]]
        p,d,*_=refs(axis)
        result.append(dict(step_id=i,center=point(p),direction=point(d),radius=float(entities[i].rsplit(',',1)[-1].rstrip(')'))))
    return result
bodies=[]
for i,v in entities.items():
    if not v.startswith('MANIFOLD_SOLID_BREP'): continue
    ds=descendants(i); pts=vertex_points(ds)
    rec=dict(step_id=i,name=re.search(r"\('([^']*)'",v).group(1),vertex_bbox=[pts.min(0).tolist(),pts.max(0).tolist()],cylinders=cylinders(ds))
    bodies.append(rec)
    print(json.dumps(rec))
(root/'unofficial_step_geometry.json').write_text(json.dumps({'units':'mm','warning':'Community model, not Qorvo CAD. Vertex bounds omit curved extrema.','bodies':bodies},indent=2))

x0,y0=-16.5982235186972,31.658389416027
names=['main PCB','DWM3001C substrate','module shield','J2 insulator','J2 upper pin','J2 lower pin','ground test point base','ground test point loop','upper button body','lower button body','J20 upper USB','J9 lower USB','upper button actuator','lower button actuator','LED','LED','LED','LED','LED','LED']
for b,name in zip(bodies,names):
    lo,hi=b['vertex_bbox']
    b['inferred_feature']=name
    b['front_xy_vertex_bounds']=[[lo[0]-x0,y0-hi[1]],[hi[0]-x0,y0-lo[1]]]
    b['front_cylinders']=[dict(center=[c['center'][0]-x0,y0-c['center'][1],c['center'][2]],radius=c['radius'],direction=c['direction']) for c in b['cylinders']]
(root/'unofficial_step_geometry_front_coordinates.json').write_text(json.dumps(dict(units='mm',coordinate_frame='Front/component view, antenna up. Origin main PCB upper-left; +x right, +y down, +z towards viewer. z=0 underside of main PCB, top=1.68.',warning='Approximate community STEP, not original Qorvo CAD. Vertex ranges may omit curved extrema; use cylinder centers for circular buttons and holes.',bodies=bodies),indent=2))

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle,Circle
fig,ax=plt.subplots(figsize=(8,10))
x0,y0=-16.5982235186972,31.658389416027
for rec in bodies:
    lo,hi=np.array(rec['vertex_bbox'])
    x,y=lo[0]-x0,y0-hi[1]
    w,h=hi[0]-lo[0],hi[1]-lo[1]
    ax.add_patch(Rectangle((x,y),w,h,fill=True,alpha=.20,edgecolor='black',facecolor='lightblue'))
    ax.text(x+w/2,y+h/2,rec['name'],ha='center',va='center',fontsize=8)
    for c in rec['cylinders']:
        if abs(c['direction'][2])>.99:
            cx,cy,cz=c['center']
            ax.add_patch(Circle((cx-x0,y0-cy),c['radius'],fill=False,color='black'))
ax.set_xlim(-6,49);ax.set_ylim(59,-15);ax.set_aspect('equal');ax.grid(alpha=.3)
ax.set_xlabel('X from main PCB left edge, mm');ax.set_ylabel('Y from main PCB upper edge, mm')
ax.set_title('Downloaded community STEP: projected vertex ranges\nNot original Qorvo CAD; imperfect approximation')
fig.tight_layout();fig.savefig(root/'unofficial_step_body_map.png',dpi=150)
