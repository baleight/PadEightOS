#!/usr/bin/env python3
"""Prova l'app Tema Gleam: accesa veste tutto il sistema (colori, icone, sfondo, vetro), spenta o tolta rimette tutto com'era, e la scelta resta dopo il
riavvio. Gli sfondi li prepara il programma vero (gleam/sfondo.c), coi controlli di gcc. Stessi strumenti e argomenti di test_ipadui.py."""
import os
_s = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "test_ipadui.py"), encoding="utf-8").read()
exec(compile(_s[:_s.index("p = subprocess.Popen([EXE]")], "test_ipadui.py", "exec"))
QUI = os.path.dirname(os.path.abspath(__file__)); RAD = os.path.realpath(os.environ.get("APP") or QUI+"/../app")+"/.."; GD = D+"/app/gleam"; GIORNO = 20814*86400
r = subprocess.run(["gcc", "-g", "-O1", "-w", "-fsanitize=address,undefined", "-o", GD+"/sfondo", RAD+"/gleam/sfondo.c", "-ljpeg", "-lm"], capture_output=True, text=True); check("sfondo si compila", r.returncode == 0, r.stderr[-400:])
for f in os.listdir(RAD+"/gleam"):
    if f.endswith((".jpg", ".raw")): shutil.copy(RAD+"/gleam/"+f, GD+"/")
os.environ["ASAN_OPTIONS"] = "detect_leaks=0"
r = subprocess.run([sys.executable, "-I", RAD+"/gleam/tinte_gleam.py", QUI+"/../desktop"], capture_output=True, text=True); check("nessun contrasto sotto 4,5 (scritte) e 3 (simboli)", r.returncode == 0, r.stderr); check("gleam_dati.h e' aggiornato", r.stdout == open(RAD+"/app/gleam/gleam_dati.h", encoding="utf-8").read())
_g = [int(x, 16) for x in re.findall(r"0x([0-9a-f]{6})", r.stdout[r.stdout.index("gl_ruoli"):r.stdout.index("gl_icone")])]; GR = lambda a, s, n: _g[(a*2+s)*len(RUOLI)+RUOLI.index(n)]
# ---- il programma da solo: file rovinati e misure strane
def prep(w, h, f): x = subprocess.run([GD+"/sfondo", "sfondo", str(w), str(h), D+"/prova.raw", f], capture_output=True, text=True, env={"ASAN_OPTIONS": "detect_leaks=0"}); return x.returncode, x.stderr[-300:]
b = open(GD+"/gleam-scuro.jpg", "rb").read(); import random; random.seed(3); male = []
for k in range(24):
    c = bytearray(b[:random.randrange(len(b))] if k % 3 == 0 else b); [c.__setitem__(random.randrange(len(c)), random.randrange(256)) for _ in range(k)] if len(c) else 0; open(D+"/rotto.jpg", "wb").write(c)
    e = prep(200, 100, D+"/rotto.jpg"); male += [e] if e[0] not in (0, 1) or "runtime error" in e[1] or "Sanitizer" in e[1] else []
