"""R1 independent connections, board extents, keepout and verification-manifest checks.
Use KiCad 10 bundled Python.
"""
from pathlib import Path
import hashlib, json
from xml.etree import ElementTree as ET
import pcbnew as p
R=Path(__file__).resolve().parents[1]
def check(project,name,report,netlist,dim):
    path=R/project/'KiCad'
    m=json.loads((R/project/report/'manifest.json').read_text())
    assert m['status']=='pass'
    for file,digest in m['source_sha256'].items():
        assert hashlib.sha256((path/file).read_bytes()).hexdigest()==digest,file
    b=p.LoadBoard(str(path/(name+'.kicad_pcb')))
    assert b.GetCopperLayerCount()==4
    edge=b.GetBoardEdgesBoundingBox()
    wh=(round(edge.GetWidth()/1e6,2),round(edge.GetHeight()/1e6,2))
    assert all(abs(a-d)<.1 for a,d in zip(wh,dim)),wh
    actual={(f.GetReference(),pad.GetNumber()):pad.GetNetname().lstrip('/') for f in b.GetFootprints() for pad in f.Pads() if pad.GetNumber()}
    xml={(el.get('ref'),el.get('pin')):n.get('name').lstrip('/') for n in ET.parse(R/project/netlist).findall('nets/net') for el in n.findall('node')}
    assert all(actual.get(k)==val for k,val in xml.items()),[(k,v) for k,v in xml.items() if actual.get(k)!=v]
    stats=dict(bounds_mm=wh,tracks_and_vias=len(b.GetTracks()),footprints=len(b.GetFootprints()),checked_pin_assignments=len(xml),matched_project_files=len(m['source_sha256']))
    if project=='Tag':
        items=[*b.GetTracks()]+[pad for f in b.GetFootprints() for pad in f.Pads() if pad.IsOnLayer(p.F_Cu)]+[z for z in b.Zones() if not z.GetIsRuleArea()]
        lowest=min((it.GetBoundingBox().GetY()/1e6-70) for it in items)
        assert lowest>=9.62,lowest
        stats['minimum_y_copper_mm']=round(lowest,5)
        for ref,seq in {'U2':'QI5 ISET TS GND STAT_N PG_N VSET VBAT GND','U3':'VBAT GND VBAT - V3','U4':'V3 BAR_SCL GND BAR_SDA GND V3 - GND GND V3','U5':'- AC0 AC1 GND NFC_SDA NFC_SCL - VNFC','U6':'V3 GND NFC_ON - VNFC VNFC','J1':'QI5 GND','J2':'VBAT GND','J3':'TS GND','J4':'AC0 AC1','J5':'V3 SWCLK SWDIO RESET_N GND','C13':'AC0 AC1'}.items():
            for i,val in enumerate(seq.split(),1):
                if val!='-':assert actual[ref,str(i)]==val,(ref,i,val)
        for i,n in [(12,'V3'),(1,'GND'),(11,'GND'),(21,'GND'),(38,'GND'),(48,'GND'),(43,'KEY_N'),(24,'PG_N'),(33,'VB_SNS'),(37,'NFC_SDA'),(39,'NFC_SCL'),(40,'NFC_ON')]:
            assert actual['U1',str(i)]==n
    else:
        for m1,m2,net in [(1,5,'+5V'),(2,4,'+3V3'),(3,6,'GND'),(15,22,'RST_OD'),(16,24,'WAKE'),(17,23,'IRQ'),(18,26,'MISO')]:
            assert actual['M1',str(m1)]==net==actual['M2',str(m2)]
        for m1,res,m2,net in [(19,'R1',28,'SCK'),(20,'R2',27,'MOSI'),(10,'R3',25,'CS')]:
            assert actual['M1',str(m1)]==net+'_HOST'==actual[res,'1']
            assert actual[res,'2']==net==actual['M2',str(m2)]
    return stats
j={'tag':check('Tag','Tag','checks/PE-final','checks/tag.xml',(42,50)),
'anchor':check('Anchor','PoE-AoA-Anchor-R1','reports/R1-review','reports/netlist.xml',(110,112))}
(R/'Assembly'/'audit.json').write_text(json.dumps(j,indent=2));print(j)

