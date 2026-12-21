from pathlib import Path
p=Path('source/build.py')
s=p.read_text(encoding='utf-8-sig')
s='"""R04 M3 • 0.4 mm nozzle • Geometry is in mm. Rebuild from this folder."""\n'+s[s.index('from schedule'):]
s=s.replace('hl=h+.90','hl=h+BASE_WALL').replace('top+.47','top+.68')
s=s[:s.index('    return pose(cross_shape')]+'''    # Widen the tall stands along the track at floor level. That leaves lateral
    # clearance to the pouch and the charger, including on the 2200 mAh assembly.
    a=item['length']/2
    stand=cross_shape(section,2*a)
    skirt=(cq.Workplane('XZ',origin=(0,hl,0)).moveTo(-a-1.10,base).lineTo(a+1.10,base)
        .lineTo(a-.12,base+1.75).lineTo(-a+.12,base+1.75).close().extrude(2*hl).val())
    return pose(one(stand.fuse(skirt).clean()),item['x'],item['v'],item['angle'])
'''+Path('work/clamp.py').read_text(encoding='utf-8-sig')+s[s.index('def routed_deck'):]
s=s.replace('neg=pose(box(-3.14','neg=pose(box(-2.15 if k.cap=="800" else -3.14')
s=s[:s.index('    part=join(part,[bridge')]+'''    return add_hooks(part,items,D)
def coupon():
    # Reuse both product hook pairs, grooves and the actual lower saddle sections.
    c=box(0,0,0,20,32,DECK,1.25)
    hooks=[]
    for row,key in ((4.,'300'),(11.,'800')):
        k=next(x for x in KITS if x.cap==key)
        _,_,items,_=harness(k)
        for i in items:
            if i['wire']=='W5':
                hooks.append({**i,'x':10+i['station']-i['pivot'],'v':row,'angle':0,'z':DECK})
        c=c.cut(box(-1,row-CHAN/2,BED,21,row+CHAN/2,2.7))
    c=add_hooks(c,hooks,DECK)
    for p,v in ((2.,19.),(2.54,27.)):
        item=dict(x=10.,v=v,angle=0,length=6. if p==2. else 4.5,pair=p,z=PH_Z)
        c=c.fuse(holder(item,12.2).translate((0,0,DECK-FLOOR)))
    c=one(c.clean())
    mesh(c,PRINT/'26AWG-fit.stl')
    cq.exporters.export(c,str(STEP/'26AWG-fit.step'))
    assert trimesh.load_mesh(PRINT/'26AWG-fit.stl').is_volume
'''+s[s.index('COL='):]
p.write_text(s,encoding='utf8')

