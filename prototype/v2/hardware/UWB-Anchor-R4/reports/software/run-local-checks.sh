#!/bin/bash
set -uo pipefail
cd "$(dirname "$0")/../../../../firmware/UWB-Anchor-R4" || exit 99
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
run() { echo "=== $1 ==="; shift; "$@"; status=$?; echo "STATUS $status"; if [ "$status" -ne 0 ]; then failed=1; fi; }
failed=0
run firmware-native bash firmware/tests/run.sh
run fixture-build gcc -std=c11 -O2 -pedantic -Wall -Wextra -Werror -Ifirmware/include -Iradio/include firmware/src/r3_rx.c radio/src/r3_u3.c host/fleet_fixture.c -o "$work/gen"
if [ -x "$work/gen" ]; then "$work/gen" > "$work/fixture"; run host-system python3 -B host/test_system.py "$work/fixture"; fi
vendor=${R3_QORVO_HEADERS:-"../../../v1/firmware/DWM3001C-starter-firmware/Shared/dwt_uwb_driver/Inc"}
run radio-build gcc -std=c11 -Wall -Wextra -Werror -pedantic -g -no-pie -fsanitize=address,undefined -I "$vendor" -Iradio/include -Ifirmware/include radio/src/r3_qm33120.c radio/src/r3_u3.c firmware/src/r3_rx.c radio/tests/test_qm33120.c -o "$work/radio"
if [ -x "$work/radio" ]; then run radio-native "$work/radio"; fi
run analysis-unittest python3 -B -m unittest discover -s analysis -p test_capacity.py -v
run capacity-model python3 -B analysis/capacity.py
run slot-plan python3 -B host/slot_plan.py
run xtensa-objects bash app/check_objects.sh
if [ "$failed" -ne 0 ]; then echo 'OVERALL FAIL'; exit 1; fi
echo 'OVERALL PASS'