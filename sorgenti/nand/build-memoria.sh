#!/bin/sh
# build-memoria.sh - prova memoria.c sul PC con una NAND finta (corrente che manca, blocchi rotti), la compila per l'iPad e la mette nell'overlay
set -e
cd "$(dirname "$0")"; S="$(cd .. && pwd)"; . ../percorsi.sh; O=../rootfs-overlay/bin/memoria
W="$(mktemp -d)"; trap 'rm -rf "$W"' EXIT
gcc -O3 -w -DK48NAND_HOST -o "$W/memtest" memoria_test.c
for s in ${SEMI:-1 2}; do "$W/memtest" $s ${QUANTI:-150}; "$W/memtest" $s ${QUANTI:-150} a; done     # il 64 GB Samsung
for k in 0 1 2 3 4 5 6 7 8 9 10; do                                                                  # e tutti i chip della tabella
    [ $k = 0 ] || "$W/memtest" $((k + 10)) ${QUANTI:-150} $([ $((k % 2)) = 0 ] && echo a || echo d) $k
    "$W/memtest" scelta $((k + 1)) ${GIRI:-60} $k
done
$B/tool/zig cc -target arm-linux-musleabihf -mcpu=cortex_a8 -O2 -fno-sanitize=undefined -static -Wno-everything -Wl,-z,noexecstack -DK48NAND_NEON -o "$W/memoria" memoria.c k48aes-neon.S
llvm-objcopy --strip-all "$W/memoria" && cp "$W/memoria" "$O" && ls -l "$O"
