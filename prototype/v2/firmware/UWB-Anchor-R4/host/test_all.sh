#!/bin/bash
set -euo pipefail
work=$(mktemp -d)
vendor=${R3_QORVO_HEADERS:-"../../../v1/firmware/DWM3001C-starter-firmware/Shared/dwt_uwb_driver/Inc"}
gcc -std=c11 -O2 -pedantic -Wall -Wextra -Werror -Ifirmware/include -Iradio/include firmware/src/r3_rx.c radio/src/r3_u3.c host/fleet_fixture.c -o "$work/gen"
"$work/gen" > "$work/fixture"
python3 -B host/test_system.py "$work/fixture"
python3 -B host/test_udp.py "$work/fixture"
bash firmware/tests/run.sh
gcc -std=c11 -Wall -Wextra -Werror -pedantic -g -no-pie -fsanitize=address,undefined -I "$vendor" -Iradio/include -Ifirmware/include radio/src/r3_qm33120.c radio/src/r3_u3.c firmware/src/r3_rx.c radio/tests/test_qm33120.c -o "$work/radio"
"$work/radio"
(cd analysis && python3 -B -m unittest -v test_capacity)
echo 'Passed the portable software and capacity checks'
