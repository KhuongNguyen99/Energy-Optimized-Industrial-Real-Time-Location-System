from parts import *
import json,math,subprocess
scale=1.27
def mm(x):return str(round(x*scale,5))
def at(x,y):return mm(x)+' '+mm(y)
def quote(s):return json.dumps(s,ensure_ascii=False)
def fx(size=1,justify='',hide=False,bold=False):
    return '(effects (font (size %s %s)%s)%s%s)'%(mm(size),mm(size),' (bold yes)' if bold else '',f' (justify {justify})' if justify else '',' (hide yes)' if hide else '')
def draw(points,fill='none',wd=.22):
    return '(polyline (pts '+''.join('(xy '+at(x,y)+')' for x,y in points)+f')(stroke(width {wd})(type default))(fill(type {fill})))'
def box(l,t,r,b):
    return f'(rectangle (start {at(l,t)}) (end {at(r,b)}) (stroke(width 0.25)(type default))(fill(type background)))'
art={'R':box(-2,.8,2,-.8),'C':draw([(-.45,1.5),(-.45,-1.5)],wd=.42)+draw([(.45,1.5),(.45,-1.5)],wd=.42),
'D':draw([(-1,0),(1,1.2),(1,-1.2),(-1,0)],'outline')+draw([(-1,-1.2),(-1,1.2)],wd=.32)+draw([(-.6,-1),(-2,-2.4),(-1.35,-2.18)])+draw([(.5,-1),(-.9,-2.4),(-.25,-2.18)]),
'SW':draw([(-2,0),(1.7,1.35)])+draw([(-2.12,0),(-1.88,0)],wd=.55)+draw([(1.88,0),(2.12,0)],wd=.55)}
def fp_type(ref,pin,net):
    if (ref,pin) in [('J1','1'),('J2','1'),('J2','2'),('U3','5'),('U6','6'),('U7','6')]:return 'power_out'
    if ref=='U7' and pin=='3':return 'input'
    if net=='-' or not ref.startswith('U'):return 'passive'
    if net in ['GND','V3','VBAT','VNFC','QI5'] and (ref,pin) not in [('U2','8'),('U6','5')]:return 'power_in'
    if net in ['PG_N','STAT_N'] and ref=='U2':return 'open_collector'
    if ref=='U1' and net in ('NFC_ON','CHG_G_N','CHG_R_N','RGB_R_N','RGB_G_N','RGB_B_N','MON_EN'):return 'output'
    if ref=='U1' and net in ('KEY_N','VB_SNS','PG_N','STAT_N','TS_SNS'):return 'input'
    if ref=='U6' and net=='NFC_ON':return 'input'
    if net in ['NFC_SCL','NFC_SDA','BAR_SCL','BAR_SDA','SWDIO','SWCLK','RESET_N']:return 'bidirectional'
    return 'passive'
def geom(r):
    ref=r['ref'];two=r['kind'] in art or (ref.startswith('J') and ref!='J5')
    if ref in ('D1','D2'):
        return box(-6,5.5,6,-5.5),{'1':(9,0,180,3),'2':(-9,3,0,3),'3':(-9,0,0,3),'4':(-9,-3,0,3)},7,False
    if two:
        body=art.get(r['kind'],box(-1.5,1.25,1.5,-1.25)+draw([(-.9,0),(-.3,0)])+draw([(-.6,.3),(-.6,-.3)]))
        length=4-{'R':2,'C':.45,'D':1,'SW':2}.get(r['kind'],1.5)
        return body,{'1':(-4,0,0,length),'2':(4,0,180,length)},2.1 if r['kind']!='SW' else 2.5,two
    a=list(r['pins']);n=math.ceil(len(a)/2)
    left=a[:n];right=a[n:][::-1];half={'U1':15,'U5':9,'U2':9,'U4':9}.get(ref,7)
    step=2 if ref=='U1' else (4 if ref=='U5' else 3)
    h=(n-1)*step/2+2
    pins={}
    for seq,orient,side in [(left,0,-1),(right,180,1)]:
        for i,p in enumerate(seq):pins[p]=((half+3)*side,(n-1)*step/2-i*step,orient,3)
    return box(-half,h,half,-h),pins,h+1.45,two
