"""R11 M3 • 0.4 mm nozzle • Geometry is in mm. Rebuild from this folder."""
from schedule import *
import original
def pose(obj,x,v,angle):
    return obj.rotate((0,0,0),(0,0,1),-angle).translate((x,-v,0))
def cross_shape(profile,length):
    points=[V(-length/2,-u,z) for u,z in profile]
    return cq.Solid.extrudeLinear(cq.Wire.makePolygon(points,close=True),[],V(length,0,0))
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
    span=item.get('pair',0.)/2
    flush=item.get('flush',False)
    overlap=.20 if flush else .14
    H=item['height_mm']
    foot=u+item['foot_mm']
    fillet=foot-OUT
    tip=.45 if span else .36 if item['kind']=='base' else .32
    # The inside ramp and rolled tip stay at the original wire datums.
    tx=(intercept+tip*2.25-H)/slope
    tz=H-tip
    d=math.sqrt(.5)
    sh=(cq.Workplane('XZ',origin=(0,L/2,0)).moveTo(u,-overlap).lineTo(u,0)
        .threePointArc((c+ri*math.sqrt(.8),ri*math.sqrt(.2)),(c+.6*ri,.8*ri))
        .lineTo(tx-.6*tip,tz-.8*tip)
        .threePointArc((tx-tip,tz),(tx,H)))
    # Option B. Round both ends of a single bevel tangent to the flat crown
    # and upright. The battery hook follows the approved sketch at both pitches.
    # All W3 pairs have the tag's single bevel and full-width upright.
    outside=foot if span or flush else OUT
    az=.80
    ax=1.0 if span else .885 if flush else outside-(H-az)/slope
    R,S=(.72,.48) if span else (.55,.39) if flush else (.50,.32)
    ang=math.atan2(H-az,outside-ax)
    cx=ax-R*math.tan(ang/2)
    cz=az-S*math.tan((math.pi/2-ang)/2)
    assert cx>tx and cz>=(.50 if span else fillet)
    def top(a):return (cx+R*math.sin(a),H-R+R*math.cos(a))
    def bottom(a):return (outside-S+S*math.sin(a),cz+S*math.cos(a))
    sh=(sh.lineTo(cx,H).threePointArc(top(ang/2),top(ang))
        .lineTo(*bottom(ang)).threePointArc(bottom((math.pi/2+ang)/2),bottom(math.pi/2)))
    if not (span or flush):
        sh=(sh.lineTo(OUT,fillet)
            .threePointArc((foot-fillet*d,fillet*(1-d)),(foot,0)))
    sh=sh.lineTo(foot,-overlap).close().extrude(L).val()
    # Break axial edges along the wire path without changing the tip profile.
    edges=[e for e in sh.Edges() if e.geomType()=='CIRCLE' and e.BoundingBox().ylen<.0001 and e.Center().z>1.18]
    sh=sh.fillet(.14,edges)
    if span:sh=sh.translate((span,0,0))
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
def support(pair,narrow=False,short_end=False):
    """Raised shelf with buttressed floor connection. In the 2200, keep the web
    to one side of the adapter and carry the outer root above the outgoing wire."""
    i,j=pair
    length=i['length']+j['length']+i['gap']
    a=length/2
    p=i['pair']/2
    z=i['z']
    h=p+CHAN/2; w=h+i['foot_mm']
    near=-.67 if narrow else -w
    base=FLOOR-.12
    tray=box(-a,near,base,a,w,z-BASE_SEAT)
    # Include an axial flare at floor level, except at the charger face.
    b=.95
    end=0. if short_end else b
    skirt=(cq.Workplane('XZ',origin=(0,-near,0)).moveTo(-a-b,base).lineTo(a+end,base)
        .lineTo(a-.22,base+1.65).lineTo(-a+.22,base+1.65).close().extrude(w-near).val())
    solids=[skirt]
    for item,lo,hi in [(i,-a,-a+i['length']),(j,a-j['length'],a)]:
        if item['root']==1:
            solids.append(box(lo,h,z-BASE_SEAT-.05,hi,w,z))
        else:
            solids.append(box(lo,-w,z-BASE_SEAT-.05,hi,-h,z))
            if narrow:
                # Local relief for the 2200 removable connector and wire W1.
                web=cross_shape([(-w,z-BASE_SEAT),(-.50,z-BASE_SEAT),(-.50,z-3.18),(-w,z-1.01)],hi-lo)
                solids.append(web.translate(((hi+lo)/2,0,0)))
    mid=one(join(tray,solids))
    t=math.radians(i['angle'])
    offset=a-i['length']/2
    return pose(mid,i['x']+offset*math.cos(t),i['v']+offset*math.sin(t),i['angle'])
