"""UWB C2 / R12 M3 printable prototype, dimensions in mm. Run with the pinned environment in requirements.txt.
Parameters follow the front view of the component survey (+x right, +v toward the cable end).
The exported assembly uses right-handed x,-v,z coordinates. The base exterior is z=0.
"""
from dataclasses import dataclass,asdict
from pathlib import Path
import json,math,sys,time
import cadquery as cq
import trimesh
from cadquery import Vector as V

ROOT=Path(__file__).resolve().parents[1]
SURVEY=ROOT.parent/'component-review'/'inputs'
REF=ROOT/'source'/'scene'
PRINT=ROOT/'Print'
STEP=ROOT/'CAD'
L,T,WALL,FLOOR=-9.7,-12.,1.8,2.
# User kit, hex socket machine screws and full hex nuts. All axial stations use the case back as datum.
BOSS_R=4.35
THRU_R=1.75
BORE_R=3.20
NUT_AF=5.90
NUT_DEPTH=5.0
HEAD_FACE=21.0
BOLT_LENGTH=20.0
M3_HEAD_D,M3_HEAD_H=5.50,3.0
M3_NUT_AF,M3_NUT_H=5.5,2.4

DECK=1.8
STAND=2.2
OVER=12.6
ROOF=1.8
SLIDE=19.5
CDK_PINS=((39.225,3.90),(3.775,50.10),(39.225,50.10))
# R12. Keep the exterior 14 x 7.7 cable approach at the R11 datum (V=65.20).
# Board and socket move together. The assumed board length excludes the socket.
PORT_DATUM_V = 64.70
INSET = 1.20
PCB_WIDTH, PCB_LENGTH, SOCKET_OVERHANG = 13.50, 17.50, 1.60
SIDE_PLAY, FRONT_PLAY, REAR_PLAY = .35, .30, .30
THROAT, STOP_DEPTH, STOP_TOP = 10.60, .95, 6.30
PORT_CENTER_X = 43.45
# The assembled geometry uses a local frame with the battery pocket below a rigid deck.
@dataclass(frozen=True)
class Kit:
    name:str
    right:float
    end:float
    split:float
    cell:tuple # left, top, width, taped length, thickness
    charger:tuple # left, top, assembled width, assembled length
    fourth:tuple
    @property
    def screws(self):return [(L+4.5,7.4),(self.right-4.5,7.4),(L+4.5,53.9),self.fourth]
    @property
    def landing(self):return self.split+DECK
    @property
    def board(self):return self.landing+STAND
    @property
    def height(self):return self.board+OVER+ROOF
    @property
    def cap(self):return self.name.split('-')[-1]
    @property
    def jack(self):
        x,v,w,l=self.charger
        # Fixed housing datum, independent of the recessed PCB in this variant.
        if self.cap=='2200':return (PORT_CENTER_X,PORT_DATUM_V)
        return (x+w,v+l/2) if self.cap=='800' else (x+w/2,v+l)
    @property
    def feet(self):
        x,v,w,l=self.charger
        return [] if self.cap=='2200' else [(a,b) for a in (x+2.54,x+w-2.54) for b in (v+2.54,v+l-2.54)]
KITS=[
    Kit('Tag-300',53.,62.8,12.2,(2.,6.,20.,26.,6.),(22.1,37.54,19.05,22.86),(48.5,52.)),
    Kit('Anchor-800',53.,70.7,12.8,(.95,3.,36.5,25.,8.),(25.1,29.4,25.4,31.75),(37.5,66.2)),
    Kit('Anchor-2200',53.,67.2,14.6,(.8,5.,34.,52.,10.),
        (PORT_CENTER_X-PCB_WIDTH/2,PORT_DATUM_V-INSET-PCB_LENGTH,PCB_WIDTH,PCB_LENGTH),(30.2,62.7))
]
def box(x,v,z,X,B,Z,r=0):
    assert X>x and B>v and Z>z,(x,v,z,X,B,Z)
    shape=cq.Solid.makeBox(X-x,B-v,Z-z,V(x,-B,z))
    if r: shape=cq.Workplane(obj=shape).edges('|Z').fillet(r).val()
    return shape
