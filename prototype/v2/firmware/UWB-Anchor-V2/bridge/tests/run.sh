#!/usr/bin/env bash
set -euo pipefail
here=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)
build_dir=${1:-/tmp/anchor-v2-bridge-tests}
mkdir -p "$build_dir"
cc -std=c11 -Wall -Wextra -Werror -O2 "$here/test_core.c" "$here/../bridge_core.c" -o "$build_dir/test_core"
"$build_dir/test_core"
cc -std=c11 -Wall -Wextra -Werror -O2 -I"$here/mock" "$here/test_net.c" "$here/../w6300_net.c" -o "$build_dir/test_net"
"$build_dir/test_net"
