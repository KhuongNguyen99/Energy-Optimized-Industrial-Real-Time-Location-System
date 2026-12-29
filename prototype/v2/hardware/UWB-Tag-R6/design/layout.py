from parts import *
from xml.etree import ElementTree as ET
import pcbnew as b
import sys,json
def xy(x,y):return b.VECTOR2I(b.FromMM(x),b.FromMM(y))
def pt(x,y):return xy(x+100,y+70)
shape=json.loads((S/'shape.json').read_text()); W,H,R=shape['W'],shape['H'],shape['R']
def lands(name,n,pitch,w,h):
    s=f'(footprint "{name}" (version 20240108) (generator "wearable")(layer "F.Cu") (attr smd)'
    for num in range(1,n+1):
        y=(num-(n+1)*.5)*pitch
        s+=f'(pad "{num}" smd rect (at 0 {y}) (size {w} {h})(layers "F.Cu" "F.Mask"))'
    x=w/2+.22;y=((n-1)*pitch+h)/2+.22
    s+=f'(fp_rect (start {-x} {-y})(end {x} {y})(stroke(width 0.05)(type solid))(fill none)(layer "F.CrtYd")))'
    (L/(name+'.kicad_mod')).write_text(s)
lands('Pogo5',5,1.27,.86,.86)
lands('WirePair',2,1.85,1.75,1.32)
board=b.BOARD()
board.SetCopperLayerCount(4)
board.GetDesignSettings().SetAuxOrigin(pt(0,H))
board.GetDesignSettings().SetBoardThickness(b.FromMM(1.0))
def edge(start,end,mid=None):
    e=b.PCB_SHAPE(board)
    if mid is None:
        e.SetShape(b.SHAPE_T_SEGMENT);e.SetStart(pt(*start));e.SetEnd(pt(*end))
    else:
        e.SetShape(b.SHAPE_T_ARC);e.SetArcGeometry(pt(*start),pt(*mid),pt(*end))
    e.SetWidth(b.FromMM(.05));e.SetLayer(b.Edge_Cuts);board.Add(e)
a=R*(1-2**-.5)
edge((R,0),(W-R,0));edge((W-R,0),(W,R),(W-a,a))
r2=shape['Rbottom']
a2=r2*(1-2**-.5)
edge((W,R),(W,H-r2));edge((W,H-r2),(W-r2,H),(W-a2,H-a2))
edge((W-r2,H),(r2,H));edge((r2,H),(0,H-r2),(a2,H-a2))
edge((0,H-r2),(0,R));edge((0,R),(R,0),(a,a))
nets={};match={}
early='--pads' in sys.argv
if not early:
    for net in ET.parse(K/'tag.xml').findall('nets/net'):
        info=b.NETINFO_ITEM(board,net.get('name'));board.Add(info)
        nets[net.get('name').lstrip('/')]=info
        for node in net.findall('node'):match[node.get('ref'),node.get('pin')]=info,node
