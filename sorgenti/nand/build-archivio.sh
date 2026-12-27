#!/bin/sh
# build-archivio.sh - prova archivio.c sul PC, lo compila per l'iPad (ARM statico) e lo mette nell'overlay
set -e
cd "$(dirname "$0")"; S="$(cd .. && pwd)"; . ../percorsi.sh; O=../rootfs-overlay/bin/archivio
W="$(mktemp -d)"; trap 'rm -rf "$W"' EXIT
gcc -O1 -Wall -D_GNU_SOURCE -DARCHIVIO_TEST -o "$W/archivio.host" archivio.c
python3 -I ../test/test_archivio.py "$W/archivio.host" "$W"
$B/tool/zig cc -target arm-linux-musleabihf -mcpu=cortex_a8 -O2 -fno-sanitize=undefined -static -Wno-everything -Wl,-z,noexecstack -DK48NAND_NEON -o "$W/archivio" archivio.c k48aes-neon.S
llvm-objcopy --strip-all "$W/archivio" && cp "$W/archivio" "$O" && ls -l "$O"
