# Reproducible model output

The simulation uses seed 20261221 and 60 seconds per scenario. Field capacity remains unverified.

| Scenario | Offered home/s | RF clean % | Reference reception % | Eligible 3/4 % | Zero eligible tags | Fairness p10/p50/p90 % | Decoded UART % |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| isolated_cell_1000_u3 | 400.0 | 85.3 | 84.2 | 51.9 | 0 | 38/50/67 | 10.4 |
| isolated_cell_1000_u3_300ms_bracket | 400.0 | 85.3 | 84.2 | 79.2 | 0 | 67/79/92 | 10.4 |
| isolated_cell_1000_u2 | 400.0 | 85.3 | 84.1 | 52.6 | 0 | 38/54/67 | 10.4 |
| crowded_1000_u3 | 400.0 | 85.3 | 84.2 | 51.9 | 0 | 38/50/67 | 10.4 |
| leaky_cells_1000_plus_1000 | 400.0 | 71.7 | 75.0 | 29.8 | 1 | 17/29/42 | 16.6 |
| leaky_cells_1000_plus_1000_300ms_bracket | 400.0 | 71.7 | 75.0 | 59.1 | 0 | 46/58/71 | 16.6 |
| all_5000_audible_u3 | 2000.1 | 44.5 | 54.4 | 5.8 | 1233 | 0/4/12 | 24.0 |
| all_5000_audible_u3_300ms_bracket | 2000.1 | 44.5 | 54.4 | 20.7 | 29 | 8/21/33 | 24.0 |
| all_5000_audible_u2 | 2000.1 | 44.5 | 54.2 | 5.7 | 1197 | 0/4/12 | 24.1 |
| crowded_1000_2hz_u2 | 2000.1 | 44.9 | 53.8 | 4.9 | 4 | 2/5/8 | 24.5 |
| crowded_1000_2hz_u3 | 2000.1 | 44.9 | 54.4 | 5.2 | 2 | 2/5/8 | 24.4 |
| all_5000_2hz_u3 | 10000.0 | 1.8 | 25.6 | 0.0 | 5000 | 0/0/0 | 4.4 |
| crowded_1000_10pct_moving | 55.0 | 97.4 | 94.3 | 84.6 | 140 | 0/100/100 | 1.9 |
| all_5000_idle | 83.3 | 96.8 | 93.9 | 83.2 | 840 | 0/100/100 | 2.8 |
| crowded_1000_rearm_25us | 400.0 | 85.3 | 86.1 | 57.5 | 0 | 46/58/71 | 10.6 |
| crowded_1000_rearm_250us | 400.0 | 85.3 | 82.2 | 44.9 | 0 | 29/46/58 | 9.8 |
| crowded_1000_ref_receiver_out | 400.0 | 85.3 | 64.5 | 38.8 | 0 | 25/38/54 | 10.3 |
| crowded_1000_coincident | 408.5 | 1.1 | 93.6 | 0.0 | 1000 | 0/0/0 | 0.4 |

Fairness measures the eligible fraction for each tag that transmitted. The zero column includes idle tags with no attempt during the observation window. The UART figure uses decoded records and can look low when radio losses are high. See transport.csv for the offered load.