pads=[]
for ref,r in rows.items():
    lib,name=r['fp'].split(':')
    path=L if lib=='Wearable' else Path(os.environ['KICAD10_FOOTPRINT_DIR'])/(lib+'.pretty')
    f=b.FootprintLoad(str(path),name)
    assert f,r['fp']
    f.SetReference(ref);f.SetValue(r['val']);f.SetFPIDAsString(r['fp'])
    f.SetPath(b.KIID_PATH('/'+uid('root')+'/'+uid(ref)))
    board.Add(f)
    # KiCad's FromMM truncates some exact decimal placements by one nanometre.
    f.SetPosition(b.VECTOR2I(round((100+r['x'])*1e6),round((70+r['y'])*1e6)))
    if r['side']=='B':f.Flip(f.GetPosition(),b.FLIP_DIRECTION_TOP_BOTTOM)
    f.SetOrientationDegrees(r['a'])
    f.Reference().SetVisible(False);f.Value().SetVisible(False)
    f.SetField('Part',r['mpn'])
    f.GetField('Part').SetVisible(False)
    seen=set()
    for pad in f.Pads():
        a=pad.GetNumber()
        if not a: continue
        seen.add(a)
        desc,net=r['pins'][a]
        if not early and (ref,a) in match:
            info,node=match[ref,a]
            pad.SetNet(info);pad.SetPinType(node.get('pintype','passive'));pad.SetPinFunction(node.get('pinfunction',''))
            if net!='-':assert net==info.GetNetname().lstrip('/'),(ref,a,net,info.GetNetname())
        elif not early:assert net=='-',(ref,a,net)
        box=pad.GetBoundingBox();p=pad.GetPosition()
        if not pad.IsOnLayer(b.F_Cu if r['side']=='F' else b.B_Cu):continue
        pads.append(dict(ref=ref,pin=a,side=r["side"],net=net,x=round(p.x/1e6-100,5),y=round(p.y/1e6-70,5),w=round(box.GetWidth()/1e6,5),h=round(box.GetHeight()/1e6,5),th=pad.GetAttribute()==b.PAD_ATTRIB_PTH))
    assert seen==set(r['pins']),ref
out=json.dumps(pads,indent=1)
if early:
    (S/'pads.json').write_text(out)
    b.SaveBoard(str(K/'placed.kicad_pcb'),board,True)
    print(len(rows),'parts',len(pads),'pads');sys.exit()
assert out==(S/'pads.json').read_text(), 'stale pads'

routes=json.loads((S/'routes.json').read_text())
assert not routes['failed']
for net,side,w,x1,y1,x2,y2 in routes['tracks']:
    tr=b.PCB_TRACK(board);tr.SetNet(nets[net]);tr.SetLayer(b.F_Cu if side=='F' else b.B_Cu);tr.SetWidth(b.FromMM(w))
    tr.SetStart(pt(x1,y1));tr.SetEnd(pt(x2,y2));board.Add(tr)
for net,x,y in routes['vias']:
    vi=b.PCB_VIA(board);vi.SetPosition(pt(x,y));vi.SetWidth(b.FromMM(.45));vi.SetDrill(b.FromMM(.20))
    vi.SetViaType(b.VIATYPE_THROUGH);vi.SetLayerPair(b.F_Cu,b.B_Cu);vi.SetNet(nets[net]);board.Add(vi)
for layer,net in [(b.In1_Cu,'GND'),(b.In2_Cu,'V3'),(b.F_Cu,'GND'),(b.B_Cu,'GND')]:
    z=b.ZONE(board);z.SetLayer(layer);z.SetNet(nets[net]);z.SetLocalClearance(b.FromMM(.155))
    z.SetMinThickness(b.FromMM(.15));z.SetPadConnection(b.ZONE_CONNECTION_FULL)
    z.SetIslandRemovalMode(b.ISLAND_REMOVAL_MODE_ALWAYS)
    outline=z.Outline();outline.NewOutline()
    for x,y in [(0,.63),(W,.63),(W,H),(0,H)]:
        q=pt(x,y);outline.Append(q.x,q.y)
    board.Add(z)
def label(msg,x,y,sz=.76,back=False,angle=0):
    sz=max(sz,.82)
    tx=b.PCB_TEXT(board);tx.SetText(msg);tx.SetLayer(b.B_SilkS if back else b.F_SilkS)
    tx.SetMirrored(back)
    tx.SetTextSize(xy(sz,sz));tx.SetTextThickness(b.FromMM(max(.115,sz*.16)));tx.SetTextAngleDegrees(angle)
    tx.SetPosition(pt(x,y));board.Add(tx)
exec((S/'legend.py').read_text(),globals())
assert b.SaveBoard(str(P/'Tag.kicad_pcb'),board,True)
print('Saved routed board.',len(routes['tracks']),'segments',len(routes['vias']),'vias')

