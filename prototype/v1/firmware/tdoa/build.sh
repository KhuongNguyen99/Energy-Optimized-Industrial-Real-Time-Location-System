#!/bin/bash
set -eu
cd "$(dirname "$0")"
T=$HOME/uwb-tools
SDK=$T/nRF5_SDK_17.1.0_ddde560
MDK=$SDK/modules/nrfx/mdk
SD=$SDK/components/softdevice/s140
D=../DWM3001C-starter-firmware/Shared/dwt_uwb_driver
export PATH=$T/usr/bin:$PATH
mkdir -p build
sed '/KEEP(.*isr_vector/a\        . = ALIGN(4); __dw_drivers_start = .; KEEP(*(SORT(.dw_drivers*))) __dw_drivers_end = .;' "$MDK/nrf_common.ld" > build/common.ld
cp "$SD"/hex/*softdevice.hex build/softdevice.hex
for role in "${@:-all}"; do
  if [ "$role" = all ]; then bash build.sh 1 2 3 4 5 6; exit; fi
  case "$role" in [1-6]) ;; *) echo Invalid role >&2; exit 2;; esac
  name=$role
  linker=board.ld
  if [[ ${RAM_TEST:-0} = 1 && $role -ge 5 ]]; then
    name=ram$role
    linker=ram.ld
  fi
  bench=()
  if [[ "$name" == ram* && ${SENSOR_TEST:-0} = 1 ]]; then bench=(-DTAG_BENCH); fi
  sources=(main.c bluetooth.c uplink.c)
  if [[ $role -ge 5 ]]; then sources=(tag.c motion.c); fi
  arm-none-eabi-gcc -mcpu=cortex-m4 -mthumb -mfloat-abi=hard -mfpu=fpv4-sp-d16 \
    -isystem "$T/usr/include/newlib" -I"$MDK" -I"$SDK/components/toolchain/cmsis/include" \
    -I"$SD/headers" -I"$SD/headers/nrf52" -I"$D/Inc" -DNRF52833_XXAA -DS140 -DSOFTDEVICE_PRESENT \
    -D__START=main -D__STARTUP_CLEAR_BSS "${bench[@]}" -DROLE="$role" -Wall -Wextra -Wno-unused-parameter -Os -g -std=gnu11 \
    -ffunction-sections -fdata-sections -fno-strict-aliasing -nostartfiles \
    "$MDK/gcc_startup_nrf52833.S" "$MDK/system_nrf52833.c" radio.c "${sources[@]}" \
    -L"$MDK" -L"$T/usr/lib/arm-none-eabi/newlib/thumb/v7e-m+fp/hard" \
    -T$linker -Wl,--gc-sections,-Map=build/$name.map \
    -Wl,--start-group -Wl,--whole-archive "$D/lib/libdwt_uwb_driver-m4-hfp-6.0.7.a" -Wl,--no-whole-archive -lm -lc -lgcc -lnosys -Wl,--end-group -o build/$name.elf
  arm-none-eabi-size build/$name.elf
  arm-none-eabi-objcopy -O ihex build/$name.elf build/$name.hex
done
