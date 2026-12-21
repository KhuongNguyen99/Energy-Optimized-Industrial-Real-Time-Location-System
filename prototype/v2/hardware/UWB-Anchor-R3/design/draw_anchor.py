"""Render a point-to-point anchor diagram from the verified board inventory."""
import json
q=lambda x:json.dumps(x,ensure_ascii=False)
def render(parts, uid, NAME, PROJECT):
    def xy(x,y):return f'{x*1.27:.4f} {y*1.27:.4f}'
    def font(size=1.15,just='',bold=False):return f'(effects(font(size {size} {size})'+(' (bold yes)' if bold else '')+')'+('(justify '+just+')' if just else '')+')'
    def rec(a,b,c,d):
        return f'(rectangle(start {xy(a,b)})(end {xy(c,d)})(stroke(width .23)(type default))(fill(type background)))'
    def line(pts,fill='none'):
        return '(polyline(pts'+''.join('(xy '+xy(*p)+')' for p in pts)+')(stroke(width .25)(type default))(fill(type '+fill+')))'
    def circle(r):return f'(circle(center 0 0)(radius {r})(stroke(width .25)(type default))(fill(type none)))'
    defs=[];syms=[];wires=[];notes=[];term={}
    def text(label,x,y,sz=1.38,b=False):
        notes.append(f'(text {q(label)} (at {xy(x,y)} 0){font(sz,"left",b)}(uuid "{uid("text"+label)}"))')
    def panel(x,y,r,h,title):
        notes.append(f'(rectangle(start {xy(x,y)})(end {xy(r,h)})(stroke(width .24)(type solid)(color 26 100 107 1))(fill(type none))(uuid "{uid(title+"frame")}"))')
        text(title,x+3,y+4,1.77,True)
    def wire(x,y,x2,y2,net,offset=0):
        a=len(wires)
        wires.append(f'(wire(pts(xy {xy(x,y)})(xy {xy(x2,y2)}))(stroke(width 0)(type default))(uuid "{uid("line"+str(a))}"))')
        # Place the label at an endpoint so the wire stays editable on grid.
        rev=x2<x
        wires.append(f'(label {q(net)}(at {xy(x2,y2)} {180 if rev else 0}){font(1.16,"right bottom" if rev else "left bottom")}(uuid "{uid("net"+str(a))}"))')
    bus=[('1','5',40),('2','4',45),('3','6',50),('19','28',59),('20','26',68),('10','25',77),('18','27',84),('16','23',90),('9','24',96),('15','22',102)]
    mapping={('M1',i):y for i,j,y in bus}|{('M2',j):y for i,j,y in bus}
    placements={'M1':(57,73),'M2':(269,73),'R1':(147,59),'R2':(147,68),'R3':(147,77),
         'C1':(28,137),'C2':(62,137),'C3':(99,137),'C4':(43,148),'C5':(87,148),'R4':(28,159),'R5':(62,159),'R7':(99,159),
         'R6':(150,140),'D1':(195,140),'SW1':(151,155),'SW2':(196,155)}
    for i in range(1,8):placements['TP'+str(i)]=(28+(i-1)*29,188)
    for i in range(1,5):placements['H'+str(i)]=(230+i*19,150)
    for a in parts:
        ref=a['ref'];name=ref+'_symbol';pins=a['pins'];x,y=placements[ref];mod=ref in ('M1','M2');h=39 if mod else 2
        if mod:body=rec(-24,h,24,-h)
        elif ref.startswith('R'):body=rec(-2,.8,2,-.8)
        elif ref.startswith('C'):body=line([(-.42,1.5),(-.42,-1.5)])+line([(.42,1.5),(.42,-1.5)])
        elif ref=='D1':body=line([(-1,0),(1,1.1),(1,-1.1),(-1,0)],'outline')+line([(-1,1.15),(-1,-1.15)])+line([(-.5,-1),(-2,-2.5),(-1.4,-2.3)])+line([(.6,-1),(-.9,-2.5),(-.3,-2.3)])
        elif ref.startswith('SW'):body=line([(-2,0),(1.65,1.24)])
        elif ref.startswith('H'):body=circle(2.3)+circle(1.25)
        else:body=circle(1.27)
        pin_defs=[];extra=[row[0] for row in pins if (ref,row[0]) not in mapping]
        for i,(num,label,net,typ) in enumerate(pins):
            if mod:
                inner=(ref,num) in mapping
                side=1 if (ref=='M1')==inner else -1
                row=mapping[ref,num] if inner else (y+(extra.index(num)*2-len(extra)+1)*(3 if ref=='M1' else 1.5)+(0 if ref=='M1' else .5))
                dx=side*27;dy=y-row;length=3
            else:
                side=-1 if i==0 else 1;dx=side*4;dy=0;length=4-(.42 if ref.startswith('C') else (1 if ref.startswith(('D','T')) else 2))
            px,py=x+dx,y-dy
            pin_defs.append(f'(pin {typ} line(at {xy(dx,dy)} {0 if side<0 else 180})(length {round(length*1.27,5)})(name {q(label)}{font(1.04)})(number {q(num)}{font(1.03)}))')
            term[ref,num]=(px,py,net)
            if net is None:wires.append(f'(no_connect(at {xy(px,py)})(uuid "{uid(ref+num+"nc")}"))')
            elif (ref,num) not in mapping and ref not in ('R1','R2','R3'): wire(px,py,px+side*3,py,net)
        prop=f'(property "Reference" {q(ref)} (at 0 {(h+4)*1.27} 0){font(1.27)})(property "Value" {q(a["value"])} (at 0 {(h+2)*1.27} 0){font(1.15)})'
        style='(pin_names(offset 1))' if mod else '(pin_numbers hide)(pin_names(offset 0) hide)'
        defs.append(f'(symbol "Anchor:{name}"{style}(in_bom yes)(on_board yes){prop}(symbol "{name}_0_1"{body})(symbol "{name}_1_1"{"".join(pin_defs)}))')
        pr=''
        for j,(k,v) in enumerate([('Reference',ref),('Value',a['value']),('Footprint',a['fp']),('Manufacturer',a['manufacturer']),('MPN',a['mpn']),('Datasheet',a['datasheet'])]):
            py=y-h-(4 if mod else 2)+j*1.8
            pr+=f'(property {q(k)} {q(v)} (at {xy(x,py)} 0)(effects(font(size 1.2 1.2))'+(' (hide yes)' if j>1 else '')+'))'
        syms.append(f'(symbol(lib_id "Anchor:{name}")(at {xy(x,y)} 0)(unit 1)(exclude_from_sim no)(in_bom yes)(on_board yes)(dnp no)(uuid "{uid(ref)}"){pr}'+''.join(f'(pin {q(n)}(uuid "{uid(ref+n)}"))' for n,*_ in pins)+f'(instances(project "{NAME}"(path "/{uid("root")}"(reference {q(ref)})(unit 1)))))')

    def join(a,b):
        x,y,net=term[a];u,v,n=term[b];assert n==net and v==y,(a,b,n,net)
        mid=int((u+x)/2)
        wires.append(f'(wire(pts(xy {xy(x,y)})(xy {xy(u,v)}))(stroke(width 0)(type default))(uuid "{uid("link"+net)}"))')
        wires.append(f'(label {q(net)} (at {xy(mid,y)} 0){font(1.16,"left bottom")}(uuid "{uid("linklabel"+net)}"))')
    for i,j,y in bus:
        a,b=('M1',i),('M2',j)
        if y in (59,68,77):
            r={59:'R1',68:'R2',77:'R3'}[y]
            join(a,(r,'1'));join((r,'2'),b)
        else:join(a,b)
    text('DIRECTIONAL UWB ANCHOR   /   ISOLATED PoE',12,15,3.0,True)
    text('R3     /     126 × 112 mm     /     4 layers     /     ENGINEERING PROTOTYPE',215,15,1.42,True)
    panel(12,22,318,117,'01    ETHERNET HOST     /     3.3 V SPI     /     DUAL-ANTENNA RECEIVER')
    text('M1   •   EXT1 + EXT2, WROOM only',96,32)
    text('M2   •   QM33120W AoA shield + JL359',170,32)
    text('GPIO33 must be open drain.     D11 is radio input.     D12 is radio output.',110,109)
    panel(12,121,126,165,'02    BYPASS   /   DEFAULT STATES')
    panel(129,121,218,165,'03    POWER LED   /   RESETS')
    panel(221,121,318,165,'04    CARRIER MOUNTING')
    text('Four 3.2 mm clearance holes for M3 standoffs.',227,134)
    text('Keep hardware outside the dual-antenna field.',227,159)
    panel(12,169,218,201,'05    TEST ACCESS')
    text('TP1 is ground. Probe SCK at R1, MOSI at R2, CS at R3. Use PoE only. Both internal planes are ground.',17,197)
    panel(221,169,318,198,'06    SETUP')
    for i,t in enumerate(['Fit JL359. Verify jumper settings before power.','Leave microSD and UEXT unused. Disable Wi-Fi and BLE.','Ethernet transports timestamps. Sync clocks over UWB.','Combined 5 V + 3.3 V external load must stay within 1 W.']):
        text(t,226,179+i*4.7,1.24)
    sheet=f'(kicad_sch(version 20250114)(generator "anchor_generator")(uuid "{uid("root")}")(paper "A3")(title_block(title "Directional UWB anchor | Isolated PoE")(date "2026-12-20")(rev "R3")(company "PROTOTYPE   /   VERIFY BEFORE BUILD"))(lib_symbols {"".join(defs)}){"".join(syms+wires+notes)}(sheet_instances(path "/"(page "1"))))'
    (PROJECT/(NAME+'.kicad_sch')).write_text(sheet,encoding='utf-8')
    (PROJECT/'Anchor.kicad_sym').write_text('(kicad_symbol_lib(version 20241209)(generator "anchor_generator")'+''.join(d.replace('Anchor:','') for d in defs)+')',encoding='utf-8')

if __name__=='__main__':
    import build_anchor as a
    from xml.etree import ElementTree as ET
    for c in ET.parse(a.ROOT/'reports/netlist.xml').findall('components/comp'):
        r=next(p for p in a.parts if p['ref']==c.get('ref'))
        r['fp']=c.findtext('footprint')
    render(a.parts,a.uid,a.NAME,a.PROJECT)