def tapered_pair(i,j,cap='sample'):
    """Tag-style W3 pedestal, in the local section of the selected wire.
    The local wire points down -Y. Opposite open corners recede toward the
    wire while the flared skirt and both full-width feet stay integral.
    """
    assert i['root']==1 and j['root']==-1 and i['length']==j['length']
    assert i['flush'] and j['flush'] and i['wire']==j['wire']=='W3'
    t=i['width']/2
    h=i['length']+i['gap']/2
    z=i['z']
    z0=FLOOR-.12
    z1=z0+1.32
    def loop(q,level):
        r=1.33-(q-h)*(t-1.33)/(h+1.05)
        pts=[(-t,q),(r,q),(t,-1.05),(t,-q),(-r,-q),(-t,1.05)]
        outline=cq.Workplane('XY',origin=(0,0,level)).polyline(pts).close().val()
        face=cq.Face.makeFromWires(outline)
        corners=[v for v in face.Vertices() if abs(v.Center().x)<2 or abs(v.Center().y)<1.15]
        return face.fillet2D(.88,corners).outerWire()
    shoulder=loop(h,z1)
    skirt=cq.Solid.makeLoft([loop(h+.95,z0),shoulder],ruled=True)
    block=cq.Solid.extrudeLinear(shoulder,[],V(0,0,z-BASE_SEAT-z1))
    x,v=(i['x']+j['x'])/2,(i['v']+j['v'])/2
    # Construct in the installed Tag frame and rotate to the wire direction.
    body=one(block.fuse(skirt).clean()).translate((x,-v,0))
    foot_z=z-BASE_SEAT-.08
    roots=[box(x-t,v-h,foot_z,x-CHAN/2,v-i['gap']/2,z),
           box(x+CHAN/2,v+i['gap']/2,foot_z,x+t,v+h,z)]
    body=one(body.fuse(*roots).clean())
    if cap=='800' and i['angle']==90:
        # End the skirt at the charger approach while flaring its switch end.
        body=one(body.cut(box(x-t-1,v+h,0,x+t+1,v+h+2,z+.1)).clean())
    if cap=='2200':
        # Retain a continuous full-height spine beside the inline socket.
        # The far foot grows out on a slope above W1, beyond the plug.
        cut_x=x+.67
        full=body
        web=body.intersect(box(x-t-1,v-h-2,0,cut_x,v+h+2,z+.1))
        slope=(cq.Workplane('XZ',origin=(0,-40.6,0))
               .polyline([(cut_x-.12,z-3.34),(x+t+.1,z-1.03),
                          (x+t+.1,z+.1),(cut_x-.12,z+.1)])
               .close().extrude(6.).val())
        wing=full.intersect(slope)
        body=one(web.fuse(wing).clean())
    if i['angle']!=90:
        body=body.rotate((x,-v,0),(x,-v,1),90-i['angle'])
    return one(body.fuse(hook(i,z),hook(j,z)).clean())
def lower_supports(part,items,cap):
    base=[i for i in items if i['kind']=='base']
    ribs=[]; tapered=[]
    for i,j in zip(base[::2],base[1::2]):
        assert i['wire']==j['wire'] and i['root']==-j['root'] and i['angle']==j['angle']
        if i.get('flush'):
            tapered.append(tapered_pair(i,j,cap))
            continue
        single=i['wire']=='W3'
        ribs.append(support((i,j),cap=='2200' and single,cap=='800' and single and i['angle']==90))
    part=join(part,ribs)
    part=one(join(part,[hook(i,i['z']) for i in base if not i.get('flush')]))
    return one(join(part,tapered))