def cyl(x,v,z,r,h):return cq.Solid.makeCylinder(r,h,V(x,-v,z))
def taper(x,v,z,r,R,h):return cq.Solid.makeCone(r,R,h,V(x,-v,z))
def many(*solids):return cq.Compound.makeCompound(list(solids))
def join(a,parts):return a.fuse(*parts).clean() if parts else a
def strip(a,parts):return a.cut(*parts).clean() if parts else a
def one(a):
    ss=a.Solids()
    assert len(ss)==1 and a.isValid(),('part invalid',len(ss),a.isValid())
    return ss[0]
def profile(k,z,h,edge,ch=.38):
    item=box(L,T,z,k.right,k.end,z+h,4.6)
    return cq.Workplane(obj=item).faces(edge).edges().chamfer(ch).val() if edge else item
def cavity(k,z,Z):
    return box(L+WALL,T+WALL,z,k.right-WALL,k.end-WALL,Z,4.6-WALL)
def switch_pos(k):
    return (k.right-WALL-.25, SLIDE, k.split-4.35) # outside of body, v center, bottom z
def hexagon(x,v,z,af,h):
    # Vertices point toward X, parallel flats are separated in Y.
    return cq.Workplane("XY",origin=(x,-v,z)).polygon(6,2.*af/math.sqrt(3.)).extrude(h).val()
def bolt(x,v):
    shaft=cyl(x,v,HEAD_FACE-BOLT_LENGTH,1.5,BOLT_LENGTH)
    head=cyl(x,v,HEAD_FACE,M3_HEAD_D/2,M3_HEAD_H)
    key=hexagon(x,v,HEAD_FACE+1.6,2.5,1.6)
    return one(shaft.fuse(head).cut(key))
def nut(x,v):
    z=NUT_DEPTH-M3_NUT_H
    return one(hexagon(x,v,z,M3_NUT_AF,M3_NUT_H).cut(cyl(x,v,z-.1,1.51,M3_NUT_H+.2)))
def hardware(k):
    return {'Bolts':many(*[bolt(x,v) for x,v in k.screws]),'Nuts':many(*[nut(x,v) for x,v in k.screws])}
def loc_post(x,v):
    foot=cyl(x,v,1.9,2.0,1.7)
    stem=cyl(x,v,3.58,1.,1.22)
    return one(foot.fuse(stem).fuse(taper(x,v,4.8,1.,.77,.23)))
def tape_seat(k):
    x,v,w,l=k.charger
    if k.cap=='300':return (x+4.7,v+4.7,w-9.4,l-9.4)
    if k.cap=='800':return (x+4.7,v+4.7,w-9.4,l-9.4)
    return (x+1.0,v+4.,w-2.,l-5.2)
def boss_foot(k,x,v,z,up):
    # 0.8 mm long radial flare in the first 1.0 mm of each printed upright.
    # Trim to the existing side wall, leaving the outside profile unchanged.
    a,b=(z-.10,z+1.) if up else (z-1.,z+.10)
    r,R=BOSS_R-.05,BOSS_R+.9
    shape=taper(x,v,a,R if up else r,r if up else R,b-a)
    return shape.intersect(profile(k,a-.1,b-a+.2,''))
