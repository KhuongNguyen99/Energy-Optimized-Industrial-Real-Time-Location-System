"""Inspect every R08 hook in the actual print meshes and compare R07 placement.
Uses print coordinates and the independent local hook drawing dimensions in mm.
"""
from pathlib import Path
from math import sin, cos, pi, radians, degrees, atan, tan
from hashlib import sha256
import json
import numpy as np
import trimesh
from shapely.geometry import MultiLineString, Point

root=Path(__file__).resolve().parents[1]
old=root.parent/'enclosures-M3-R07'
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
    files=[Path(f) for f in ['Wire-lengths.csv','Print/M3-joint-sample.stl','Parts.csv']]
    report={}
    coupon=read(root/'checks/coupon-layout.json')
    changed={}
    for k in kits:
        path=Path('source/scene')/k/'layout.json'
        before,now=read(old/path),read(root/path)
        assert before['revision']=='R07-M3' and now['revision']=='R08-M3'
        for key in (set(before)|set(now))-{'revision','volumes_mm3','retainers'}:
            assert before[key]==now[key],(k,key)
        for prev,item in zip(before['retainers'],now['retainers'],strict=True):
            expected=prev
            if k=='Tag-300' and prev['wire']=='W3':
                pos=27.375 if prev['root']==1 else 33.125
                expected=dict(prev,length=2.75,v=pos,station=pos,pivot=30.25,wall_mm=1.85,flush=True)
            assert item==expected,(k,prev,item)
        files+=[Path('Print')/k/'Lid.stl']
        checks=[]
        for kind in ['Base','Deck']:
            p=Path('Print')/k/(kind+'.stl')
            if k=='Tag-300' and kind=='Base':
                assert sha(root/p)!=sha(old/p)
                changed[p.as_posix()]=sha(root/p)
            else:
                files.append(p)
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
    assert sha(root/p)!=sha(old/p)
    changed[p.as_posix()]=sha(root/p)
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
    result=dict(compared_with=old.name,unchanged_sha256={p.as_posix():sha(root/p) for p in files},updated_sha256=changed,
        scope='The R08 layout changes only the Tag-300 W3 pair, revision and part volumes. All wire routes and hardware match R07. STL sections sampled at 9, 13 and 9 points on top round, bevel and lower round. Limit 0.01 mm. Sections through hook centers except the rear 2200 battery hook, sampled 0.90 mm along the hook where its outer face emerges from the switch fence.',
        sections=report)
    (root/'checks/R07-compatible.json').write_text(json.dumps(result,indent=2)+'\n')
if __name__=='__main__':main()
