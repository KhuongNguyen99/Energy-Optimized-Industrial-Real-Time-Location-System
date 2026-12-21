"""Reproducible battery-terminal charge model. Python standard library only.

Run python budget.py from any directory. Writes results next to this file.
No firmware writes, network access or spreadsheet macro execution.
"""
from pathlib import Path
import csv
import hashlib
import json
import math
import platform

ROOT = Path(__file__).resolve().parent
ARCHITECTURE = 'Generic hardware with component selection paused'


def read_inputs():
    with (ROOT / 'inputs/candidate.csv').open(newline='') as file:
        return {row['parameter']: float(row['value']) for row in csv.DictReader(file)}


def annual(p, moving_period, continuous=False, idle=None, charge=None, usable=None):
    idle = p['baseline'] if idle is None else idle
    charge = p['event_charge'] if charge is None else charge
    usable = p['usable_share'] if usable is None else usable
    year_s = p['year_days'] * 86400
    active_s = year_s if continuous else p['work_days'] * p['work_hours'] * 3600
    rest_events = (year_s-active_s)/p['rest_period']
    moving_events = active_s/moving_period
    events = moving_events + rest_events
    baseline_mAh = idle * year_s / 3_600_000
    event_mAh = events * charge / 3_600_000
    budget = p['capacity'] * usable
    total = baseline_mAh + event_mAh + p['maintenance']
    remaining = budget-baseline_mAh-p['maintenance']
    return {
        'moving_period_s': moving_period,
        'continuous_motion': continuous,
        'idle_uA': idle,
        'event_uC': charge,
        'usable_share': usable,
        'moving_events_year': moving_events,
        'rest_events_year': rest_events,
        'total_events_year': events,
        'baseline_mAh_year': baseline_mAh,
        'events_mAh_year': event_mAh,
        'maintenance_mAh_year': p['maintenance'],
        'total_mAh_year': total,
        'budget_mAh': budget,
        'margin_mAh': budget-total,
        'average_battery_uA': total*3_600_000/year_s,
        'budget_equivalent_days': p['year_days']*budget/total,
        'max_event_uC_for_year': remaining*3_600_000/events,
        'max_idle_uA_for_year': (budget-p['maintenance']-event_mAh)*3_600_000/year_s,
        'one_year_budget_pass': total <= budget,
    }