def routed_base(k,items):
    return lower_supports(original.base(k),items,k.cap)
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
    # Standard and compact deck hooks, both battery pitches and the raised W3 pair.
    c=box(0,0,0,20,57,DECK,1.25)
    hooks=[]
    for row,key in ((4.,'300'),(11.,'800')):
        k=next(x for x in KITS if x.cap==key)
        _,_,items,_=harness(k)
        for i in items:
            if i['wire']=='W5':
                hooks.append({**i,'x':10+i['station']-i['pivot'],'v':row,'angle':0,'z':DECK})
        c=c.cut(box(-1,row-CHAN/2,BED-.11 if key=='800' else BED,21,row+CHAN/2,2.7))
    c=add_hooks(c,hooks,DECK)
    lower=[]
    for key,name,row in [('300','W1/W2',20.5),('2200','W1/W2',32.5),('300','W3',42.5),('800','W3',51.5)]:
        k=next(x for x in KITS if x.cap==key)
        _,_,items,_=harness(k)
        for i in items:
            # The last row tests the narrower 1.60 mm wall used beside the packs.
            if i['wire']==name and not (key=='800' and i['angle']!=90):
                lower.append({**i,'x':10+i['station']-i['pivot'],'v':row,'angle':0,'z':i['z']})
    # Keep the product floor datum. The old 1.8 mm deck is raised to 2 mm
    # under the pedestals to duplicate the base without shifting the deck tests.
    c=c.fuse(box(1.,15.,1.55,19.,56.,FLOOR,1.))
    c=lower_supports(c,lower,'sample')
    (ROOT/'checks'/'coupon-layout.json').write_text(json.dumps(lower,indent=2))
    c=one(c.clean())
    mesh(c,PRINT/'26AWG-fit.stl')
    cq.exporters.export(c,str(STEP/'26AWG-fit.step'))
    assert trimesh.load_mesh(PRINT/'26AWG-fit.stl').is_volume
COL={'W1':'e62932','W3':'f03a38','W4':'ed2431',
    'W2':'222732','W5':'1a202d','Plugs':'ebede5','Charger':'14708a','Battery':'e8ad31','Switch':'53616b',
    'Stem':'202531','UWB':'edece5','Antenna':'e6b246','Metal':'abb7c2','Details':'444e60','Ports':'b4c5cb','Bolts':'424852','Nuts':'515962'}
def export(k,models,tag=''):
    assy=cq.Assembly(name=k.name+tag)
    colors={**COL,**{part:spec['hex'][1:] for part,spec in filaments(k.name).items()}}
    for key,s in models.items():
        assy.add(s,name=key,color=cq.Color(*[int(colors[key][i:i+2],16)/255 for i in (0,2,4)]))
    assy.export(str(STEP/(k.name+tag+'.step')))
def build(k):
    from retention import layers
    view=REF/k.name
    out=PRINT/k.name
    for p in (view,out,STEP):p.mkdir(parents=True,exist_ok=True)
    wires,info,items,riser=harness(k)
    orig=routed_deck(k,items,riser)
    upper,lower=layers(k,orig)
    for name,s in [('Deck',upper),('Keeper',lower)]:
        stl=out/(name+'.stl')
        placed=s.rotate((0,0,0),(1,0,0),180) if name=='Keeper' else s
        if '--bases-only' not in sys.argv or not stl.exists():mesh(on_bed(placed,name),stl)
        m=trimesh.load_mesh(stl)
        print(k.name,name,round(s.Volume(),1),m.is_volume,len(m.split(only_watertight=False)),flush=True)
        assert m.is_volume and len(m.split(only_watertight=False))==1
    parts=dict(Base=routed_base(k,items),Keeper=lower,Deck=upper,Lid=original.lid(k))
    refs={**cdk_refs(k),**rear_refs(k),**hardware(k),**wires}
    layout(k,parts)
    for name,s in {**parts,**refs}.items():
        if name in ('Base','Lid') and (name=='Base' or '--bases-only' not in sys.argv or not (out/(name+'.stl')).is_file()):
            mesh(on_bed(s,name),out/(name+'.stl'))
        mesh(s,view/(('Upper' if name=='Deck' else name)+'.stl'))
    mesh(one(lower.fuse(upper).clean()),view/'Deck.stl')
    export(k,parts)
    export(k,{**parts,**refs},'-Wired')
    print(k.name,'exported',flush=True)
if __name__=='__main__':
    from concurrent.futures import ProcessPoolExecutor
    with ProcessPoolExecutor(max_workers=3) as pool:
        list(pool.map(build,[k for k in KITS if len(sys.argv)==1 or k.cap in sys.argv[1:]]))
    schedule()
