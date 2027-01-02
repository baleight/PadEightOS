#!/usr/bin/env python3
"""Prova l'aspetto di Gleam (desktop/gleam.h): colori, icone, sfondi e vetro in tutto il sistema; la foto dell'utente; il passaggio dall'app Tema Gleam 1.0 e il
ritorno. Gli sfondi li prepara il programma vero (gleam/sfondo.c), coi controlli di gcc. Stessi strumenti e argomenti di test_ipadui.py."""
import os
_s = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "test_ipadui.py"), encoding="utf-8").read()
exec(compile(_s[:_s.index("p = subprocess.Popen([EXE]")], "test_ipadui.py", "exec"))
QUI = os.path.dirname(os.path.abspath(__file__)); SG = QUI+"/../gleam"; GD = D+"/gleam"; GIORNO = 20814*86400; os.makedirs(GD, exist_ok=True)
r = subprocess.run(["gcc", "-g", "-O1", "-w", "-fsanitize=address,undefined", "-o", GD+"/sfondo", SG+"/sfondo.c", "-ljpeg", "-lm"], capture_output=True, text=True); check("sfondo si compila", r.returncode == 0, r.stderr[-400:])
for f in os.listdir(SG):
    if f.endswith((".jpg", ".raw")): shutil.copy(SG+"/"+f, GD+"/")
# ---- il programma da solo: file rovinati e misure strane
def prep(w, h, f): x = subprocess.run([GD+"/sfondo", "sfondo", str(w), str(h), D+"/prova.raw", f], capture_output=True, text=True, env={"ASAN_OPTIONS": "detect_leaks=0"}); return x.returncode, x.stderr[-300:]
b = open(GD+"/scuro.jpg", "rb").read(); import random; random.seed(3); male = []
for k in range(24):
    c = bytearray(b[:random.randrange(len(b))] if k % 3 == 0 else b); [c.__setitem__(random.randrange(len(c)), random.randrange(256)) for _ in range(k)] if len(c) else 0; open(D+"/rotto.jpg", "wb").write(c)
    e = prep(200, 100, D+"/rotto.jpg"); male += [e] if e[0] not in (0, 1) or "runtime error" in e[1] or "Sanitizer" in e[1] else []