def save_csv(path, rows):
    with path.open('w', newline='', encoding='utf-8') as file:
        writer = csv.DictWriter(file, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def sewio(period, continuous=False):
    # Inert transcription of public OEM v6.3 VBA, Personal / RF5 / new FW.
    # Its Leonardo branch overrides generic RF5 durations to 0.086 + 0.086 ms.
    # Sleep enabled in all rows, payload none, no backchannel or added sensors.
    base_mA = 0.02711
    duration_ms = 1.6 + 0.086 + 0.086
    incremental_uC = 13.8*1.6 + 65*0.086 + 110*0.086 - base_mA*duration_ms
    p = read_inputs()
    p.update(baseline=base_mA*1000, event_charge=incremental_uC, maintenance=0)
    return {'model': 'OEM public calculator v6.3 RF5 sleep enabled', **annual(p,period,continuous)}


def main():
    p = read_inputs()
    assert 0 < p['usable_share'] <= 1
    assert p['work_days']*p['work_hours'] <= p['year_days']*24
    with (ROOT/'inputs/idle_allocation.csv').open(newline='') as file:
        assert math.isclose(sum(float(r['allocation_uA']) for r in csv.DictReader(file)),p['baseline'])
    schedules = [('15s_continuous',15,True),('10s_continuous',10,True),
                 ('2.5s_workday',2.5,False),('5s_workday',5,False),('10s_workday',10,False),
                 ('2Hz_workday',0.5,False),('2Hz_continuous',0.5,True),
                 ('60s_continuous',60,True)]
    rows = [{'hardware':ARCHITECTURE,'scenario':name,**annual(p,period,cont)} for name,period,cont in schedules]
    save_csv(ROOT/'candidate_results.csv',rows)
    save_csv(ROOT/'oem_reference_results.csv',[sewio(t,c) for _,t,c in schedules])
    sensitivity = [annual(p,15,True,idle,q,usable)
                   for idle in (10,15,25,35) for q in (50,100,200)
                   for usable in (0.60,0.70,0.80,0.90)]
    save_csv(ROOT/'sensitivity.csv',sensitivity)
    feature_rows=[]
    for name,charge,rate,status in [
        ('BLE at one advertisement each second',13,1,'OEM approximate13uC event repeated at assumed rate'),
        ('BLE at one advertisement each minute',13,1/60,'OEM approximate13uC event repeated at assumed rate'),
        ('BLE accompanying each15s UWB report',13,1/15,'Additional to100uC target unless included in measured report'),
        ('Extra10ms channel5 RX each15s',72*10,1/15,'Illustration using indicative72mA current not guaranteed waveform'),
        ('LED1mA for5ms each15s',5,1/15,'Assumed LED pulse not selected design requirement')]:
        extra=charge*rate*p['year_days']*86400/3_600_000
        feature_rows.append({'feature':name,'event_uC':charge,'events_per_s':rate,
                             'additional_mAh_year':extra,'evidence':status})
    save_csv(ROOT/'feature_costs.csv',feature_rows)
    # Unit and boundary checks, including an intentionally excessive idle load.
    assert math.isclose(annual(p,0.5,True)['total_events_year'],63072000)
    assert math.isclose(annual(p,5)['total_events_year'],1898400)
    assert annual(p,5)['one_year_budget_pass']
    assert not annual(p,5,idle=35)['one_year_budget_pass']
    edge = annual(p,5)['max_event_uC_for_year']
    assert math.isclose(annual(p,5,charge=edge)['margin_mAh'],0,abs_tol=1e-9)
    active_s=p['work_days']*p['work_hours']*3600
    year_s=p['year_days']*86400
    allowance=p['capacity']*p['usable_share']-p['maintenance']-p['baseline']*year_s/3_600_000
    max_events=allowance*3_600_000/p['event_charge']
    rest_events=(year_s-active_s)/p['rest_period']
    max_hz=max(0,(max_events-rest_events)/active_s)
    lines=[
      'Calculated results for '+ARCHITECTURE+' with unmeasured design targets',
      '',
      'At the assumed charge limits, 15 seconds while moving and 60 seconds while resting is a candidate schedule.',
      'This target tolerates continuous movement under the assumed electrical limits. A 10-second moving interval also meets the model with less margin. Workday rows are comparisons, not a requirement.',
      'Neither schedule certifies one-year battery life before current and cell testing.',
      '',
      '| Schedule | Events per year | Demand mAh/year | Margin mAh | Max event uC | Max idle uA | Budget |',
      '| --- | --- | --- | --- | --- | --- | --- |',
    ]
    for r in rows:
        lines.append(f"| {r['scenario']} | {r['total_events_year']:,.0f} | {r['total_mAh_year']:.2f} | {r['margin_mAh']:.2f} | {r['max_event_uC_for_year']:.2f} | {r['max_idle_uA_for_year']:.2f} | {'pass' if r['one_year_budget_pass'] else 'fail'} |")
    continuous_hz=max_events/year_s
    lines += ['',f'The continuous moving-rate limit is {continuous_hz:.4f} Hz, one report every {1/continuous_hz:.3f} seconds, at 15 uA baseline and 100 uC per event. This is a mathematical boundary with no extra margin. For the 8-hour/260-day comparison the limit is {max_hz:.4f} Hz. The 10 and 15 second trials both allow continuous movement under the stated assumptions.',
      '', 'The maximum event and maximum idle columns each hold the other input fixed. They are not two simultaneous independent limits. A negative limit means the other loads already exceed the budget. Event charge is incremental above the baseline.',
      '', 'At 70% usable capacity the continuous 15-second schedule has '+f"{annual(p,15,True,usable=0.7)['margin_mAh']:.2f} mAh margin. At 60% it has {annual(p,15,True,usable=0.6)['margin_mAh']:.2f} mAh margin.",
      '', 'The equivalent-day CSV field scales an annualized duty cycle. It is not a calendar discharge simulation or a predicted service life.',
    ]
    (ROOT/'results.md').write_text('\n'.join(lines)+'\n',encoding='utf-8')
    inputs=['budget.py','extract_reference.py','inputs/candidate.csv','inputs/idle_allocation.csv',
            'inputs/module_reference.csv','inputs/ISP3080_DS_R7.pdf','inputs/ISP3080_AN240101_R3.pdf',
            'inputs/Battery_calculator_v6.3.xlsm','inputs/sewio_reference_vba.txt']
    hashes={name:hashlib.sha256((ROOT/name).read_bytes()).hexdigest() for name in inputs}
    for name in ('tag.c','tag_schedule.h','motion.c','radio.c','motion.h','app.h'):
        source=ROOT/'inputs/firmware'/name
        hashes['inputs/firmware/'+name]=hashlib.sha256(source.read_bytes()).hexdigest()
    (ROOT/'run_manifest.json').write_text(json.dumps({'hardware':ARCHITECTURE,'python':platform.python_version(),'command':'python budget.py','input_sha256':hashes,'unit_checks':'passed','firmware_status':'tdoa snapshot is historical reference only. No port or new firmware is selected.'},indent=2)+'\n')
    print('\n'.join(lines))


if __name__ == '__main__':
    main()
