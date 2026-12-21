"""Isolated R03 interface samples. Y along lead, Z=0 groove rim. All units mm."""
from pathlib import Path
import math,json
import cadquery as cq
from cadquery import Vector as V
import trimesh
ROOT=Path(__file__).resolve().parents[1]
WORK=ROOT/'work'
CHECKS=ROOT/'checks'
for d in (WORK,CHECKS):d.mkdir(exist_ok=True)
WIDTH=2.05; RI=WIDTH/2; OD=1.40; PCB=2.2; THICK=1.8; DEPTH=.94
RO=1.825; RC=(RO+RI)/2; TIP=(RO-RI)/2
opts={'R03':None,'A':1.30,'B':1.20}
def block(w,l,z,h,x=0,y=0,r=None):
    q=cq.Workplane('XY',origin=(x,y,z)).box(w,l,h,centered=(True,True,False))
    if r:q=q.edges('|Z').fillet(r)
    return q.val()
def polar(r,a):
    return (r*math.cos(a),r*math.sin(a))
def clip(gap,length):
    if gap is None:
        # Same outside width, roof and clearance as R03 build.bridge()
        return block(3.95,length,-.12,1.95).cut(block(WIDTH,length+.3,-.30,1.33))
    angle=math.acos((gap/2+TIP)/RC)
    c=polar(RC,angle)
    rhs=(cq.Workplane('XZ',origin=(0,length/2,0)).moveTo(RI,-.12).lineTo(RI,0)
       .threePointArc(polar(RI,angle/2),polar(RI,angle))
       .threePointArc((gap/2,c[1]),polar(RO,angle))
       .threePointArc(polar(RO,angle/2),(RO,0))
       .lineTo(RO,-.12).close().extrude(length).val())
    return cq.Compound.makeCompound([rhs,rhs.mirror('YZ')])
def cutgroove(body,length,x=0):
    return body.cut(block(WIDTH,length+.2,-DEPTH,DEPTH+.1,x=x))
def wire(length,x=0,z=0):
    return cq.Solid.makeCylinder(OD/2,length,V(x,-length/2,z),V(0,1,0))
def tidy(o):
    q=o.clean()
    assert q.isValid() and len(q.Solids())==1
    return q.Solids()[0]
def mesh(o,path):
    o.exportStl(str(path),tolerance=.005,angularTolerance=.075,ascii=False,relative=False)
    m=trimesh.load_mesh(path)
    assert m.is_volume and abs(m.volume/o.Volume()-1)<.001
    return m
def example(id,gap):
    plate=cutgroove(block(7.4,7.8,-THICK,THICK,r=.45),7.8)
    seat=clip(gap,3.20)
    solid=tidy(plate.fuse(*seat.Solids()))
    dz=solid.BoundingBox().zmax
    clearance=solid.distance(wire(9.5))
    board_gap=solid.distance(block(7.4,8,PCB,1.5))
    assert board_gap>=.36 and abs(board_gap-(PCB-dz))<1e-5
    assert abs(clearance-.24)<1e-5
    note={'opening_mm':gap,'height_above_deck_mm':round(dz,4),'clearance_to_flat_pcb_mm':round(board_gap,4),
          'nominal_seated_jacket_gap_mm':round(clearance,4)}
    if gap:
        lips=seat.Solids()
        g=lips[0].distance(lips[1])
        assert abs(g-gap)<.00001
        tip_z=math.sqrt(RC**2-(gap/2+TIP)**2)
        collision=solid.intersect(wire(9.5,z=tip_z))
        assert sum(t.Volume() for t in collision.Solids())>1e-5
        note.update(rigid_wire_passes=False,combined_compliance_needed_mm=round(OD-g,3),
                    inner_arc_degrees=round(math.degrees(math.acos((gap/2+TIP)/RC)),3),
                    lip_radius_mm=round(TIP,3),wall_mm=round(RO-RI,3),lip_z=tip_z)
    mesh(solid,WORK/(id+'.stl'))
    return note
def print_test():
    w,l=26.,20.
    body=block(w,l,-THICK,THICK,r=2.)
    rows=[('A',-5.5),('B',5.5)]
    for mark,x in rows:
        body=cutgroove(body,l,x)
        for y,length in [(-4.4,3.2),(4.4,2.70)]:
            jaws=clip(opts[mark],length).translate((x,y,0))
            body=body.fuse(*jaws.Solids())
        letter=cq.Workplane('XY',origin=(math.copysign(10,x),0,-.06)).text(mark,4.1,.46,font='Arial',kind='bold',combine=False).val()
        body=body.fuse(*letter.Solids())
    body=tidy(body).translate((w/2,l/2,THICK))
    cpath=ROOT/'C-clip-test.step'
    cq.exporters.export(body,str(cpath))
    ref=cq.importers.importStep(str(cpath)).solids().vals()
    assert len(ref)==1 and ref[0].isValid()
    assert abs(ref[0].Volume()-body.Volume())<1.e-4
    for mark,x in rows:
        obj=wire(21,x=x).translate((w/2,l/2,THICK))
        assert abs(ref[0].distance(obj)-.24)<1.e-4
    m=mesh(body,ROOT/'C-clip-test.stl')
    assert abs(m.bounds[0,2])<.0001 and len(m.split(only_watertight=False))==1
    assert abs(m.extents[0]-w)<.001 and abs(m.extents[1]-l)<.001
    return {'size_mm':m.extents.round(3).tolist(),'solid_count':1,'watertight':bool(m.is_volume),
            'printed_lengths_mm':[3.2,2.7],'print_min_z_mm':round(float(m.bounds[0,2]),4)}
if __name__=='__main__':
    info=dict(assumed_od_mm=OD,deck_thickness_mm=THICK,groove_width_mm=WIDTH,groove_depth_mm=DEPTH,
              original_flat_board_plane_mm=PCB,inside_radius_mm=RI,outside_radius_mm=RO,
              choices={name:example(name,gap) for name,gap in opts.items()},sample=print_test())
    print(json.dumps(info,indent=2))
    (CHECKS/'dimensions.json').write_text(json.dumps(info,indent=2))
