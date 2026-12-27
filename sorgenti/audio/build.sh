#!/bin/sh
# build.sh - prova suono sul PC, lo compila per l'iPad (ARM statico) e lo mette nell'overlay
set -e
cd "$(dirname "$0")"; S="$(cd .. && pwd)"; . ../percorsi.sh
python3 -I ../test/test_suono.py
$B/tool/zig cc -target arm-linux-musleabihf -mcpu=cortex_a8 -O2 -fno-sanitize=undefined -static -Wall -Wno-misleading-indentation -Wl,-z,noexecstack \
    -o ../rootfs-overlay/bin/suono suono.c -lm && llvm-objcopy --strip-all ../rootfs-overlay/bin/suono && ls -l ../rootfs-overlay/bin/suono
