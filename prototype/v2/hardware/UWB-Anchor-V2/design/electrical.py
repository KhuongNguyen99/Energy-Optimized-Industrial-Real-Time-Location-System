"""Independent connection check and conditional rail and edge-time budget."""
import csv, json, math
from pathlib import Path
root=Path(__file__).resolve().parents[1]
fw=root.parents[1]/'firmware/UWB-Anchor-V2'
rows=list(csv.DictReader((root/'Harness.csv').open()))
# From Qorvo QSG Rev B tables 1,3 and schematic, and Waveshare RP2350-POE-ETH Pin Out.
expected={('RP.31','CDK.J10.2'):0, ('RP.3','CDK.J10.9'):0, ('CDK.J10.19','RP.2'):470}

def validates(wires):
    return (len(wires)==3 and all(0<float(w['Limit_mm'])<=100 for w in wires)
            and {(w['From'],w['To']):int(w['Series_ohm']) for w in wires}==expected)


def assess(vsys, peak, module, resistance=.10, cap_pf=50):
    # Peak includes 0.15 A CDK allowance at VSYS. Conditionally test 0.45 A for host.
    buck=vsys-0.15*resistance-0.45-0.06
    edge=math.log(9)*(470*1.01+100)*cap_pf/1000
    return {'assumed_vsys_V':vsys,'buck_input_floor_V':round(buck,4),
            'peak_total_A':peak,'assumed_module_A':module,'uart_10_90_ns':round(edge,3),
            'passes_assumed_limits':4.35<=vsys<=5.25 and buck>=3.70 and peak<=.8*module and edge<=100}


assert validates(rows)
assert not validates([{**rows[0],'From':'RP.32'},*rows[1:]])
assert not validates([rows[0],rows[1],{**rows[2],'To':'RP.1'}])
assert 'PSEL.TXD=27;' in (fw/'radio/uart.c').read_text()
assert 'gpio_set_function(1, GPIO_FUNC_UART)' in (fw/'bridge/main.c').read_text()

cases={'planning_floor':assess(4.35,.60,.75),'sag_fault':assess(4.10,.60,.75),
       'capacity_fault':assess(4.35,.60,.65),'load_capacitance_fault':assess(4.35,.60,.75,cap_pf=150)}
assert cases['planning_floor']['passes_assumed_limits']
assert all(not v['passes_assumed_limits'] for k,v in cases.items() if k.endswith('fault'))
assert abs(cases['planning_floor']['buck_input_floor_V']-3.825)<1e-6
out=dict(harness='matches both drawings and firmware pins',faults_rejected=['VBUS','GP0'],
         cases=cases,required_min_module_A_at_example_load=.75,hardware='unverified')
(root/'checks').mkdir(exist_ok=True)
(root/'checks/electrical.json').write_text(json.dumps(out,indent=2)+'\n')
print(out)