placements={
'U1':(61,65),'C1':(87,132),'C2':(87,146),'J5':(40,140),
'J1':(136,40),'C3':(190,40),'U2':(143,63),'J2':(192,56),'J3':(192,70),
'R1':(135,84),'R2':(165,84),'C4':(194,84),'R3':(135,98),
'U3':(134,138),'C5':(166,131),'C6':(166,145),
'U5':(243,49),'J4':(293,47),'C13':(266,62),'U6':(243,78),'C8':(294,36),'C9':(293,76),'C10':(293,91),
'R10':(292,62),'R8':(239,99),'R9':(274,99),
'U4':(243,139),'C7':(280,131),'C12':(303,131),'R6':(282,144),'R7':(282,155),
'R4':(32,181),'R5':(65,181),'C11':(94,181),'SW1':(32,196),'R11':(65,196),'R15':(94,196),'U7':(194,139),
'D1':(193,181),'D2':(193,198),'R12':(140,186),'R13':(140,177),'R14':(135,106),
'R19':(244,181),'R20':(274,181),'C14':(302,181),
'R16':(131,196),'R17':(159,196),'R18':(145,204)}
assert set(placements)==set(rows)
def prop(name,value,x,y,show=False,sz=1):return '(property '+quote(name)+' '+quote(value)+' (at '+at(x,y)+' 0) '+fx(sz,hide=not show,bold=name=='Reference')+')'
def libkey(r):
    k=r['kind'];return {'R':'R','C':'C','D':'LED','SW':'Momentary','J':'Pair_'+r['ref']}.get(k,r['val']) if r['ref']!='J5' else 'SWD_POGO'
def symboldef(r,prefix):
    body,ends,top,two=geom(r)
    k=libkey(r)
    props=prop('Reference','D' if r['kind']=='RGB' else r['kind'],0,top+2,True)+prop('Value',k,0,top,True)+prop('Footprint','',0,0)
    nameopt='(pin_numbers hide) (pin_names (offset 0) hide)' if two else '(pin_names (offset 1.0))'
    pins=''
    for p,(x,y,a,length) in ends.items():
        label,net=r['pins'][p]
        typ=fp_type(r['ref'],p,net)
        pins+=f'(pin {typ} line (at {at(x,y)} {a}) (length {mm(length)}) (name {quote(label)} {fx(.9)}) (number "{p}" {fx(.78)}))\n'
    return f'(symbol "{prefix}{k}" {nameopt} (exclude_from_sim no) (in_bom yes)(on_board yes) {props}(symbol "{k}_0_1" {body})(symbol "{k}_1_1" {pins}))'
def inst(r):
    body,ends,top,two=geom(r);ref=r['ref'];x,y=placements[ref];k=libkey(r)
    props=prop('Reference',ref,x,y-top-1.7,True)+prop('Value',r['val'],x,y-top,True,.93)+prop('Footprint',r['fp'],x,y)+prop('Part',r['mpn'],x,y)
    if ref in ('D1','D2'):props+=prop('Datasheet','https://www.vishay.com/docs/80510/vlmrgb1500.pdf',x,y)
    if ref=='U1':props+=prop('Datasheet','https://www.qorvo.com/products/p/DWM3001C',x,y)
    uuids='';wires=''
    for p,(dx,dy,a,length) in ends.items():
        name,net=r['pins'][p];pk=ref+'.'+p
        uuids+=f'(pin "{p}" (uuid "{uid(pk)}"))'
        x1=x+dx;y1=y-dy
        if net=='-':
            wires+=f'(no_connect(at {at(x1,y1)})(uuid "{uid(pk+"nc")}"))\n'
        else:
            x2=x1+(2 if dx>0 else -2)
            wires+=f'(wire(pts(xy {at(x1,y1)})(xy {at(x2,y1)}))(stroke(width 0)(type default))(uuid "{uid(pk+"wire")}"))\n'
            wires+=f'(label "{net}"(at {at(x2,y1)} {0 if dx>0 else 180}) {fx(.89, "left bottom" if dx>0 else "right bottom")}(uuid "{uid(pk+"lab")}"))\n'
    return f'(symbol(lib_id "Wearable:{k}") (at {at(x,y)} 0)(unit 1)(exclude_from_sim no)(in_bom yes)(on_board yes)(dnp no)(uuid "{uid(ref)}"){props}{uuids}(instances(project "Tag"(path "/{uid("root")}"(reference "{ref}")(unit 1)))))\n'+wires

def text(s,x,y,z=1.04,bold=False):
    return f'(text {quote(s)} (exclude_from_sim no)(at {at(x,y)} 0){fx(z,"left",bold=bold)}(uuid "{uid(s+str(x))}"))\n'
def panel(x,y,x2,y2,label):
    return f'(rectangle(start {at(x,y)})(end {at(x2,y2)})(stroke(width .24)(type solid)(color 26 100 107 1))(fill(type none))(uuid "{uid(label+"border")}"))'+text(label,x+3,y+4,1.44,True)
