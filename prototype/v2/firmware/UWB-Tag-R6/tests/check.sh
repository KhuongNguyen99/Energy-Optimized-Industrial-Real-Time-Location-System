#!/usr/bin/env bash
# Run from the R6 firmware folder. Keep test binaries outside the project.
set -eu
tmp=$(mktemp -d)
trap 'rm -f "$tmp/core" "$tmp/adapter" "$tmp/indicator.o" "$tmp/indicator_nrf52833.o"; rmdir "$tmp"' EXIT
flags=(-std=c11 -Wall -Wextra -Werror -I.)
gcc "${flags[@]}" -pedantic indicator.c tests/test_indicator.c -o "$tmp/core"
"$tmp/core"
gcc "${flags[@]}" -pedantic -Itests/mock indicator_nrf52833.c tests/test_nrf52833.c -o "$tmp/adapter"
"$tmp/adapter"
if [ "${1:-}" = "--host-only" ]; then exit 0; fi
sdk="${NRF_SDK_ROOT:-$HOME/uwb-tools/nRF5_SDK_17.1.0_ddde560}"
cc="${ARM_GCC:-$HOME/uwb-tools/usr/bin/arm-none-eabi-gcc}"
for f in indicator indicator_nrf52833; do
    "$cc" "${flags[@]}" -mcpu=cortex-m4 -mthumb -DNRF52833_XXAA \
        -I"$sdk/modules/nrfx/mdk" -I"$sdk/components/toolchain/cmsis/include" \
        -c "$f.c" -o "$tmp/$f.o"
    echo "$f.c compiled for nRF52833"
done
