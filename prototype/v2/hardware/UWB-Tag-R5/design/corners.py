"""R5 offline electrical budget. Uses published limits, not measured waveforms.
Thermistor 0–45 C selected points from EPCOS B57371V2103H060 table, p.27.
Thermal switch limits from TI BQ25170 §6.5. Links and test conditions in README.
"""
import math,csv,json
from pathlib import Path
t=Path(__file__).resolve().parents[1]
parts={r['Ref']:r for r in csv.DictReader((t/'review/PCB-parts.csv').open(encoding='utf-8-sig'))}
for r,v in {'R1':'5.00k','R2':'27k','U2':'BQ25170DSGR','U3':'TPS78330DDCR','U7':'TPS22917DBVR','R15':'100k','R4':'68k','R5':'33k','C11':'100p','C1':'100n','C2':'10u','C5':'1u','C8':'100n','C10':'100n','C6':'10u','C7':'100n','C9':'1u','C12':'100n'}.items():
    assert parts[r]['Value']==v
assert 'B57371V2103H060' in (t/'review/System-parts.csv').read_text(encoding='utf-8-sig')
report={}
# RT1 min/nom/max ohms. Limited to the temperatures needed for thresholds and recovery.
rt=[(0,34249,36896,39544),(5,26233,27994,29755),(10,20242,21406,22570),(15,15731,16492,17253),(25,9700,10000,10300),(30,7568,7866,8165),(35,5947,6228,6509),(40,4703,4961,5219),(45,3742,3976,4210)]
def temp(r,corner):
    for left,right in zip(rt,rt[1:]):
        if left[corner]>=r>=right[corner]:
            frac=math.log(r/left[corner])/math.log(right[corner]/left[corner])
            return round(1/((1-frac)/(left[0]+273.15)+frac/(right[0]+273.15))-273.15,2)
    raise ValueError(r)
limits={'cold_stop':[990,1040,1090],'cold_recover':[830,880,930],'hot_stop':[176,188,200],'hot_recover':[208,220,232]}
trips={k:[temp(v[2]*1e3/36.5,1),temp(v[1]*1e3/38,2),temp(v[0]*1e3/39.5,3)] for k,v in limits.items()}
def margins(r0,r45):
    return [round(36.5*r0/1000-1090,4),round(176-39.5*r45/1000,4)]
stop=margins(rt[0][1],rt[-1][3])
recovery=[round(830-39.5*rt[3][3]/1000,3),round(36.5*rt[5][1]/1000-232,3)]
fault=margins(27700,math.sqrt(5811*4147)) # previous nominal, interpolated at 45
stress=margins(.97*rt[0][1],1.03*rt[-1][3]+10)
assert min(stop+recovery+stress)>0 and max(fault)<0
report['thermal']={'initial_sensor_stop_margin_mV_cold_hot':stop,'sensor_estimates_C_low_typ_high':trips,'recovery_15C_and_30C_margin_mV':recovery,'illustrative_additional_3pct_drift_and_10ohm_series_hot_margin_mV_cold_hot':stress,'deliberate_old_3435K_substitution_margin_mV_approx_should_fail':fault,'exclusions':'thermal contact, lag, gradients, leakage and actual life drift'}
# Divider and sampling. Resistances in ohms, capacitance in pF.
def divider(top,bottom,pf):
    r=top*bottom/(top+bottom)
    tau_us=r*pf*1e-6
    return dict(Rth_ohm=r,ratio=bottom/(bottom+top),at_4V2_V=4.2*bottom/(bottom+top),tau_us=tau_us,t99_us=math.log(100)*tau_us,step_fraction_at_us={us:-math.expm1(-us/tau_us) for us in (20,80,100,1000)})
r2=divider(6.8e6,3.3e6,100000)
r3=divider(68000,33000,100)
test=divider(68000*1.001,33000*1.001,105+50)
assert test['Rth_ohm']<100000 and test['step_fraction_at_us'][80]>.99 and r2['step_fraction_at_us'][1000]<.005
report['adc']={'R2':r2,'R5':r3,'R5_plus_0p1pct_R_5pct_C_and_50pF_stray_assumption':test,'min_pulse_evaluated_us':100,'sample_interval_us':20,'acquisition_us':10,'nominal_enabled_divider_uA':4.2e6/101000,'monitor_only_typ_uA_at_2ms_on_2Hz':.01*.996+(4.2e6/101000+.5+30)*.004,'excluded':'ADC, clocks, start time variation, leakage, conversion accuracy, parasitics and other loads'}

# R5 charger. Use the actual fitted data and connectivity, not a target current as input.
import xml.etree.ElementTree as ET
nets={node.get('ref')+'.'+node.get('pin'):e.get('name').lstrip('/') for e in ET.parse(t/'checks/tag.xml').findall('nets/net') for node in e.findall('node')}
assert [nets['U3.'+str(i)] for i in range(1,6)]==['VBAT','GND','VBAT','GND','V3']
assert nets['R1.1']==nets['U2.2']=='ISET' and nets['R1.2']=='GND'
for r,id in {'R1':'PNM0402E5001BST1','C2':'C2012X7R1A106K125AC','C6':'C2012X7R1A106K125AC','C5':'C1608X7R1C105K080AC'}.items():
    assert parts[r]['Part or specification'].split()[0]==id
