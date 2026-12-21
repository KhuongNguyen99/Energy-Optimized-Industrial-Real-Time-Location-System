"""R3 offline electrical budget. Uses published limits, not measured waveforms.
Thermistor 0–45 C selected points from EPCOS B57371V2103H060 table, p.27.
Thermal switch limits from TI BQ25170 §6.5. Links and test conditions in README.
"""
import math,csv,json
from pathlib import Path
t=Path(__file__).resolve().parents[1]
parts={r['Ref']:r for r in csv.DictReader((t/'review/PCB-parts.csv').open(encoding='utf-8-sig'))}
for r,v in {'R1':'4.12k','R2':'27k','U2':'BQ25170DSGR','U3':'TPS7A0230PDBVR','U7':'TPS22917DBVR','R15':'100k','R4':'68k','R5':'33k','C11':'100p','C1':'100n','C2':'10u','C6':'10u','C7':'100n','C9':'1u','C12':'100n'}.items():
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
report['adc']={'R2':r2,'R3':r3,'R3_plus_0p1pct_R_5pct_C_and_50pF_stray_assumption':test,'min_pulse_evaluated_us':100,'sample_interval_us':20,'acquisition_us':10,'nominal_enabled_divider_uA':4.2e6/101000,'monitor_only_typ_uA_at_2ms_on_2Hz':.01*.996+(4.2e6/101000+.5+30)*.004,'excluded':'ADC, clocks, start time variation, leakage, conversion accuracy, parasitics and other loads'}
report['frozen_inputs']={'nominal_charge_mA':300000/4120,'mA_low_high_at_1pct_R1':[270000/4120/1.01,330000/4120/.99],'rate_C':300000/4120/300,'pack_standard_mA':60,'pack_max_mA':150,'V3_known_nominal_cap_uF':21.3,'switched_extra_uF':.2,'regulator_max_effective_uF':22,'regulator_status':'needs actual DC bias, module capacitance, temperature and tolerance','overvoltage_trip_low_V':4.275-.05,'charger_full_temp_max_V':4.2*1.008,'runtime_status':'unmeasured'}
(t/'checks/electrical.json').write_text(json.dumps(report,indent=2))
print('RT1 margins mV',stop,'estimates',trips)
print('R3 t99 us',r3['t99_us'],'R2 1ms response',r2['step_fraction_at_us'][1000])