def charger_cradle(k):
    """Floor-supported corner returns take cable pull on the PCB edge.
    Only the low portion of the rails passes beneath the four keeper toes.
    Separate the two inner shoulders from the full-width cable approach.
    """
    x,v,w,l=k.charger
    a=x-SIDE_PLAY
    b=x+w+SIDE_PLAY
    front=v+l+FRONT_PLAY
    inner_left, inner_right=PORT_CENTER_X-THROAT/2,PORT_CENTER_X+THROAT/2
    end=front+STOP_DEPTH
    assert end < min(k.jack[1]+.5, v+l+SOCKET_OVERHANG-REAR_PLAY)
    assert v+l+SOCKET_OVERHANG < k.end-WALL
    low=FLOOR-.12
    # Reinforce each L-shaped return on the outside of the PCB, from the floor.
    features=[]
    # Set the inside blends back from the PCB corners by 0.30 mm. With
    # full side play, even a square board reaches the flat bearing face.
    for lo,hi,offset,left,right in [(a-.90,a,-.30,a-1.20,inner_left),
                                     (b,51.58,.30,inner_right,51.88)]:
        rail=box(lo,v+2.0,low,hi,front-1.0,4.95,.22)
        upright=box(lo+offset,61.0,low,hi+offset,end,STOP_TOP)
        lip=box(left,front,low,right,end,STOP_TOP)
        stop=one(upright.fuse(lip).clean())
        stop=cq.Workplane(obj=stop).edges('|Z').fillet(.25).val()
        stop=cq.Workplane(obj=stop).faces('>Z').edges().chamfer(.18).val()
        features.extend([rail,stop])
    # Push-in reaction at the unsoldered middle of the opposite edge.
    rear=box(PORT_CENTER_X-1.65,v-REAR_PLAY-1.65,low,
             PORT_CENTER_X+1.65,v-REAR_PLAY,5.85,.32)
    features.append(cq.Workplane(obj=rear).faces('>Z').edges().chamfer(.22).val())
    return features

def base(k):
    R,E,D=k.right,k.end,k.split
    part=profile(k,0,D,'<Z',.26).cut(cavity(k,FLOOR,D+1))
    # Screw posts are molded into the wall. No fastener traverses the active board or cell.
    add=[cyl(x,v,1.9,BOSS_R,D-1.9) for x,v in k.screws]
    add += [boss_foot(k,x,v,FLOOR,True) for x,v in k.screws]
    holes=[cyl(x,v,-.1,THRU_R,D+.2) for x,v in k.screws]
    recess=[hexagon(x,v,-.1,NUT_AF,NUT_DEPTH+.1) for x,v in k.screws]
    # Open-topped switch pocket with side fences, back lips outside the terminal pitch and a stem channel.
    f,v,z=switch_pos(k)
    add += [box(f-4.,v-5.9,1.9,R-1.65,v+5.9,z)]
    for s in [-1,1]:
        a,b=sorted([v+s*4.75,v+s*5.95])
        c,d=sorted([v+s*3.45,v+s*5.95])
        add += [box(f-4.9,a,1.9,R-1.7,b,D-.1),box(f-4.9,c,1.9,f-3.75,d,D-.1)]
    holes += [box(R-2.05,v-2.65,z+.32,R+1,v+2.65,D+.5)]
    # A plug comes in from outside, stopping on the connector face.
    x,y=k.jack
    if k.cap=='800':
        holes += [box(R-3.0,y-7.5,2.1,R+1,y+7.5,10.5)]
    else:
        holes += [box(x-7.5,E-3,2.1,x+7.5,E+1,10.5)]
    for x,v in k.feet:
        add += [loc_post(x,v)]
    px,pv,pw,pl=tape_seat(k)
    add += [box(px,pv,1.9,px+pw,pv+pl,2.8,.9)]
    # Smooth battery bed with shallow, radiused corner markers. Thin removable adhesive holds the pack.
    x,v,w,l,t=k.cell
    for xx in (x+2.5,x+w-5.5):
        for vv in (v-2.0,v+l+1.):
            if k.cap=='800' and vv>v:continue
            if k.cap=='2200' and vv>v and xx>20:continue
            add += [box(xx,vv,1.9,xx+3,vv+1,2.7,.48)]
    part=join(part,add)
    part=strip(strip(part,holes),recess)
    if k.cap=='2200':
        part=join(part,charger_cradle(k))
    return one(part)
