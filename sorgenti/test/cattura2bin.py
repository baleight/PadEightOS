#!/usr/bin/env python3
"""Converte un log di `mtprobe boot` (righe FRAME) nel formato di Z2_FRAMES.
I byte oltre quelli registrati nel log vengono messi a zero."""
import re, struct, sys
out = b""
for l, d in re.findall(r"FRAME \d+ seq=\d+ len=(\d+) data=([0-9a-f]+)", open(sys.argv[1], errors="replace").read()):
    n = int(l) + 5; b = bytes.fromhex(d[:len(d)//2*2])[:n]
    if len(b) >= min(n, 48): out += struct.pack("<H", n) + b.ljust(n, b"\0")
open(sys.argv[2], "wb").write(out)
