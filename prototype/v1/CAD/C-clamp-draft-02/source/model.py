"""Alternative side-entry hooks. Millimetres. The installed 26 AWG wire runs along Y at Z=0.
The supplied STEP remains a reference. All outputs here are independent test parts.
"""
from pathlib import Path
import cadquery as cq
from cadquery import Vector as V
import json,math,hashlib,trimesh
ROOT=Path(__file__).resolve().parents[1]
WORK=ROOT/'work'
CHECKS=ROOT/'checks'
for folder in [WORK,CHECKS]:folder.mkdir(exist_ok=True)
REF=ROOT/'inputs'/'Untitled.step'
WIDTH=5.6
LENGTH=12.
DEPTH=.94
THICK=1.8
BOARD=2.2
OD=1.4
R=1.025
WALL=.80
TIP=WALL/2
OUT=R+WALL
PIVOT=6.5
RELIEF=.64
OVERLAP=.62
TURN=50.
LEVEL=.20
# Right-hand root first, left-hand root second, following the attachment
HOOKS=[(1,2.,5.),(-1,8.,10.5)]
def box(x0,y0,z0,x1,y1,z1):
    return cq.Solid.makeBox(x1-x0,y1-y0,z1-z0,V(x0,y0,z0))
def solid(sh):
    a=sh.clean()
    assert len(a.Solids())==1 and a.isValid()
    return a.Solids()[0]
def hook(sign,a,b):
    # The curled tip follows a half-circle around (0,R+TIP).
    s=math.sqrt(.5)
    arm=(cq.Workplane('XZ',origin=(0,b,0)).moveTo(R,-.12).lineTo(R,0)
       .threePointArc((R*s,R*s),(0,R))
       .threePointArc((-TIP,R+TIP),(0,OUT))
       .threePointArc((OUT*s,OUT*s),(OUT,0)).lineTo(OUT,-.12).close().extrude(b-a).val())
    # Round the two axial rims without changing the bounding stations.
    rim_edges=[e for e in arm.Edges() if e.geomType()=='CIRCLE' and e.BoundingBox().ylen<1e-6]
    arm=arm.fillet(.12,rim_edges)
    return arm if sign==1 else arm.mirror('YZ')
def design():
    plate=box(-WIDTH/2,0,-THICK,WIDTH/2,LENGTH,0)
    verts=[e for e in plate.Edges() if e.BoundingBox().zlen>1]
    plate=plate.fillet(.32,verts)
    # A rounded trough gives a smooth seat inside the R03 2.05 x .94 envelope.
    slot=box(-R,-.5,-DEPTH,R,LENGTH+.5,.2)
    slot=slot.fillet(.90,[e for e in slot.Edges() if e.BoundingBox().ylen>LENGTH and e.Center().z<-.90])
    plate=plate.cut(slot)
    for tool in (box(-4,-.5,-RELIEF,0,PIVOT+OVERLAP,.5),box(0,PIVOT-OVERLAP,-RELIEF,4,LENGTH+.5,.5)):
        plate=plate.cut(tool)
    # Chamfered entries keep hard corners away from the jacket.
    e0=[e for e in plate.Edges() if e.geomType()=='LINE' and e.BoundingBox().xlen>1 and abs(e.Center().z)<1e-6 and abs(abs(e.Center().y-PIVOT)-OVERLAP)<.001]
    if e0:plate=plate.fillet(.20,e0)
    for stats in HOOKS:plate=plate.fuse(hook(*stats))
    part=solid(plate)
    return part
def wire(angle=0,z=0,length=20.):
    a=math.radians(angle);d=V(math.sin(a),math.cos(a),0)
    return cq.Solid.makeCylinder(OD/2,length,V(0,PIVOT,z)-d*length/2,d)
def mesh(o,out):
    o.exportStl(str(out),tolerance=.006,angularTolerance=.075,relative=False,ascii=False)
    m=trimesh.load_mesh(out)
    assert m.is_volume and abs(m.volume/o.Volume()-1)<.001
    return m
def describe(s):
    b=s.BoundingBox()
    return dict(bounds_mm=[round(j,5) for j in (b.xmin,b.ymin,b.zmin,b.xmax,b.ymax,b.zmax)],volume_mm3=round(s.Volume(),5))
def path(t):
    # Three stages of a diagonal lay-in, turn and settle. The board must be off.
    if t<=1:return TURN,3.25+(LEVEL-3.25)*t
    if t<=2:return TURN*(2-t),LEVEL
    return 0.,LEVEL*(3-t)
def main():
    ref=cq.importers.importStep(str(REF)).solids().vals()
    assert len(ref)==2 and all(s.isValid() for s in ref)
    w0,p0=sorted(ref,key=lambda s:s.Volume())
    assert abs(w0.BoundingBox().xlen-1)<1e-5
    mesh(p0,WORK/'reference.stl')
    mesh(w0,WORK/'reference-wire.stl')
    plate=design()
    mesh(plate,WORK/'draft.stl')
    print('part',describe(plate),flush=True)
    piece=plate.translate((WIDTH/2,0,THICK))
    m=mesh(piece,ROOT/'Alternating-hooks-test.stl')
    assert len(m.split(only_watertight=False))==1 and abs(m.bounds[0,2])<.0001
    cq.exporters.export(piece,str(ROOT/'Alternating-hooks-test.step'))
    assembly=cq.Assembly(name='Alternating-side-hooks')
    assembly.add(plate,name='Two opposing hooks',color=cq.Color(.09,.37,.45))
    assembly.add(wire(),name='26 AWG jacket envelope',color=cq.Color(.92,.29,.14))
    assembly.export(str(ROOT/'Alternating-hooks-wired.step'))
    test=solid(cq.importers.importStep(str(ROOT/'Alternating-hooks-test.step')).val()).translate((-WIDTH/2,0,-THICK))
    board=box(-8,-2,BOARD,8,LENGTH+2,BOARD+1)
    assert abs(test.Volume()-plate.Volume())<.0001
    a=cq.importers.importStep(str(ROOT/'Alternating-hooks-wired.step')).solids().vals()
    assert len(a)==2 and all(s.isValid() for s in a)
    clearance=a[0].distance(a[1])
    assert abs(clearance-.24)<.001,clearance
    report={'reference':{'sha256':hashlib.sha256(REF.read_bytes()).hexdigest(),'plate':describe(p0),'wire':describe(w0),'gap_mm':round(p0.distance(w0),4)},
      'proposed':{'plate':describe(plate),'wire':describe(wire()),'jacket_mm':OD,'seated_gap_mm':round(clearance,5),'board_plane_gap_mm':round(test.distance(board),5),
        'groove_width_mm':R*2,'groove_depth_mm':DEPTH,'wall_mm':WALL,'tip_radius_mm':TIP,'entrance_recess_mm':RELIEF,'hook_stations_mm':HOOKS,
        'wire_pivot_y_mm':PIVOT,'lay_in_angle_degrees':TURN,'turn_height_mm':LEVEL,'sample_min_z_mm':round(float(m.bounds[0,2]),5),'stl_is_single_volume':True}}
    print('clearances, seated and board',clearance,test.distance(board),flush=True)
    for t in [0,.5,.8,1,1.2,1.4,1.5,1.7,2,3]:
        aa,z=path(t)
        print(round(aa,1),round(z,3),round(test.distance(wire(aa,z)),5))
    (CHECKS/'geometry.json').write_text(json.dumps(report,indent=2))
if __name__=='__main__':main()

