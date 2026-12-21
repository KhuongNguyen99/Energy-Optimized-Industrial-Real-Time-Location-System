from pathlib import Path
import sys,json,math,hashlib
HERE=Path(__file__).resolve().parent
OUTDIR=HERE/'work'
OUTDIR.mkdir(exist_ok=True)
R6=HERE.parent/'enclosures-M3-R06'
sys.path.insert(0,str(R6/'source'))
import build as b
from build import cq,V,one,box,pose
import trimesh
from math import sin,cos,sqrt,atan2,tan,pi
def hooks_for(kit):
    layout=json.loads((R6/'source'/'scene'/kit/'layout.json').read_text())
    return [i for i in layout['retainers'] if i['wire']=='W1/W2']
def local(kit='Tag-300'):
    return [dict(i,x=i['station']-i['pivot'],v=0.,angle=0.,z=0.) for i in hooks_for(kit)]
def design(i,kind):
    if kind=='R06':return b.hook(i,i['z'])
    u=1.025; f=u+3.; r=.9;c=.125; nose=.45
    H=i['height_mm']; span=i['pair']*.5
    tx=(1.21875+2.25*nose-H)/.75
    tz=H-nose
    sh=(cq.Workplane('XZ',origin=(0,i['length']/2,0)).moveTo(u,-.14).lineTo(u,0)
        .threePointArc((c+r*sqrt(.8),r*sqrt(.2)),(c+.6*r,.8*r))
        .lineTo(tx-.6*nose,tz-.8*nose).threePointArc((tx-nose,tz),(tx,H)))
    if kind=='A':
        radius=H-.50
        x0=f-radius
        sh=sh.lineTo(x0,H).threePointArc((x0+radius*sqrt(.5),.50+radius*sqrt(.5)),(f,.50))
    elif kind=='B':
        # A single chamfer, tangent to the flat roof and outside wall through two rounds.
        ax,az=1.0,.80
        ang=atan2(H-az,f-ax)
        R=.72; S=.48
        cx=ax-R*tan(ang/2)
        cz=az-S*tan((pi/2-ang)/2)
        assert cz>=.5
        def top(a):return (cx+R*sin(a),H-R+R*cos(a))
        def bot(a):return (f-S+S*sin(a),cz+S*cos(a))
        sh=sh.lineTo(cx,H).threePointArc(top(ang/2),top(ang)).lineTo(*bot(ang)).threePointArc(bot((pi/2+ang)/2),bot(pi/2))
    else:raise KeyError(kind)
    sh=sh.lineTo(f,-.14).close().extrude(i['length']).val()
    edges=[e for e in sh.Edges() if e.geomType()=='CIRCLE' and e.BoundingBox().ylen<.0001 and e.Center().z>1.18]
    sh=sh.fillet(.14,edges).translate((span,0,0))
    if i['root']<0:sh=sh.mirror('YZ')
    return pose(sh.translate((0,0,i['z'])),i['x'],i['v'],90+i['angle'])
def pair(kit,kind):
    data=local(kit);i,j=data; h=1.025+i['pair']/2; w=3.+h
    x0=i['x']-i['length']/2; x1=j['x']+j['length']/2
    shelf=box(x0,-w,-4,x1,w,-.96)
    plugs=[box(x0,h,-1.06,x0+i['length'],w,0),box(x1-j['length'],-w,-1.06,x1,-h,0)]
    main=one(shelf.fuse(*plugs).clean())
    return one(main.fuse(*(design(j,kind) for j in data)).clean())
def save(s,path):
    assert s.isValid()
    s.exportStl(str(path),tolerance=.007,angularTolerance=.07,relative=False)
    m=trimesh.load_mesh(path)
    assert m.is_volume and len(m.split(only_watertight=False))==1
    print(path.name, m.bounds.round(3).tolist(),flush=True)
if __name__=='__main__':
    for label,y in [('red',1.),('black',-1.)]:
        save(cq.Solid.makeCylinder(.7,16,V(-8,y,0),V(1,0,0)),OUTDIR/(label+'.stl'))
    for tag in ['R06','A','B']:
        solid=pair('Tag-300',tag)
        save(solid,OUTDIR/(tag+'.stl'))
        if tag!='R06':
            # Full bed contact and the same layer phase at the wire datum as the actual enclosure.
            plinth=box(-9.25,-8.0,-5.12,8.75,8.0,-3.92,1.50)
            test=one(solid.fuse(plinth).clean()).translate((9.25,8.,5.12))
            save(test,HERE/(tag+'-sample.stl'))
            cq.exporters.export(test,str(HERE/(tag+'-sample.step')))

