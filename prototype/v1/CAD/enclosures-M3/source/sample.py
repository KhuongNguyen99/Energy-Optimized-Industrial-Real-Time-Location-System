"""Two-piece printer coupon. One production M3 joint, slide pocket, and two locating peg sizes."""
from build import *
from plate import read_binary_stl,validate_mesh
def sample():
    k=KITS[0]
    x,v=k.screws[1]
    # Actual base crop, including the outer hex recess, and switch channel.
    lower=base(k).intersect(box(26.,1.8,-1.,54.,26.7,13.))
    support=deck(k).intersect(box(0.,46.5,k.landing,7.5,54.,k.board+2.)).translate((31.2-3.775,50.1-8.5,2.-k.landing))
    lower=one(join(lower,[support,loc_post(31.2,21.5)]))
    # Preserve the full grip by integrating a circular portion of the deck with the lid test block.
    upper=lid(k).intersect(box(x-4.6,v-4.6,k.landing-.1,k.right+1.,v+4.6,k.height+1.))
    washer=deck(k).intersect(cyl(x,v,k.split-.01,BOSS_R,DECK+.02))
    upper=one(join(upper,[washer]))
    hardware_pair=many(bolt(x,v),nut(x,v))
    for a,b in [(lower,upper),(hardware_pair,lower),(hardware_pair,upper)]:
        assert sum(abs(s.Volume()) for s in a.intersect(b).Solids())<1e-6
    assert abs(upper.BoundingBox().zmin-k.split)<1e-5
    plate=many(on_bed(lower,'Base'),on_bed(upper,'Lid').translate((32,0,0)))
    dest=PRINT/'Optional-fit-sample.stl'
    mesh(plate,dest)
    pts,fs=read_binary_stl(dest)
    loaded=trimesh.Trimesh(vertices=pts,faces=fs,process=False)
    records=[]
    for i,m in enumerate(loaded.split(only_watertight=False)):
        assert abs(m.bounds[0,2])<.0001
        records.append(validate_mesh(m.vertices,m.faces,'Fit piece '+str(i)))
    assert len(records)==2
    result={'hardware':'M3 x 20 plus plain M3 nut','grip_mm':HEAD_FACE-NUT_DEPTH,'two_parts':records}
    (ROOT/'source'/'sample-check.json').write_text(json.dumps(result,indent=2))
    print(result)
if __name__=='__main__':sample()

