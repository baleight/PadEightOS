#!/usr/bin/env python3
"""snap.py [FILE.png] - fotografa lo schermo dell'iPad (Linux, col cavo) con /bin/fbshot."""
import base64, gzip, re, socket, struct, sys, time, zlib
OUT = sys.argv[1] if len(sys.argv) > 1 else "schermo.png"
def prendi():
    s = socket.create_connection(("192.168.7.2", 23), timeout=10); s.settimeout(.5); time.sleep(.3); b = b""; fine = time.time()+60
    s.sendall(b"echo INI''ZIO; /bin/fbshot /tmp/fb.ppm >/dev/null 2>&1; /bin/busybox gzip -c /tmp/fb.ppm | /bin/busybox base64; rm -f /tmp/fb.ppm; echo FI''NE\n")
    while b"\nFINE" not in b[-300:].replace(b"\r", b"") and time.time() < fine:
        try:
            d = s.recv(1 << 18)
            if not d: break
            b += d
        except socket.timeout: pass
    s.close(); b = b.replace(b"\r", b""); return gzip.decompress(base64.b64decode(b[b.index(b"INIZIO\n")+7:b.rindex(b"\nFINE")]))
ppm = prendi(); m = re.match(rb"P6\s+(\d+)\s+(\d+)\s+255\s", ppm); w, h = int(m.group(1)), int(m.group(2)); px = ppm[m.end():]
ch = lambda t, d: struct.pack(">I", len(d))+t+d+struct.pack(">I", zlib.crc32(t+d))
open(OUT, "wb").write(b"\x89PNG\r\n\x1a\n"+ch(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0))+ch(b"IDAT", zlib.compress(b"".join(b"\0"+px[y*w*3:(y+1)*w*3] for y in range(h)), 6))+ch(b"IEND", b"")); print("PNG:", OUT, w, "x", h)
