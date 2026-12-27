#!/usr/bin/env python3
"""Prova touchd contro il controller simulato (z2_mock.h) e catture reali.

Uso: test_touchd.py <touchd.host> <mtprobe.host>"""
import os, struct, subprocess, sys, tempfile
T, M = map(os.path.abspath, sys.argv[1:3])
D = os.path.join(os.path.dirname(os.path.abspath(__file__)), "dati")
tmp = tempfile.mkdtemp(); fw = tmp+"/fw"; out = tmp+"/touch"
open(fw, "wb").write(bytes(i*13 & 255 for i in range(47160)))
bad = 0
def check(name, ok, extra=""):
    global bad; bad += not ok; print("OK  " if ok else "ERR ", name, extra)
def run(cmd, **env):
    p = subprocess.run(cmd, env={"Z2_"+k: str(v) for k, v in env.items()}, capture_output=True, text=True, timeout=60)
    return p.returncode, p.stdout
def frames(path):
    b = open(path, "rb").read(); o = 0
    while o < len(b): n, = struct.unpack_from("<H", b, o); yield b[o+2:o+2+n]; o += n+2
def rec():
    r = struct.unpack("<7i", open(out, "rb").read()[:28]); x = 0
    for v in r: x ^= v
    assert x == 0, "xor errato"; return r
def rec2():                                     # il secondo dito (x, y, giu')
    r = struct.unpack("<11i", open(out, "rb").read()); x = 0
    for i, v in enumerate(r):
        if i != 6: x ^= v
    assert x == 0, "xor del secondo dito errato"; return r[7:10]

# 1) stessa sequenza SPI di mtprobe (quella provata sull'iPad)
f1 = D+"/un-dito.bin"
rc, o = run([M, "boot", fw, "0x1000c000", "0x3D1", "60"], FRAMES=f1, TRACE=tmp+"/m", END=100)
rc, o = run([T, fw, out], FRAMES=f1, TRACE=tmp+"/t", END=100)
spi = lambda f: [l for l in open(f).read().split("\n") if l.startswith("spi")]
a, b = spi(tmp+"/m"), spi(tmp+"/t"); n = min(len(a), len(b))
diff = next((i for i in range(n) if a[i] != b[i]), None)
check("sequenza SPI identica a mtprobe", diff is None and n > 1500, f"({n} trasferimenti)" if diff is None else f"diverge a {diff}: {a[diff]} / {b[diff]}")
pmu = [l for l in open(tmp+"/t").read().split("\n") if l.startswith("pmu")]
check("alimentazione: 3,0 V prima dell'accensione", pmu == ["pmu 271a", "pmu 153f", "pmu 5053"], pmu)

# 2) catture reali: le pressioni contate sono quelle ricavate dagli stati
fr = list(frames(f1)); st = [(f[29], f[30] in (3, 4)) for f in fr]; exp = 0; cur = None
for i, c in st:
    if c and cur is None: exp += 1; cur = i
    elif not c or i != cur: cur = None
last = [f for f in fr if f[30] in (3, 4)][-1]
r = rec()
check("cattura con un dito: pressioni", r[3] == exp and exp > 10, f"({r[3]}, attese {exp})")
check("ultima posizione a contatto", r[:2] == struct.unpack_from("<hh", last, 33), r[:2])
check("dito rilasciato alla fine", r[2] == 0)
rc, o = run([T, fw, out], FRAMES=D+"/molte-dita.bin"); r = rec()
check("cattura con 10 dita: nessun errore", rc == 0 and r[2] == 0, f"({r[3]} pressioni)")

# 3) frame costruiti
def frame(*fing):
    body = bytes([0x44, 1, 24, 0]) + bytes(12) + bytes([len(fing), 28]) + bytes(6)
    for i, s, x, y in fing: body += bytes([i, s, 0, 0]) + struct.pack("<hh", x, y) + bytes(20)
    body += b"\0\0"; h = bytes([0xEA, 1, len(body) & 255, len(body) >> 8]); return h + bytes([-sum(h) & 255]) + body
def play(*fs, **env):
    open(tmp+"/f", "wb").write(b"".join(struct.pack("<H", len(f))+f for f in fs)); 
    return run([T, fw, out], FRAMES=tmp+"/f", **{"END": 100, **env})
play(frame((1, 2, 50, 60))); check("dito solo vicino (stato 2): non e' una pressione", open(out, "rb").read() == b"")
play(frame((1, 3, 50, 60)), frame((1, 4, 70, 80))); check("contatto", rec()[:6] == (70, 80, 1, 1, 50, 60), rec())
play(frame((1, 4, 50, 60)), frame((1, 7, 900, 900))); check("rilascio immediato, posizione conservata", rec()[:4] == (50, 60, 0, 1), rec())
play(frame((1, 4, 5, 6)), frame((2, 4, 900, 900), (1, 4, 7, 8))); check("secondo dito: il cursore resta sul primo", rec()[:4] == (7, 8, 1, 1), rec())
play(frame((1, 4, 5, 6), (2, 4, 9, 9)), frame((1, 7, 5, 6), (2, 4, 9, 9)), frame((2, 4, 9, 9)))
check("alzo il primo di due: nessun tap fantasma", rec()[2:4] == (0, 1), rec())
play(frame((1, 4, 5, 6)), END=3000); check("rilascio perso: sbloccato dopo 1 s", rec()[2] == 0, rec())
play(frame((1, 4, 5, 6), (2, 4, 90, 91))); check("due dita insieme: primo e secondo", rec()[:3] == (5, 6, 1) and rec2() == (90, 91, 1), (rec(), rec2()))
play(frame((1, 4, 5, 6)), frame((2, 3, 90, 91), (1, 4, 7, 8)), frame((3, 3, 500, 501), (2, 4, 92, 93), (1, 4, 9, 10))); check("il secondo resta lo stesso anche con un terzo", rec()[:2] == (9, 10) and rec2() == (92, 93, 1), (rec(), rec2()))
play(frame((1, 4, 5, 6), (2, 4, 90, 91)), frame((1, 4, 7, 8))); check("il secondo si alza: resta il primo", rec()[:3] == (7, 8, 1) and rec2()[2] == 0, (rec(), rec2()))
play(frame((1, 4, 5, 6), (2, 4, 90, 91)), frame((2, 4, 90, 91))); check("il primo si alza: finisce anche il secondo", rec()[2] == 0 and rec2()[2] == 0, (rec(), rec2()))

# 4) guasti: deve uscire (init lo rilancia) oppure resistere
for f, want, msg in (("fw", 2, "firmware rifiutato"), ("boot", 2, "non risponde"), ("i2c", 2, "non affidabile"),
                     ("dead", 3, "non risponde piu'"), ("corrupt", 3, "a vuoto"), ("atn", 3, "a vuoto"),
                     ("noise", 0, "primo frame"), ("bigcal", 0, "calibrazione 4096")):
    rc, o = run([T, fw, out], FRAMES=f1, FAULT=f, TRACE=tmp+"/x"); check("guasto "+f, rc == want and msg in o, f"(rc={rc})")
    if f == "i2c": check("  nessuna scrittura al PMU", "pmu" not in open(tmp+"/x").read())
rc, o = run([T, fw, out], FRAMES=f1, END=3600_000); check("un'ora a riposo: resta attivo", rc == 0)
rc, o = run([T, "/non/esiste", out]); check("firmware assente", rc == 1)
sys.exit(bad != 0)
