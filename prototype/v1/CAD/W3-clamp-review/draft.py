"""Tag-300 W3 only. Side-by-side concept, no changes to the released R07 files."""
import sys,json,math,hashlib
from pathlib import Path
here=Path(__file__).resolve().parent
r7=here.parent/'enclosures-M3-R07'
out=here/'work'
out.mkdir(exist_ok=True)
sys.path.insert(0,str(r7/'source'))
import build as b
import cadquery as cq
from cadquery import Vector as V
import trimesh
from math import sin,cos,tan,atan2,sqrt,pi
kit=next(k for k in b.KITS if k.cap=='300')
data=json.loads((r7/'source/scene/Tag-300/layout.json').read_bytes())
old=[h for h in data['retainers'] if h['wire']=='W3']
X=old[0]['x']
a=old[0]['v']-old[0]['length']/2
e=old[1]['v']+old[1]['length']/2
mid=(a+e)/2
gap=old[0]['gap']
arm=(e-a-gap)/2
D=old[0]['z']
t=old[0]['width']/2
new=[dict(i,station=m,v=m,length=arm,pivot=mid,wall_mm=i['foot_mm']) for i,m in zip(old,(a+arm/2,e-arm/2))]
assert (a,e,gap,arm)==(26,34.5,3,2.75)
def flush_hook(i):
    # Keep the exact W3 throat, inside ramp, nose and height. The outer bevel
    # now ends on the existing pedestal face instead of a recessed vertical wall.
    H=i['height_mm'];u=1.025;r=.9;c=.125;n=.36
    tip=(1.21875+2.25*n-H)/.75
    tip_z=H-n
    R,S=.55,.39
    th=atan2(H-.8,t-.885)
    cx=.885-R*tan(th/2)
    cz=.8-S*tan((pi/2-th)/2)
    def crown(q):return (cx+R*sin(q),H-R+R*cos(q))
    def wall(q):return (t-S+S*sin(q),cz+S*cos(q))
    sh=(cq.Workplane('XZ',origin=(0,arm/2,0)).moveTo(u,-.2).lineTo(u,0)
        .threePointArc((c+r*sqrt(.8),r*sqrt(.2)),(c+.6*r,.8*r))
        .lineTo(tip-.6*n,tip_z-.8*n).threePointArc((tip-n,tip_z),(tip,H))
        .lineTo(cx,H).threePointArc(crown(th*.5),crown(th))
        .lineTo(*wall(th)).threePointArc(wall((pi/2+th)/2),wall(pi/2))
        .lineTo(t,-.2).close().extrude(arm).val())
    edges=[edge for edge in sh.Edges() if edge.geomType()=='CIRCLE' and edge.BoundingBox().ylen<.0001 and edge.Center().z>1.18]
    sh=sh.fillet(.14,edges)
    if i['root']<0:sh=sh.mirror('YZ')
    return b.pose(sh.translate((0,0,D)),X,i['v'],180.)
def platform():
    # Keep the shelf 2.05 mm wide in the center and flare up to both feet.
    # Symmetric outline at the two entry ends, with rounded open corners.
    h=(e-a)/2
    # The tapered sides continue down to the floor. Loft the flared ends
    # between tangent profiles, so the plinth has no thin projecting steps.
    z0=b.FLOOR-.12; z1=z0+1.32
    def loop(q,z):
        r=1.33-(q-h)*(t-1.33)/(h+1.05)
        pts=[(-t,q),(r,q),(t,-1.05),(t,-q),(-r,-q),(-t,1.05)]
        section=cq.Workplane('XY',origin=(0,0,z)).polyline(pts).close().val()
        face=cq.Face.makeFromWires(section)
        return face.fillet2D(.88,[v for v in face.Vertices() if abs(v.Center().x)<2 or abs(v.Center().y)<1.15]).outerWire()
    shoulder=loop(h,z1)
    sk=cq.Solid.makeLoft([loop(h+.95,z0),shoulder],ruled=True)
    s=cq.Solid.extrudeLinear(shoulder,[],V(0,0,D-b.BASE_SEAT-z1))
    s=b.one(s.fuse(sk).clean()).translate((X,-mid,0))
    roots=[b.box(X-t,a,D-1.04,X-1.025,a+arm,D),b.box(X+1.025,e-arm,D-1.04,X+t,e,D)]
    return b.one(s.fuse(*roots).clean())
def group(draft):
    if draft:return b.one(platform().fuse(*(flush_hook(i) for i in new)).clean())
    return b.one(b.support(old).fuse(*(b.hook(i,D) for i in old)).clean())
def export_mesh(s,path):
    s.exportStl(str(path),tolerance=.012,angularTolerance=.095,relative=False)
    m=trimesh.load_mesh(path)
    assert m.is_volume and len(m.split(only_watertight=False))==1,(path,m.is_volume)
def run():
    wires,_,items,_=b.harness(kit)
    rest=b.lower_supports(b.original.base(kit),[i for i in items if i['wire']!='W3'],kit.cap)
    exported=sorted(cq.importers.importStep(str(r7/'CAD/Tag-300.step')).solids().vals(),key=lambda s:s.BoundingBox().zmin)
    live=exported[0]
    draft=group(True)
    original=group(False)
    assert abs(live.Volume()-b.one(rest.fuse(original).clean()).Volume())<.001
    base=b.one(rest.fuse(draft).clean())
    print('R07 / concept volume, mm3',live.Volume(),base.Volume(),flush=True)
    # Only the portion above the floor is rendered separately from the context.
    for name,s in [('old',original),('new',draft)]:
        visible=b.one(s.intersect(b.box(35,23,2.0001,46,38,16)))
        export_mesh(visible,out/(name+'.stl'))
    # End-on view clips away the out-of-plane bends to show the local wire.
    export_mesh(b.one(wires['W3'].intersect(b.box(X-2,a-.40,D-2,X+2,e+.25,D+2))),out/'section.stl')
    b.mesh(rest,out/'rest.stl')
    b.mesh(base,out/'proposed-base.stl')
    cq.exporters.export(base,str(out/'proposed-base.step'))
    # Printable short comparison part with the same upright height and layer phase.
    pad=b.box(X-8,mid-9,0,X+8,mid+9,b.FLOOR,1.3)
    part=b.one(pad.fuse(draft).clean()).translate((8-X,9+mid,0))
    export_mesh(part,here/'W3-sample.stl')
    cq.exporters.export(part,str(here/'W3-sample.step'))
    (out/'proposed-layout.json').write_text(json.dumps(new,indent=2))
    print('Mesh and STEP exports complete',flush=True)
if __name__=='__main__':run()

