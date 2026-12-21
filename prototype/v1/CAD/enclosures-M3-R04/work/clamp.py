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

