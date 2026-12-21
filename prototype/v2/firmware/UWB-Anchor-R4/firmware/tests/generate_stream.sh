#!/bin/sh
set -eu
cd "$(dirname "$0")"
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT HUP INT TERM
${CC:-gcc} -std=c11 -O2 -Wall -Wextra -Werror -pedantic \
    -I../include ../src/r3_rx.c generate_stream.c -o "$work/generate_stream"
"$work/generate_stream"
