"""Generate two dimensionally scaled cross sections from the sliced part's STL and plot G-code centers."""
from pathlib import Path
import json
import numpy as np
import trimesh
from shapely.geometry import LineString,box
from shapely.ops import polygonize
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Circle,Rectangle
from matplotlib.lines import Line2D
root=Path(__file__).resolve().parents[1]
kit='Tag-300'
data=json.loads((root/'source'/'scene'/kit/'layout.json').read_text())
mesh=trimesh.load_mesh(root/'Print'/kit/'Deck.stl')
hooks=[s for s in data['retainers'] if s['wire']=='W4'][:2]
cuts=json.loads((root/'checks/slice-check.json').read_text())['files'][kit+'/Deck.stl']['sections']
result=json.loads((root/'checks/hook-check.json').read_text())
w=result['assemblies'][kit]['hooks'][0]['sizes_mm'][0]
w0=result['draft_width_mm'][0]
ink='#142e40'; jade='#057f77';blue='#155264';gray='#536e7c';paper='#ffffff';amber='#ffc968'
fig=plt.figure(figsize=(13,6.55),dpi=140,facecolor=paper)
def txt(x,y,label,sz,col=ink,weight='normal',ha='left'):
    fig.text(x,y,label,ha=ha,va='center',size=sz,color=col,weight=weight)
def line(y):fig.add_artist(Line2D([.036,.964],[y,y],transform=fig.transFigure,lw=1,color='#c6dadb'))
txt(.036,.935,'UWB    /    R04     •     FDM   0.4 mm',10,jade,'bold')
txt(.964,.935,'TAG 300    /    W4     •     SECTION THROUGH EACH HOOK',9,gray,'bold','right')
txt(.036,.856,'Alternating C-clamps',23,ink,'bold')
txt(.964,.849,'Two sections along the same wire  ·  dimensions in mm',11,gray,ha='right')
line(.794)
for n,h in enumerate(hooks):
    dx=.036+.48*n
    txt(dx,.74,('01     Opens left','02     Opens right')[n],13,jade,'bold')
    txt(dx+.446,.74,'%.1f mm long'%h['length'],10,gray,ha='right')
    ax=fig.add_axes([dx,.231,.446,.462]);ax.set_aspect('equal');ax.axis('off')
    edges=trimesh.intersections.mesh_plane(mesh,[1,0,0],[h['x']-data['left'],0,0])
    segs=np.stack((data['end']-h['v']-edges[:,:,1],edges[:,:,2]-1.8),axis=-1).round(5)
    polys=[p.intersection(box(-3.22,-1.8,3.22,2.6)) for p in polygonize([LineString(e) for e in segs])]
    poly=max(polys,key=lambda x:x.area);assert poly.area>8
    ax.fill(*poly.exterior.xy,color=blue,zorder=1)
    for r in cuts[n]['section']:
        z=r['layer_z']-1.8-.075
        for x in r['centers_mm']:ax.scatter([h['root']*x],[z],s=8,fc=amber,edgecolors='none',zorder=4)
    ax.add_patch(Rectangle((-3.22,2.2),6.44,.30,fc='#dde9e9'))
    ax.text(0,2.35,'PCB underside',va='center',ha='center',size=8.5,color=gray)
    ax.add_patch(Circle((0,0),.70,fc='#df5241',ec='#bd392e',lw=1.05,zorder=2))
    ax.text(0,0,'Ø1.40',ha='center',va='center',size=10,color='white',weight='bold')
    s=h['root']
    ax.text(-s*2,.64,'Entry',va='center',ha='center',size=10,weight='bold',color=jade)
    ax.annotate('',xy=(-s*.93,.31),xytext=(-s*2.65,.31),arrowprops=dict(arrowstyle='-|>',lw=1.6,color=jade))
    ax.text(s*1.99,1.47,'0.325 gap',ha='center',va='center',size=9,color=ink)
    ax.plot(np.array([.12,.57,1.88])*s,[1.875,1.875,1.875],lw=.85,color=gray)
    ax.plot([1.85*s,1.85*s],[1.875,2.2],lw=.95,color=gray,marker='_',ms=6)
    ax.plot([1.85*s,1.85*s],[1.71,1.84],lw=.8,color=gray)
    ax.text(0,-1.40,'Groove depth   0.94',size=9.5,ha='center',va='center',color='white')
    ax.set(xlim=(-3.22,3.22),ylim=(-1.81,2.51))
line(.202)
txt(.036,.15,'Wider hook roots',11,ink,'bold')
txt(.036,.093,'%.2f → %.2f mm at the first layer center'%(w0,w),10,gray)
txt(.392,.15,'12 layers above the deck',11,ink,'bold')
txt(.392,.093,'Gold dots mark toolpath centers.',10,gray)
txt(.703,.15,'0.15 mm layers',11,ink,'bold')
txt(.703,.093,'Test with a loose wire before assembly.',10,gray)
fig.savefig(root/'Hook-sections.png',facecolor=paper)