check("24 immagini rovinate: mai un errore di memoria", not male, male[:2]); check("misure sbagliate: no", all(prep(w, h, GD+"/scuro.jpg")[0] == 1 for w, h in ((0, 5), (5, -1), (5000, 5))))
lum = lambda c: sum(k*((v/12.92) if v <= .04045 else ((v+.055)/1.055)**2.4) for k, v in zip((.2126, .7152, .0722), ((c >> s & 255)/255 for s in (16, 8, 0))))
for n, chiaro in (("chiaro", 1), ("scuro", 0), ("aurora", 0), ("patagonia", 0)):
    for w, h in ((1024, 768), (768, 1024)):
        prep(w, h, f"{GD}/{n}.jpg"); d = open(D+"/prova.raw", "rb").read(); px_ = struct.unpack(f"<{w*h}I", d[:-4])[::97]; testo = lum(0x121622 if chiaro else 0xffffff); k = sorted((max(testo, l)+.05)/(min(testo, l)+.05) for l in map(lum, px_))
        check(f"{n} {w}x{h}: si legge quello che c'e' scritto sopra", len(d) == w*h*4+4 and d[-4] == chiaro and k[len(k)//40] >= 4.3, (len(d), d[-4], k[len(k)//40]))
check("gli sfondi, tutti insieme, stanno sotto i 300 KB", sum(os.path.getsize(f"{GD}/{n}.jpg") for n in ("chiaro", "scuro", "aurora", "patagonia")) < 300000)
# ---- il sistema
def pix(x, y): return struct.unpack_from("<I", fb(), (y*W+x)*4)[0] & 0xffffff
def vic(a, b, t=12): return all(abs((a >> s & 255)-(b >> s & 255)) <= t for s in (0, 8, 16))
VETRO, MODO, COL, SF = NB["B_LKICON"], NB["B_LKMODE"], NB["B_LKHUE"], NB["B_ROW"]+600
def avvia(ora=GIORNO+12*3600):
    global p; p = subprocess.Popen([EXE], stdout=subprocess.DEVNULL, env={"ADESSO": str(ora), "ASAN_OPTIONS": "detect_leaks=0"}); time.sleep(1)
def ferma(): p.kill(); p.wait()
def alive(): return p.poll() is None
def aspetto_(): tap(*HOME); tap(*CA["sys"]); tap(*bi("B_LOOK")); return wait(lambda: schermo() == "LOOK")
def fondo(): return pix(4, 600)                 # con una schermata aperta
mia = lambda: rd(DOC+"/.sfondo"); scelte = lambda: (rd(DOC+"/.gleam") or "").split("\n")
def quale():                                    # che sfondo ha preparato: si confronta con quello che farebbe il programma
    r = open(RUN+"/sfondo.raw", "rb").read() if os.path.exists(RUN+"/sfondo.raw") else b""
    for n in ("chiaro", "scuro", "aurora", "patagonia"):
        if n not in PRONTI: prep(1024, 768, f"{GD}/{n}.jpg"); PRONTI[n] = open(D+"/prova.raw", "rb").read()
        if r == PRONTI[n]: return n
    return len(r)
PRONTI = {}
os.makedirs(DOC, exist_ok=True); subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "color=0x2080c0:s=1200x900", "-frames:v", "1", DOC+"/mare.jpg"])
avvia(); check("la prima volta c'e' gia' Gleam, chiaro", wait(lambda: quale() == "chiaro", 6), quale()); time.sleep(.5); shot("g01-home-chiara"); check("sullo schermo", pix(3, 700) == struct.unpack_from("<I", PRONTI["chiaro"], (700*1024+3)*4)[0], hex(pix(3, 700)))
x, y = CA["orol"]; check("l'icona dell'orologio e' quella di GleamOS: nera, col quadrante bianco", vic(pix(x-41, y), 0x2f2f2f, 40) and min(pix(x-18, y-10) >> 16, pix(x-18, y-10) & 255) > 225, (hex(pix(x-41, y)), hex(pix(x-18, y-10))))
x, y = CA["agenda"]; rosso = lambda: sum(1 for i in range(-36, 36) for j in range(-30, -12) if (pix(x+i, y+j) >> 16) > 200 and (pix(x+i, y+j) & 255) < 90); check("l'Agenda ha il giorno di oggi, in rosso", rosso() > 20, rosso())
x, y = CA["meteo"]; check("chi non c'e' in GleamOS sta sulla sua piastra bianca", pix(x-34, y) & 0xf0f0f0 == 0xf0f0f0, hex(pix(x-34, y))); tap(*CA["note"]); time.sleep(.2); check("le app hanno i suoi colori", pix(4, 300) == ruolo("SURFACE") == 0xf2f5fa, hex(pix(4, 300))); shot("g02-note"); tap(*HOME); tap(300, 10); time.sleep(.3); shot("g03-centro"); tap(100, 700)
check("Aspetto si apre da Sistema", aspetto_()); check("le miniature arrivano", wait(lambda: len({pix(32+148*i+74, 420) for i in range(3)}) == 3 and pix(106, 440) != ruolo("BOX_HIGH"), 8)); time.sleep(.3); shot("g04-aspetto")
tap(*bi(MODO+1)); check("scuro: tutto diventa scuro", wait(lambda: fondo() == ruolo("SURFACE", 1)), hex(fondo())); check("e lo sfondo lo segue", wait(lambda: quale() == "scuro", 6), quale()); time.sleep(.3); shot("g05-aspetto-scuro")
for i in range(7): tap(*bi(COL+i), .03, .15); check(f"accento {i}", scelte()[0].split()[1] == str(i) and pix(32+84*i+42, 276) == ruolo("PRIMARY", 1, i), (scelte(), hex(pix(32+84*i+42, 276)), hex(ruolo("PRIMARY", 1, i))))
tap(*bi(COL+2)); tap(*HOME); time.sleep(1); shot("g06-home-scura"); tap(300, 10); time.sleep(.3); shot("g07-centro"); tap(100, 700); aspetto_(); tap(*bi(SF+1)); check("Aurora", wait(lambda: quale() == "aurora", 6), quale()); tap(*HOME); time.sleep(.8); shot("g08-aurora"); a = region(fb(), 700, 40, 300, 60)
tap(300, 10); time.sleep(.3); tap(*bi("B_CCLOCK")); time.sleep(.5); check("il blocco ha lo sfondo, e la barra di vetro", pix(3, 700) not in (ruolo("SURFACE", 1, 2), 0) and pix(700, 662) != ruolo("BOX_HIGH", 1, 2), hex(pix(700, 662))); shot("g09-blocco"); sblocca(); time.sleep(.3)
aspetto_(); tap(*bi(VETRO)); tap(*HOME); time.sleep(.3); check("senza vetro, Cerca e' un pulsante normale", region(fb(), 700, 40, 300, 60) != a); aspetto_(); tap(*bi(VETRO)); tap(*bi(SF+2)); check("Patagonia", wait(lambda: quale() == "patagonia", 6), quale()); tap(*HOME); time.sleep(.8); shot("g10-patagonia")
wr(RUN+"/sensori", "300 0 16000"); time.sleep(2); shot("g11-verticale"); check("in verticale lo sfondo si rifa'", wait(lambda: struct.unpack_from("<I", fb(), (767*W+3)*4)[0] & 0xffffff not in (0, ruolo("SURFACE", 1, 2)))); x, y = cella(CASE.index("sys"), len(CASE)+1, True); tap(y, 767-x); x, y = bi("B_LOOK"); tap(y, 767-x); check("e Aspetto si apre anche in verticale", wait(lambda: schermo() == "LOOK")); time.sleep(.6); shot("g12-aspetto-verticale"); wr(RUN+"/sensori", "300 16000 0"); time.sleep(1.5); wr(RUN+"/sensori", "300 0 0")
ferma(); os.remove(RUN+"/sfondo.raw"); avvia(); check("dopo il riavvio e' ancora cosi'", wait(lambda: quale() == "patagonia", 6) and aspetto_() and fondo() == ruolo("SURFACE", 1), (quale(), hex(fondo())))
# ---- la foto dell'utente
x, y = bi(SF+3); tap(x, y); check("senza una foto non si puo' scegliere", scelte()[0].split()[2] == "2", scelte()); time.sleep(.2); shot("g20-nessuna-foto")
ferma(); wr(DOC+"/.sfondo", DOC+"/mare.jpg"); os.remove(DOC+"/.gleam"); avvia(); mare = lambda: isinstance(quale(), int) and quale() == W*H*4 and vic(pix(3, 700) if schermo() == "HOME" else 0x1d7cb7, 0x1d7cb7, 20)
check("chi aveva gia' una foto, e mai Gleam, tiene la sua", wait(mare, 6), (quale(), hex(pix(3, 700)))); aspetto_(); time.sleep(.2); shot("g21-mia-foto"); tap(*bi(SF)); check("scegliendo Gleam la foto resta da parte", wait(lambda: quale() == "scuro", 6) and mia() == DOC+"/mare.jpg" and scelte() == ["1 0 0 1 1", DOC+"/mare.jpg"], (quale(), mia(), scelte()))
tap(*bi(SF+3)); check("e si riprende", wait(mare, 6) and scelte()[0].split()[2] == "3", (quale(), scelte())); tap(*bi("B_LKPHOTO")); check("togliendola torna Gleam", wait(lambda: quale() == "scuro", 6) and mia() is None and scelte() == ["1 0 0 1 1", ""], (quale(), mia(), scelte()))
tap(*bi(MODO+2)); check("automatico, di giorno: chiaro", wait(lambda: quale() == "chiaro", 6) and fondo() == ruolo("SURFACE")); ferma(); avvia(GIORNO+22*3600); check("di sera: scuro, sfondo compreso", wait(lambda: quale() == "scuro", 6), quale())
aspetto_(); tap(*bi("B_LKRESET")); check("l'aspetto iniziale", wait(lambda: quale() == "chiaro", 6) and scelte()[0] == "1 0 0 1 1" and fondo() == ruolo("SURFACE"), (quale(), scelte()))
# ---- chi aveva l'app Tema Gleam 1.0: sfondo e foto di prima erano scritti cosi'
os.makedirs(D+"/app/gleam", exist_ok=True); wr(D+"/app/gleam/app.txt", "app gleam\nnome Tema Gleam\nversione 1.0\napi 2\n"); wr(D+"/app/gleam/gleam.mod", "vecchio modulo"); wr(D+"/app/gleam/gleam-aurora.jpg", "x")
def da(sf, gl):
    ferma(); [os.remove(DOC+"/"+f) for f in (".sfondo", ".gleam") if os.path.exists(DOC+"/"+f)]; sf and wr(DOC+"/.sfondo", sf); gl and wr(DOC+"/.gleam", gl); os.path.exists(RUN+"/sfondo.raw") and os.remove(RUN+"/sfondo.raw"); avvia()
