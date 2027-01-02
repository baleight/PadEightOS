#!/usr/bin/env python3
"""Prova i pallini dove si gira pagina (app/comune/pallini.h) in Wallpaper, Foto e Video, e il dito che passa all'immagine dopo. Stessi strumenti e argomenti di test_ipadui.py."""
import os
exec(compile(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "wall_testa.py"), encoding="utf-8").read(), "wall_testa.py", "exec"))
def riga(y, w=W):                               # i pallini di quella riga: [(quanto e' largo, colore nel mezzo)]
    d = fb(); px = lambda x: int.from_bytes(d[(y*W+x)*4:(y*W+x)*4+4], "little") & 0xffffff; x0, x1 = w//2-110, w//2+110; fondo = px(x0); r = []; x = x0
    while x < x1:
        if px(x) != fondo:
            a = x
            while x < x1 and px(x) != fondo: x += 1
            r.append((x-a, px((a+x)//2)))
        x += 1
    return r
def pieno(r, c=None): c = ruolo("ON_SURFACE") if c is None else c; return [i for i, (_, k) in enumerate(r) if k == c]
def sono(y, n, i, c=None): return wait(lambda: len(riga(y)) == n and pieno(riga(y), c) == [i], 4)
GR, IM = 712-11, 36+14+512+16+58+56+5           # le righe: sotto la griglia, e sotto l'immagine aperta
for i in range(14): fai(DOC+f"/f{i:02d}.jpg", "color=c=0x%02x80c0" % (i*17), 320, 240)
NP = (len(FILM)+11)//12; N = FILM[0][2]
avvia()
try:
    tap(*bt("Wallpaper")); wait(lambda: S() == S_WP and celle() == 12); check("i film: un pallino per pagina, pieno il primo", sono(GR, NP, 0), riga(GR)); shot("pa1-film")
    drag((800, 300), (300, 305)); check("col dito: il secondo", sono(GR, NP, 1), riga(GR)); drag((300, 300), (800, 305)); check("e indietro", sono(GR, NP, 0), riga(GR))
    film(0); check("un film: cinque pagine", sono(GR, (N+11)//12, 0), riga(GR)); tap(*bi(CEL)); check("l'immagine si apre", pronta())
    check("cinquanta immagini: nove pallini", sono(IM, 9, 0), riga(IM)); r = riga(IM); check("l'ultimo e' piccolo: ce ne sono altre", r and r[-1][0] < r[0][0], r); shot("pa2-immagine")
    drag((800, 690), (400, 692)); check("dito sotto l'immagine: quella dopo", wait(lambda: pronta() and pieno(riga(IM)) == [1], 8), riga(IM)); drag((400, 690), (800, 692)); check("e quella prima", wait(lambda: pieno(riga(IM)) == [0], 8), riga(IM))
    drag((400, 690), (800, 692)); time.sleep(.5); check("prima della prima non c'e' niente", pieno(riga(IM)) == [0]); pronta(); drag((700, 300), (400, 302)); time.sleep(.5); check("sull'immagine il dito sceglie la parte da vedere", pieno(riga(IM)) == [0])
    for i in range(6): tap(*bi(GIU)); wait(pronta, 8)
    check("in mezzo: quello pieno resta al centro, piccoli ai due lati", wait(lambda: pieno(riga(IM)) == [4], 4) and riga(IM)[0][0] < riga(IM)[1][0] and riga(IM)[-1][0] < riga(IM)[1][0], riga(IM)); shot("pa3-in-mezzo")
    tap(*BACK); time.sleep(.5); tap(*BACK); time.sleep(.5); tap(*bi(MIE)); check("le mie foto: due pagine", sono(GR, 2, 0), riga(GR)); tap(*HOME); time.sleep(.5)
    tap(*bt("Foto")); check("Foto: due pagine", sono(GR, 2, 0), riga(GR)); time.sleep(.5); shot("pa4-foto"); drag((800, 300), (300, 305)); check("Foto: la seconda", sono(GR, 2, 1), riga(GR)); drag((300, 300), (800, 305)); sono(GR, 2, 0); time.sleep(.4)
    tap(100, 120); check("la foto intera: bianchi sul nero", wait(lambda: 0xffffff in [k for _, k in riga(712-19, W)] or pix(W//2-80, 712-19) == 0xffffff, 5), [hex(pix(x, 693)) for x in range(W//2-90, W//2+90, 10)]); shot("pa5-foto-intera"); tap(*HOME); time.sleep(.4)
    for i in range(3, 14): os.unlink(DOC+f"/f{i:02d}.jpg")
    tap(*bt("Foto")); time.sleep(1); check("una pagina sola: niente pallini", riga(GR) == [], riga(GR)); check("in piedi", alive())
finally: p.kill(); p.wait(); sito.kill()
print("ERRORI:", bad); sys.exit(bad != 0)
