"""Independent R11/R12 pull-out comparison from installed STEP. All values are mm.

Travel boxes are swept axis-aligned bounds. A clear box rules out contact
through that entire translation. Contact tests use the rounded STEP solids.
No restraint from tape or leads is assumed. No loads or compliance modeled.
"""
import itertools, hashlib, json
from pathlib import Path
import cadquery as cq

ROOT=Path(__file__).resolve().parents[1]
OLD=ROOT.parent/'enclosures-M3-R11'

def parts(path):
    a=cq.Assembly.importStep(str(path))
    return {n.split('/')[-1]:s.moved(p) for s,n,p,_ in a}

def volume(a,b):
    return sum(abs(q.Volume()) for q in a.intersect(b).Solids())

def block(x,v,z,X,V,Z):
    return cq.Solid.makeBox(X-x,V-v,Z-z,cq.Vector(x,-V,z))

def sweep(s,dv=0,dz=0):
    b=s.BoundingBox()
    return block(b.xmin,-b.ymax,b.zmin,b.xmax,-b.ymin+dv,b.zmax+dz)

def probe(a,b):
    return sorted([round(s.Volume(),6) for s in a.intersect(b).Solids() if s.Volume()>1.e-6])

def test(root):
    src=root/'CAD'/'Anchor-2200-Wired.step'
    m=parts(src)
    base,keeper,pcb=m['Base'],m['Keeper'],m['Charger']
    shell=cq.Compound.makeCompound([base,keeper])
    socket,ic=sorted(m['Ports'].Solids(),key=lambda p:-p.BoundingBox().xlen)
    b=pcb.BoundingBox()
    assert abs(b.xlen-13.5)<.001 and abs(b.ylen-17.5)<.001
    assert abs(-socket.BoundingBox().ymin+b.ymin-1.60)<.001
    assert abs(b.zmin-3.6)<.001
    # 21.5 moves the trailing edge past V=67.2 for both revisions.
    travel=21.5
    assert -b.ymax+travel>67.2
    full={n:round(volume(shell,sweep(s,travel)),6) for n,s in [('PCB',pcb),('USB-C',socket),('IC',ic)]}
    detail=dict(sha256=hashlib.sha256(src.read_bytes()).hexdigest(),external_cable_direction='-Y',
                travel_mm=travel,swept_box_overlap_mm3=full,pcb_front_v=-b.ymin,
                axial_stop_pass=full['PCB']>0 and not (full['USB-C'] or full['IC']))
    if root==OLD:
        assert not any(full.values()),full
        return detail
    assert detail['axial_stop_pass'],full
    # Full 3D path from open case into the seat. The tape is installed on
    # the base first. Each box starts at its installed bottom and rises 14 mm.
    entry={n:round(base.distance(sweep(s,dz=14)),5)
           for n,s in [('PCB',pcb),('USB-C',socket),('IC',ic)]}
    assert min(entry.values())>=.25,entry
    detail['entry_clearance_mm']=entry
    # Full original gauge, then extend it inward to the new face and
    # separately check a centered cable boot over allowed axial travel.
    face=-socket.BoundingBox().ymin
    gauges={'R11 14 x 7.7':block(36.45,65.20,2.4,50.45,78,10.1),
            '14 x 7.7 to socket face':block(36.45,face,2.4,50.45,78,10.1),
            '14 x 6.4 centered, combined play':block(36.10,face-.3,3.60,50.80,78,10.43)}
    detail['cable_to_housing_clearance_mm']={n:round(shell.distance(s),5) for n,s in gauges.items()}
    assert min(detail['cable_to_housing_clearance_mm'].values())>0,detail
    assert abs(keeper.distance(pcb)-.43)<1e-5
    assert len(probe(keeper,pcb.translate((0,0,.445))))==4
    # Both shoulders must hit even at either side of the guides and max lift.
    matrix=[]
    for dx,z in itertools.product([-.35,0,.35],[0,.43]):
        for sign,count in [(1,2),(-1,1)]:
            before=pcb.translate((dx,-sign*.29,z))
            after=pcb.translate((dx,-sign*.32,z))
            hits=probe(base,after)
            assert volume(base,before)<1e-6 and len(hits)==count,(dx,z,sign,hits)
            d=base.distance(socket.translate((dx,-sign*.32,z)))
            assert d>.4,(dx,z,sign,d)
            matrix.append(dict(dx=dx,lift=z,direction='pull' if sign==1 else 'push',
                         free_at_mm=.29,probe_mm=.32,contact_volumes_mm3=hits,socket_clearance_mm=round(d,5)))
    detail['probes']=matrix
    # Additional oblique pulls with an upward pitch about the PCB rear.
    # Stop tests use an imposed pose, without deformation of any part.
    tilt=[]
    for deg in [1,2]:
        pivot=(43.45,b.ymax,b.zmin)
        part=pcb.rotate(pivot,(44.45,b.ymax,b.zmin),-deg)
        hits=probe(base,part.translate((0,-.40,0)))
        assert len(hits)==2
        tilt.append(dict(angle_deg=deg,probe_mm=.40,contact_volumes_mm3=hits,
                         keeper_overlap_mm3=round(volume(keeper,part.translate((0,-.40,0))),7)))
    detail['pitch_probes']=tilt
    for n in ['Deck','Lid','Keeper']:
        path=Path('Print')/'Anchor-2200'/(n+'.stl')
        assert (root/path).read_bytes()==(OLD/path).read_bytes()
    solo=next(iter(parts(root/'CAD'/'Anchor-2200-Base.step').values()))
    assert solo.isValid() and len(solo.Solids())==1
    assert abs(base.Volume()-solo.Volume())<.001 and (base.Center()-solo.Center()).Length<.0001
    detail['base_volume_mm3']=round(solo.Volume(),4)
    return detail

if __name__=='__main__':
    result={}
    for label,root in [('R11',OLD),('R12',ROOT)]:
        result[label]=test(root)
        print(label,result[label],flush=True)
        (ROOT/'checks'/'retention.json').write_text(json.dumps(result,indent=2)+'\n')