artwork=text('COMPACT   /   UWB TAG      •      DWM3001C',12,15,2.65,True)+text('R6   /   22.8 × 23.5 mm     /     4 layers     /     ENGINEERING PROTOTYPE',217,15,1.13,True)
artwork+=panel(12,23,110,111,'01    UWB   /   BLE   /   MOTION')+text('U1 includes the MCU, DW3110, antennas and accelerometer.',16,102)+text('Antenna end toward top edge. No metal in the RF clearance.',16,106)
artwork+=panel(12,114,110,161,'02    PROGRAMMING   /   RADIO BYPASS')+text('J5 pin 1 is a reference voltage. Do not power from the probe.',16,156)
artwork+=panel(113,23,213,111,'03    QI RECEIVER INPUT   /   1S CHARGER')+text('Protected pack   •   4.20 V   •   300 mAh',161,96)+text('R1 sets 60.0 mA nominal.',161,101)+text('J3 to B57371V2103H060 on cell.',161,106)
artwork+=panel(113,114,213,161,'04    3.0 V RAIL   /   SWITCHED PACK SENSE')+text('U3 pads 2 and 4 to GND. C5 bypasses IN. C6 bypasses OUT.',117,156)
artwork+=panel(216,23,318,111,'05    PASSIVE NFC   /   SWITCHED HOST BUS')+text('SCL on P0.27. Float both bus pins before removing VNFC.',220,106)
artwork+=panel(216,114,318,161,'06    PRESSURE   /   I2C  0x5C')+text('Keep pressure port clear.',220,156)
artwork+=panel(12,164,110,207,'07    PACK MONITOR   /   USER KEY')+panel(113,164,213,207,'08    BATTERY D1   /   USER D2   /   ACTIVE LOW')+panel(216,164,318,198,'09    TEMPERATURE INPUT   /   READ ONLY')
for j,line in enumerate(['AIN3   /   P0.05     No internal pulls. Never drive this input.','D1 blue is unused. Check PG, STAT, TS and pack voltage.','J1 takes regulated 5 V. Use a protected pack on J2.']):
    artwork+=text(line,220,187+4*j,1.02)
symbols={libkey(r):r for r in rows.values()}
def lib(prefix):return '\n'.join(symboldef(r,prefix) for r in symbols.values())
(P/'Wearable.kicad_sym').write_text('(kicad_symbol_lib(version 20241209)(generator "kicad_symbol_editor")'+lib('')+')',encoding='utf-8')
for which,end in [('sym','kicad_sym'),('fp','pretty')]:
    (P/(which+'-lib-table')).write_text('('+which+'_lib_table (version 7)(lib (name "Wearable")(type "KiCad")(uri "$'+'{KIPRJMOD}/Wearable.'+end+'")(options "")(descr "Compact tag R6")))\n')
sheet='(kicad_sch (version 20250114)(generator "eeschema")(uuid "'+uid("root")+'")(paper "A3")(title_block(title "Compact UWB tag | DWM3001C")(date "2026-12-21")(rev "R6")(company "PROTOTYPE   /   VERIFY BEFORE BUILD"))\n(lib_symbols '+lib('Wearable:')+')\n'+artwork+'\n'.join(inst(r) for r in rows.values())+'(sheet_instances(path "/"(page "1"))))\n'
(P/'Tag.kicad_sch').write_text(sheet,encoding='utf-8')
pr=json.loads((Path(os.environ['KICAD10_FOOTPRINT_DIR']).parent/'template/kicad.kicad_pro').read_text())
pr['meta']['filename']='Tag.kicad_pro'
pr['sheets']=[[uid('root'),'Root']]
pr['board']['design_settings']['rules']=dict(min_clearance=.125,min_track_width=.15,min_via_diameter=.45,min_through_hole_diameter=.2,min_via_annular_width=.1,min_copper_edge_clearance=.4,min_hole_to_hole=.25,min_hole_clearance=.15)
pr['net_settings']['classes']=[dict(name='Default',clearance=.125,track_width=.15,via_diameter=.45,via_drill=.2)]
pr['erc']={'rule_severities':{n:'warning' for n in ('single_global_label','four_way_junction','simulation_model_issue','footprint_filter')}}
pr['board']['design_settings']['rule_severities']={n:'warning' for n in ('missing_courtyard','track_not_centered_on_via','tuning_profile_track_geometries','footprint_filters_mismatch','footprint_type_mismatch')}
(P/'Tag.kicad_pro').write_text(json.dumps(pr,indent=2))
cli=os.environ['KCLI']
for args in [['sch','export','netlist','--format','kicadxml','-o',K/'tag.xml'],['sch','erc','--format','json','-o',K/'erc.json'],['sch','export','pdf','-o',T/'review'/'Tag-schematic.pdf']]:
    subprocess.run([cli]+args+[P/'Tag.kicad_sch'],check=True)
with (T/'review/PCB-parts.csv').open('w',newline='',encoding='utf-8-sig') as f:
    w=csv.writer(f);w.writerow(['Ref','Value','Part or specification','Footprint','X mm','Y mm','KiCad angle deg','Side'])
    for r in rows.values():w.writerow([r[key] for key in ['ref','val','mpn','fp','x','y','a','side']])




