"""Inspect every R09 hook and compare all actual meshes with R08.
Uses print coordinates and the independent local hook drawing dimensions in mm.
"""
from pathlib import Path
from math import sin, cos, pi, radians, degrees, atan, tan
from hashlib import sha256
import json,csv
import cadquery as cq
import numpy as np
import trimesh
from shapely.geometry import MultiLineString, Point

root=Path(__file__).resolve().parents[1]
old=root.parent/'enclosures-M3-R08'
kits=['Tag-300','Anchor-800','Anchor-2200']
def sha(p):
    return sha256(p.read_bytes()).hexdigest()
def read(p):
    return json.loads(p.read_bytes())
def check(mesh,hook,origin,offset=0.):
    theta=radians(hook['angle'])
    axis=np.array([cos(theta),-sin(theta),0.])
    across=hook['root']*np.array([-sin(theta),-cos(theta),0.])
    assert abs(offset)<hook['length']/2-.14
    center=np.array([hook['x'],-hook['v'],hook['z']])-origin+axis*offset
    pitch=hook.get('pair',0.)
    plane=trimesh.intersections.mesh_plane(mesh,axis,center)-center
    section=MultiLineString(np.stack((plane@across-pitch*.5,plane[:,:,2]),axis=-1).tolist())
    H=hook['height_mm']
    if pitch:
        wall,top,low=4.025,.72,.48
        slope=(H-.80)/3.025
    elif hook.get('flush'):
        wall,top,low=2.875,.55,.39
        slope=(H-.80)/(wall-.885)
    else:
        wall,top,low=2.425,.50,.32
        slope=.75
    a=atan(slope)
    # Predict contact points by intersecting offset tangent lines.
    line=.80+slope*wall
    c1=(line-top/cos(a)-H+top)/slope
    c2=line-low/cos(a)-slope*(wall-low)
    arc1=[(c1+top*sin(t),H-top+top*cos(t)) for t in np.linspace(0.,a,9)]
    arc2=[(wall-low+low*sin(t),c2+low*cos(t)) for t in np.linspace(a,pi/2,9)]
    flat=np.linspace(arc1[-1],arc2[0],13)
    errors=[max(section.distance(Point(p)) for p in pts) for pts in (arc1,flat,arc2)]
    return dict(wire=hook['wire'],part=hook['kind'],root=hook['root'],station_mm=round(hook['station'],6),
                axial_offset_mm=offset,slope_degrees=round(degrees(a),5),max_profile_deviation_mm=[round(x,6) for x in errors])
def main():
    files=[Path('Wire-lengths.csv'),Path('checks/coupon-layout.json')]
    for folder in ['Print','source/scene']:
        paths=sorted(p.relative_to(root) for p in (root/folder).rglob('*.stl'))
        assert paths==sorted(p.relative_to(old) for p in (old/folder).rglob('*.stl'))
        files+=paths
    def parts(folder):
        with (folder/'Parts.csv').open(encoding='utf-8-sig',newline='') as stream:
            return [r[:-1] if r[0].startswith('Printed ') else r for r in csv.reader(stream)]
    assert parts(old)==parts(root)
    report={}
    coupon=read(root/'checks/coupon-layout.json')
    colors={}
    for k in kits:
        path=Path('source/scene')/k/'layout.json'
        before,now=read(old/path),read(root/path)
        assert before['revision']=='R08-M3'
        assert now==dict(before,revision='R09-M3',filaments=now['filaments'])
        expected={'Base':('Black','#202124'),'Lid':('White','#FAFAFA'),
                  'Deck':('Red','#D62932') if k=='Tag-300' else ('Blue','#1565D8')}
        assert now['filaments']=={name:dict(name=label,hex=hexcode) for name,(label,hexcode) in expected.items()}
        for suffix in ('.step','-Wired.step'):
            step=Path('CAD')/(k+suffix)
            obj=cq.Assembly.load(str(root/step))
            recorded={}
            for name,(label,hexcode) in expected.items():
                rgba=obj.objects[name].color.toTuple()
                encoded='#'+''.join(f'{round(value*255):02X}' for value in rgba[:3])
                assert encoded==hexcode and rgba[3]>.999,(step,name,rgba)
                recorded[name]=dict(name=label,hex=encoded)
            colors[step.as_posix()]=dict(sha256=sha(root/step),readback=recorded)
            print(step,{name:spec['name'] for name,spec in recorded.items()})
        checks=[]
        for kind in ['Base','Deck']:
            p=Path('Print')/k/(kind+'.stl')
            mesh=trimesh.load_mesh(root/p)
            origin=np.array([now['left'],-now['end'],now['split'] if kind=='Deck' else 0.])
            for i in now['retainers']:
                if i['kind'].title()!=kind:continue
                # The rear 2200 support merges with the switch fence at v=24.7.
                # Cut through the exposed roof at v=25.6, 0.35 mm from the end.
                tied=k=='Anchor-2200' and i['wire']=='W1/W2' and i['root']==-1
                checks.append(check(mesh,i,origin,.9 if tied else 0.))
                if i['wire']=='W5' and k in kits[:2]:
                    row=4. if k==kits[0] else 11.
                    coupon.append(dict(i,x=10+i['station']-i['pivot'],v=row,angle=0,z=1.80))
        report[k]=checks
    assert len(coupon)==12 and sum(len(a) for a in report.values())==32
    p=Path('Print/26AWG-fit.stl')
    mesh=trimesh.load_mesh(root/p)
    report['coupon']=[check(mesh,i,np.zeros(3)) for i in coupon]
    assert all(sha(old/f)==sha(root/f) for f in files)
    worst=0.
    for k,rows in report.items():
        errors=[max(r['max_profile_deviation_mm']) for r in rows]
        worst=max(worst,max(errors))
        print(k,len(rows),'maximum deviation',max(errors),'mm')
        for r,e in zip(rows,errors):
            if e>.01:print(r)
    assert worst<.01
    result=dict(compared_with=old.name,unchanged_sha256={p.as_posix():sha(root/p) for p in files},step_filaments=colors,
        scope='All print and scene meshes, routes, hardware and quantities match R08. Filament colors read from six STEP assemblies. STL sections sampled at 9, 13 and 9 points on top round, bevel and lower round. Limit 0.01 mm. Sections through hook centers except the rear 2200 battery hook, sampled 0.90 mm along the hook where its outer face emerges from the switch fence.',
        sections=report)
    (root/'checks/R08-compatible.json').write_text(json.dumps(result,indent=2)+'\n')
if __name__=='__main__':main()
