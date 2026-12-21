"""R04 M3 • 0.4 mm nozzle • Geometry is in mm. Rebuild from this folder."""
from schedule import *
import original
def pose(obj,x,v,angle):
    return obj.rotate((0,0,0),(0,0,1),-angle).translate((x,-v,0))
def cross_shape(profile,length):
    points=[V(-length/2,-u,z) for u,z in profile]
    return cq.Solid.extrudeLinear(cq.Wire.makePolygon(points,close=True),[],V(length,0,0))
def holder(item,split):
    h=(CHAN+item['pair'])/2
    z=item['z'];base=FLOOR-.10
    hl=h+item.get('wall',BASE_WALL)
    right=[(hl,base)]
    if item['pair']:
        throat=1.03
        top=z+.38+h-throat
        right.extend([(hl,top+.68),(throat,top+.68),(throat,top),(h,z+.38)])
    else:
        right.extend([(hl,split-.15),(h,split-.15)])
    right.append((h,z-.96))
    section=right+[(-u,t) for u,t in reversed(right)]
    # Widen the tall stands along the track at floor level. That leaves lateral
    # clearance to the pouch and the charger, including on the 2200 mAh assembly.
    a=item['length']/2
    stand=cross_shape(section,2*a)
    skirt=(cq.Workplane('XZ',origin=(0,hl,0)).moveTo(-a-1.10,base).lineTo(a+1.10,base)
        .lineTo(a-.12,base+1.75).lineTo(-a+.12,base+1.75).close().extrude(2*hl).val())
    return pose(one(stand.fuse(skirt).clean()),item['x'],item['v'],item['angle'])
def hook(item,D):
    """Side-entry hook, tangent gusset against the deck, rounded and ramped free end.
    Draw across the track, then rotate so +v is the positive side of the sketch.
    The axial ends stay independent, even on the compact pair.
    """
    L=item['length']
    u=CHAN/2
    ri=.9; c=u-ri
    # 3:4 ramp rather than a flat ceiling. Rise 0.15 for 0.20 mm run.
    slope=.75
    intercept=ri*1.25+c*slope
    tip=.26
    tx=(intercept+tip*1.25+tip-OUT)/slope
    tz=OUT-tip
    theta=math.asin(ROOT_R/(OUT+ROOT_R))
    def arc(r,t,x=0,z=0):return (x+r*math.cos(t),z+r*math.sin(t))
    sh=(cq.Workplane('XZ',origin=(0,L/2,0)).moveTo(u,-.14).lineTo(u,0)
        .threePointArc(arc(ri,math.atan2(4,3)/2,c),(c+.6*ri,.8*ri))
        .lineTo(tx-.6*tip,tz-.8*tip)
        .threePointArc((tx-tip,tz),(tx,OUT)).lineTo(0,OUT)
        .threePointArc(arc(OUT,(math.pi/2+theta)/2),arc(OUT,theta))
        .threePointArc(arc(ROOT_R,math.pi*1.25+theta*.5,FOOT,ROOT_R),(FOOT,0))
        .lineTo(FOOT,-.14).close().extrude(L).val())
    # Break axial edges along the wire path without changing the tip profile.
    edges=[e for e in sh.Edges() if e.geomType()=='CIRCLE' and e.BoundingBox().ylen<.0001 and e.Center().z>1.1]
    sh=sh.fillet(.12,edges)
    if item['root']<0:sh=sh.mirror('YZ')
    return pose(sh.translate((0,0,D)),item['x'],item['v'],90+item['angle'])
def relief(i,D):
    s=i['root']
    a=i['length']/2
    # The two shallow recesses overlap across the gap. No relief under a hook foot.
    first=i['station']<i['pivot']
    back=i['gap']/2+.55
    p,q=(-a-1.30,a+back) if first else (-a-back,a+1.30)
    lo,hi=sorted((-.03*s,-3.08*s))
    tool=box(p,lo,D-RELIEF,q,hi,D+.05,.34)
    return pose(tool,i['x'],i['v'],i['angle'])
def add_hooks(part,items,D):
    deck=[i for i in items if i['kind']=='deck']
    part=strip(part,[relief(i,D) for i in deck])
    return one(join(part,[hook(i,D) for i in deck]))
def routed_base(k,items):
    return one(join(original.base(k),[holder(i,k.split) for i in items if i['kind']=='base']))

