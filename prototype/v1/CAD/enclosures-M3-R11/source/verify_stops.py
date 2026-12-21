"""Retest the installed parts by small vertical lift probes. Static CAD only."""
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
from original import *
from retention import SKIN, GUIDES, MINI, LANDS
from routes import harness

def digest(p):return sha256(p.read_bytes()).hexdigest()
def volume(s,t):return sum(abs(i.Volume()) for i in s.intersect(t).Solids())
def audit(k):
    cad=STEP/(k.name+'.step')
    base,keeper,deck,lid=sorted(cq.importers.importStep(str(cad)).solids().vals(),key=lambda s:s.BoundingBox().zmin)
    refs=rear_refs(k)
    wires=harness(k)[0]
    x,v,w,l,t=k.cell
    row={'sha256':digest(cad),'nominal_mm':{},'probes':{},'unchanged_prints':{}}
    r=row['nominal_mm']
    assert abs(keeper.BoundingBox().zmax-k.split-SKIN)<1e-5
    assert abs(deck.BoundingBox().zmin-k.split-SKIN)<1e-5
    assert volume(keeper,box(8.6,53.,2.,22.6,59.5,k.landing+.5))<1.e-5
    # The lower part has a solid layer across each mounting annulus. It should be
    # impossible to advance one of the retained parts through the keeper.
    def lift(name,s,amount,count):
        before=s.translate((0,0,amount-.01))
        after=s.translate((0,0,amount+.015))
        assert volume(keeper,before)<1.e-6,(k.name,name,'early contact')
        hits=[item for item in keeper.intersect(after).Solids() if item.Volume()>1.e-5]
        assert len(hits)>=count,(k.name,name,'miss',len(hits))
        row['probes'][name]={'lift_mm':amount,'contact_count':len(hits),
         'patch_centers_x_v':[[round(item.Center().x,3),round(-item.Center().y,3)] for item in hits],
         'volumes_at_0.015_overtravel_mm3':[round(item.Volume(),6) for item in hits]}
    lift('charger',refs['Charger'],.43,4)
    lift('switch body',refs['Switch'],.30,1)
    pack_gap={'300':1.75,'800':1.70,'2200':1.50}[k.cap]
    lift('battery top',refs['Battery'],pack_gap,1)
    if k.cap=='2200': lift('adapter',wires['Plugs'],.68,2)
    # Ports and components should remain clear as the board lifts to the stop.
    assert volume(keeper,refs['Ports'].translate((0,0,.43)))<1.e-6
    # Four independent side relief tests. The antenna and cable openings stay open.
    cell=refs['Battery']
    for label,(dx,dv) in zip(('left','right','top','bottom'),((-1,0),(1,0),(0,-1),(0,1))):
        a=cell.translate((dx*.98,-dv*.98,0))
        b=cell.translate((dx*1.03,-dv*1.03,0))
        assert volume(keeper,a)<1e-6 and volume(keeper,b)>.01,(k.name,label)
    assert volume(keeper,box(x-.45,v-.45,2.5,x+w+.45,v+l+.45,2.5+t+1.))<1.e-6
    r['battery_guide_gap']=1.
    r['battery_headroom']=pack_gap
    r['battery_headroom_R09']=round(k.split-2.5-t,3)
    r['switch_body_R09']=.45
    r['switch_body']=round(keeper.distance(refs['Switch']),4)
    r['charger_board']=round(keeper.distance(refs['Charger']),4)
    r['nearest_keeper_wire']=round(min(keeper.distance(wires['W'+str(i)]) for i in range(1,6)),4)
    assert r['nearest_keeper_wire']>=.30,r
    # Separately examine openings around the actual supplier parts, when present.
    if k.feet:
        x,v,w,l=k.charger
        tag=k.cap=='300'
        p=next((SURVEY/'adafruit').glob(('4410' if tag else '6091')+'*.step'))
        leaves=cq.importers.importStep(str(p)).solids().vals()
        installed=[s.rotate((0,0,0),(0,0,1),90 if tag else -90).translate((x+w,-v-l,3.6) if tag else (x,-v,3.6)) for s in leaves]
        components=[s for s in installed if s.BoundingBox().zmax>5.25]
        assert components
        moving=many(*components).translate((0,0,.43))
        r['supplier_parts_at_lift']=round(keeper.distance(moving),4)
        assert volume(keeper,moving)<1e-6 and r['supplier_parts_at_lift']>0
    # Broad plate moves down onto already seated hardware. W4/W5 are fed loose.
    # Check several heights near final seat. Horizontal insertion is not intended.
    fixed=many(base,*refs.values(),wires['Plugs'],wires['W1'],wires['W2'],wires['W3'])
    for shift in (.2,1.,3.,6.,9.):
        assert volume(keeper.translate((0,0,shift)),fixed)<1e-5,(k.name,shift)
    # Only the two anchor bases change from R10. Guard all other meshes.
    for n in ('Deck.stl','Keeper.stl','Lid.stl')+(('Base.stl',) if k.cap=='300' else ()):
        p=PRINT/k.name/n
        assert digest(p)==digest(ROOT.parent/'enclosures-M3-R10'/'Print'/k.name/n)
        row['unchanged_prints'][n]=digest(p)
    row['status']='pass'
    print(k.name,r,flush=True)
    return row
if __name__=='__main__':
    with ProcessPoolExecutor(max_workers=3) as pool:
        data=dict(zip((k.name for k in KITS),pool.map(audit,KITS)))
    assert digest(ROOT/'Wire-lengths.csv')==digest(ROOT.parent/'enclosures-M3-R10/Wire-lengths.csv')
    (ROOT/'checks'/'stop-check.json').write_text(json.dumps(data,indent=2))

