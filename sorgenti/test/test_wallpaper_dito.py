#!/usr/bin/env python3
"""Prova Wallpaper con le animazioni accese: la griglia segue il dito, con la pagina vicina gia' pronta; lasciandola va al suo posto, o torna indietro; in fondo
resiste; i pulsanti scorrono; un film e un'immagine entrano di lato. Stessi strumenti e argomenti di test_ipadui.py."""
import os
exec(compile(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "wall_testa.py"), encoding="utf-8").read(), "wall_testa.py", "exec"))
ENV = {**ENV, "MOTO": "3"}                      # tre volte piu' lente, per guardarci dentro
def touch(x, y):                                # il dito giu' in x, y; da dove si era appoggiato lo ricorda da se'
    global cnt, d0, u0; u0 = (x, y)
    if d0 is None: cnt += 1; d0 = (x, y)
    put(x, y, 1, *d0)
def up():
    global d0; put(*u0, 0, *d0); d0 = None
d0 = u0 = None
def zona(b, x, y, w, h): return region(b, x, y, w, h)
def diversi(a, b): return sum(a[i] != b[i] for i in range(0, len(a), 97)) / max(1, len(a)//97)
def fermo(): return wait(lambda: (lambda a: (time.sleep(.12), a == fb())[1])(fb()), 6)
avvia()
try:
    tap(*bt("Wallpaper")); wait(lambda: S() == S_WP); check("le prime si vedono", wait(piene, 8)); wait(lambda: len(scaricate(".png")) >= 24); fermo(); time.sleep(.5); prima = fb()
    # il dito a meta' strada: la pagina e' spostata di quanto si e' mosso, e accanto c'e' gia' l'altra
    touch(700, 300); time.sleep(.05)
    for x in range(690, 399, -10): touch(x, 300); time.sleep(.012)
    time.sleep(.15); a = fb(); shot("wd1-dito"); d = {q: diversi(zona(a, 60, 60, 200, 120), zona(prima, 60+q, 60, 200, 120)) for q in range(270, 301)}; q = min(d, key=d.get)
    check("la griglia segue il dito", 280 <= q <= 292 and d[q] < .05, (q, d[q])); check("accanto si vede gia' la pagina dopo", pix(1024+16-q+60, 110) != ruolo("BOX_HIGH") and pix(1024+16-q+60, 110) != ruolo("SURFACE"), hex(pix(1024+16-q+60, 110)))
    [(touch(x, 300), time.sleep(.012)) for x in range(390, 299, -10)]; up(); time.sleep(.2); m = fb(); shot("wd2-va"); check("lasciandola e' ancora in viaggio", m != a); fermo(); check("e arriva alla seconda pagina", st(SU) == "txt" and st(GIU) == "txt" and celle() == 12); shot("wd3-seconda"); seconda = fb()
    touch(500, 300); time.sleep(.05)
    for x in range(495, 439, -5): touch(x, 300); time.sleep(.05)
    time.sleep(.4); check("uno spostamento piccolo e lento", fb() != seconda); up(); fermo(); check("torna dov'era", fb()[W*60*4:W*700*4] == seconda[W*60*4:W*700*4])
    tap(*bi(GIU)); time.sleep(.15); m = fb(); shot("wd4-pulsante"); check("coi pulsanti scorre", diversi(zona(m, 0, 60, 1024, 600), zona(seconda, 0, 60, 1024, 600)) > .2 and celle() == 0); fermo(); check("terza e ultima", celle() == len(FILM)-24 and st(GIU) == "dis"); terza = fb()
    touch(800, 300); time.sleep(.05)
    for x in range(790, 199, -20): touch(x, 300); time.sleep(.012)
    time.sleep(.1); shot("wd5-fondo"); check("oltre l'ultima resiste", fb() != terza); up(); fermo(); check("e torna", celle() == len(FILM)-24 and st(GIU) == "dis")
    tap(*bi(SU)); fermo(); tap(*bi(SU)); fermo(); check("di nuovo la prima, senza riscaricare", st(SU) == "dis" and diversi(zona(fb(), 0, 60, 1024, 600), zona(prima, 0, 60, 1024, 600)) < .01 and len(chieste()) == len(FILM), len(chieste()))
    tap(*bi(CEL), .03, .1); m = fb(); shot("wd6-film"); fermo(); wait(piene, 8); check("un film entra di lato", diversi(zona(m, 0, 60, 1024, 600), zona(fb(), 0, 60, 1024, 600)) > .2); tap(*bi(CEL+3)); time.sleep(.2); shot("wd7-immagine"); check("e un'immagine si apre", pronta()); fermo()
    tap(*bi(GIU)); time.sleep(.2); shot("wd8-successiva"); check("la successiva arriva", pronta()); fermo(); tap(*BACK); time.sleep(.2); shot("wd9-indietro"); fermo(); check("indietro: la griglia", celle() == 12 and piene())
    for _ in range(12): tap(*bi(GIU), .03, .02) if st(GIU) == "txt" else None
    for x0, x1 in ((800, 200), (200, 800), (800, 200)): drag((x0, 300), (x1, 300), 5, .01)
    tap(*HOME); check("in fretta: resta in piedi, e uscendo non resta niente", wait(lambda: not vivi() and not scaricate("")) and alive()); err = rd(RUN+"/foto.log") or ""; check("nessun errore di memoria nel programma", "Sanitizer" not in err and "runtime error" not in err, err[-300:])
finally: p.kill(); p.wait(); sito.kill()
print("ERRORI:", bad); sys.exit(bad != 0)
