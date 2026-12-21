"""Add a plain-language diagram to the standalone review and check its five lines."""
from pathlib import Path
from hashlib import sha256
from xml.etree import ElementTree
import json

here = Path(__file__).resolve().parent
# R11 changes the anchor base clamps; its wiring and electrical schematic remain
# those checked and released with R09.
root = here.parents[1]
# The two sides of the charger are deliberately separate, including both black wires.
# Order: W1 end, W2 end, W3 start, W5 start.
chargers = {
    "Tag-300": (
        "Blue charger", "The battery plugs into the charger. Two separate holes connect the charger to the switch and UWB board.",
        [("4410 JST +","JST2","Plug"),("4410 JST -","JST1","Plug"),("4410 BAT","H5","BAT"),("4410 GND","H4","GND")]),
    "Anchor-800": (
        "Two sockets", "One socket takes the battery plug. The other feeds the switch and UWB board.",
        [("6091 BATT +","B2","BATT"),("6091 BATT -","B1","BATT"),("6091 LOAD +","L2","LOAD"),("6091 LOAD -","L1","LOAD")]),
    "Anchor-2200": (
        "Small black charger", "The battery uses a short adapter. Keep the two black wires separate. Check the markings on your charger before connecting either pair.",
        [("V1008 B+","B+","B+"),("V1008 B-","B-","B−"),("V1008 OUT+","OUT+","OUT+"),("V1008 OUT-","OUT-","OUT−")]),
}

def add_diagram(items):
    report = json.loads((root/'checks/connectivity.json').read_text())
    assert items.keys() == chargers.keys()
    for variant, model in items.items():
        sch = root/'Electrical/KiCad'/variant/(variant+'.kicad_sch')
        assert report[variant]['schematic_sha256'] == sha256(sch.read_bytes()).hexdigest()
        diagram = ElementTree.parse(root/'checks'/variant/'netlist.xml')
        nets = {net.get('name').lstrip('/'): sorted(node.get('ref')+'.'+node.get('pin')
                for node in net.findall('node')) for net in diagram.findall('./nets/net')}
        name, note, ports = chargers[variant]
        plus, minus, feed, back = ports
        pairs = [
            ('Pack +',plus[0],'BT1.+','A1.'+plus[1],'red'),
            ('Pack -',minus[0],'BT1.-','A1.'+minus[1],'black'),
            (feed[0],'SW1 ON','A1.'+feed[1],'SW1.1','red'),
            ('SW1 COM','J1 +','SW1.2','A2.1','red'),
            (back[0],'J1 -','A1.'+back[1],'A2.2','black'),
        ]
        for i,(w,(start,end,a,b,color)) in enumerate(zip(model['wires'],pairs,strict=True),1):
            assert (w['id'],w['from'],w['to'],w['color']) == ('W'+str(i),start,end,color)
            assert nets.pop(w['id']) == sorted([a,b])
        assert list(nets.values()) == [['SW1.3']]
        model['circuit'] = dict(name=name,note=note,marks=[p[2] for p in ports])
        print(variant, '5 diagram connections checked against KiCad')

def insert_once(s, old, new):
    assert s.count(old) == 1, old
    return s.replace(old, new, 1)

def embed(start, js):
    css = (here/'diagram.css').read_text(encoding='utf-8')
    script = (here/'diagram.js').read_text(encoding='utf-8')
    controls, panel = (here/'diagram.html').read_text(encoding='utf-8').split('<!-- diagram -->')
    start = insert_once(start, '</style>', css+'\n</style>')
    title = '<p id="subtitle">Wiring view</p></div>'
    start = insert_once(start, title, title+controls)
    container = '<div class="viewport" id="viewport">'
    start = insert_once(start, container, container+panel)
    start = insert_once(start, 'class="bottom"', 'class="bottom" id="modelLegend"')
    for old,new in (
        ('Three enclosure variants · routed harness · exploded assemblies','Three models with 3D views and circuit diagrams'),
        ('01 / Variant','01 / Model'),('02 / View','02 / 3D views'),
        ('<span>Envelope</span>','<span>Size</span>'),('Nominal jacket OD','Wire thickness'),
        ('Keep the factory leads intact. Dry-fit before trimming.','Keep the battery wires intact. Check the fit before trimming any new wire.'),
        ('OFFLINE 3D REVIEW · DRAG TO ORBIT','OFFLINE VIEWER · M3 R11'),
        ('Harness / 05 routes','Wiring / 5 wires'),('Wire schedule','Wire lengths'),
        ('Select a route to reveal its terminals and length.','Choose a wire to see where it connects.'),
    ):
        start = insert_once(start,old,new)
    js=insert_once(js,"document.getElementById('charger').textContent=model.charger;",
                   "document.getElementById('charger').textContent=model.circuit.name;")
    js=insert_once(js,"+' mm · '+model.charger+' · 2 copies'","+' mm · 2 copies'")
    js=insert_once(js,"mode=b.dataset.mode;updateMode()", "setCircuit(false);mode=b.dataset.mode;updateMode()")
    js=js.replace('k===mode', '!inCircuit&&k===mode')
    # Use one selection state and the original 3D data for both displays.
    js=js[:js.index('function cutText(w)')] + script + '\n' + js[js.index("document.getElementById('wiresToggle').addEventListener"):]
    return start, js

