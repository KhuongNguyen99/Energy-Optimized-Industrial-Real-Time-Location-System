"""Generate the dimensioned comparison from installed STL sections, not a sketch."""
from pathlib import Path
import numpy as np
from shapely.geometry import box, LineString
from shapely.ops import polygonize
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, FancyArrowPatch, Circle

root=Path(__file__).resolve().parents[1]
ink='#102e42'
muted='#456277'
teal='#00746f'
edge='#005b58'
orange='#d05c17'
case='#466173'
light='#eaf1f3'
steel='#ccdae3'
fig=plt.figure(figsize=(14,8.0),dpi=150,facecolor='white')
def txt(x,y,s,size=12,color=ink,bold=False,**kw):
    fig.text(x/1400,1-y/800,s,fontsize=size,color=color,weight='bold' if bold else 'normal',
             ha='left',va='center',**kw)
def panel(x,y,w,h,limits):
    ax=fig.add_axes([x/1400,(800-y-h)/800,w/1400,h/800],facecolor=light)
    a,b,c,d=limits
    ax.set_xlim(a,c)
    ax.set_ylim(d,b)
    ax.set_aspect('equal',adjustable='datalim')
    ax.set_xticks([])
    ax.set_yticks([])
    for sp in ax.spines.values(): sp.set_visible(False)
    return ax

def section(rev,name,z):
    p=root.parent/('enclosures-M3-'+rev)/'source'/'scene'/'Anchor-2200'/(name+'.stl')
    triangles=np.fromfile(p,dtype=[('n','<f4',3),('tri','<f4',(3,3)),('attr','<u2')],offset=84)['tri'].astype(float)
    triangles[:,:,1]*=-1
    mask=(triangles[:,:,2].min(1)<z)&(triangles[:,:,2].max(1)>z)
    lines=[]
    for tri in triangles[mask]:
        points=[]
        for i in range(3):
            a,b=tri[i-1],tri[i]
            if (a[2]<z)!=(b[2]<z):
                t=(z-a[2])/(b[2]-a[2])
                points.append(tuple(np.round(a[:2]+t*(b-a)[:2],6)))
        if len(points)==2 and points[0]!=points[1]: lines.append(LineString(points))
    polygons=list(polygonize(lines))
    assert polygons,(rev,name)
    # Include material regions only. These local components have no through holes.
    return [p for p in polygons if p.area>.01 and not any(q.exterior.contains(p) or
             any(p.exterior.equals(r) for r in q.interiors) for q in polygons if q is not p)]

def fill(ax,s,c,ec=None,dy=0,lw=1):
    if s.is_empty:return
    if s.geom_type!='Polygon':
        for part in s.geoms:fill(ax,part,c,ec,dy,lw)
        return
    for loop,col in [(s.exterior,c)]+[(ring,light) for ring in s.interiors]:
        x,y=np.array(loop.coords).T
        ax.fill(x,y+dy,color=col,edgecolor=ec or col,linewidth=lw,joinstyle='round')

def line(ax,a,b,c=ink,lw=1.2,style='-'):
    ax.plot([a[0],b[0]],[a[1],b[1]],color=c,lw=lw,ls=style)
def label(ax,x,y,s,color=ink,size=12,bold=True):
    ax.text(x,y,s,ha='center',va='center',fontsize=size,color=color,weight='bold' if bold else 'normal')
def arrow(ax,xy,xy2,c):
    ax.add_patch(FancyArrowPatch(xy,xy2,arrowstyle='-|>',color=c,mutation_scale=15,linewidth=1.8))

def draw(ax,rev,travel=0,main=False):
    base=section(rev,'Base',4.411)
    board=section(rev,'Charger',4.411)
    parts=section(rev,'Ports',6.251)
    assert len(board)==1 and len(parts)==2
    socket=max(parts,key=lambda p:p.bounds[3])
    front=board[0].bounds[3]+travel
    for p in base:
        fill(ax,p,case)
        if rev=='R12':
            for zone in [box(35.1,61.,38.25,65.),box(48.65,61.,51.9,65.),box(41.7,44.,45.2,45.8)]:
                fill(ax,p.intersection(zone),orange)
    if rev=='R11':
        for xx in [36.7,50.2]:line(ax,(xx,64.7),(xx,68.3),'#acbabf',1,'--')
    fill(ax,board[0],teal,edge,travel,.9)
    for p in parts:fill(ax,p,steel if p==socket else ink,muted if p==socket else ink,travel,.85)
    label(ax,43.45,front-2.83,'USB-C',ink,11)
    if main:
        label(ax,43.45,47.6,'V1008','white',14)
        label(ax,43.45,53.,'IC','white',11)
        for a,b in [(36.7,50.2)]:
            line(ax,(a,50.1),(b,50.1),'white',1)
            for x in [a,b]:line(ax,(x,49.78),(x,50.42),'white',1)
        label(ax,43.45,49.18,'13.5 mm','white',10)
        for i,(x,v,x2,v2) in enumerate([(43.45,44.85,39.6,43.8),(35.9,54.,32.5,54.),(37.3,64.3,34.7,68.6)],1):
            line(ax,(x,v),(x2,v2),ink,1.5)
            ax.add_patch(Circle((x2,v2),.83,fc=ink))
            label(ax,x2,v2,str(i),'white',10)
        arrow(ax,(43.45,65.55),(43.45,68.18),orange)
        label(ax,43.45,69.0,'Cable pull',orange,10)
    elif rev=='R11':
        for x in [37.82,49.08]:
            arrow(ax,(x,62.7),(x,66.9),'white')
    else:
        for x in [37.45,49.45]:
            arrow(ax,(x,61.25),(x,63.73),'white')
        line(ax,(38.2,66.37),(48.7,66.37),ink,1)
        for xx in [38.15,48.75]:line(ax,(xx,66.10),(xx,66.64),ink,1)
        label(ax,43.45,67.08,'10.60 mm between stops',ink,10)

txt(46,37,'UWB    /    ANCHOR 2200                                     BASE     R12',11,teal,True)
txt(45,86,'Charger retention at the USB-C port',25,ink,True)
txt(45,128,'Section through the PCB at Z = 4.41 mm. The socket and chip are projected from above. The keeper is hidden.',12,muted)
ax=panel(46,168,535,538,(29.7,42.,57.4,69.85))
draw(ax,'R12',0,True)
txt(48,738,'1   Rear stop            2   Side guide            3   Front stops',12,ink,True)
txt(48,771,'Installed position. The existing keeper limits lift to 0.43 mm.',10.7,muted)
txt(630,184,'R11     The PCB can pass through the opening',16,ink,True)
draw(panel(630,213,720,196,(27.6,61.5,59.3,70.13)),'R11',3.05)
txt(630,436,'The 15 mm opening clears the full width of the 13.5 mm board.',11.5,muted)
txt(630,493,'R12     Both corners meet the stops',16,ink,True)
draw(panel(630,520,720,196,(27.6,59.81,59.3,68.44)),'R12',.30)
txt(630,740,'After 0.30 mm of travel, the PCB rests against the two orange shoulders.',11.2,muted)
txt(630,770,'The 8.94 mm socket clears both stops. Dimensions are nominal.',11.2,muted)
fig.savefig(root/'Anchor-2200-R12.png',dpi=150)
plt.close(fig)
