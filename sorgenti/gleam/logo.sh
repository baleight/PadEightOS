#!/bin/bash
# logo.sh - prepara logo.raw, l'"8" di PadEightOS per la schermata di avvio ("ipadui logo"), da logo/icona.png. Vuole ImageMagick.
# larghezza e altezza (16 bit), una tavolozza di 256 colori, poi un byte a punto per il colore e uno per la trasparenza (intera, o i bordi si seghettano).
set -euo pipefail; cd "$(dirname "$0")"; T=$(mktemp -d); trap 'rm -rf "$T"' EXIT
magick logo/icona.png -crop 570x910+225+60 +repage -resize x${1:-200} -depth 8 $T/a.png
magick $T/a.png -alpha extract -depth 8 -format '%w %h' -write info:$T/m GRAY:$T/t
magick $T/a.png -background '#5a8fd0' -alpha background -alpha off +dither -colors 255 -depth 8 RGB:$T/r
python3 -I - $T/r $T/t $(cat $T/m) logo.raw <<'P'
import struct, sys
d, t = (open(f, "rb").read() for f in sys.argv[1:3]); w, h = int(sys.argv[3]), int(sys.argv[4]); assert len(d) == w*h*3 and len(t) == w*h
p = [d[i:i+3] for i in range(0, len(d), 3)]; c = sorted(set(p)); assert len(c) <= 256, len(c); n = {x: i for i, x in enumerate(c)}
t = bytes(0 if v < 8 else v for v in t)
open(sys.argv[5], "wb").write(struct.pack("<HH256I", w, h, *[int.from_bytes(x, "big") for x in c], *[0]*(256-len(c)))+bytes(n[x] if a else 0 for x, a in zip(p, t))+t); print(w, h, len(c), "colori")
P
ls -l logo.raw; xz -9c logo.raw | wc -c
