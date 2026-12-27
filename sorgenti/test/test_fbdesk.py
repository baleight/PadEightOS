#!/usr/bin/env python3
"""Prova fbdesk su PC con framebuffer e touch.dat simulati.

Uso: test_fbdesk.py <fbdesk.host> <fake.fb> <fake.touch> [out.png]
(fbdesk.host = fbdesk.c compilato -m32 con -DFBDEV/-DTOUCHDAT sui due file)
"""
import os, struct, subprocess, sys, time, zlib
EXE, FB, TD = sys.argv[1:4]
W, H = 1024, 768
if os.access("/dev/tty0", os.W_OK):
    sys.exit("rifiuto: /dev/tty0 scrivibile, fbdesk cambierebbe modo alla console")
open(FB, "wb").write(bytes(W * H * 4))
open(TD, "wb").close()

def sens(x, y):                       # schermo -> sensore (inversa della calibrazione)
    return ((H-1-y) * 14744 + H//2) // (H-1), ((W-1-x) * 19660 + W//2) // (W-1)
cnt = 0
def put(x, y, dn, x0, y0):
    with open(TD, "r+b") as f:
        r = [*sens(x, y), dn, cnt, *sens(x0, y0)]
        f.write(struct.pack("<7i", *r, r[0]^r[1]^r[2]^r[3]^r[4]^r[5]))
def tap(x, y, hold=.09):
    global cnt; cnt += 1
    put(x, y, 1, x, y); time.sleep(hold); put(x, y, 0, x, y); time.sleep(.8)
def drag(a, b):
    global cnt; cnt += 1
    for i in range(11):
        put(a[0]+(b[0]-a[0])*i//10, a[1]+(b[1]-a[1])*i//10, 1, *a); time.sleep(.02)
    put(*b, 0, *a); time.sleep(.8)
def fb(): return open(FB, "rb").read()
def pix(d, x, y): return struct.unpack_from("<I", d, (y*W+x)*4)[0] & 0xffffff
def active():                         # pulsante con cornice bianca
    d = fb(); return [i for i in range(6) if pix(d, 252+i*90-4, 720) == 0xffffff]
bad = 0
def check(name, got, want):
    global bad; ok = got == want; bad += not ok
    print("OK  " if ok else "ERR ", name, "" if ok else f"-> {got}, atteso {want}")

p = subprocess.Popen([EXE], stdout=subprocess.DEVNULL)
try:
    time.sleep(1); check("avvio: auto attivo", active(), [5])
    for i, n in ((2, "mt"), (0, "sh"), (4, "sys"), (1, "fb"), (3, "net"), (5, "auto")):
        tap(280+i*90, 726); check("tap su "+n, active(), [i])
    tap(300, 250); check("tap sul terminale = comando successivo", active(), [0])
    tap(700, 600); check("tap sullo sfondo: nessun effetto", active(), [0])
    drag((460, 726), (460, 400)); check("trascinamento dal dock: nessun click", active(), [0])
    # tap interamente concluso mentre fbdesk e' fermo (come durante un comando lento)
    p.send_signal(19); cnt += 1; put(460, 726, 0, 460, 726); p.send_signal(18); time.sleep(.8)
    check("tap durante un blocco: non perso", active(), [2])
    for c in ((0, 0), (1023, 0), (0, 767), (1023, 767)): tap(*c)
    check("angoli: nessun crash", p.poll(), None)
    # daemon riavviato: file troncato, contatore da zero
    open(TD, "wb").close(); time.sleep(.2); cnt = 0; tap(370, 726)
    check("tap dopo riavvio del daemon", active(), [1])
    # nessuna scia: spostato il cursore, la zona vecchia torna sfondo
    before = None
    cnt += 1; put(600, 560, 0, 0, 0); time.sleep(.8); before = fb()
    put(800, 600, 0, 0, 0); time.sleep(.1); put(600, 560, 0, 0, 0); time.sleep(.1); after = fb()
    zone = lambda d: [pix(d, x, y) for y in range(585, 640) for x in range(780, 830)]
    check("nessuna scia del cursore", zone(after) == zone(before), True)
    put(500, 600, 1, 500, 600); t = time.time()
    while pix(fb(), 495, 595) != 0xff5a5a and time.time()-t < 2: time.sleep(.002)
    print(f"     latenza cursore (PC): {(time.time()-t)*1000:.0f} ms")
    if len(sys.argv) > 4:
        d = fb(); rows = b"".join(b"\0"+b"".join(bytes((d[o+2], d[o+1], d[o])) for o in range(y*W*4, (y+1)*W*4, 4)) for y in range(H))
        ch = lambda t, b: struct.pack(">I", len(b))+t+b+struct.pack(">I", zlib.crc32(t+b))
        open(sys.argv[4], "wb").write(b"\x89PNG\r\n\x1a\n"+ch(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))+ch(b"IDAT", zlib.compress(rows))+ch(b"IEND", b""))
finally:
    p.kill()
sys.exit(bad != 0)
