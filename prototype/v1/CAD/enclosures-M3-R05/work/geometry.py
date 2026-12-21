from pathlib import Path
p=Path('source/build.py')
s=p.read_text(encoding='utf8')
s=s[:s.index('def holder(')]+s[s.index('def hook('):]
s=s.replace('    tx=(intercept+tip*1.25+tip-OUT)/slope\n    tz=OUT-tip','''    span=item.get('pair',0.)/2
    tx=(intercept+tip*1.25+tip-OUT)/slope-span
    tz=OUT-tip+span*slope
    # On a wide pair, continue the same printable slope to just past the bundle
    # center. A common external tangent joins the crown to the unchanged root.
    phi=math.pi/2 if not span else math.atan2(tz,tx)-math.acos((OUT-tip)/math.hypot(tx,tz))
    end=arc_position=(tx+tip*math.cos(phi),tz+tip*math.sin(phi))''').replace('end=arc_position=','end=')
s=s.replace('.threePointArc((tx-tip,tz),(tx,OUT)).lineTo(0,OUT)', '.threePointArc((tx-tip,tz),end).lineTo(*arc(OUT,phi))').replace('arc(OUT,(math.pi/2+theta)/2)','arc(OUT,(phi+theta)/2)')
s=s.replace("    if item['root']<0:sh=sh.mirror('YZ')","    if span:sh=sh.translate((span,0,0))\n    if item['root']<0:sh=sh.mirror('YZ')")
s=s[:s.index('def routed_base')]+'''def support(pair,narrow=False,short_end=False):
    """Raised shelf with buttressed floor connection. In the 2200, keep the web
    to one side of the adapter and carry the outer root above the outgoing wire."""
    i,j=pair
    length=i['length']+j['length']+i['gap']
    a=length/2
    p=i['pair']/2
    z=i['z']
    h=p+CHAN/2; w=p+FOOT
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
def lower_supports(part,items,cap):
    base=[i for i in items if i['kind']=='base']
    ribs=[]
    for i,j in zip(base[::2],base[1::2]):
        assert i['wire']==j['wire'] and i['root']==-j['root'] and i['angle']==j['angle']
        single=i['wire']=='W3'
        ribs.append(support((i,j),cap=='2200' and single,cap=='800' and single and i['angle']==90))
    part=join(part,ribs)
    return one(join(part,[hook(i,i['z']) for i in base]))
def routed_base(k,items):
    return lower_supports(original.base(k),items,k.cap)
'''+s[s.index('def routed_deck'):]
s=s.replace('    # Reuse both product hook pairs, grooves and the actual lower saddle sections.','    # Standard and compact deck hooks, both battery pitches and the raised W3 pair.').replace('20,32,DECK','20,43,DECK')
s=s[:s.index('    for p,v in ((2.')]+'''    lower=[]
    for key,name,row in [('300','W1/W2',19.),('2200','W1/W2',28.5),('300','W3',37.5)]:
        k=next(x for x in KITS if x.cap==key)
        _,_,items,_=harness(k)
        for i in items:
            if i['wire']==name:
                lower.append({**i,'x':10+i['station']-i['pivot'],'v':row,'angle':0,'z':i['z']})
    # Keep the product floor datum. The old 1.8 mm deck is raised to 2 mm
    # under the pedestals to duplicate the base without shifting the deck tests.
    c=c.fuse(box(1.,15.,1.55,19.,42.,FLOOR,1.))
    c=lower_supports(c,lower,'sample')
    (ROOT/'checks'/'coupon-layout.json').write_text(json.dumps(lower,indent=2))
'''+s[s.index('    c=one(c.clean())'):]
p.write_text(s,encoding='utf8')

