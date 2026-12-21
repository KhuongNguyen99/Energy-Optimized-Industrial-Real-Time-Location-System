# Capacity model results

Generated with Python standard library and seed 20261220. Each scenario observes 120 s.

All percentages and rates below are model outputs. No crowded-zone hardware measurement is claimed.

| Scenario | Offered per s | Overlap free % | Remote sync % | Eligible fixes % | Eligible fixes per tag per s |
| --- | --- | --- | --- | --- | --- |
| five_isolated_zones_each_1000 | 400.0 | 77.15 | 72.94 | 40.63 | 0.163 |
| one_zone_1000 | 400.0 | 77.15 | 72.94 | 40.63 | 0.163 |
| one_zone_1000_coincident | 404.4 | 0.08 | 91.15 | 0.00 | 0.000 |
| all_5000_audible | 2000.0 | 27.54 | 24.21 | 1.53 | 0.006 |
| all_5000_coincident | 2020.9 | 0.00 | 91.58 | 0.00 | 0.000 |
| future_two_channels_500_each | 200.0 | 87.96 | 84.52 | 62.83 | 0.251 |
| future_two_channels_2500_each | 1000.0 | 52.65 | 46.25 | 10.87 | 0.043 |
| bench_extrapolation_1000 | 1999.9 | 45.13 | 45.48 | 9.23 | 0.185 |
| bench_extrapolation_5000 | 10000.0 | 1.89 | 2.92 | 0.00 | 0.000 |
| bench_1000_coincident | 2004.0 | 1.19 | 76.25 | 0.02 | 0.000 |
| STS256_1000 | 400.0 | 67.90 | 66.10 | 29.37 | 0.117 |
| ten_percent_moving_1000 | 55.0 | 96.29 | 91.69 | 81.41 | 0.045 |
| all_idle_5000 | 83.3 | 94.36 | 89.71 | 75.76 | 0.013 |

A five-zone result is per isolated zone. Total offered load is five times that row. The repeated single-zone row deliberately demonstrates that total facility population is irrelevant only under perfect RF isolation.

Eligible fixes need at least three of four receivers with a decoded blink and two valid reference marks. Geometry, angle validity, multipath, receiver processing time and backend filtering can reduce actual position output further.

Read README.md for assumptions, source provenance and deployment limits.
