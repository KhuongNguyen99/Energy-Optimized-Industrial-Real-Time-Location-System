"""R11 location drawing from installed coordinates, actual keeper sections and lower leads."""
import json
from pathlib import Path
import numpy as np
import trimesh
from shapely.ops import polygonize
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as p
from matplotlib.patches import FancyBboxPatch,Circle,Rectangle,Polygon
from original import KITS, REF, ROOT, switch_pos, L, T
from retention import LANDS, MINI
ink='#122d3c'; steel='#556d79'; teal='#087869'; light='#d9f1eb'; line='#c4d1d6'
fig=p.figure(figsize=(14,9.35),facecolor='#f8fafb')
def txt(x,y,s,size=12,c=ink,b=False,align='left'):
    fig.text(x,y,s,color=c,fontsize=size,weight='bold' if b else 'normal',ha=align,va='center')
def rect(a,x,y,X,Y,r,fc,ec,lw=.85,z=1):
    a.add_patch(FancyBboxPatch((x,y),X-x,Y-y,boxstyle='round,pad=0,rounding_size='+str(r),
                 fc=fc,ec=ec,lw=lw,zorder=z))
def disk(a,x,y,r,fc,ec,lw=.85,z=1):
    a.add_patch(Circle((x,y),r,fc=fc,ec=ec,lw=lw,zorder=z))
def label(a,x,v,s,sz,c=ink):a.text(x,v,s,ha='center',va='center',color=c,fontsize=sz,weight='bold',zorder=11)
def rule(y):fig.add_artist(p.Line2D([.04,.96],[y,y],color=line,lw=.9))
txt(.04,.955,'R11    /    DECK ASSEMBLY',10,teal,True)
txt(.04,.90,'How the lower deck holds the parts',22,ink,True)
txt(.04,.851,'Looking down through the deck, with the antenna end up. Green shows the stops. Wires are shown only below the deck.',11,steel)
rule(.818)
data=json.loads((ROOT/'checks/stop-check.json').read_text())
for i,k in enumerate(KITS):
    left=.039+i*.315
    mid=left+.145
    m=trimesh.load_mesh(REF/k.name/'Keeper.stl')
    cfg=json.loads((REF/k.name/'layout.json').read_text())
    z0=k.split
    name,cap=k.name.split('-')
    color='#c53039' if i==0 else '#1665bc'
    txt(mid,.78,name+'   /   '+cap+' mAh',13,color,True,'center')
    a=fig.add_axes([left,.246,.29,.508]);a.set_aspect('equal');a.set_xlim(-12,55);a.set_ylim(72,-14);a.axis('off')
    rect(a,L,T,k.right,k.end,4.6,'#354856',ink)
    rect(a,L+1.8,T+1.8,k.right-1.8,k.end-1.8,2.8,'#eff3f5',line,.55)
    for x,v in k.screws:
        disk(a,x,v,4.35,'#354856','#354856')
        disk(a,x,v,2.05,'white',ink)
    a.plot([15,28],[-7.2,-7.2],color='#b0c0c8',lw=.8)
    label(a,21.5,-4.5,'ANTENNA END',6.2,steel)
    x,v,w,l,t=k.cell
    rect(a,x,v,x+w,v+l,1.3,'#ffedb7','#b89540')
    label(a,x+w/2,v+l/2,'Battery',8.5)
    x,v,w,l=k.charger
    rect(a,x,v,x+w,v+l,2.54 if k.feet else .15,'#c8e3f6','#3e7296')
    for xx,vv in k.feet:disk(a,xx,vv,1.25,'#fff','#52728b',.7)
    X,Y=k.jack
    if k.cap=='800':
        rect(a,X-6.92,Y-4.47,X+.99,Y+4.47,.25,'#e2e8ee',steel)
        for yy in (40.83,49.72):rect(a,21.98,yy-3.,33.18,yy+3.,.65,'white',line,.9)
    else:
        rect(a,X-4.47,Y-6.78,X+4.47,Y+1.13,.25,'#e2e8ee',steel)
        if k.cap=='300':rect(a,27.675,34.3,35.575,45.47,.65,'white',line)
        else:rect(a,39.02,28.,47.02,40.,.5,'white','#a1aebc')
    f,v,s=switch_pos(k)
    rect(a,f-3.5,v-4.4,f,v+4.4,.12,'#aebdc9',steel)
    rect(a,f,v-1.75,f+4,v-.25,.12,ink,ink)
    for y in (v-2.5,v,v+2.5):a.plot([f-6.5,f-3.5],[y,y],color=steel,lw=1.6)
    label(a,47.7,25.8,'Switch',6.8) if i==2 else label(a,46,12.9,'Switch',6.8)
    for w in cfg['wires']:
        for segment in w['spans']:
            pts=np.array(segment['samples'])
            pts=pts[pts[:,2]<=z0+.015]
            if len(pts)>1:
                for col,width in [('white',3.9),('#cc4844' if w['color']=='red' else '#374652',2.5)]:
                    a.plot(pts[:,0],pts[:,1],color=col,lw=width,solid_capstyle='round',zorder=4)
    # Cut the actual installed Keeper through each set of supports.
    for z,kind in [(5.72,'feet'),(8.5,'walls'),(k.split-.085,'switch'),(12.1,'adapter')]:
        if kind=='adapter' and i!=2:continue
        segs=trimesh.intersections.mesh_plane(m,[0,0,1],[0,0,z])
        for curve in polygonize(segs[:,:,:2].round(6)):
            xy=np.asarray(curve.exterior.coords)*[1,-1]
            x,v=xy.mean(axis=0)
            if kind=='feet' and v<36 and x<25:continue
            if kind=='walls' and (v>37 and x>22 or i==1 and x>25 and v>29.5):continue
            if kind=='switch' and not (47.9<x<50.5 and 16<v<23):continue
            if kind=='adapter' and not (39.6<x<46.42 and 29<v<39):continue
            a.add_patch(Polygon(xy,fc=teal,ec='#034e4d',lw=.7,zorder=7))
    for xx,vv in k.feet:
        disk(a,xx,vv,.53,'white','none',0,8)
    if i==0:label(a,31.65,49.9,'Charger',7.7)
    if i==1:label(a,38.35,45,'Charger',7.5)
    if i==2:
        label(a,43.4,55,'Charger',6.5)
        label(a,43,34.1,'Plug',6.2,'white')
    gap=data[k.name]['nominal_mm']['battery_headroom']
    txt(mid,.223,f'{gap:.2f} mm above battery',11,ink,True,'center')
    txt(mid,.189,['Four stops around the charger holes','One stop moves clear of the red wire','Four small feet along the charger edges'][i],9,steel,False,'center')
rule(.15)
txt(.04,.117,'ASSEMBLY',9,teal,True)
txt(.147,.117,'Set the keeper over the parts with the stops down. Place the upper deck on it with the wire clamps up.',10,ink)
txt(.04,.076,'FIT CHECK',9,teal,True)
txt(.147,.076,'The charger has 0.43 mm of lift and the switch has 0.30 mm. Keep the battery pad and check that the pouch stays free.',10,ink)
txt(.04,.033,'Nominal dimensions only. Check all four small feet on the 2200 mAh charger against the actual board before tightening.',9,steel)
fig.savefig(ROOT/'Deck-fit.png',dpi=135)

