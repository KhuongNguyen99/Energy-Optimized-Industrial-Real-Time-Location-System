"""Create the editable, unwired terminal blocks and the Physical Engineering plan."""
import uuid,json
from pathlib import Path
from variants import variants,schedule
INK='22 47 70'
TEAL='0 103 103'
RED='177 47 39'
SLATE='52 77 100'
RULE='143 166 177'
BLUE='29 42 58'
GOLD='152 67 10'
def q(s):
    return json.dumps(s,ensure_ascii=False)
def uid(s):
    return str(uuid.uuid5(uuid.NAMESPACE_URL,'uwb-cdk/wiring/rev-a/'+s))
def tag(x):
    return f'(uuid "{uid(x)}")'
def n(x):
    return str(round(x,4))
def pt(x,y):
    return n(x)+' '+n(y)
def effect(sz,col=None,bold=False,align='',hide=False):
    col=' (color '+col+' 1)' if col else ''
    thick=round(sz*(0.17 if bold else .115),3)
    return f'(effects (font (size {sz} {sz}) (thickness {thick})'+(' (bold yes)' if bold else '')+col+')'+(f' (justify {align})' if align else '')+(' (hide yes)' if hide else '')+')'
def text(x,y,s,sz=2.15,col=INK,bold=False,align='left'):
    return f'(text {q(s)} (exclude_from_sim no) (at {pt(x,y)} 0) {effect(sz,col,bold,align)} {tag(str((x,y,s)))})'
def stroke(size,color=INK):
    return f'(stroke (width {size}) (type solid) (color {color} 1))'
def line(x1,y1,x2,y2,size=.24,col=RULE,inner=False):
    ends=f'(xy {pt(x1,y1)}) (xy {pt(x2,y2)})'
    return f'(polyline (pts {ends}) {stroke(size,col)} (fill (type none)) '+('' if inner else tag(ends))+')'
def rect(x0,y0,x1,y1):
    return f'(rectangle (start {pt(x0,y0)}) (end {pt(x1,y1)}) {stroke(.43)} (fill (type none)))'
def itext(x,y,s,sz=1.8,color=INK,bold=False,align=''):
    return f'(text {q(s)} (at {pt(x,y)} 0) {effect(sz,color,bold,align)})'
def prop(key,val,x,y,size=1.8,col=INK,hide=False,bold=False):
    return f'(property {q(key)} {q(val)} (at {pt(x,y)} 0) {effect(size,col,bold,hide=hide)})'
