#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
TOOLS_ROOT=${TOOLS_ROOT:-"$HOME/uwb-tools"}
SDK_ROOT=${SDK_ROOT:-"$TOOLS_ROOT/nRF5_SDK_17.1.0_ddde560"}
DRIVER_ROOT=${DRIVER_ROOT:-../../../../v1/firmware/DWM3001C-starter-firmware/Shared/dwt_uwb_driver}
MDK="$SDK_ROOT/modules/nrfx/mdk"
export PATH="$TOOLS_ROOT/usr/bin:$PATH"
for file in "$MDK/gcc_startup_nrf52833.S" "$DRIVER_ROOT/lib/libdwt_uwb_driver-m4-hfp-6.0.7.a" ../common/wire.h; do
  [[ -f "$file" ]] || { echo "Missing build input: $file" >&2; exit 1; }
done
DOMAIN=${DOMAIN:-0xb7}
RX_ANT_DELAY=${RX_ANT_DELAY:-16385}
TX_ANT_DELAY=${TX_ANT_DELAY:-16385}
mkdir -p build
sed '/KEEP(.*isr_vector/a\        . = ALIGN(4); __dw_drivers_start = .; KEEP(*(SORT(.dw_drivers*))) __dw_drivers_end = .;' "$MDK/nrf_common.ld" > build/common.ld
if [[ $# = 0 ]]; then set -- reference listener; fi
for role in "$@"; do
  case "$role" in reference) reference=1;; listener) reference=0;; *) echo 'Usage: bash build.sh [reference|listener ...]' >&2; exit 2;; esac
  out="build/$role"
  arm-none-eabi-gcc -mcpu=cortex-m4 -mthumb -mfloat-abi=hard -mfpu=fpv4-sp-d16 \
    -isystem "$TOOLS_ROOT/usr/include/newlib" -I"$MDK" -I"$SDK_ROOT/components/toolchain/cmsis/include" -I"$DRIVER_ROOT/Inc" \
    -DNRF52833_XXAA -D__START=main -D__STARTUP_CLEAR_BSS -D__HEAP_SIZE=0 -D__STACK_SIZE=8192 \
    -DAV2_REFERENCE="$reference" -DAV2_DOMAIN="$DOMAIN" -DAV2_RX_ANT_DELAY="$RX_ANT_DELAY" -DAV2_TX_ANT_DELAY="$TX_ANT_DELAY" \
    -Wall -Wextra -Werror -Wno-unused-parameter -Os -g -std=c11 -ffunction-sections -fdata-sections -fno-strict-aliasing -nostartfiles \
    "$MDK/gcc_startup_nrf52833.S" "$MDK/system_nrf52833.c" main.c radio.c uart.c protocol.c \
    -L"$MDK" -L"$TOOLS_ROOT/usr/lib/arm-none-eabi/newlib/thumb/v7e-m+fp/hard" -Tboard.ld -Wl,--gc-sections,-Map="$out.map" \
    -Wl,--start-group -Wl,--whole-archive "$DRIVER_ROOT/lib/libdwt_uwb_driver-m4-hfp-6.0.7.a" \
    -Wl,--no-whole-archive -lm -lc -lgcc -lnosys -Wl,--end-group -o "$out.elf"
  arm-none-eabi-size "$out.elf"
  arm-none-eabi-objcopy -O ihex "$out.elf" "$out.hex"
  arm-none-eabi-objcopy -O binary "$out.elf" "$out.bin"
  {
    printf 'role=%s\ndomain=%s\nrx_antenna_delay=%s\ntx_antenna_delay=%s\n' "$role" "$DOMAIN" "$RX_ANT_DELAY" "$TX_ANT_DELAY"
    arm-none-eabi-gcc --version | head -n 1
    sha256sum "$out.elf" "$out.hex" "$out.bin" "$DRIVER_ROOT/lib/libdwt_uwb_driver-m4-hfp-6.0.7.a" ../common/wire.h
    sha256sum app.h config.h main.c radio.c uart.c protocol.h protocol.c queue.h schedule.h board.ld build.sh
    sha256sum "$MDK/gcc_startup_nrf52833.S" "$MDK/system_nrf52833.c" "$MDK/system_nrf52.c" "$MDK/nrf_common.ld"
  } > "$out.manifest.txt"
done