ohms=float(parts['R1']['Value'].removesuffix('k'))*1000
def ichg(r,tol):
    return [270000/r/(1+tol),300000/r,330000/r/(1-tol)]
mA=ichg(ohms,.001)
# +/-25 ppm/K with a conservative 60 K deviation from 25 C (resistor temperature).
extended=ichg(ohms,.001+60*25e-6)
assert mA[1]==60 and extended[2]<150 and ichg(4120,.01)[1]>72
report['charge']={'R1_ohms':ohms,'gain_and_R1_initial_mA':mA,'with_60K_resistor_excursion_mA':extended,
    'fast_charge_C':mA[1]/300,'standard_mA':60,'max_mA':150,'precharge_typ_mA':.2*mA[1],
    'termination_typ_mA':.1*mA[1],'ideal_CC_comparison_hours':300/mA[1],'fast_timer_hours_min_typ_max':[9.5,10,10.5],
    'PCM_overvoltage_min_V':4.275-.05,'charger_V_max_25C':4.2*1.005,'charger_V_max_full_Tj':4.2*1.008,
    'full_Tj_protection_overlap_mV':round(1000*(4.2*1.008-(4.275-.05)),3),
    'qualification':'Shared OUT, PCM, charger and TS behavior require measurements.'}
# Read the external shunts from the actual netlist. Count the switched rail separately.
caps={rail:{} for rail in ['V3','VNFC','VBAT']}
for ref,row in parts.items():
    if ref[0]!='C':continue
    rail=nets[ref+'.1']
    if rail in caps and nets[ref+'.2']=='GND':
        val=row['Value']
        caps[rail][ref]=float(val[:-1])*{'n':.001,'u':1}[val[-1]]
fixed,extra=[round(sum(caps[k].values()),6) for k in ['V3','VNFC']]
assert (fixed,extra)==(21.3,.2)
# A sensitivity case. 70% loss to DC bias/aging is assumed, not guaranteed.
retained=.30
c_min=lambda ref:caps[nets[ref+'.1']][ref]*.9*.85*retained
cin,cout=c_min('C5'),c_min('C6')
def qualifies(ci,co,esr):
    return ci>=.1 and co>1 and 0<=esr<1
assert qualifies(cin,cout,.1)
assert not qualifies(.09,cout,.1) and not qualifies(cin,.95,.1) and not qualifies(cin,cout,1.)
assert fixed+extra+1>22 # Illustrative 1 uF extra already breaks former nominal comparison.
assert qualifies(cin,100,.1) # The TPS783 has no specified 22 uF ceiling.
# DC and initial pulse screens. These do not model control-loop dynamics.
v0=3*(1-.03)
vp=3*(1+.03)
assert v0>2.5 and vp<3.6
steps=[]
for m in (45,100,150):
    for hold in (2,5,10):
        current=m/1000
        esr=.1
        v=v0-current*(esr+hold/cout)
        steps.append(dict(mA=m,us=hold,V=round(v,4),above_2p5=v>=2.5))
assert steps[3]['above_2p5'] and not steps[-1]['above_2p5']
report['U3']={'part':parts['U3']['Value'],'capacitors_nominal_uF':caps,'carrier_V3_nom_uF':fixed,
    'additional_switched_uF':extra,'C5_required_uF':.1,'C6_required_uF':1,'ESR_must_be_below_ohms':1,
    'example_bias_and_age_retained':retained,'C5_example_min_uF':cin,'C6_example_min_uF':cout,
    'screen_conditions':'3.5 to 5.5 V input, 100 uA to 150 mA for +/-3% DC. Pulse sensitivity uses C6 only, 100 mOhm ESR and no incremental LDO response.',
    'qualified_dc_output_V':[v0,vp],'module_operating_V':[2.5,3.6],'rated_mA':150,'dropout_max_mV_at_150mA':250,
    'no_response_examples':steps,'100mA_hold_to_2p5_us':(v0-2.5-.1*.1)*cout/.1,
    'thermal_screen_degC_at_100mA_45C_4p2V':45+(4.2-v0)*.100*193,
    'status':'Design calculation only. Measure effective capacitance, ESR, cold startup, ramp, sleep and TX/RX at U1.12.'}
# Preserve the earlier duty profile and add the typical unloaded Iq difference.
hours=365*24
reports=(260*8*3600/2.5)+(hours-260*8)*3600/60
extra_iq=.420-.025
service=5
base=(15+extra_iq)*hours/1000
per_report=100
usable=300*.80
spent=service+base+per_report*reports/3.6e6
assert spent<usable and service+base+110*reports/3.6e6>usable
report['year_example']={'typ_no_load_Iq_change_uA':extra_iq,'annual_delta_mAh':hours*extra_iq/1000,'total_reports':reports,
    'base_uA':15+extra_iq,'service_mAh':service,'incremental_report_uC':per_report,'usable_mAh':usable,
    'total_mAh':spent,'remaining_mAh':usable-spent,'max_uC_per_report_at_assumed_base':(usable-service-base)*3.6e6/reports,
    'status':'Assumptions only. No claim of measured time or peak current.'}
(t/'checks/electrical.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
print('Charge mA',mA,'annual sensitivity',report['year_example'])
print('C5 C6 sensitivity uF',cin,cout,'100mA pulse',steps[3:6])


