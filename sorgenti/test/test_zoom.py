#!/usr/bin/env python3
"""Prova l'ingrandimento a due dita: Foto (pizzico, spostamento, doppio tocco, immagine grande) e pagine dei PDF.
Stessi strumenti e argomenti di test_ipadui.py."""
import os
_s = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "test_ipadui.py"), encoding="utf-8").read()
exec(compile(_s[:_s.index("p = subprocess.Popen([EXE]")], "test_ipadui.py", "exec"))
ARC = RUN+"/arc"; LIB = ARC+"/Libri"
for d in (DOC, LIB+"/Manuale.pagine"): os.makedirs(d, exist_ok=True)
def ppm(path, w, h, pix_):
    open(RUN+"/x.ppm", "wb").write(b"P6 %d %d 255\n" % (w, h) + bytes(pix_)); ff("-i", RUN+"/x.ppm", "-q:v", "1", "-pix_fmt", "yuvj444p", "-frames:v", "1", path)
# quattro quadranti, un quadratino nero nel primo, righe fitte nel quarto
def foto():
    q = {(0, 0): (220, 30, 30), (1, 0): (30, 200, 30), (0, 1): (30, 30, 220), (1, 1): (230, 230, 230)}; out = bytearray()
    for y in range(1200):
        r = bytearray(bytes(q[0, y >= 600])*800 + bytes(q[1, y >= 600])*800)
        if 260 <= y < 340: r[360*3:440*3] = bytes(80*3)
        if 700 <= y < 1100: r[900*3:1500*3] = (bytes(12) + b"\xff"*12)*75
        out += r
    return out