def deck(k):
    a=k.split; b=k.landing
    # Continuous external stripe. A broad rear cutout passes a disconnected harness before the CDK drops on.
    part=profile(k,a,DECK,'')
    cut=[cyl(x,v,a-.1,THRU_R,DECK+.2) for x,v in k.screws]
    cut += [box(7.0,52.0,a-.2,25.,60.3,b+.2,1.6)]
    part=strip(part,cut)
    add=[]
    for x,v in CDK_PINS:
        # Separate mating operations avoid coincident annular caps in STEP.
        post=cyl(x,v,b-.1,2.65,STAND+.1).fuse(cyl(x,v,k.board-.02,1.13,1.28))
        add += [post.fuse(taper(x,v,k.board+1.26,1.13,.86,.26)),taper(x,v,b-.1,3.36,2.57,.93)]
    return one(join(part,add))


def face_mark(k):
    # Recessed stencil identifiers. Ties keep every first-layer island attached to the lid.
    z=k.height-.45
    font={'T':('111','010','010','010','010'),
          'A':('111','101','111','101','101'),
          '3':('111','001','111','001','111'),
          '8':('111','101','111','101','111'),
          '2':('111','001','111','100','111'),
          '0':('111','101','101','101','111')}
    name=('T' if k.cap=='300' else 'A')+' '+k.cap
    blocks=[]
    start=4.0
    for glyph_index,c in enumerate(name):
        if c==' ':
            start+=.9
            continue
        X=[start,start+.90,start+3.40,start+4.30]
        Y=[43.50,44.40,46.20,47.10,48.90,49.80]
        # The T's central stem stays a single stroke.
        for i,row in enumerate(font[c]):
            for j,ch in enumerate(row):
                if ch!='1':continue
                left,right=X[j:j+2]
                if c=='T' and i>0:left,right=start+1.70,start+2.60
                blocks.append(box(left,Y[i],z+(.15 if glyph_index in (0,3) else 0.),right,Y[i+1],z+.6))
        start+=5.65
    breaks=[]
    for i,c in enumerate(name.replace(' ','')):
        x=4.+5.65*i+(.90 if i else 0)
        if c in '0A':breaks.append(box(x+1.66,43.40,z-.1,x+2.64,44.55,z+.7))
        if c=='8':
            breaks.extend([box(x+3.28,44.81,z-.1,x+4.40,45.79,z+.7),box(x-.1,47.51,z-.1,x+1.02,48.49,z+.7)])
    # Radio mark. A center and two 110-degree arcs.
    center=V(12.0,-10.,z)
    marks=[cyl(12,10,z,1.45,.6)]
    for r in (4.,7.):
        for a in (0,180):
            s=cq.Solid.makeCylinder(r+.52,.6,center,V(0,0,1),106).rotate(center,center+V(0,0,1),a-53)
            marks.append(s.cut(cyl(12,10,z-.1,r-.52,.8)))
    return [strip(join(blocks[0],blocks[1:]),breaks)]+marks
def lid(k):
    Z,a,C=k.height,k.landing,k.board
    roof=Z-ROOF
    part=profile(k,a,Z-a,'>Z',.30).cut(cavity(k,a-1,roof))
    add=[cyl(x,v,a,BOSS_R,roof-a+.1) for x,v in k.screws]
    add += [boss_foot(k,x,v,roof,False) for x,v in k.screws]
    # The enlarged screws are entirely outboard of the main PCB.
    # A small lift allowance prevents board clamp loads. Supports land on the mounting annuli only.
    add += [cyl(x,v,C+2.18,2.53,roof-C-2.18+.1) for x,v in CDK_PINS]
    part=join(part,add)
    cut=[cyl(x,v,a-.1,THRU_R,Z-a+.2) for x,v in k.screws]
    part=strip(part,[cyl(x,v,HEAD_FACE,BORE_R,Z-HEAD_FACE+.2) for x,v in k.screws])
    cut += [box(L-1,23.15,a-.5,.2,48.25,C+8.0)]
    # Access for the two switches and a rounded LED viewing slot.
    for v in (3.48,10.18):
        cut += [cyl(31.02,v,roof-.1,2.65,ROOF+.2)]
    cut += [box(27.6,15.1,roof-.1,33.2,27.4,Z+.1,2.7)]
    part=strip(part,cut)
    part=strip(part,[taper(x,v,Z-.18,BORE_R,BORE_R+.20,.20) for x,v in k.screws])
    part=strip(part,[taper(31.02,v,Z-.42,2.65,3.10,.45) for v in (3.48,10.18)])
    part=strip(part,face_mark(k))
    return one(part)