check("24 immagini rovinate: mai un errore di memoria", not male, male[:2]); check("misure sbagliate: no", all(prep(w, h, GD+"/gleam-scuro.jpg")[0] == 1 for w, h in ((0, 5), (5, -1), (5000, 5))))
lum = lambda c: sum(k*((v/12.92) if v <= .04045 else ((v+.055)/1.055)**2.4) for k, v in zip((.2126, .7152, .0722), ((c >> s & 255)/255 for s in (16, 8, 0))))
for n, chiaro in (("chiaro", 1), ("scuro", 0), ("aurora", 0), ("patagonia", 0)):
    for w, h in ((1024, 768), (768, 1024)):
        prep(w, h, f"{GD}/gleam-{n}.jpg"); d = open(D+"/prova.raw", "rb").read(); px_ = struct.unpack(f"<{w*h}I", d[:-4])[::97]; testo = lum(0x121622 if chiaro else 0xffffff); k = sorted((max(testo, l)+.05)/(min(testo, l)+.05) for l in map(lum, px_))
        check(f"{n} {w}x{h}: si legge quello che c'e' scritto sopra", len(d) == w*h*4+4 and d[-4] == chiaro and k[len(k)//40] >= 4.3, (len(d), d[-4], k[len(k)//40]))
# ---- l'app
def pix(x, y): return struct.unpack_from("<I", fb(), (y*W+x)*4)[0] & 0xffffff
def vic(a, b, t=12): return all(abs((a >> s & 255)-(b >> s & 255)) <= t for s in (0, 8, 16))
G = NB["B_APP"]+800; ON, VETRO, ICONE, MODO, COL, SF = G+1, G+2, G+3, G+4, G+7, G+14
def avvia(ora=GIORNO+12*3600):
    global p; p = subprocess.Popen([EXE], stdout=subprocess.DEVNULL, env={"ADESSO": str(ora), "ASAN_OPTIONS": "detect_leaks=0"}); time.sleep(1)
def ferma(): p.kill(); p.wait()
def alive(): return p.poll() is None
def gleam(): tap(*HOME); tap(*CA["gleam"]); return wait(lambda: schermo() == "176")
def fondo(): return pix(4, 600)
sfo = lambda: rd(DOC+"/.sfondo")
os.makedirs(DOC, exist_ok=True); subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "color=0x2080c0:s=1200x900", "-frames:v", "1", DOC+"/mare.jpg"])
avvia(); home = region(fb(), 0, 100, 1024, 560); shot("g01-home"); check("si apre dalla Home", gleam()); time.sleep(1.6); shot("g02-spento"); check("spento: i colori sono quelli di sempre", fondo() == ruolo("SURFACE"), hex(fondo()))
check("le miniature ci sono", len({pix(32+148*i+74, 450) for i in range(3)}) == 3 and pix(106, 440) != ruolo("BOX_HIGH"))
tap(*bi(ON)); check("acceso: il fondo e' quello di Gleam", wait(lambda: fondo() == GR(0, 0, "SURFACE")), (hex(fondo()), hex(GR(0, 0, "SURFACE")))); check("la scelta e' nei Documenti", (rd(DOC+"/.gleam") or "").startswith("1 0 0 1 1\n"), rd(DOC+"/.gleam")); check("e lo sfondo e' quello chiaro", wait(lambda: sfo() == GD+"/gleam-chiaro.jpg"), sfo()); time.sleep(.6); shot("g03-acceso")
tap(*HOME); check("la Home ha lo sfondo", wait(lambda: pix(3, 700) != GR(0, 0, "SURFACE") and region(fb(), 0, 100, 1024, 560) != home)); time.sleep(.5); shot("g04-home-chiara")
x, y = CA["orol"]; check("l'icona dell'orologio e' quella di GleamOS: nera, col quadrante bianco", vic(pix(x-41, y), 0x2f2f2f, 40) and min(pix(x-18, y-10) >> 16, pix(x-18, y-10) & 255) > 225, (hex(pix(x-41, y)), hex(pix(x-18, y-10))))
x, y = CA["agenda"]; rosso = lambda: sum(1 for i in range(-36, 36) for j in range(-30, -12) if (pix(x+i, y+j) >> 16) > 200 and (pix(x+i, y+j) & 255) < 90); check("l'Agenda ha il giorno di oggi, in rosso", rosso() > 20, rosso())
x, y = CA["meteo"]; check("chi non c'e' in GleamOS sta sulla sua piastra bianca", pix(x-34, y) & 0xf0f0f0 == 0xf0f0f0, hex(pix(x-34, y))); tap(*CA["note"]); check("anche le altre app", fondo() == GR(0, 0, "SURFACE") or pix(4, 300) == GR(0, 0, "SURFACE"), hex(pix(4, 300))); shot("g05-note"); tap(*HOME); tap(300, 10); time.sleep(.3); shot("g06-centro"); tap(100, 700)
gleam(); tap(*bi(MODO+1)); check("scuro: tutto diventa scuro", wait(lambda: fondo() == GR(0, 1, "SURFACE")), hex(fondo())); check("e lo sfondo lo segue", wait(lambda: sfo() == GD+"/gleam-scuro.jpg"), sfo()); time.sleep(.6); shot("g07-scuro")
for i in range(7): tap(*bi(COL+i), .03, .1); check(f"accento {i}", (rd(DOC+"/.gleam") or "").split()[1] == str(i) and pix(32+84*i+42, 298) == GR(i, 1, "PRIMARY"), (rd(DOC+"/.gleam"), hex(pix(32+84*i+42, 298)), hex(GR(i, 1, "PRIMARY"))))
tap(*bi(COL+2)); tap(*HOME); time.sleep(1.2); shot("g08-home-scura"); tap(300, 10); time.sleep(.3); shot("g09-centro"); tap(100, 700); gleam(); tap(*bi(SF+1)); check("Aurora", wait(lambda: sfo() == GD+"/gleam-aurora.jpg")); tap(*HOME); time.sleep(1.2); shot("g10-aurora"); a = region(fb(), 700, 40, 300, 60)
tap(300, 10); time.sleep(.3); tap(*bi("B_CCLOCK")); time.sleep(.5); check("il blocco ha lo sfondo, e la barra di vetro", pix(3, 700) not in (GR(2, 1, "SURFACE"), 0) and pix(700, 662) != GR(2, 1, "BOX_HIGH"), hex(pix(700, 662))); shot("g10b-blocco"); sblocca(); time.sleep(.3)
gleam(); tap(*bi(VETRO)); tap(*HOME); time.sleep(.3); check("senza vetro, Cerca e' un pulsante normale", region(fb(), 700, 40, 300, 60) != a); gleam(); tap(*bi(VETRO)); tap(*bi(ICONE)); tap(*HOME); time.sleep(.3); shot("g11-icone-tenui"); gleam(); tap(*bi(ICONE)); tap(*bi(SF+2)); tap(*HOME); time.sleep(1.2); shot("g12-patagonia")
wr(RUN+"/sensori", "300 0 16000"); time.sleep(2); shot("g13-verticale"); u = CASE.index("gleam"); check("in verticale lo sfondo si rifa'", wait(lambda: os.path.getsize(RUN+"/sfondo.raw") == W*H*4+4)); x, y = cella(u, len(CASE)+1, True); tap(y, 767-x); check("l'app si apre anche in verticale", wait(lambda: schermo() == "176")); time.sleep(.6); shot("g14-app-verticale"); wr(RUN+"/sensori", "300 16000 0"); time.sleep(1.5); wr(RUN+"/sensori", "300 0 0")
ferma(); avvia(); check("dopo il riavvio e' ancora cosi'", wait(lambda: sfo() == GD+"/gleam-patagonia.jpg") and gleam() and fondo() == GR(2, 1, "SURFACE"), (sfo(), hex(fondo())))
# ---- convive con Aspetto e con le foto dell'utente
tap(*HOME); tap(*CA["sys"]); time.sleep(.2); shot("g20-sistema"); tap(*bi("B_LOOK")); time.sleep(.2); shot("g21-aspetto"); tap(*bi(NB["B_LKHUE"]+3)); check("un colore scelto in Aspetto toglie il tema", wait(lambda: fondo() == ruolo("SURFACE", 1, 8)), (hex(fondo()), hex(ruolo("SURFACE", 1, 8)))); check("e lo sfondo: prima non ce n'era", wait(lambda: sfo() is None), sfo()); check("si ricorda accento e sfondo", (rd(DOC+"/.gleam") or "").split() == ["0", "2", "2", "1", "1"], rd(DOC+"/.gleam"))
ferma(); wr(DOC+"/.sfondo", DOC+"/mare.jpg"); avvia(); gleam(); tap(*bi(ON)); check("con una foto dell'utente: la mette da parte", wait(lambda: sfo() == GD+"/gleam-patagonia.jpg") and rd(DOC+"/.gleam").split("\n")[1] == DOC+"/mare.jpg", rd(DOC+"/.gleam")); tap(*bi(SF+3)); check("Il mio: torna la foto, col tema acceso", wait(lambda: sfo() == DOC+"/mare.jpg") and fondo() == GR(2, 1, "SURFACE"), sfo()); time.sleep(.3); shot("g22-il-mio")
tap(*bi(SF)); wait(lambda: "gleam-" in sfo()); tap(*bi(ON)); check("spento: torna la foto", wait(lambda: sfo() == DOC+"/mare.jpg"), sfo()); tap(*bi(ON)); wait(lambda: "gleam-" in sfo()); check("un altro giro non perde la foto", rd(DOC+"/.gleam").split("\n")[1] == DOC+"/mare.jpg")
tap(*bi(MODO+2)); check("automatico, di giorno: chiaro", wait(lambda: sfo() == GD+"/gleam-chiaro.jpg") and fondo() == GR(2, 0, "SURFACE")); ferma(); avvia(GIORNO+22*3600); check("di sera: scuro, sfondo compreso", wait(lambda: sfo() == GD+"/gleam-scuro.jpg", 5), sfo())
# ---- aggiornata, e poi tolta
gleam(); os.utime(GD+"/gleam.mod"); os.utime(D+"/app"); time.sleep(2.5); check("aggiornando l'app il tema resta", alive() and sfo() == GD+"/gleam-scuro.jpg" and rd(DOC+"/.gleam")[0] == "1", (sfo(), rd(DOC+"/.gleam"))); tap(*HOME); time.sleep(.3); shot("g23-aggiornata")
os.rename(GD, D+"/via"); check("tolta l'app: torna la foto di prima", wait(lambda: sfo() == DOC+"/mare.jpg", 6), sfo()); time.sleep(.6); check("e il sistema e' in piedi, coi suoi colori", alive()); tap(*CA["note"]); time.sleep(.2); check("quelli scelti in Aspetto", pix(4, 300) == ruolo("SURFACE", 1, 8), (hex(pix(4, 300)))); shot("g24-tolta")
open(DOC+"/.gleam", "wb").write(os.urandom(300)); os.rename(D+"/via", GD); os.utime(D+"/app"); time.sleep(2.5); check("con le scelte rovinate non succede niente", alive()); open(DOC+"/.gleam", "w").write("1 99 -4 7 7\n"+"/x"*400); ferma(); avvia(); check("ne' coi numeri sbagliati", alive() and gleam()); time.sleep(.5); check("e resta in piedi", alive()); ferma()
print("ERRORI:", bad); sys.exit(bad != 0)
