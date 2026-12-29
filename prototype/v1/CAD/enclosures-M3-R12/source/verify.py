"""Read the exported STEP solids back and check assembly clearance.
Use the STEP models already downloaded in component-review/inputs, when available.
Run with --references to require those external files. No online calls.
"""
from build import *
from itertools import combinations
from hashlib import sha256
EPS=1e-5
def sumvol(a,b):
    return sum(abs(i.Volume()) for i in a.intersect(b).Solids())
def fileid(p):return sha256(p.read_bytes()).hexdigest()
def check(k):
    errors=[]
    p=STEP/(k.name+'.step')
    shells=cq.importers.importStep(str(p)).solids().vals()
    assert len(shells)==4 and all(s.isValid() for s in shells)
    shells=sorted(shells,key=lambda v:v.BoundingBox().zmin)
    parts=dict(zip(['Base','Keeper','Deck','Lid'],shells))
    print('Checking',k.name,flush=True)
    nominals={**cdk_refs(k),**rear_refs(k)}
    report={'step_sha256':fileid(p),'supplier_sha256':{},'checks_mm3':{},'nominal_mm':{},'failures':errors}
    values=report['nominal_mm']
    def test(s,a,b):
        vv=sumvol(a,b)
        report['checks_mm3'][s]=round(vv,7)
        if vv>EPS:errors.append([s,round(vv,7)])
    for a,b in combinations(parts,2):test(a+' / '+b,parts[a],parts[b])
    housing=many(*shells)
    for name,s in nominals.items():test('Housing / '+name,housing,s)
    for a,b in combinations(nominals,2):test(a+' / '+b,nominals[a],nominals[b])
    def load_ref(folder,pre,degrees,shift):
        path=next((SURVEY/folder).glob(pre+'*.step'),None)
        if not path:
            if '--references' in sys.argv:raise FileNotFoundError(folder+'/'+pre)
            return
        report['supplier_sha256'][path.name]=fileid(path)
        ss=cq.importers.importStep(str(path)).solids().vals()
        for i,s in enumerate(ss):
            if degrees:s=s.rotate((0,0,0),(0,0,1),degrees)
            s=s.translate(shift)
            test(pre+' #'+str(i)+' / housing',s,housing)
    load_ref('qorvo','unofficial_',0,(16.5982235186972,-31.658389416027,k.board))
    x,v,w,l=k.charger
    if k.cap=='300':load_ref('adafruit','4410',90,(x+w,-v-l,3.6))
    if k.cap=='800':load_ref('adafruit','6091',-90,(x,-v,3.6))
    # Usable plug approach gauges, oriented at the midpoints on the survey. Not a cable guarantee.
    C=k.board
    for i,y in enumerate([30.4,41.2]):
        test('Micro USB '+str(i+1)+' 13.2 x 7.4 gauge',housing,box(-12,y-6.6,C-.52,-.1,y+6.6,C+6.88))
    x,y=k.jack
    usbc=box(x+.5,y-7.,2.4,x+12.,y+7.,10.1) if k.cap=='800' else box(x-7.,y+.5,2.4,x+7.,y+12.,10.1)
    test('USB-C 14 x 7.7 gauge',housing,usbc)
    for y in [3.48,10.18]:
        test('SW '+str(y)+' diameter 4.2 gauge',housing,cyl(31.02,y,C+7,2.1,12.))
    f,v,z=switch_pos(k)
    test('Switch travel and vertical entry',housing,box(f,v-1.95,z+1.10,f+4.5,v+1.95,z+2.8))
    test('Switch entry before deck',parts['Base'],box(f-3.51,v-4.41,z,f+.01,v+4.41,k.split+1.))
    test('Switch stem entry before deck',parts['Base'],box(f,v-1.95,z+1.1,f+4.5,v+1.95,k.split+1.))
    test('J12 wire opening 14 x 6.5',parts['Deck'],box(8.6,53,k.split-.3,22.6,59.5,k.landing+.25))
    x,v,w,l,t=k.cell
    extra=box(x-.45,v-.45,2.5,x+w+.45,v+l+.45,2.5+t+1.)
    test('Pack plus 0.45 per side and 1 in height',housing,extra)
    for name in ('Charger','Switch','Ports'):test('Enlarged pack / '+name,extra,nominals[name])
    ant=box(-6.,-9.,0,33.15,0.,k.height)
    metal=[]
    for name in ['Battery','Charger','Switch','Ports','Metal']:
        test('Antenna zone / '+name,ant,nominals[name])
    # Gauges are based on the physical kit tolerances, independent of the seat and pocket cutters.
    expected_head_z=21.0
    assert len(k.screws)==4 and HEAD_FACE==expected_head_z and BOLT_LENGTH==20.0 and NUT_DEPTH==5.0
    assert THRU_R>=1.70 and BORE_R>=3.10 and 5.8<=NUT_AF<6.01
    assert k.height-24.0>5.0
    def seat(label,solid,gauge):
        missing=abs(gauge.Volume()-sumvol(solid,gauge))
        report['checks_mm3'][label]=round(missing,7)
        if missing>EPS:errors.append([label,missing])
    def ring(x,y,z,r,R,h):
        return cyl(x,y,z,R,h).cut(cyl(x,y,z-.01,r,h+.02))
    for i,(x,y) in enumerate(k.screws):
        q='M3 '+str(i+1)+' '
        test(q+'shaft gauge 3.40',housing,cyl(x,y,-.2,1.70,k.height+.4))
        test(q+'head insertion gauge 5.90',housing,cyl(x,y,21.,2.95,k.height-20.))
        test(q+'nut insertion gauge 5.60 AF',housing,hexagon(x,y,-1.,5.6,6.))
        seat(q+'head seat missing volume',parts['Lid'],ring(x,y,20.6,1.8,2.75,.4))
        seat(q+'nut seat missing volume',parts['Base'],ring(x,y,5.,1.8,2.75,.4))
        seat(q+'deck interface support lower',parts['Base'],ring(x,y,k.split-.25,1.8,4.,.25))
        seat(q+'deck interface support upper',parts['Lid'],ring(x,y,k.landing,1.8,4.,.25))
        seat(q+'deck material at hole',parts['Deck'],ring(x,y,k.split+.45,1.8,4.,DECK-.45))
        seat(q+'keeper material at hole',parts['Keeper'],ring(x,y,k.split,1.8,4.,.45))
        rot=nut(x,y).rotate((x,-y,0),(x,-y,1),30)
        if sumvol(parts['Base'],rot)<.03:errors.append([q+'nut can spin'])
        metal.extend([nut(x,y),bolt(x,y)])
    test('Antenna zone / hardware',ant,many(*metal))
    test('Installed M3 hardware / exported housing',housing,many(*metal))
    for name in nominals:test('Hardware / '+name,nominals[name],many(*metal))
    test('Enlarged pack / hardware',extra,many(*metal))
    # Open gate before the charger is lowered onto its pins. Clear locators by 0.22 mm.
    if k.feet:
        d=V(-1.8,0,1.65) if k.cap=='800' else V(0,1.8,1.65)
        for name in ('Charger','Ports'):
            for frac in (0.,.5,1.):
                test(name+' lateral insertion '+str(frac),parts['Base'],nominals[name].translate((d.x*frac,d.y*frac,1.65)))
            for rise in (.5,1.):test(name+' vertical insertion '+str(rise),parts['Base'],nominals[name].translate((0,0,rise)))
        for x,y in k.feet:
            seat('Locating pin '+str((round(x,2),round(y,2))),parts['Base'],cyl(x,y,3.6,.97,1.18))
    x,y,w,h=tape_seat(k)
    tape=box(x+.5,y+.5,2.8,x+w-.5,y+h-.5,3.6,.5)
    test('Insulating tape / base',parts['Base'],tape)
    test('Insulating tape / charger',nominals['Charger'],tape)
    seat('Flat mounting pad support',parts['Base'],tape.translate((0,0,-.8)))
    values.update({'grip':16.,'head_recess_below_face':round(k.height-24.,2),
                   'tip_inset':1.,'thread_beyond_nut':1.6,'hex_flat_clearance_per_face':.2,
                   'shaft_radial_clearance':.25,'head_radial_clearance':.45,
                   'minimum_radial_boss_wall_at_hex_vertex':round(BOSS_R-NUT_AF/math.sqrt(3),3),
                   'charger_pin_radial_clearance':.25 if k.feet else None})
    values.update({'pack_to_outer_split_datum':round(k.split-2.5-t,2),'jumper_proxy_to_ceiling':round(OVER-12.,2),
        'jumper_pin_tail_to_deck':round(STAND-1.32,2),'pcb_lift':round(2.18-1.68,2),
        'antenna_tip_to_inner_wall':round(-8.91-(T+WALL),2),
        'charger_stated_height_to_outer_split_datum':round(k.split-3.6-7.2,2),
        'minimum_post_radial_gap_to_community_board':round(1.5-1.13-math.hypot(.068,.07),3)})
    for name,s in parts.items():
        meshp=PRINT/k.name/(name+'.stl')
        m=trimesh.load_mesh(meshp)
        deviation=abs(1.-m.volume/s.Volume())
        if deviation>.001:errors.append([name+' STEP to STL volume drift',deviation])
        if abs(m.bounds[0,2])>.001 or not m.is_volume:errors.append([name+' mesh placement or volume'])
    print('   checks',len(report['checks_mm3']),'exceptions',errors,flush=True)
    return report
if __name__=='__main__':
    from concurrent.futures import ProcessPoolExecutor
    with ProcessPoolExecutor(max_workers=3) as pool:
        data=dict(zip((k.name for k in KITS),pool.map(check,KITS)))
    (ROOT/'source'/'fit-check.json').write_text(json.dumps(data,indent=2))
    if any(review['failures'] for review in data.values()):raise SystemExit(1)

