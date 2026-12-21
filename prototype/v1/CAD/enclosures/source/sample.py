"""Printer sample of the exact Tag base pocket, case counterbore, screw pilot and one CDK locator."""
from build import *
from plate import read_binary_stl,validate_mesh
def sample():
    k=KITS[0]
    tag=base(k)
    part=tag.intersect(box(24.,3.6,-1.,50.,27.,13.))
    # Actual deck post, surrounded by clear space to try it in one corner hole.
    peg=deck(k).intersect(box(0.,46.5,k.landing,7.5,54.,k.board+2.)).translate((26.-.775, -12.+50.1,2.-k.landing))
    # Test bore with the lid's pilot diameter and lead-in. Print with the open end up.
    post=cyl(29.,22.,1.92,2.7,k.split-1.92)
    part=join(part,[post,peg])
    part=strip(part,[cyl(29.,22.,1.7,.825,11.),taper(29.,22.,k.split-.44,.825,1.14,.45)])
    part=one(part)
    dest=PRINT/'Optional-fit-sample.stl'
    mesh(on_bed(part,'Sample'),dest)
    pts,fs=read_binary_stl(dest)
    record=validate_mesh(pts,fs,'Optional-fit-sample')
    (ROOT/'source'/'sample-check.json').write_text(json.dumps(record,indent=2))
    print(record)
if __name__=='__main__':sample()

