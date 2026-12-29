"""R10 deck. All dimensions in mm, from the R09 installed base and PCB datums.
The parting face is flat on both pieces. Print the keeper with stops UP.
The unchanged four screw seats hold both pieces in the assembled case.
"""
from original import *
from routes import JM
SKIN=.45                    # 3 layers at the wall, backed by the upper deck
SWITCH_PAD=.15              # leaves .30 mm above the switch shell
# Feet over mounting holes or adjacent bare edges. Last coordinate is radius.
FEET={'300':[(24.64,40.08,2.),(37.89,39.42,1.60),(24.82,57.86,1.85),(38.61,57.86,2.)],
      '800':[(27.64,34.92,1.45),(47.96,31.94,2.),(27.64,58.61,2.),(47.96,58.61,2.)]}
# x,v,X,V of rounded guide fences. Keep cell tabs and lead exits open.
GUIDES={
 '300':[(-1,10,1,28),(23,14,25,28),(6,3,18,5),(6,33,18,35)],
 '800':[(-2.05,13,-.05,20.45),(38.45,5,40.45,16),(6,0,33,2),(5,29,12,31)],
 '2200':[(-2.2,15,-.2,46),(35.8,14,37.35,19.5),(5,2,30,4),(1.1,58,6.15,60)]}
# Narrow edge-only noses. Tops of actual components on the V1008 require inspection.
MINI=[(35.87,37.5),(49.4,50.86)]
LANDS=[(51.30,52.70),(58.20,59.60)]
def round_end(s,r):
    return cq.Workplane(obj=s).faces('<Z').edges().fillet(r).val()
def guide_foot(x,v,X,VV,i,z,extra):
    # Widen the OUTSIDE face only, starting 2.1 mm below the sheet.
    def loop(h,e):
        a,b,c,d=x-e*(i==0),v-e*(i==2),X+e*(i==1),VV+e*(i==3)
        raw=cq.Workplane('XY',origin=((a+c)/2,-(b+d)/2,h)).rect(c-a,d-b).val()
        face=cq.Face.makeFromWires(raw)
        return face.fillet2D(.70,face.Vertices()).outerWire()
    return cq.Solid.makeLoft([loop(z-2.1,0),loop(z+.1,extra)],ruled=True)
def layers(k,blank):
    """Partition the cable deck. The shallowest channel keeps a .30 mm floor."""
    split=k.split
    h=split+SKIN
    upper=one(blank.cut(box(-20,-20,-1,70,90,h)).clean())
    keeper=one(blank.intersect(box(-20,-20,split-.01,70,90,h)).clean())
    # The third post backs on a solid margin beside the cable access opening.
    if k.cap=='300':
        keeper=one(keeper.fuse(box(22.92,51.9,split,25.1,60.4,h)).clean())
    # A backer bed printed on the continuous membrane. Relief avoids the bosses,
    # switch fences, upper turns of the red and black leads, and the harness hatch.
    z=split-.60
    back=box(-7.13,-9.42,z,50.43,k.end-2.57,split+.10,2.35)
    def slot(x,v,X,V,r=1.):return box(x,v,z-1,X,V,h+.1,r)
    cuts=[cyl(x,v,z-.1,5.1,1.4) for x,v in k.screws]
    cuts.extend([slot(35.8,16.9,45.15,22.1),slot(45.10,12.55,52.5,26.45),
                 slot(6.4,51.4,22.92 if k.cap=='300' else 25.6,60.9,1.05)])
    if k.cap=='300':
        cuts+=[slot(20.2,41.6,35.6,48.9),slot(33.8,41.6,43.4,46.4),
               slot(36.55,23.9,44.6,36.6),slot(25.7,16.65,37.4,29.4),
               slot(38.90,35.,43.1,43.8)]
    elif k.cap=='800':
        cuts+=[slot(13.4,46.3,22,54.1),slot(14.3,28.95,24.9,36.2),
               slot(36.8,21.1,44.2,30.9),slot(26.,30.85,37.6,34.05)]
    else:cuts+=[slot(44.8,41.,52.9,46.2),slot(34.7,38.,41.15,45.5)]
    back=strip(back,cuts)
    features=[back]
    # Add flat, wide coverage wherever there is height to spare. Never preload a pouch.
    if k.cap=='300':
        features.append(round_end(box(1.4,5.4,split-1.95,22.6,32.6,split+.05,2.35),.72))
    # Smooth tapered lead-ins on each guide edge. Clearance from the pouch is 1 mm.
    bottom=2.5+k.cell[4]*.53
    for i,(x,v,X,VV) in enumerate(GUIDES[k.cap]):
        r=min(.93,(X-x)*.48,(VV-v)*.48)
        features.append(round_end(box(x,v,bottom,X,VV,split+.08,r),min(.60,r*.84)))
        if not (k.cap=='2200' and i==1):
            features.append(guide_foot(x,v,X,VV,i,split,1.10))
    # The moving switch stem is outside the pad. Land on the steel body only.
    features.append(box(47.95,16.1,split-SWITCH_PAD,50.45,22.9,split+.1,.62))
    # Stop dimensions are quantized from the print bed, keeping nominal board lift ~0.45.
    stop=h-{'300':7.05,'800':7.65,'2200':9.45}[k.cap]
    if k.cap in FEET:
        for i,(x,v,r) in enumerate(FEET[k.cap]):
            stem=round_end(cyl(x,v,stop,r,split+.09-stop),.16)
            # Keep the fillet out of both the crossing red lead and the cable hatch.
            if not ((k.cap=='300' and i in (1,2)) or (k.cap=='800' and i==0)):
                stem=stem.fuse(taper(x,v,split-1.62,r-.02,r+1.,1.66)).clean()
            features.append(stem)
    else:
        for i,(x,X) in enumerate(MINI):
            u,U=(x,38.25) if i==0 else (48.65,X)
            spine=box(u,50.54,7.8,U,60.36,split+.09,.63)
            for lo,hi in LANDS:
                toe=round_end(box(x,lo,stop,X,hi,8.,.27),.09)
                spine=spine.fuse(toe)
            features.append(spine.clean())
        # Capture the hard two-piece plug body without loading the four wires.
        features.append(round_end(box(39.65,29.1,11.75,46.4,38.9,split+.05,1.05),.47))
    keeper=one(join(keeper,features))
    return upper,keeper



