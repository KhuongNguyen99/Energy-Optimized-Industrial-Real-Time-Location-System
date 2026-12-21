# Host checks on 2026-12-20

Existing Ubuntu WSL GCC 11.4.0 built and ran both the optimized C11 executable and the AddressSanitizer plus UndefinedBehaviorSanitizer executable successfully. Both builds passed the following checks.

| Check | Observed result |
| --- | --- |
| Golden binary record | Exact match across all 72 bytes |
| Current U2 bench frames | Both tags and reference accepted with preserved fields |
| Invalid lengths and metadata | Rejected |
| 1500 record burst without consumer | 1024 accepted and 476 queue drops |
| Queue and packet sequence wrap | Preserved ordering and wrap counter |
| Failed network batch | One network error and 29 lost records |
| Logical 400 blinks/s and 10 references/s for ten seconds | 4100 records with zero queue drops across 1000 tag IDs |
| Logical 2000 blinks/s and 10 references/s for ten seconds | 20100 records with zero queue drops across 5000 tag IDs |
| Sender delayed for 200 ms in both schedules | Backlog drained |
| Concurrent producer and consumer | Exact sequence and timestamp ordering for 100000 records across 5000 tag IDs |
| C binary stream generator | 173 packets and 5000 records parsed independently by Python |

The host compiler measured 41024 bytes for the context and 40 bytes for each RAM record. Maximum UDP payload was 1192 bytes. Concurrent producer retries on full queue are permitted by the test harness to exercise handoff and ordering. The real receive path drops and counts such records.

These are functional host tests. Logical time advances in the harness without real-time delays. No measured target latency, RF capacity or Ethernet throughput is asserted. A separate Xtensa object check is recorded in reports/xtensa-check.log. No final driver link or execution on target was performed. No compiler packages were installed. WSL printed an existing swap-file access warning and still completed both test executions with exit code zero.