def draw(v,folder,planfile):
    code=v['code']
    root=uid(code)
    section=[]
    libs={}
    instances=[]
    coords={}
    def symbol(ref,name,val,cx,cy,pins,graphics,refy=25.4,valy=19.05):
        subpins=[]
        pindefs=[]
        for number,term,px,py,kind in pins:
            direction=0 if px<0 else 180
            subpins.append(f'(pin {q(number)} (uuid "{uid(code+ref+number)}"))')
            pindefs.append(f'(pin {kind} line (at {pt(px,py)} {direction}) (length 3.81) (name {q(term)} (effects (font (size 1.9 1.9)))) (number {q(number)} (effects (font (size 1.27 1.27)))))')
            coords[(ref,number)]=[round(cx+px,3),round(cy-py,3)]
        def props(x,y,lib=False):
            return '\n'.join([prop('Reference',ref.rstrip('1234') if lib else ref,x,y+refy if lib else y-refy,2.2,TEAL,bold=True),
                          prop('Value',name if lib else val,x,y+valy if lib else y-valy,2.25,INK,bold=True),
                          prop('Footprint','',x,y,hide=True),prop('Datasheet','',x,y,hide=True)])
        lib=f'''(symbol "{name}"
          (pin_numbers (hide yes)) (pin_names (offset 1.8) (hide yes))
          (exclude_from_sim no) (in_bom yes) (on_board no)
          {props(0,0,True)}
          (symbol "{name}_0_1" {' '.join(graphics)})
          (symbol "{name}_1_1" {' '.join(pindefs)}))'''
        libs[name]=lib
        instances.append(f'''(symbol (lib_id "Field:{name}") (at {pt(cx,cy)} 0) (unit 1)
          (exclude_from_sim no) (in_bom yes) (on_board no) (dnp no) {tag(code+ref)}
          {props(cx,cy)}
          {' '.join(subpins)}
          (instances (project {q(code)} (path "/{root}" (reference {q(ref)}) (unit 1)))))''')
    def lead(x,y,txt,col,align='left'):
        return itext(x,y,txt,2.1,col,True,align)
    def il(*a):
        return line(*a,inner=True)
    # y = 83.82 / 62.23. The contact drawn in the OFF state ends on an unused pin.
    cy=71.12
    symbol('BT1','LiPo_1S',str(v['capacity'])+' mAh',30.48,cy,
        [('+','PACK+',20.32,-12.7,'passive'),('-','PACK-',20.32,8.89,'passive')],
        [rect(-16.51,13.97,16.51,-19.05),itext(0,1.66,'1S LiPo',2.12,INK,True),
         itext(0,-5.1,'3.7 V nom.',1.92,SLATE),
         lead(14.3,-12.7,'+',RED,'right'),lead(14.3,8.89,'-',BLUE,'right')])
    pads=v['pads']
    contacts=[(pin,pad,x,y,'passive') for pin,pad,(x,y) in zip(v['ids'],pads,[(-27.94,-12.7),(-27.94,8.89),(27.94,-12.7),(27.94,8.89)])]
    symbol('A1',v['library'],v['board'],97.79,cy,contacts,
        [rect(-24.13,13.97,24.13,-19.05),itext(0,1.9,'USB-C   /   5 V',1.85,TEAL,True),itext(0,-3.8,'Charge input',1.82,SLATE),
         lead(-21.5,-12.7,pads[0],RED),lead(-21.5,8.89,pads[1],BLUE),
         lead(21.5,-12.7,pads[2],RED,'right'),lead(21.5,8.89,pads[3],BLUE,'right')])
    sw=[('2','COM',20.32,0,'passive'),('1','ON',-20.32,-5.08,'passive'),('3','OFF',-20.32,5.08,'passive')]
    art=[il(16.51,0,9.78,0,.47,INK),il(-9.78,5.08,-16.51,5.08,.47,INK),il(-9.78,-5.08,-16.51,-5.08,.47,INK),
         il(7.97,.25,-7.97,4.83,.63,INK),itext(11.5,-3.55,'2  COM',1.83,INK,True),itext(-12.50,-8.45,'1  ON',1.83,RED,True),
         itext(-12.50,8.9,'3  OFF',1.83,SLATE,True)]
    for x,y in ((8.89,0),(-8.89,5.08),(-8.89,-5.08)):
        art.append(f'(circle (center {pt(x,y)}) (radius .89) {stroke(.48)} (fill (type none)))')
    symbol('SW1','SPDT_slide','Slide switch',167.64,78.74,sw,art,33.02,26.67)
    x,y=coords['SW1','3']
    section.append(f'(no_connect (at {pt(x,y)}) {tag(code+"nc")})')
    symbol('A2','DWM3001CDK_C2','DWM3001CDK',241.30,cy,
        [('1','J1+',-26.67,-7.62,'passive'),('2','J1-',-26.67,8.89,'passive')],
        [rect(-22.86,13.97,22.86,-19.05),lead(-20.25,-7.62,'J1  +    lower',RED),lead(-20.25,8.89,'J1  -    upper',BLUE),
         itext(0,.4,'C2   /   antenna up',1.86,INK,True),itext(0,-14.3,'J12 stays empty',1.8,SLATE)])
    # Physical connector terminals only. No board-internal copper or artificial power symbols.
    conns=[]
    for wire,a,i,b,j,*_ in schedule(v):
        start=coords[a,i]
        end=coords[b,j]
        assert start[1]==end[1],(a,b,start,end)
        conns.append(dict(net=wire,pins=[[a,i],[b,j]],paths_mm=[[start,end]]))
    planfile.write_text(json.dumps(dict(connections=conns),indent=2),encoding='utf-8')
    def t(*a): section.append(text(*a))
    def ln(*a): section.append(line(*a))
    # All dimensions in mm on US Letter landscape. Markers stay clear of page margins.
    t(13,14,'UWB    /    DWM3001CDK C2      +      M3 ENCLOSURES',2.0,TEAL,True)
    t(266,14,f'POWER HARNESS     /     REV A      /      0{v["number"]} OF 04',1.95,SLATE,True,'right')
    ln(13,19,266,19,.45,INK)
    title=code.split('-')[0]+'   /   '+str(v['capacity'])+' mAh'
    t(13,27,title,4.2,INK,True)
    t(266,26.6,'BUILD TWO     /     ONE PACK PER UNIT',2.28,TEAL,True,'right')
    t(13,35,v['detail'],2.2,SLATE)
    ln(13,40,266,40)
    for x,s in [(30.48,v['model']),(97.79,v['source']),(167.64,'Shown OFF   /   3 unused'),(241.30,'J1 solder pads')]:
        t(x,96,s,1.87,SLATE,False,'')
    ln(13,102,266,102,.45,INK)
    t(13,110,'Point-to-point wiring',2.95,INK,True)
    t(153,110,'Charger setup',2.95,INK,True)
    cols=[13,30,75,119]
    for x,s in zip(cols,['ID','FROM','TO','LEAD']): t(x,119,s,1.9,TEAL,True)
    ln(13,123,144,123,.35,TEAL)
    for k,(wire,a,i,b,j,start,end,meaning,c) in enumerate(schedule(v)):
        y=129+k*9.8
        for m,(x,s) in enumerate(zip(cols,[wire,a+'  '+start,b+'  '+end,c])):
            t(x,y,s,2.06,(RED if c=='Red' else BLUE) if m in [0,3] else INK,m==0)
        ln(13,y+4.8,144,y+4.8,.17)
    for k,s in enumerate(v['setup']):t(153,120+k*7,s,2.02,INK)
    t(153,147,'Power limits',2.95,INK,True)
    for k,s in enumerate(v['limits']):t(153,156+k*7,s,2.02,INK)
    ln(13,179,266,179,.45,INK)
    t(13,186,'BEFORE POWER',2.18,GOLD,True)
    t(54,186,'Check pack protection, plug polarity, switch rating and J1 polarity. Verify COM by continuity.',2.02,INK)
    t(54,193,'Confirm the pack allows 4.2 V and '+v['charge']+' charging. Unplug both CDK USB ports.',2.02,INK)
    t(13,201,'Wire with all power disconnected. Insulate terminal 3. Run on battery only. Charge with SW1 OFF.',2.03,TEAL,True)
    table='(sym_lib_table (version 7) (lib (name "Field")(type "KiCad")(uri "$'+'{KIPRJMOD}/Field.kicad_sym")(options "")(descr "DWM3001CDK external wiring only")))\n'
    folder.mkdir(parents=True,exist_ok=True)
    (folder/'sym-lib-table').write_text(table,encoding='utf-8')
    (folder/'Field.kicad_sym').write_text('(kicad_symbol_lib (version 20241209) (generator "uwb_harness")\n'+'\n'.join(libs.values())+'\n)\n',encoding='utf-8')
    (folder/'Field.kicad_wks').write_text('''(kicad_wks (version 20231118) (generator "uwb_harness")
    (setup (textsize 1.5 1.5) (linewidth 0.15) (textlinewidth 0.15) (left_margin 9) (right_margin 9) (top_margin 9) (bottom_margin 9))
    (rect (name "border") (start 0 0 ltcorner) (end 0 0 rbcorner) (linewidth 0.2)))''',encoding='utf-8')
    (folder/(code+'.kicad_pro')).write_text(json.dumps({'meta':{'filename':code+'.kicad_pro','version':1},'schematic':{'page_layout_descr_file':'Field.kicad_wks'}},indent=2),encoding='utf-8')
    cache='\n'.join(s.replace('(symbol "'+name+'"','(symbol "Field:'+name+'"',1) for name,s in libs.items())
    sheet=f'''(kicad_sch (version 20250114) (generator "uwb_harness") (uuid "{root}") (paper "USLetter")
    (title_block (title "DWM3001CDK power harness / {code}") (date "2026-12-18") (rev "A") (comment 1 "Field wiring only / pack ratings require verification"))
    (lib_symbols {cache})
    {'\n    '.join(section)}
    {'\n    '.join(instances)}
    (sheet_instances (path "/" (page "1"))))'''
    (folder/(code+'.kicad_sch')).write_text(sheet+'\n',encoding='utf-8')
if __name__=='__main__':
    for v in variants:draw(v,Path('source/start')/v['code'],Path('source')/(v['code']+'.json'))

