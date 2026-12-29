"""Installed centerlines. x right, v towards the cable end, z from flat case back, mm."""
from original import *
import numpy as np
OD=1.40
CHAN=2.05
BED=.86
# Keep inside surfaces at the original wire datum. Build outwards from the groove.
WALL_HOOK=1.40
OUT=CHAN/2+WALL_HOOK
RELIEF=.64
ROOT_R=.45
FOOT=OUT+ROOT_R
DECK_CROWN=1.950
BASE_CROWN=2.025
BUNDLE_CROWN=2.280
BUNDLE_FOOT=3.00 # actual wire-to-outer-wall section at the top of the support
BASE_SEAT=.96
JX,JP,JM=11.,46.14,43.60
PH_Z=8.27
# Cut allowances are along the conductor beyond the route's datum faces.
# The 2.5 mm allowance at a board includes the board thickness.
ALLOW={'pcb':2.5,'lug':2.0,'ph':3.0,'mate':3.5}
def _v(p):return V(float(p[0]),-float(p[1]),float(p[2]))
def unit(d):return d/np.linalg.norm(d)
def runline(points,radii,d=OD):
    pts=np.asarray(points,float)
    prev=pts[0]
    edges=[];samples=[prev.tolist()]; log=[]
    def straight(p,q):
        ll=np.linalg.norm(q-p)
        if ll<1e-6:return
        edges.append(cq.Edge.makeLine(_v(p),_v(q)))
        samples.extend(np.linspace(p,q,int(math.ceil(ll/.38))+1)[1:].tolist())
        log.append(dict(line=round(float(ll),7)))
    assert len(radii)==len(pts)-2
    for i,rad in enumerate(radii,1):
        p=pts[i]
        a=unit(p-pts[i-1]);b=unit(pts[i+1]-p)
        th=math.acos(float(np.clip(a@b,-1,1)))
        assert .00001<th<3.14,(i,th,points)
        dt=rad*math.tan(th/2)
        entry=p-a*dt;end=p+b*dt
        assert (entry-prev)@a > -1e-5, ('tangent overlap',i,rad,(entry-prev)@a,points)
        straight(prev,entry)
        normal=unit(b-a*(b@a))
        center=entry+rad*normal
        def arc(t):
            return center + rad*(a*math.sin(t)-normal*math.cos(t))
        edges.append(cq.Edge.makeThreePointArc(_v(entry),_v(arc(th*.5)),_v(end)))
        samples.extend(arc(t).tolist() for t in np.linspace(0,th,max(6,int(math.ceil(th/.075)))+1)[1:])
        log.append(dict(radius=rad,radians=round(th,9)))
        prev=end
    assert (pts[-1]-prev)@unit(pts[-1]-pts[-2])>=-1e-5, ('end overlap',points)
    straight(prev,pts[-1])
    length=sum(e.Length() for e in edges)
    wire=cq.Wire.assembleEdges(edges)
    section=cq.Wire.makeCircle(d/2,_v(pts[0]),_v(unit(pts[1]-pts[0])))
    solid=one(cq.Solid.sweep(section,[],wire,True,False,transitionMode='transformed'))
    assert abs(solid.Volume()-math.pi*(d/2)**2*length)<.0001
    return solid,dict(samples=[[round(float(v),5) for v in p] for p in samples],length_exact=length,geometry=log,control_mm=points,radii_mm=radii)
