"""Revision 03. Reuse original M3 shell, change only harness interfaces. All dimensions in mm."""
from schedule import *
import original
def pose(obj,x,v,angle):
    return obj.rotate((0,0,0),(0,0,1),-angle).translate((x,-v,0))
def cross_shape(profile,length):
    points=[V(-length/2,-u,z) for u,z in profile]
    return cq.Solid.extrudeLinear(cq.Wire.makePolygon(points,close=True),[],V(length,0,0))
def holder(item,split):
    h=(CHAN+item['pair'])/2
    z=item['z'];base=FLOOR-.10
    hl=h+.90
    right=[(hl,base)]
    if item['pair']:
        throat=1.03
        top=z+.38+h-throat
        right.extend([(hl,top+.47),(throat,top+.47),(throat,top),(h,z+.38)])
    else:
        right.extend([(hl,split-.15),(h,split-.15)])
    right.append((h,z-.96))
    section=right+[(-u,t) for u,t in reversed(right)]
    return pose(cross_shape(section,item['length']),item['x'],item['v'],item['angle'])
def bridge(item,a):
    L=item['length']/2
    h=CHAN/2
    b=box(-L,-h-.95,a+DECK-.12,L,h+.95,a+TOP)
    tunnel=box(-L-.2,-h,a+DECK-.3,L+.2,h,a+BRIDGE)
    return pose(b.cut(tunnel),item['x'],item['v'],item['angle'])
def routed_base(k,items):
    return one(join(original.base(k),[holder(i,k.split) for i in items if i['kind']=='base']))
def routed_deck(k,items,riser):
    a=k.split;D=k.landing;z=a+BED;H=D+.1;h=CHAN/2
    # Arc annuli keep 2.05 mm channel width through both rounded corners.
    def arc(x,y,r,sign):
        sleeve=cyl(x,y,z,r+h,H-z).cut(cyl(x,y,z-.1,r-h,H-z+.2))
        y0,y1=sorted((y,y+sign*(r+h+.2)))
        return sleeve.intersect(box(x-r-h-.3,y0,z-.2,x,y1,H+.2))
    w4=join(box(9.65,19.5-h,z,38,19.5+h,H),[
        arc(9.65,23.50,4,-1),box(5.65-h,23.50,z,5.65+h,JP-3,H),arc(8.65,JP-3,3,1),
        box(8.65,JP-h,z,JX,JP+h,H),cyl(JX,JP,z,h,H-z)])
    x,v=riser;angle=math.degrees(math.atan2(v-JM,x-JX))
    length=math.hypot(x-JX,v-JM)
    w5=pose(box(0,-h,z,length,h,H),JX,JM,angle).fuse(cyl(JX,JM,z,h,H-z))
    neg=pose(box(-3.14,-1.36,a-.15,1.40,1.36,H,.56),x,v,angle)
    pos=box(36.80,18.14,a-.15,43.40,20.86,H,.79)
    openings=[pos,neg]
    if k.cap=='800':openings.append(box(16.45,50.33,a-.15,19.7,53.12,H,.45))
    part=strip(original.deck(k),openings)
    part=strip(part,[w4,w5])
    part=join(part,[bridge(i,a) for i in items if i['kind']=='deck'])
    return one(part)
def coupon():
    # Same bed, wall, roof and lip sections as the product. Check one bridge and both lead spacings.
    a=0; width=27
    c=box(0,0,0,width,28,DECK,1.8)
    c=c.cut(box(-1,4-CHAN/2,BED,width+1,4+CHAN/2,2.7))
    c=join(c,[bridge(dict(x=x,v=4,angle=0,length=3.2),0) for x in (6,20)])
    for p,vv in ((2.,12.),(2.54,21.)):
        item=dict(x=13.5,v=vv,angle=0,length=6.,pair=p,z=4.1)
        c=c.fuse(holder(item,6).translate((0,0,-.2)))
    c=one(c.clean())
    mesh(c,PRINT/'26AWG-fit.stl')
    cq.exporters.export(c,str(STEP/'26AWG-fit.step'))
    assert trimesh.load_mesh(PRINT/'26AWG-fit.stl').is_volume
COL={'Base':'263e53','Deck':'c98437','Lid':'e8eff0','W1':'e62932','W3':'f03a38','W4':'ed2431',
    'W2':'222732','W5':'1a202d','Plugs':'ebede5','Charger':'14708a','Battery':'e8ad31','Switch':'53616b',
    'Stem':'202531','UWB':'edece5','Antenna':'e6b246','Metal':'abb7c2','Details':'444e60','Ports':'b4c5cb','Bolts':'424852','Nuts':'515962'}
def export(k,models,tag=''):
    assy=cq.Assembly(name=k.name+tag)
    for key,s in models.items():
        assy.add(s,name=key,color=cq.Color(*[int(COL[key][i:i+2],16)/255 for i in (0,2,4)]))
    assy.export(str(STEP/(k.name+tag+'.step')))
def build(k):
    view=REF/k.name
    out=PRINT/k.name
    for p in (view,out,STEP):p.mkdir(parents=True,exist_ok=True)
    wires,info,items,riser=harness(k)
    parts=dict(Base=routed_base(k,items),Deck=routed_deck(k,items,riser),Lid=original.lid(k))
    refs={**cdk_refs(k),**rear_refs(k),**hardware(k),**wires}
    export(k,parts)
    export(k,{**parts,**refs},'-Wired')
    for name,s in {**parts,**refs}.items():

        if name in parts:
            path=out/(name+'.stl')
            mesh(on_bed(s,name),path)
            m=trimesh.load_mesh(path)
            print(k.name,name,round(s.Volume(),1),m.is_volume,len(m.split(only_watertight=False)),flush=True)
        mesh(s,view/(name+'.stl'))
    layout(k,parts)
if __name__=='__main__':
    from concurrent.futures import ProcessPoolExecutor
    with ProcessPoolExecutor(max_workers=3) as pool:
        list(pool.map(build,[k for k in KITS if len(sys.argv)==1 or k.cap in sys.argv[1:]]))
    coupon()
    schedule()

