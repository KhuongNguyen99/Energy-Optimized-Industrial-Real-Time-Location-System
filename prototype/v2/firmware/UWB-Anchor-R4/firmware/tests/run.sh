#!/bin/sh
set -eu
cd "$(dirname "$0")"
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT HUP INT TERM
${CC:-gcc} -std=c11 -O2 -Wall -Wextra -Werror -pedantic -pthread \
    -I../include ../src/r3_rx.c test_rx.c -o "$work/test_rx"
"$work/test_rx"
${CC:-gcc} -std=c11 -O1 -g -Wall -Wextra -Werror -pthread \
    -no-pie -fsanitize=address,undefined -fno-omit-frame-pointer \
    -I../include ../src/r3_rx.c test_rx.c -o "$work/test_rx_san"
"$work/test_rx_san"