def cdk_refs(k):
    # Explicit review envelopes keep this recipe portable without redistributing supplier models.
    C=k.board
    pcb=strip(box(0,0,C,43.13,54,C+1.68),[cyl(x,v,C-.1,1.5,2) for x,v in CDK_PINS])
    module=box(4.,-8.91,C+1.68,23.15,18.34,C+2.53)
    antenna=box(11.55,-8.46,C+2.53,22.8,-.07,C+2.61,3.9)
    shield=box(5.23,1.21,C+2.53,21.92,17.11,C+4.83,.6)
    sockets=[box(-2.49,v-4.39,C+1.68,5.01,v+4.39,C+4.68,.28) for v in (30.44,41.41)]
    other=[box(6.65,25.60,C+1.68,9.7,30.65,C+12.,.27),
           box(29.3,42.7,C+1.68,36.1,49.5,C+3.3,.32),
           box(11.2,48.8,C+1.68,17.2,54.2,C+5.6,.2)]
    other += [box(7.84,v-.32,C-1.32,8.48,v+.32,C) for v in (26.87,29.41)]
    for v in (3.48,10.18):
        other += [box(26.02,v-3.22,C+1.68,35.2,v+3.22,C+5.48,.32),cyl(31.02,v,C+5.48,1.75,3.5)]
    other += [box(29.,16.8+i*1.65,C+1.68,30.9,17.7+i*1.65,C+2.75,.15) for i in range(6)]
    return {'UWB':many(pcb,module),'Metal':many(shield,*sockets),'Details':many(*other),'Antenna':antenna}
def rear_refs(k):
    x,v,w,l,t=k.cell
    cell=box(x,v,2.5,x+w,v+l,2.5+t,1.3)
    f,y,z=switch_pos(k)
    sw=box(f-3.5,y-4.4,z,f,y+4.4,z+3.9,.12)
    pins=[box(f-6.5,yy-.25,z+1.72,f-3.5,yy+.25,z+2.18) for yy in (y-2.5,y,y+2.5)]
    stem=box(f,y-1.75,z+1.2,f+4,y-.25,z+2.7,.15)
    x,v,w,l=k.charger
    top=5.17
    pcb=box(x,v,3.6,x+w,v+l,top,2.54 if k.feet else .09)
    pcb=strip(pcb,[cyl(xx,vv,3.5,1.25,1.85) for xx,vv in k.feet])
    a,b=k.jack
    if k.cap=='800':
        ports=[box(a-6.92,b-4.47,top,a+.99,b+4.47,8.37,.22)]
        ports += [box(x+.48,v+i-3.95,top,x+8.08,v+i+3.95,9.97,.2) for i in (11.43,20.32)]
    else:
        b=v+l
        ports=[box(a-4.47,b-6.78,top,a+4.47,b+(1.13 if k.feet else SOCKET_OVERHANG),8.43,.2)]
        if k.feet:ports+=[box(a-3.95,v+.35,top,a+3.95,v+7.95,9.97,.2)]
        else:ports+=[box(a-2.55,v+4.5,top,a+2.55,v+9.5,6.75,.3)]
    return {'Battery':cell,'Switch':many(sw,*pins),'Stem':stem,'Charger':pcb,'Ports':many(*ports)}

def mesh(s,path):
    s.exportStl(str(path),tolerance=.025,angularTolerance=.12,ascii=False,relative=False,parallel=True)
def on_bed(p,name):
    if name=='Lid':p=p.rotate((0,0,0),(1,0,0),180)
    b=p.BoundingBox()
    return p.translate((-b.xmin,-b.ymin,-b.zmin))