da(D+"/app/gleam/gleam-aurora.jpg", "1 4 1 0 1\n"+DOC+"/mare.jpg"); check("tema acceso con Aurora: resta Aurora, coi suoi colori", wait(lambda: quale() == "aurora", 6), quale()); aspetto_(); check("accento e vetro compresi", pix(32+84*4+42, 276) == ruolo("PRIMARY", 0, 4) and fondo() == ruolo("SURFACE", 0, 4)); check("la vecchia app non si carica, e non se ne parla", "cadut" not in str(rd(RUN+"/app.caduta")) and not ce("Va bene")); time.sleep(.2); shot("g30-dalla-1.0")
check("finche' non si cambia qualcosa i file della 1.0 sono com'erano", mia() == D+"/app/gleam/gleam-aurora.jpg" and scelte() == ["1 4 1 0 1", DOC+"/mare.jpg"], (mia(), scelte())); tap(*bi(SF+3)); check("la foto di prima c'e' ancora", wait(mare, 6), quale()); check("e le scelte si leggono anche con la 1.0", scelte() == ["1 4 3 0 1", DOC+"/mare.jpg"], scelte())
tap(*HOME); tap(*bi("B_STORE")); time.sleep(.4); check("nello store non c'e'", not any("Gleam" in b[6] for b in pulsanti())); shot("g31-store")
da(DOC+"/mare.jpg", "0 5 2 1 1\n"); check("tema spento, con una foto: resta la foto", wait(mare, 6), quale()); da(None, "0 5 2 1 1\n"); check("tema spento e nessuna foto: l'ultimo Gleam scelto", wait(lambda: quale() == "patagonia", 6), quale()); da(D+"/app/gleam/gleam-aurora.jpg", None); check("senza le scelte, col vecchio sfondo: Gleam", wait(lambda: quale() == "chiaro", 6), quale())
# ---- le app che il sistema non usa piu' se ne vanno da sole, una alla volta; ma non finche' la versione nuova e' in prova
os.makedirs(D+"/app/navigatore", exist_ok=True); wr(D+"/app/navigatore/app.txt", "app navigatore\nnome Navigatore\nversione 1.0\napi 2\n"); wr(D+"/app/navigatore/navigatore.mod", "vecchio modulo"); ferma(); wr(RUN+"/pulisci", ""); wr(RUN+"/sistema.stato", "1.8 prova\n"); _ap = rd(RUN+"/ns/app") if os.path.exists(RUN+"/ns/app") else None
wr(RUN+"/ns/app", f'#!/bin/sh\necho "$@" >>{RUN}/app.tolte\n[ "$1" = togli ] && rm -rf "{D}/app/$2"\n'); os.chmod(RUN+"/ns/app", 0o755); avvia(); tap(*HOME); time.sleep(.3); tap(*bt("AppStorEight")); time.sleep(.5); check("il Navigatore installato non si vede piu'", not ce("Navigatore") and not any("Navigatore" in b[6] for b in pulsanti())); time.sleep(2); check("finche' la versione e' in prova non si toglie niente", not os.path.exists(RUN+"/app.tolte"), rd(RUN+"/app.tolte"))
os.remove(RUN+"/sistema.stato"); check("poi si toglie, e anche Tema Gleam 1.0", wait(lambda: not os.path.exists(D+"/app/navigatore") and not os.path.exists(D+"/app/gleam"), 8), rd(RUN+"/app.tolte")); time.sleep(2); check("una volta ciascuna", sorted((rd(RUN+"/app.tolte") or "").split("\n")[:-1]) == ["togli gleam", "togli navigatore"], rd(RUN+"/app.tolte")); os.remove(RUN+"/pulisci"); os.remove(RUN+"/ns/app"); _ap and (wr(RUN+"/ns/app", _ap), os.chmod(RUN+"/ns/app", 0o755))
# ---- scelte rovinate, foto che non si apre, file del sistema mancanti
ferma(); open(DOC+"/.gleam", "wb").write(os.urandom(300)); avvia(); check("con le scelte rovinate parte lo stesso", alive() and aspetto_()); da(None, "1 99 -4 7 7\n"+"/x"*400); check("e coi numeri sbagliati", alive() and aspetto_()); time.sleep(.5); check("e resta in piedi", alive())
wr(DOC+"/rotta.jpg", "non e' una foto"); da(DOC+"/rotta.jpg", "1 0 3 1 1\n"+DOC+"/rotta.jpg"); check("una foto che non si apre: intanto Gleam", wait(lambda: quale() == "chiaro", 8), quale()); check("ma la scelta resta", mia() == DOC+"/rotta.jpg" and scelte()[0].split()[2] == "3")
ferma(); os.rename(GD, D+"/via"); avvia(); time.sleep(1); check("senza i suoi file il sistema va lo stesso", alive() and pix(3, 700) == ruolo("SURFACE")); shot("g32-senza-file"); tap(*CA["note"]); check("e le app si aprono", wait(lambda: schermo() == "NOTES")); ferma()
print("ERRORI:", bad); sys.exit(bad != 0)
