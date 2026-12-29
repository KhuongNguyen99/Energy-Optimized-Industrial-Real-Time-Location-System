from routes import *
from filaments import filaments
import csv
def layout(k,parts=None):
    view=REF/k.name
    view.mkdir(parents=True,exist_ok=True)
    refs,wires,keepers,riser=harness(k)
    info={**asdict(k),'revision':'R12-M3','left':L,'top':T,'screws':k.screws,'landing':k.landing,'board':k.board,'height':k.height,
        'usb_c':k.jack,'charger_locators':k.feet,'tape_seat':tape_seat(k),'hardware':{'head_seat_z':HEAD_FACE,'through_diameter':2*THRU_R,'counterbore_diameter':2*BORE_R,'hex_AF':NUT_AF,'hex_depth':NUT_DEPTH,'bolt_under_head':BOLT_LENGTH,'quantity':4},'size_mm':[round(i,2) for i in (k.right-L,k.end-T,k.height)],
        'wire_od_mm':OD,'awg':26,'retainers':keepers,'wires':wires,'allowance_by_end_mm':ALLOW,
        'filaments':filaments(k.name)}
    if k.cap=='2200':
        info['socket_face_v']=k.charger[1]+k.charger[3]+SOCKET_OVERHANG
        info['charger_locators']={'front_gap':FRONT_PLAY,'rear_gap':REAR_PLAY,'side_gap':SIDE_PLAY,
                                  'stop_top_z':STOP_TOP,'stop_depth':STOP_DEPTH,'opening':THROAT}
    if parts:info['volumes_mm3']={n:round(s.Volume(),3) for n,s in parts.items()}
    (view/'layout.json').write_text(json.dumps(info,indent=1))
    return info
def schedule():
    with (ROOT/'Wire-lengths.csv').open('w',newline='',encoding='utf-8-sig') as f:
        p=csv.writer(f)
        p.writerow(['Enclosure','Wire','Segment','Color','AWG','Qty for two units','From','To','Routed mm','From allowance mm','To allowance mm','Nominal blank mm','From back of existing plug to cut tip mm','Fit note'])
        for k in (k for k in KITS if k.cap=='2200'):
            info=json.loads((REF/k.name/'layout.json').read_text())
            for w in info['wires']:
                for i,s in enumerate(w['spans']):
                    start=w['from'] if not i else 'Inline socket rear'
                    end=w['to'] if not w['segments'] or i else 'Factory plug rear'
                    length=s['length_exact']
                    a,b=s['ends'] if s['ends'] else ('','')
                    p.writerow([k.name,w['id'],'Factory' if not a else 'Adapter' if i else 'Harness',w['color'],26,2,start,end,
                         f'{length:.3f}',ALLOW.get(a,''),ALLOW.get(b,''),s['cut_mm'] if a else '',
                         round(length+ALLOW[b],1) if a in ('ph','mate') else '',
                         'Dry-fit long then trim to actual terminals' if a else 'Keep intact. Route from taped exit to plug rear. Verify plug and polarity.'])
if __name__=='__main__':
    for k in KITS:
        if not (REF/k.name/'layout.json').exists():layout(k)
    schedule()
