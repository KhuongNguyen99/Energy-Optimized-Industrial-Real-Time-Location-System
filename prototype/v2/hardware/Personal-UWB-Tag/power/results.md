Calculated results for Generic hardware with component selection paused with unmeasured design targets

At the assumed charge limits, 15 seconds while moving and 60 seconds while resting is a candidate schedule.
This target tolerates continuous movement under the assumed electrical limits. A 10-second moving interval also meets the model with less margin. Workday rows are comparisons, not a requirement.
Neither schedule certifies one-year battery life before current and cell testing.

| Schedule | Events per year | Demand mAh/year | Margin mAh | Max event uC | Max idle uA | Budget |
| --- | --- | --- | --- | --- | --- | --- |
| 15s_continuous | 2,102,400 | 194.80 | 45.20 | 177.40 | 20.16 | pass |
| 10s_continuous | 3,153,600 | 224.00 | 16.00 | 118.26 | 16.83 | pass |
| 2.5s_workday | 3,396,000 | 230.73 | 9.27 | 109.82 | 16.06 | pass |
| 5s_workday | 1,898,400 | 189.13 | 50.87 | 196.46 | 20.81 | pass |
| 10s_workday | 1,149,600 | 168.33 | 71.67 | 324.43 | 23.18 | pass |
| 2Hz_workday | 15,376,800 | 563.53 | -323.53 | 24.25 | -21.93 | fail |
| 2Hz_continuous | 63,072,000 | 1888.40 | -1648.40 | 5.91 | -173.17 | fail |
| 60s_continuous | 525,600 | 151.00 | 89.00 | 709.59 | 25.16 | pass |

The continuous moving-rate limit is 0.1183 Hz, one report every 8.456 seconds, at 15 uA baseline and 100 uC per event. This is a mathematical boundary with no extra margin. For the 8-hour/260-day comparison the limit is 0.4446 Hz. The 10 and 15 second trials both allow continuous movement under the stated assumptions.

The maximum event and maximum idle columns each hold the other input fixed. They are not two simultaneous independent limits. A negative limit means the other loads already exceed the budget. Event charge is incremental above the baseline.

At 70% usable capacity the continuous 15-second schedule has 15.20 mAh margin. At 60% it has -14.80 mAh margin.

The equivalent-day CSV field scales an annualized duty cycle. It is not a calendar discharge simulation or a predicted service life.