def routed_deck(k,items,riser):
    a=k.split;D=k.landing;z=a+BED;H=D+.1;h=CHAN/2
    # Arc annuli keep 2.05 mm channel width through both rounded corners.
    def arc(x,y,r,sign):
        sleeve=cyl(x,y,z,r+h,H-z).cut(cyl(x,y,z-.1,r-h,H-z+.2))
        y0,y1=sorted((y,y+sign*(r+h+.2)))
        return sleeve.intersect(box(x-r-h-.3,y0,z-.2,x,y1,H+.2))
    w4=join(box(9.65,19.5-h,z,38,19.5+h,H),[
        arc(9.65,23.50,4,-1),box(5.65-h,23.50,z,5.65+h,JP-3,H),arc(8.65,JP-3,3,1),
        box(8.65,JP-h,z,JX,JP+h,H),cyl(JX,JP,z,h,H-z)])
    x,v=riser;angle=math.degrees(math.atan2(v-JM,x-JX))
    length=math.hypot(x-JX,v-JM)
    bed5=z-.11 if k.cap=='800' else z # five 0.15 mm floor layers at the tight upward bend
    w5=pose(box(0,-h,bed5,length,h,H),JX,JM,angle).fuse(cyl(JX,JM,bed5,h,H-bed5))
    # A radiused throat clears the 800's return bend while leaving both roots intact.
    neg=pose(box(-2.25,-1.11,a-.15,1.40,1.11,H,1.09) if k.cap=='800'
             else box(-3.14,-1.36,a-.15,1.40,1.36,H,.56),x,v,angle)
    pos=box(36.80,18.14,a-.15,43.40,20.86,H,.79)
    openings=[pos,neg]
    if k.cap=='800':openings.append(box(16.45,50.33,a-.15,19.7,53.12,H,.45))
    part=strip(original.deck(k),openings)
    part=strip(part,[w4,w5])
    return add_hooks(part,items,D)
def coupon():
    # Reuse both product hook pairs, grooves and the actual lower saddle sections.
    c=box(0,0,0,20,32,DECK,1.25)
    hooks=[]
    for row,key in ((4.,'300'),(11.,'800')):
        k=next(x for x in KITS if x.cap==key)
        _,_,items,_=harness(k)
        for i in items:
            if i['wire']=='W5':
                hooks.append({**i,'x':10+i['station']-i['pivot'],'v':row,'angle':0,'z':DECK})
        c=c.cut(box(-1,row-CHAN/2,BED-.11 if key=='800' else BED,21,row+CHAN/2,2.7))
    c=add_hooks(c,hooks,DECK)
    for p,v in ((2.,19.),(2.54,27.)):
        item=dict(x=10.,v=v,angle=0,length=6. if p==2. else 4.5,pair=p,z=PH_Z)
        c=c.fuse(holder(item,12.2).translate((0,0,DECK-FLOOR)))
    c=one(c.clean())
    mesh(c,PRINT/'26AWG-fit.stl')
    cq.exporters.export(c,str(STEP/'26AWG-fit.step'))
    assert trimesh.load_mesh(PRINT/'26AWG-fit.stl').is_volume
COL={'Base':'263e53','Deck':'c98437','Lid':'e8eff0','W1':'e62932','W3':'f03a38','W4':'ed2431',
    'W2':'222732','W5':'1a202d','Plugs':'ebede5','Charger':'14708a','Battery':'e8ad31','Switch':'53616b',
    'Stem':'202531','UWB':'edece5','Antenna':'e6b246','Metal':'abb7c2','Details':'444e60','Ports':'b4c5cb','Bolts':'424852','Nuts':'515962'}
def export(k,models,tag=''):
    assy=cq.Assembly(name=k.name+tag)
    for key,s in models.items():
        assy.add(s,name=key,color=cq.Color(*[int(COL[key][i:i+2],16)/255 for i in (0,2,4)]))
    assy.export(str(STEP/(k.name+tag+'.step')))
def build(k):
    view=REF/k.name
    out=PRINT/k.name
    for p in (view,out,STEP):p.mkdir(parents=True,exist_ok=True)
    wires,info,items,riser=harness(k)
    parts=dict(Base=routed_base(k,items),Deck=routed_deck(k,items,riser),Lid=original.lid(k))
    refs={**cdk_refs(k),**rear_refs(k),**hardware(k),**wires}
    export(k,parts)
    export(k,{**parts,**refs},'-Wired')
    for name,s in {**parts,**refs}.items():

        if name in parts:
            path=out/(name+'.stl')
            mesh(on_bed(s,name),path)
            m=trimesh.load_mesh(path)
            print(k.name,name,round(s.Volume(),1),m.is_volume,len(m.split(only_watertight=False)),flush=True)
        mesh(s,view/(name+'.stl'))
    layout(k,parts)
if __name__=='__main__':
    from concurrent.futures import ProcessPoolExecutor
    with ProcessPoolExecutor(max_workers=3) as pool:
        list(pool.map(build,[k for k in KITS if len(sys.argv)==1 or k.cap in sys.argv[1:]]))
    coupon()
    schedule()



