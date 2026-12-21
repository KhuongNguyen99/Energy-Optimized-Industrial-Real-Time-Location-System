#!/bin/bash
# Invoke with bash app/check_objects.sh at the root of the R4 firmware project.
set -eu
esp=$HOME/.arduino15/packages/esp32/tools
libs=$(echo "$esp"/esp32-libs/*)
bin="$esp/esp-x32/2601/bin/xtensa-esp32-elf"
work=$(mktemp -d)
"$bin-gcc" -dumpversion
grep '^#define ESP_IDF_VERSION_\(MAJOR\|MINOR\|PATCH\)' "$libs"/include/esp_common/include/esp_idf_version.h
for f in firmware/src/*.c firmware/espidf/r3_rx/*.c radio/src/*.c radio/esp_idf/*.c app/main/*.c; do
  echo "Cross-compiling $f"
  "$bin-gcc" @"$libs/flags/c_flags" @"$libs/flags/defines" -iprefix "$libs/include/" @"$libs/flags/includes" -I"$libs/qio_qspi/include" -I../../../v1/firmware/DWM3001C-starter-firmware/Shared/dwt_uwb_driver/Inc -Ifirmware/include -Ifirmware/espidf/r3_rx -Iradio/include -DCONFIG_R3_ANCHOR_ID=1 -DCONFIG_R3_DESTINATION_PORT=4242 '-DCONFIG_R3_DESTINATION_IPV4="192.0.2.1"' -DCONFIG_R3_RX_ANTENNA_DELAY=0 -DCONFIG_R3_ACCEPT_U3=1 -Wall -Werror -c "$f" -o "$work/$(basename "$f").o"
done
"$bin-size" "$work"/*.o
"$bin-gcc" @"$libs/flags/c_flags" @"$libs/flags/defines" -iprefix "$libs/include/" @"$libs/flags/includes" -I"$libs/qio_qspi/include" -I../../../v1/firmware/DWM3001C-starter-firmware/Shared/dwt_uwb_driver/Inc -Ifirmware/include -Ifirmware/espidf/r3_rx -Iradio/include -DCONFIG_R3_ANCHOR_ID=2 -DCONFIG_R3_DESTINATION_PORT=4242 '-DCONFIG_R3_DESTINATION_IPV4="192.0.2.1"' -DCONFIG_R3_RX_ANTENNA_DELAY=0 -DCONFIG_R3_ACCEPT_U3=1 -DCONFIG_R3_DIRECTIONAL=1 -DCONFIG_R3_CHANNEL_9=1 -DCONFIG_R3_STS_QUALITY=90 -DCONFIG_R3_SPI_VALIDATED=1 -DCONFIG_R3_FAST_MHZ=8 -Wall -Werror -c app/main/app_main.c -o "$work/directional.alt"
echo "Alternate directional entry object compiled. Definitions exercise both branches and do not set production values."
"$bin-gcc" -nostdlib -r "$work"/*.o -o "$work/r3.rel"
"$bin-nm" -u "$work/r3.rel" | grep -E ' r3_| dwt_|atomic_' || true
echo "Partial link complete. Objects in $work"
