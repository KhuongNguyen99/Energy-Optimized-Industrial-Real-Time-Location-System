#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
export PYTHONDONTWRITEBYTECODE=1
python3 verify.py
python3 radio/tests/verify_images.py
bash radio/tests/run.sh
bash bridge/tests/run.sh
bash host/test.sh
python3 -m unittest discover -s analysis -p test_capacity.py -v
python3 analysis/capacity.py
python3 - <<'PY'
import csv
from math import exp
with open("analysis/scenarios.csv") as f:
    rows={r["scenario"]:r for r in csv.DictReader(f)}
r=rows["isolated_cell_1000_u3"]
expected=100*exp(-2*float(r["offered_airtime_pct"])/100)
assert abs(float(r["overlap_free_pct"])-expected)<2
print("Independent Poisson collision estimate %.2f%%, simulated %.2f%%" %
      (expected,float(r["overlap_free_pct"])))
for name,value in [('isolated_cell_1000_u3',51.9),('isolated_cell_1000_u3_300ms_bracket',79.2),
                   ('all_5000_audible_u3',5.8),('all_5000_audible_u3_300ms_bracket',20.7)]:
    assert round(float(rows[name]['eligible_pct']),1)==value
print('Published model claims match regenerated rows')
PY
