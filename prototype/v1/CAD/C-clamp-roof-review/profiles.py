"""Extract comparable sections from the real review meshes."""
from pathlib import Path
import json
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Circle
from matplotlib.lines import Line2D
from shapely.geometry import LineString,box
from shapely.ops import polygonize
import numpy as np, trimesh
root=Path(__file__).resolve().parent
def section(tag):
    m=trimesh.load_mesh(root/'work'/(tag+'.stl'))
    e=trimesh.intersections.mesh_plane(m,[1,0,0],[-4.,0,0])
    p=np.stack((-e[:,:,1],e[:,:,2]),axis=-1).round(5)
    region=max(polygonize(LineString(row) for row in p),key=lambda a:a.area)
    assert abs(region.intersection(LineString([(1.9,0),(5.1,0)])).length-3)<.002
    return region.intersection(box(-6,-1.92,6,4.0))
ink='#142f41'; muted='#4e6878';teal='#007b71'; blue='#265e75';gray='#4f6b7a'
fig=plt.figure(figsize=(14,5.15),dpi=128,facecolor='#fbfcfc')
def text(x,y,t,size,color=ink,bold=False,ha='left'):
    fig.text(x,y,t,ha=ha,va='center',size=size,weight='bold' if bold else 'normal',color=color)
def rule(y):
    fig.add_artist(Line2D([.036,.964],[y,y],lw=1,color='#ccdcdf',transform=fig.transFigure))
text(.036,.905,'Battery clamp roof',22,bold=True)
text(.964,.893,'W1 / W2    •    2.00 mm pitch    •    Same scale',11,muted,ha='right')
rule(.818)
for n,(tag,title,note) in enumerate([('R06','Current','A step interrupts the curve.'),('A','Round shoulder','One curve meets the support.'),('B','Soft bevel','A shallow slope joins two rounded edges.')]):
    x=.036+.314*n
    text(x,.735,tag+'   /   '+title,14,ink if n==0 else teal,bold=True)
    text(x,.655,note,10.25,muted)
    ax=fig.add_axes([x,.179,.298,.425])
    ax.axis('off'); ax.set_aspect('equal')
    shape=section(tag)
    ax.fill(*shape.exterior.xy,fc=gray if not n else blue,ec=ink,lw=.95)
    for v,k,c in [(-1,'W1','#de5141'),(1,'W2','#242f3a')]:
        ax.add_patch(Circle((v,0),.70,fc=c,ec='white',lw=1.35))
        ax.text(v,0,k,color='white',size=8.5,weight='bold',ha='center',va='center')
    for j in (2.025,5.025):
        ax.plot([j,j],[-.16,.16],color='#ffad91',lw=1.8)
    ax.plot([2.025,5.025],[0,0],color='#ffad91',lw=2.4)
    ax.text(3.525,-.47,'3.00 mm',ha='center',va='center',weight='bold',color='white',size=10.5)
    ax.set(xlim=(-5.15,5.15),ylim=(-2.,3.44))
rule(.142)
text(.036,.066,'Fixed dimensions',10.8,teal,True)
text(.203,.066,'3.00 mm joint   /   1.40 mm wire diameter   /   5.00 mm gap between hooks',10.5,muted)
text(.964,.066,'DESIGN REVIEW',9.8,teal,True,ha='right')
fig.savefig(root/'Roof-comparison.png')

