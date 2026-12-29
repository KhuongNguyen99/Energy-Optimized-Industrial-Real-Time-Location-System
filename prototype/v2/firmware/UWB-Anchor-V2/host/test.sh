#!/bin/sh
set -eu
cd "$(dirname "$0")"
dir="$(mktemp -d)"
trap 'rm -f "$dir/streams" "$dir/fixture" "$dir/cells"; rmdir "$dir"' EXIT
cc -std=c11 -O2 -Wall -Wextra -Werror streams.c ../radio/protocol.c ../bridge/bridge_core.c -o "$dir/streams"
"$dir/streams" >"$dir/fixture"
for d in 0xb7 0xb8 0xb9 0xba 0xbb; do
    cc -std=c11 -O2 -Wall -Wextra -Werror -DAV2_DOMAIN=$d streams.c ../radio/protocol.c ../bridge/bridge_core.c -o "$dir/streams"
    "$dir/streams" cell >>"$dir/cells"
done
AV2_STREAM="$dir/fixture" AV2_CELLS="$dir/cells" python3 -B -m unittest -v test_collector
