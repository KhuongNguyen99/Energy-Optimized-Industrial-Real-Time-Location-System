from parts import *
from xml.etree import ElementTree as ET
import pcbnew as b
import sys,json
def xy(x,y):return b.VECTOR2I(b.FromMM(x),b.FromMM(y))
def pt(x,y):return xy(x+100,y+70)
def lands(name,n,pitch,dia,drill):
    s=f'(footprint "{name}" (version 20240108) (generator "wearable")(layer "F.Cu") (attr '+('through_hole' if drill else 'smd')+')'
    for num in range(1,n+1):
        y=(num-(n+1)*.5)*pitch
        s+='\n(pad "%s" %s %s (at 0 %g) (size %g %g) %s (layers %s))'%(num,'thru_hole' if drill else 'smd','rect' if num==1 else 'circle',y,dia,dia,f'(drill {drill})' if drill else '', '"*.Cu" "*.Mask"' if drill else '"F.Cu" "F.Mask"')
    x=dia/2+.27;y=(n-1)*.5*pitch+x
    s+=f'\n(fp_rect (start {-x} {-y})(end {x} {y})(stroke(width 0.05)(type solid))(fill none)(layer "F.CrtYd")))\n'
    (L/(name+'.kicad_mod')).write_text(s)
lands('Pogo5',5,2,1.30,0)
lands('WirePair',2,2.54,1.85,.9)
board=b.BOARD()
board.SetCopperLayerCount(4)
board.GetDesignSettings().SetAuxOrigin(pt(0,50))
edge=b.PCB_SHAPE(board)
edge.SetShape(b.SHAPE_T_RECT)
edge.SetLayer(b.Edge_Cuts)
edge.SetStart(pt(0,0))
edge.SetEnd(pt(42,50))
edge.SetWidth(b.FromMM(.05))
board.Add(edge)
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
    f.SetPosition(pt(r['x'],r['y']));f.SetOrientationDegrees(r['a'])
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
        if not pad.IsOnLayer(b.F_Cu):continue
        pads.append(dict(ref=ref,pin=a,net=net,x=round(p.x/1e6-100,5),y=round(p.y/1e6-70,5),w=round(box.GetWidth()/1e6,5),h=round(box.GetHeight()/1e6,5),th=pad.GetAttribute()==b.PAD_ATTRIB_PTH))
    assert seen==set(r['pins']),ref
    board.Add(f)
out=json.dumps(pads,indent=1)
if early:
    (S/'pads.json').write_text(out)
    print(len(rows),'parts',len(pads),'pads');sys.exit()
assert out==(S/'pads.json').read_text(), 'stale pads'

routes=json.loads((S/'routes.json').read_text())
assert not routes['failed']
# Bring traces into the circular pogo lands, not just the envelope.
for pad in pads:
    if pad['ref']!='J5' or pad['pin']=='1':continue
    x,y=pad['x'],pad['y']
    for n,side,w,ax,ay,bx,by in routes['tracks'][:]:
        if n!=pad['net'] or side!='F':continue
        for a,c in ((ax,ay),(bx,by)):
            if abs(x-a)<.66 and abs(y-c)<.66 and ((x-a)**2+(y-c)**2)**.5>.58:
                routes['tracks'].append([n,side,w,a,c,x,y])
for net,side,w,x1,y1,x2,y2 in routes['tracks']:
    tr=b.PCB_TRACK(board);tr.SetNet(nets[net]);tr.SetLayer(b.F_Cu if side=='F' else b.B_Cu);tr.SetWidth(b.FromMM(w))
    tr.SetStart(pt(x1,y1));tr.SetEnd(pt(x2,y2));board.Add(tr)
for net,x,y in routes['vias']:
    vi=b.PCB_VIA(board);vi.SetPosition(pt(x,y));vi.SetWidth(b.FromMM(.50));vi.SetDrill(b.FromMM(.25))
    vi.SetViaType(b.VIATYPE_THROUGH);vi.SetLayerPair(b.F_Cu,b.B_Cu);vi.SetNet(nets[net]);board.Add(vi)
for layer,net in [(b.In1_Cu,'GND'),(b.In2_Cu,'V3'),(b.F_Cu,'GND'),(b.B_Cu,'GND')]:
    z=b.ZONE(board);z.SetLayer(layer);z.SetNet(nets[net]);z.SetLocalClearance(b.FromMM(.155))
    z.SetMinThickness(b.FromMM(.15));z.SetPadConnection(b.ZONE_CONNECTION_FULL)
    z.SetIslandRemovalMode(b.ISLAND_REMOVAL_MODE_ALWAYS)
    outline=z.Outline();outline.NewOutline()
    for x,y in [(0,9.7),(42,9.7),(42,50),(0,50)]:
        q=pt(x,y);outline.Append(q.x,q.y)
    board.Add(z)
def label(msg,x,y,sz=.76,back=False,angle=0):
    sz=max(sz,.82)
    tx=b.PCB_TEXT(board);tx.SetText(msg);tx.SetLayer(b.B_SilkS if back else b.F_SilkS)
    tx.SetMirrored(back)
    tx.SetTextSize(xy(sz,sz));tx.SetTextThickness(b.FromMM(max(.115,sz*.16)));tx.SetTextAngleDegrees(angle)
    tx.SetPosition(pt(x,y));board.Add(tx)
label('UWB',5.7,4.15,1.25)
label('TAG',5.7,6.92,.94)
label('R1',36.65,4.15,1.25)
label('CH 5',36.65,6.92,.94)
label('KEY',37.1,10.45)
for i,s in enumerate(['3V','C','D','R','G']):label(s,3.8,11.65+i*2,.7)
label('SWD',2.58,21.35)
label('BAR',2.1,27.1,.69)
label('QI 5V',3.1,35.98)
label('+',4.45,38.33,.94)
label('-',4.45,40.87,.94)
label('TS     G',7.2,44.57)
label('CELL',20.1,44)
label('+',16.9,46.8,.94)
label('-',23.1,46.8,.94)
label('NFC',38.9,31.47)
label('CHG',18.55,41.74)
label('DWM3001C  /  TAG',32.65,42.6,.92)
label('42 x 50    4L    R1',32.65,45.3,.73)
label('3.0 V     1S LiPo',32.65,47.45,.77)
label('ANTENNA   /   NO METAL',21,4.1,1.55,True)
label('KEEP CELL AND COILS BELOW THIS LINE',21,8.6,.85,True)
label('PERSONAL    /    R1',21,22.8,1.42,True)
label('DWM3001C     3V0     SWD',21,26,.88,True)
label('PROTECTED   1S   4.2V ONLY',21,29,.88,True)
label('NFC',40,31.55,.7,True)
label('QI +',2.55,36.1,.74,True)
label('TS    G',7.2,44.35,.74,True)
label('+',16.9,46.8,1,True)
label('-',23.1,46.8,1,True)
label('CELL',20,44,.84,True)
assert b.SaveBoard(str(P/'Tag.kicad_pcb'),board,True)
print('Saved routed board.',len(routes['tracks']),'segments',len(routes['vias']),'vias')