ppm(DOC+"/a.jpg", 1600, 1200, foto()); jpg("0xe0e000", "1600x1200", DOC+"/b.jpg")
for i, c in enumerate(("red", "green", "blue", "yellow")): jpg(c, "700x990", f"{LIB}/Manuale.pagine/{i+1:04}.jpg")
def pix(x, y): return struct.unpack_from("<I", fb(), (y*W+x)*4)[0] & 0xffffff
def vic(a, b, t=40): return all(abs((a >> s & 255) - (b >> s & 255)) < t for s in (0, 8, 16))
ROSSO, VERDE, BLU, GIALLO, NERO = 0xdc1e1e, 0x1ec81e, 0x1e1edc, 0xe0e000, 0
def due(a, b, c, d, n=8, dt=.02, after=.3, lascia=True):      # due dita da a,c a b,d; la seconda si appoggia dopo e si alza prima
    global cnt; cnt += 1; lerp = lambda u, v, i: (u[0]+(v[0]-u[0])*i//n, u[1]+(v[1]-u[1])*i//n)
    put(*a, 1, *a); time.sleep(.04)
    for i in range(n+1): put(*lerp(a, b, i), 1, *a, due=lerp(c, d, i)); time.sleep(dt)
    if lascia: put(*b, 1, *a); time.sleep(.04); put(*b, 0, *a); time.sleep(after)
def pizzico(centro, da, a, **k):                               # distanza tra le dita: da -> a, orizzontale
    x, y = centro; due((x-da//2, y), (x-a//2, y), (x+da//2, y), (x+a//2, y), **k)
def doppio(x, y): tap(x, y, .05, .08); tap(x, y, .05, .35)
def grigi():                                    # quota di grigi a meta' nel riquadro delle righe
    d = region(fb(), 640, 500, 200, 80)[1::4]; return sum(60 < c < 190 for c in d)/len(d)
def intera(): return pix(20, 100) == NERO and vic(pix(75, 50), ROSSO) and vic(pix(950, 50), VERDE) and vic(pix(75, 690), BLU)
p = subprocess.Popen([EXE], stdout=subprocess.DEVNULL, env={})
try:
    time.sleep(.8); check("avvio", p.poll() is None)
    tap(*FOTOA); foto_ = lambda i: (137+i % 4*250, 154+i//4*220); time.sleep(1); tap(*foto_(0))
    check("foto aperta intera", wait(intera, 6), [hex(pix(*q)) for q in ((20, 100), (75, 50), (950, 50), (75, 690))])
    pizzico((512, 374), 100, 200)
    check("pizzico: 2x intorno al centro", wait(lambda: vic(pix(60, 55), NERO) and vic(pix(20, 200), ROSSO) and vic(pix(900, 200), VERDE) and vic(pix(20, 600), BLU)), [hex(pix(*q)) for q in ((60, 55), (20, 200), (900, 200), (20, 600))])
    shot("z01-doppio")
    check("il lettore prepara l'immagine grande", wait(lambda: os.path.exists(RUN+"/foto.fb.z"), 3))
    drag((700, 300), (300, 300)); check("ingrandita, un dito sposta (non cambia foto)", vic(pix(200, 200), VERDE) and vic(pix(300, 600), 0xe6e6e6), (hex(pix(200, 200)), hex(pix(300, 600))))
    shot("z02-spostata")
    doppio(500, 300); check("doppio tocco: di nuovo intera", wait(intera), hex(pix(20, 100)))
    doppio(286, 205); check("doppio tocco: 2,5x nel punto toccato", wait(lambda: vic(pix(286, 205), NERO) and vic(pix(380, 205), ROSSO) and vic(pix(20, 100), ROSSO)), [hex(pix(*q)) for q in ((286, 205), (380, 205), (20, 100))])
    doppio(500, 300); wait(intera); doppio(737, 543)
    check("con l'immagine grande le righe fitte sono nitide", wait(lambda: grigi() < .25, 5), grigi())
    shot("z03-righe")
    pizzico((512, 374), 400, 60); check("chiudendo le dita torna intera", wait(intera), hex(pix(20, 100)))
    pizzico((512, 374), 100, 260, lascia=False); put(*(382, 374), 1, 462, 374); time.sleep(.2); a = region(fb(), 0, 40, 1024, 660)
    for i in range(10): put(382+i*40, 374+i*20, 1, 462, 374); time.sleep(.02)
    put(742, 554, 0, 462, 374); time.sleep(.4)
    check("alzato un dito, l'altro non sposta e non cambia foto", region(fb(), 0, 40, 1024, 660) == a and vic(pix(20, 600), BLU), hex(pix(20, 600)))
    tap(924, 740); check("Successiva: l'altra foto, intera", wait(lambda: vic(pix(512, 300), GIALLO) and pix(20, 100) == NERO, 5), (hex(pix(512, 300)), hex(pix(20, 100))))
    tap(732, 740); check("Precedente: intera, senza l'ingrandimento di prima", wait(intera, 5), hex(pix(20, 100)))
    cnt += 1                                                    # un touchd vecchio (o tap.py): 7 interi
    r = [*sens(924, 740), 1, cnt, *sens(924, 740)]
    def vecchio(dn):
        r[2] = dn
        with open(TD, "r+b") as f: f.write(struct.pack("<7i", *r, r[0]^r[1]^r[2]^r[3]^r[4]^r[5])); f.truncate()
    vecchio(1); time.sleep(.08); vecchio(0); check("tocchi da 28 byte accettati", wait(lambda: vic(pix(512, 300), GIALLO), 5), hex(pix(512, 300))); time.sleep(.2)
    tap(732, 740); wait(intera, 5)
    pizzico((512, 374), 100, 300); wait(lambda: vic(pix(20, 600), BLU)); tap(*HOME)
    check("Home da ingrandita; memoria liberata", wait(lambda: not os.path.exists(RUN+"/foto.fb.z") and not os.path.exists(RUN+"/foto.fb")))
    tap(*FOTOA); time.sleep(1); tap(*foto_(0)); check("riaperta: intera", wait(intera, 6), hex(pix(20, 100)))
    # ---- verticale: stesse cose girate
    wr(RUN+"/sensori", "300 0 16000"); time.sleep(1.5)
    g = lambda x, y: (y, 767-x)                                 # punto in verticale -> coordinate per put (schermo diritto)
    pg = lambda x, y: struct.unpack_from("<I", fb(), ((767-x)*W+y)*4)[0] & 0xffffff
    check("verticale: foto intera", wait(lambda: pg(20, 100) == NERO and vic(pg(30, 300), ROSSO), 5), (hex(pg(20, 100)), hex(pg(30, 300))))
    cx, cy = 384, 36+466
    due(g(cx-50, cy), g(cx-150, cy), g(cx+50, cy), g(cx+150, cy))
    check("verticale: il pizzico ingrandisce", wait(lambda: vic(pg(20, 100), ROSSO) and vic(pg(740, 100), VERDE)), (hex(pg(20, 100)), hex(pg(740, 100))))
    wr(RUN+"/sensori", "300 -16000 0"); time.sleep(1.5); os.remove(RUN+"/sensori")
    check("tornando diritto: intera", wait(intera, 6), hex(pix(20, 100)))
    # ---- PDF
    tap(*HOME); tap(*LIBRI); time.sleep(.4); tap(300, 128)
    check("PDF aperto: due pagine", wait(lambda: vic(pix(256, 374), 0xfe0000) and vic(pix(768, 374), 0x008000), 6), (hex(pix(256, 374)), hex(pix(768, 374))))
    pizzico((768, 374), 100, 200)
    check("pizzico sulla pagina di destra: si ingrandisce quella", wait(lambda: vic(pix(256, 374), 0x008000) and vic(pix(900, 100), 0x008000) and vic(pix(20, 374), ruolo("SURFACE_DIM"), 8)), (hex(pix(256, 374)), hex(pix(20, 374))))
    shot("z04-pdf")
    check("immagine grande della pagina", wait(lambda: os.path.exists(RUN+"/libro.fb.z"), 3))
    tap(900, 400); time.sleep(.6); check("ingrandita, un tocco non gira pagina", vic(pix(512, 374), 0x008000), hex(pix(512, 374)))
    doppio(500, 300); check("doppio tocco: di nuovo due pagine", wait(lambda: vic(pix(256, 374), 0xfe0000) and vic(pix(768, 374), 0x008000)), (hex(pix(256, 374)), hex(pix(768, 374))))
    tap(900, 400); check("poi il tocco gira pagina", wait(lambda: vic(pix(256, 374), 0x0000fe) and vic(pix(768, 374), 0xffff00), 6), (hex(pix(256, 374)), hex(pix(768, 374))))
    tap(*HOME); check("uscendo si libera tutto", wait(lambda: not os.path.exists(RUN+"/libro.fb.z") and not os.path.exists(RUN+"/libro.fb")))
    # ---- Internet: il pizzico cambia l'ingrandimento del browser, tenendo fra le dita cio' che c'era
    def cmd(): return (rd(RUN+"/web.cmd") or "").split("\n")[:-1]
    grigio = lambda v: v*0x010101; FONDO = ruolo("SURFACE_DIM")
    tap(*WEB); check("Internet aperto", wait(lambda: pix(512, 300) == grigio(200), 6), hex(pix(512, 300)))
    n = len(cmd()); pizzico((512, 374), 200, 100, lascia=False); time.sleep(.2)
    check("mentre si stringe, anteprima rimpicciolita", pix(20, 100) == FONDO and pix(512, 374) == grigio(200), (hex(pix(20, 100)), hex(pix(512, 374))))
    put(412, 374, 1, 412, 374); time.sleep(.05); put(412, 374, 0, 412, 374)
    check("lasciando: Z 50 col punto", wait(lambda: any(c.startswith("Z ") for c in cmd()[n:])) and vicino(cmd()[n:][0], "Z 50 512 338 512 338"), cmd()[n:])
    check("il browser ha ridisposto: pagina nuova", wait(lambda: pix(20, 100) == grigio(90)), hex(pix(20, 100)))
    n = len(cmd()); pizzico((512, 374), 100, 400); check("allargando quattro volte dal 50: 200 per cento", wait(lambda: len(cmd()) > n) and vicino(cmd()[n], "Z 200 512 338 512 338") and len(cmd()) == n+1, cmd()[n:])
    time.sleep(.3); n = len(cmd()); pizzico((512, 374), 300, 156); check("vicino al 100 per cento ci si ferma", wait(lambda: len(cmd()) > n) and vicino(cmd()[n], "Z 100 512 338 512 338"), cmd()[n:])
    time.sleep(.3); n = len(cmd()); pizzico((512, 374), 200, 206); time.sleep(.3); check("un movimento minimo non fa nulla", len(cmd()) == n and pix(20, 100) == grigio(90), cmd()[n:])
    tap(300, 300); time.sleep(.2); check("il tocco con un dito resta un tocco", len(cmd()) == n+1 and cmd()[n].startswith("T "), cmd()[n:])
    time.sleep(.3); n = len(cmd()); pizzico((512, 374), 60, 600); check("non oltre il 300", wait(lambda: len(cmd()) > n) and vicino(cmd()[n], "Z 300 512 338 512 338"), cmd()[n:])
    tap(*HOME); check("ancora attiva", p.poll() is None)
finally:
    p.poll() is None and p.kill()
    subprocess.run(["pkill", "-f", RUN+"/ns/foto"])
print("ERRORI:", bad); sys.exit(bad != 0)
