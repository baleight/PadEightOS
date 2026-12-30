#!/bin/sh
# build.sh - compila "sfondo" per l'iPad (ARM statico) con le librerie di NetSurf e lo mette nel sistema, in /gleam, con le immagini e le icone (icone.sh).
# Le immagini sono quelle di GleamOS a 1400x788, ricompresse (magick -strip -sampling-factor 4:2:0 -interlace Plane -quality 60): nel payload ci sono 8 MB in tutto.
cd "$(dirname "$0")"; S="$(cd .. && pwd)"; . "$S/percorsi.sh"; P=$B/arm-inst; O=${O:-$S/rootfs-overlay/gleam}; mkdir -p "$O"
$B/tool/zig cc -target arm-linux-musleabihf -mcpu=cortex_a8 -Os -fno-sanitize=undefined -static -Wall -Wno-misleading-indentation -Wl,-z,noexecstack -Wl,--gc-sections \
    -I$P/include -o "$O/sfondo" sfondo.c $P/lib/libjpeg.a -lm && llvm-objcopy --strip-all "$O/sfondo" && chmod 755 "$O/sfondo" && cp icone.raw logo.raw *.jpg "$O/" && ls -l "$O"