def harness(k):
    # W4 uses a slot at the slide switch. W5 has its own passage near the charger.
    a=k.split; deckz=k.landing; zsw=a-2.4
    D=deckz
    sw=(44.45,22.,zsw);com=(44.45,19.5,zsw)
    cap=k.cap
    refs={};info=[];keepers=[];plugs=[]
    def lower(ids,x,v,ang,first,side=1,pitch=0.,z=PH_Z,compact=False,flush=False):
        # Each pair shares an integral rib down to the base floor. Local +v is the direction
        # of root +1 in the projected, clockwise x,v frame.
        # Run the full foot up the outside of every W3 clamp. Beside a pouch,
        # retain the 1.60 mm compact footprint for the enlarged pack gauge.
        foot=CHAN/2+BUNDLE_FOOT if pitch else OUT+.20 if compact and ang==90 else FOOT
        A,gap,B=(1.8,2.5,1.8) if compact else (3.,5. if pitch else 3.,2.5)
        if flush:
            assert ids=='W3' and not pitch and side==1
            A=B=(A+B)/2
        theta=math.radians(ang)
        for p,L,s in ((first,A,side),(first+A+gap,B,-side)):
            t=p+L/2
            keepers.append(dict(wire=ids,x=x+t*math.cos(theta),v=v+t*math.sin(theta),angle=ang,
                length=L,kind='base',width=2*foot+pitch,z=z,pair=pitch,root=s,
                pivot=first+A+gap/2,station=t,gap=gap,compact=compact,
                wall_mm=foot-CHAN/2 if flush else WALL_HOOK,foot_mm=foot-CHAN/2,
                height_mm=BUNDLE_CROWN+.375*pitch if pitch else BASE_CROWN,
                **({'flush':True} if flush else {})))
    def pair(w,x,v,ang,first,side=1,compact=False):
        """Start station in local X. Root +1 anchors on the positive transverse v side."""
        A,gap,B=(1.8,2.5,1.8) if compact else (3.,3.,2.5)
        theta=math.radians(ang)
        for p,L,s in ((first,A,side),(first+A+gap,B,-side)):
            t=p+L/2
            keepers.append(dict(wire=w,x=x+t*math.cos(theta),v=v+t*math.sin(theta),angle=ang,
                length=L,kind='deck',width=2*FOOT,z=D,root=s,pivot=first+A+gap/2,
                station=t,gap=gap,compact=compact,wall_mm=WALL_HOOK,foot_mm=FOOT-CHAN/2,height_mm=DECK_CROWN))
    def seg(points,radii,ends=None,desc=''):
        s,r=runline(points,radii)
        extra=sum(ALLOW[e] for e in ends) if ends else 0
        r.update(length_mm=round(r['length_exact'],3),end_allowance_mm=extra,cut_mm=round(r['length_exact']+extra,1) if ends else None,ends=ends,description=desc)
        return s,r
    def put(i,start,end,*runs):
        id='W'+str(i)
        refs[id]=runs[0][0] if len(runs)==1 else many(*[s for s,r in runs])
        ss=[r for s,r in runs]
        ln=sum(s['length_exact'] for s in ss)
        info.append({'id':id,'from':start,'to':end,'length_mm':round(ln,3),'cut_mm':ss[0]['cut_mm'] if len(ss)==1 else None,
            'color':'black' if i in (2,5) else 'red','end_allowance_mm':ss[0]['end_allowance_mm'] if len(ss)==1 else 0,
            'notes':('Retain pack lead' if len(ss)==1 else 'Retain pack lead + separate adapter tail') if i<3 else ss[0]['description'],
            'samples':[p for s in ss for p in s['samples']], 'spans':ss,'segments':ss if len(ss)>1 else None})
    if cap=='300':
        # Installed 4410 with USB down. Pack taped end at top, leads leave right edge.
        plugs.append(box(28.62,34.296,5.96,34.63,37.89,10.0,.45))
        for i,x,y,r,sg in [(1,32.625,7.6,5.5,'+'),(2,30.625,9.6,3.5,'-')]:
            put(i,'Pack '+sg,'4410 JST '+sg,seg([(22.,y,6.6),(22.85,y,6.6),(x,y,PH_Z),(x,34.296,PH_Z)],[2.5,r]))
        lower('W1/W2',31.625,0,90,17.5,pitch=2.)
        put(3,'4410 BAT','SW1 ON',seg([(24.64,43.89,5.17),(24.64,43.89,11.17),(40.6,43.89,11.17),(40.6,35.25,zsw),(40.6,22.,zsw),sw],[3.25,4,3.0,3],['pcb','lug'],'BAT pad to switch end'))
        lower('W3',40.6,0,90,26.,z=zsw,flush=True)
        riser=(24.64,46.43)
        w5=[(24.64,46.43,5.17),(24.64,46.43,D),(JX,JM,D),(JX,JM,k.board)]
        r5=[3.,2.1];n5='4410 GND';e5=['pcb','pcb']
    if cap=='800':
        for y in (40.83,49.72):plugs.append(box(21.98,y-3.,5.96,25.57,y+3.,10.,.45))
        # Crosswise pack, taped end to the left.
        for i,x,y,yy,r,sg in [(1,-2.4,26.05,39.83,2.85,'+'),(2,-4.4,24.05,41.83,4.85,'-')]:
            put(i,'Pack '+sg,'6091 BATT '+sg,seg([(.95,y,PH_Z),(x,y,PH_Z),(x,yy,PH_Z),(21.98,yy,PH_Z)],[r,r]))
        lower('W1/W2',0,40.83,0,.58,pitch=2.)
        put(3,'6091 LOAD +','SW1 ON',seg([(21.98,48.72,PH_Z),(13.1,48.72,PH_Z),(13.1,43.2,5.2),(13.1,37.5,5.2),(13.1,32.45,zsw),(40.6,32.45,zsw),(40.6,22.,zsw),sw],[3.0,3.0,3.0,3.2,3,3],['ph','lug'],'LOAD pigtail to switch end'))
        lower('W3',0,32.45,0,16.65,z=zsw,compact=True,flush=True)
        lower('W3',40.6,0,90,22.95,z=zsw,compact=True,flush=True)
        riser=(17.8,50.72)
        w5=[(21.98,50.72,PH_Z),(17.8,50.72,PH_Z),(17.8,50.72,D),(JX,JM,D),(JX,JM,k.board)]
        r5=[2.65,2.55,2.1];n5='6091 LOAD -';e5=['ph','pcb']
    if cap=='2200':
        # Shift only the charger ends. Both clamps, plug pair and deck slots stay put.
        shift=47.2-k.charger[1]
        # Removable 2.54-pitch mating pair, 8 x 12 x 5.6 envelope (measure actual housing).
        plugs.extend([box(39.02,28,5.47,47.02,34,11.07,.5),box(39.02,34.04,5.47,47.02,40,11.07,.5)])
        for i,x,y,xx,yy,r,sg in [(1,41.75,10.14,40.45,48.29,3.65,'+'),(2,44.29,7.6,47.08,48.18,6.19,'-')]:
            yy-=shift
            put(i,'Pack '+sg,'V1008 B'+sg,seg([(34.8,y,8.27),(x,y,8.27),(x,28,8.27)],[r]),
               seg([(x,40,8.27),(x,41.1,8.27),(xx,44.0,8.27),(xx,yy,8.27),(xx,yy,5.17)],[2.5,2.3,2.0],['mate','pcb'],'Socket tail to B'+sg))
        lower('W1/W2',43.02,0,90,15.45,pitch=2.54)
        put(3,'V1008 OUT+','SW1 ON',seg([(37.93,48.18-shift,5.17),(37.93,48.18-shift,zsw),(37.93,22.,zsw),sw],[2.15,4.],['pcb','lug'],'OUT+ pad to switch end'))
        lower('W3',37.93,0,90,38.7,z=zsw,compact=True,flush=True)
        riser=(49.48,JM)
        w5=[(49.48,48.17-shift,5.17),(49.48,48.17-shift,8.8),(49.48,JM,11.65),(49.48,JM,D),(JX,JM,D),(JX,JM,k.board)]
        r5=[3.,3.,2.7,2.1];n5='V1008 OUT-';e5=['pcb','pcb']
    # Route from center common to the lower, positive J1 pad. Loop around J2 tails.
    w4=[com,(40.25,19.5,zsw),(40.25,19.5,D),(5.65,19.5,D),(5.65,JP,D),(JX,JP,D),(JX,JP,k.board)]
    put(4,'SW1 COM','J1 +',seg(w4,[2.05,2.05,4.,3.0,2.1],['lug','pcb'],'Switch center to J1 lower'))
    put(5,n5,'J1 -',seg(w5,r5,e5,'Return to J1 upper'))
    pair('W4',0,19.5,0,18.)
    pair('W4',5.65,0,90,29.8)
    x,y=riser
    an=math.degrees(math.atan2(y-JM,x-JX))
    pair('W5',JX,JM,an,{'2200':14.,'800':1.80,'300':2.1}[cap],-1,cap=='800')
    refs['Plugs']=many(*plugs)
    return refs,info,keepers,riser
if __name__=='__main__':
    for k in KITS:
        refs,info,*more=harness(k)
        print(k.name,[(i['id'],i['length_mm'],i['cut_mm']) for i in info])
        for ia in range(1,6):
            for ib in range(ia+1,6):
                a,b=[refs['W'+str(n)] for n in (ia,ib)]
                ds=a.distance(b)
                if ds<.18: print('pair clearance',ia,ib,ds)







