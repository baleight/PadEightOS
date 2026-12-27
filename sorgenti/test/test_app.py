#!/usr/bin/env python3
"""Prova le app Video e Giochi, l'istantanea (Power + Home), lo sfondo con una foto, la presentazione e le righe del
blocco. Stessi strumenti e argomenti di test_ipadui.py."""
import os
_s = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "test_ipadui.py"), encoding="utf-8").read()
exec(compile(_s[:_s.index("p = subprocess.Popen([EXE]")], "test_ipadui.py", "exec"))
ARC = RUN+"/arc"
for d in (DOC, ARC+"/Video"): os.makedirs(d, exist_ok=True)
ipv(ARC+"/Video/gita.ipv", ["red"]*7+["lime"]+["red"]*67, 1)      # 75 s: la miniatura e' il fotogramma 7
ipv(DOC+"/vacanze.ipv", ["red"]*4+["blue"]+["red"]*35, 20)          # 2 s: fotogramma 4
open(DOC+"/rotto.ipv", "wb").write(b"IPV1")
BL = SYS_+"/backlight/backlight/brightness"; bri = lambda: (rd(BL) or "0").split()[0]
def pix(x, y): return struct.unpack_from("<I", fb(), (y*W+x)*4)[0] & 0xffffff
def vic(a, b, t=30): return all(abs((a >> s & 255) - (b >> s & 255)) < t for s in (0, 8, 16))
def attivo(n): return subprocess.run(["pgrep", "-f", RUN+"/ns/"+n], capture_output=True).returncode == 0
def mappa(): return region(fb(), 0, 40, 1024, 600)
def tasti(*seq):                                # maschere una dopo l'altra: 1 Home, 2 Power
    for m in seq: wr(RUN+"/tasti", str(m)); time.sleep(.18)
def avvia(): return subprocess.Popen([EXE], stdout=subprocess.DEVNULL, env={})
def alive(): return p.poll() is None
p = avvia()
try:
    time.sleep(.8); check("avvio", alive()); home = fb(); shot("a01-home")
    # ---- video
    tap(*VIDEOA); check("Video: le miniature compaiono, prese da dentro il filmato", wait(lambda: vic(pix(137, 125), 0x00ff00) and vic(pix(387, 125), 0x0000ff), 6), (hex(pix(137, 125)), hex(pix(387, 125))))
    time.sleep(.3); shot("a02-video"); elenco = mappa()
    tap(137, 125); check("tocco: parte il video dell'archivio", wait(lambda: rd(RUN+"/video.arg") == ARC+"/Video/gita.ipv" and pix(500, 300) == 0x5a5a5a, 5), (rd(RUN+"/video.arg"), hex(pix(500, 300))))
    tap(*BACK); check("Indietro torna ai video", wait(lambda: not attivo("video") and mappa() == elenco, 6))
    tap(387, 125); check("video dei Documenti", wait(lambda: rd(RUN+"/video.arg") == DOC+"/vacanze.ipv", 5), rd(RUN+"/video.arg")); tap(*HOME)
    check("uscendo si chiude il lettore delle immagini", wait(lambda: not attivo("foto") and not os.path.exists(RUN+"/foto.fb")))
    # ---- giochi
    SEME = 12345; wr(RUN+"/seme", str(SEME))
    def dado():
        s = SEME
        def rnd(n):
            nonlocal s
            s ^= (s << 13) & 0xffffffff; s ^= s >> 17; s ^= (s << 5) & 0xffffffff; return s % n
        return rnd
    tap(*GIOCHI); time.sleep(.3); shot("a03-giochi"); menu = mappa()
    # memoria: stesse carte del programma, stesso seme
    rnd = dado(); carte = [i//2 for i in range(24)]
    for i in range(23, 0, -1): j = rnd(i+1); carte[i], carte[j] = carte[j], carte[i]
    tap(137, 217); time.sleep(.2); ang = lambda i: (17+i % 6*165, 44+i//6*165); cm = lambda i: (ang(i)[0]+82, ang(i)[1]+82); col = lambda i: pix(ang(i)[0]+24, ang(i)[1]+24); CHIUSA, GIRATA = ruolo("PRIMARY_BOX"), ruolo("CARD")
    check("memoria: 24 carte coperte", all(col(i) == CHIUSA for i in range(24)), [hex(col(i)) for i in range(3)])
    a = 0; b = next(j for j in range(24) if carte[j] != carte[0]); tap(*cm(a)); tap(*cm(b)); check("due carte diverse restano un momento", col(a) == GIRATA and col(b) == GIRATA, (hex(col(a)), hex(col(b))))
    shot("a04-memoria-girate"); check("poi si ricoprono", wait(lambda: col(a) == CHIUSA and col(b) == CHIUSA, 3))
    for v in range(12):
        for i in [k for k in range(24) if carte[k] == v]: tap(*cm(i), .03, .12)
        if v == 5: time.sleep(.2); shot("a05-memoria-meta")
    time.sleep(.2); shot("a06-memoria-finita"); check("tutte le coppie: si vince", all(col(i) not in (CHIUSA, GIRATA) and col(i) == col(carte.index(carte[i])) for i in range(24)), [hex(col(i)) for i in range(24)])
    tap(520, 740); check("Nuova partita ricopre tutto", wait(lambda: all(col(i) == CHIUSA for i in range(24))))
    # quindici
    tap(*BACK); check("Indietro torna ai giochi", wait(lambda: mappa() == menu)); tap(387, 217); time.sleep(.2); shot("a07-quindici")
    rnd = dado(); q = [(i+1) % 16 for i in range(16)]; vuoto = 15; ultimo = -1
    while True:
        for k in range(400):
            v = [n for n, ok in ((vuoto-1, vuoto % 4), (vuoto+1, vuoto % 4 < 3), (vuoto-4, vuoto >= 4), (vuoto+4, vuoto < 12)) if ok]; n = v[rnd(len(v))]
            if n == ultimo: continue
            ultimo = vuoto; q[vuoto] = q[n]; q[n] = 0; vuoto = n
        if q != [(i+1) % 16 for i in range(16)]: break
    cq = lambda i: pix(212+i % 4*150+12, 74+i//4*150+12); fondo = ruolo("BOX_HIGHEST"); cc_ = lambda i: (212+i % 4*150+75, 74+i//4*150+75)
    check("quindici: il posto vuoto e' quello atteso", cq(vuoto) == fondo and sum(cq(i) == fondo for i in range(16)) == 1, (vuoto, [hex(cq(i)) for i in range(16)]))
    r0, c0 = vuoto//4, vuoto % 4; lontano = r0*4+(0 if c0 >= 2 else 3)
    tap(*cc_(lontano)); check("tocco in fondo alla riga: scorrono tutte le tessere", wait(lambda: cq(lontano) == fondo and cq(vuoto) != fondo), lontano)
    altro = next(i for i in range(16) if i//4 != lontano//4 and i % 4 != lontano % 4); m = mappa(); tap(*cc_(altro)); check("una tessera fuori riga e colonna non si muove", mappa() == m)
    tap(*cc_(vuoto)); check("e si torna indietro", wait(lambda: cq(vuoto) == fondo))
    # campo minato
    tap(*BACK); tap(637, 217); time.sleep(.2); shot("a08-mine")
    rnd = dado(); mine = [0]*126; k = 0
    while k < 20:
        i = rnd(126)
        if mine[i] or (abs(i % 14) <= 1 and abs(i//14) <= 1): continue
        mine[i] = 1; k += 1
    om = lambda i: (15+i % 14*71, 54+i//14*71); cmn = lambda i: (om(i)[0]+35, om(i)[1]+35); km = lambda i: pix(om(i)[0]+8, om(i)[1]+8); COP, SCO, BAND = ruolo("PRIMARY_BOX"), ruolo("CARD"), ruolo("ERROR")
    check("mine: tutto coperto", all(km(i) == COP for i in range(126)))
    tap(*cmn(0)); check("il primo tocco apre la zona", wait(lambda: km(0) == SCO and km(1) == SCO and km(15) == SCO), (hex(km(0)), hex(km(1))))
    bomba = next(i for i in range(126) if mine[i]); palo = lambda i: pix(om(i)[0]+34, om(i)[1]+35)
    tap(750, 740); tap(*cmn(bomba)); check("Bandiere: il tocco pianta la bandiera", wait(lambda: palo(bomba) == BAND and km(bomba) == COP), hex(palo(bomba))); shot("a09-mine-bandiera")
    tap(*cmn(bomba)); check("e la toglie", wait(lambda: palo(bomba) == COP)); tap(750, 740)
    tap(*cmn(bomba), .8); check("dito fermo: bandiera, senza scoppiare", wait(lambda: palo(bomba) == BAND and km(bomba) == COP), hex(palo(bomba)))
    tap(*cmn(bomba)); check("sulla bandiera il tocco non apre", km(bomba) == COP); tap(*cmn(bomba), .8); check("tolta col dito fermo", wait(lambda: palo(bomba) == COP))
    for i in range(126):
        if not mine[i] and km(i) != SCO: tap(*cmn(i), .03, .1)
    time.sleep(.3); shot("a10-mine-vinta"); check("campo liberato", all(km(i) == SCO for i in range(126) if not mine[i]) and all(km(i) == COP for i in range(126) if mine[i]), sum(km(i) == SCO for i in range(126)))
    tap(*cmn(bomba)); check("a partita vinta le mine non scoppiano", km(bomba) == COP)
    tap(520, 740); check("nuova partita", wait(lambda: all(km(i) == COP for i in range(126)))); tap(*cmn(0)); tap(*cmn(bomba))
    check("su una mina si perde e si vedono tutte", wait(lambda: km(bomba) == ruolo("ERROR_BOX") and all(km(i) == SCO for i in range(126) if mine[i] and i != bomba)), hex(km(bomba))); shot("a11-mine-persa")
    # quattro in fila
    tap(*BACK); tap(887, 217); time.sleep(.2)
    q4 = lambda r, c: pix(127+c*110+55, 44+r*110+55); ROS, GIA = tinta(11, 1), tinta(15)
    conta = lambda col_: sum(vic(q4(r, c), col_, 8) for r in range(6) for c in range(7))
    tap(182, 400); check("quattro: la pedina cade in fondo", wait(lambda: q4(5, 0) == ROS), hex(q4(5, 0))); check("l'iPad risponde", wait(lambda: conta(GIA) == 1, 4), conta(GIA))
    for k in range(2):
        if any(q4(r, 0) == GIA for r in range(6)): break
        tap(182, 400); wait(lambda: conta(GIA) == k+2, 4)
    shot("a12-quattro"); check("l'iPad ferma la fila di tre in colonna", any(q4(r, 0) == GIA for r in range(6)), [hex(q4(r, 0)) for r in range(6)])
    for c in (1, 1, 2, 2, 4, 4, 5, 5, 6, 6, 3, 3, 0, 1, 2, 4, 5, 6):
        tap(127+c*110+55, 400); wait(lambda: conta(GIA) == conta(ROS), 2)
    time.sleep(3); shot("a13-quattro-avanti"); check("partita lunga: nessun blocco", alive() and conta(ROS)-conta(GIA) in (0, 1), (conta(ROS), conta(GIA)))
    # il tasto Home agisce al rilascio; la partita resta
    g = mappa(); tasti(1); check("Home premuto: ancora nel gioco", mappa() == g); tasti(0); check("rilasciato: Home", wait(lambda: region(fb(), 0, 100, 1024, 600) == region(home, 0, 100, 1024, 600)))
    tap(*GIOCHI); tap(887, 217); time.sleep(.2); check("la partita e' ancora li'", region(fb(), 100, 40, 820, 600) == region(g, 100, 0, 820, 600))
    # ---- scacchi: il bianco in basso
    tap(*BACK); tap(137, 531); time.sleep(.3); shot("a14-scacchi")
    cas = lambda n: (184+(ord(n[0])-97)*82+41, 46+(8-int(n[1]))*82+41)
    scacchiera = lambda: region(fb(), 184, 46, 656, 656); casella = lambda n: region(fb(), cas(n)[0]-30, cas(n)[1]-30, 60, 60)
    inizio = scacchiera(); vuota_e4 = casella("e4"); e2 = casella("e2"); meta_alta = lambda: region(fb(), 184, 46, 656, 328)
    alto = meta_alta()
    tap(*cas("e2")); check("toccando un pezzo si vedono le mosse", scacchiera() != inizio); shot("a15-scacchi-mosse"); tap(*cas("e5")); check("una mossa non permessa non si fa", scacchiera() == inizio, "")
    tap(*cas("e2")); tap(*cas("e4")); check("e2-e4: il pedone si sposta", wait(lambda: casella("e4") != vuota_e4)); check("poi risponde l'iPad", wait(lambda: meta_alta() != alto, 8)); time.sleep(.4); shot("a16-scacchi-risposta")
    for m in (("d2", "d4"), ("g1", "f3")): prima = scacchiera(); a_ = meta_alta(); tap(*cas(m[0])); tap(*cas(m[1])); time.sleep(.6); wait(lambda: meta_alta() != a_, 8)
    time.sleep(.5); shot("a17-scacchi-avanti"); check("l'interfaccia resta viva", alive())
    for _ in range(3): tap(590, 740, .05, .5)
    check("Torna indietro: si riparte dall'inizio", scacchiera() == inizio); tap(808, 740); time.sleep(.3); shot("a18-scacchi-livello")
    # ---- sudoku: stesso generatore del programma, stesso seme
    def solo(g):                                    # quante soluzioni (fino a 2)
        best = None
        for i in range(81):
            if not g[i]:
                usate = {g[j] for j in range(81) if j//9 == i//9 or j % 9 == i % 9 or (j//27 == i//27 and j % 9//3 == i % 9//3)}
                c = [d for d in range(1, 10) if d not in usate]
                if best is None or len(c) < len(best[1]): best = (i, c)
                if len(c) < 2: break
        if best is None: return 1
        n = 0
        for d in best[1]:
            g[best[0]] = d; n += solo(g); g[best[0]] = 0
            if n >= 2: break
        return n
    def sudoku(seme, indizi):
        s_ = seme
        def rnd(n):
            nonlocal s_
            s_ ^= (s_ << 13) & 0xffffffff; s_ ^= s_ >> 17; s_ ^= (s_ << 5) & 0xffffffff; return s_ % n
        def mescola(v):
            for i in range(len(v)-1, 0, -1): j = rnd(i+1); v[i], v[j] = v[j], v[i]
        tr = rnd(2); cifre = list(range(1, 10)); mescola(cifre); ordini = []
        for k in range(2):
            fasce = [0, 1, 2]; mescola(fasce); o = []
            for i in range(3): dentro = [0, 1, 2]; mescola(dentro); o += [fasce[i]*3+x for x in dentro]
            ordini.append(o)
        sol = [0]*81
        for i in range(81):
            r, c = ordini[0][i//9], ordini[1][i % 9]; sol[i % 9*9+i//9 if tr else i] = cifre[(r*3+r//3+c) % 9]
        celle = list(range(81)); mescola(celle); g = sol[:]; restano = 81
        for p in celle:
            if restano <= indizi: break
            d = g[p]; g[p] = 0
            if solo(g[:]) != 1: g[p] = d
            else: restano -= 1
        return g, sol
    SEME2 = 424242; wr(RUN+"/seme", str(SEME2)); tap(*BACK); tap(387, 531); time.sleep(.5); shot("a19-sudoku")
    dati, sol = sudoku(SEME2, 40)
    sc = lambda i: (24+i % 9*73+36, 45+i//9*73+36); num = lambda d: (721+(d-1) % 3*98+45, 180+(d-1)//3*98)
    def scritta(i):                                 # c'e' una cifra nella casella?
        x, y = sc(i); px = [pix(x+dx, y+dy) for dx in range(-12, 13, 2) for dy in range(-16, 17, 2)]; return any(vic(p_, ruolo("ON_SURFACE"), 70) or vic(p_, ruolo("ACCENT"), 40) or vic(p_, ruolo("ERROR"), 40) for p_ in px)
    check("sudoku: le cifre date sono quelle attese", all(scritta(i) == bool(dati[i]) for i in range(81)), [i for i in range(81) if scritta(i) != bool(dati[i])][:8])
    vuote = [i for i in range(81) if not dati[i]]; i0 = vuote[0]
    doppia = next(dati[j] for j in range(81) if dati[j] and j//9 == i0//9)
    tap(*sc(i0)); tap(*num(doppia)); check("una cifra gia' presente nella riga appare in rosso", wait(lambda: any(vic(pix(sc(i0)[0]+dx, sc(i0)[1]+dy), ruolo("ERROR"), 30) for dx in range(-12, 13) for dy in range(-16, 17)))); shot("a20-sudoku-errore")
    tap(864, 464); check("Cancella", wait(lambda: not scritta(i0)))
    tap(590, 740); tap(*num(sol[i0])); check("Appunti: resta un numero piccolo, non la cifra", not scritta(i0)); shot("a21-sudoku-appunti"); tap(590, 740)
    for i in vuote: tap(*sc(i), .03, .05); tap(*num(sol[i]), .03, .05)
    time.sleep(.3); shot("a22-sudoku-risolto"); verde = lambda: any(vic(pix(x, y), ruolo("GOOD"), 24) for x in range(721, 900, 2) for y in range(50, 90, 2))
    check("completato giusto: Risolto!", verde())
    tap(808, 740); time.sleep(.8); check("cambiando livello, partita nuova", not verde()); shot("a23-sudoku-medio")
    tap(*HOME); tap(*GIOCHI); tap(887, 217); time.sleep(.3)      # di nuovo Quattro in fila
    # ---- istantanea
    def png(path):
        d = open(path, "rb").read(); i = 8; z = b""; w = h = 0; ok = d[:8] == b"\x89PNG\r\n\x1a\n"
        while i < len(d):
            n, = struct.unpack(">I", d[i:i+4]); c = d[i+4:i+8+n]; ok &= struct.unpack(">I", d[i+8+n:i+12+n])[0] == zlib.crc32(c)
            if c[:4] == b"IHDR": w, h = struct.unpack(">II", c[4:12])
            if c[:4] == b"IDAT": z += c[4:]
            i += n+12
        raw = zlib.decompress(z); return ok, w, h, [raw[y*(w*3+1)+1:(y+1)*(w*3+1)] for y in range(h)]
    def rgb_riga(d, y): r = d[y*W*4:(y+1)*W*4]; o = bytearray(W*3); o[0::3], o[1::3], o[2::3] = r[2::4], r[1::4], r[0::4]; return bytes(o)
    def istantanea(n, seq):
        time.sleep(3); a = fb(); tasti(*seq); time.sleep(.6); f = DOC+f"/schermata-{n}.png"
        if not wait(lambda: os.path.exists(f), 4): return False
        time.sleep(.3); ok, w, h, righe = png(f); return ok and (w, h) == (W, H) and all(righe[y] == rgb_riga(a, y) for y in range(40, H))
    check("Power poi Home: istantanea uguale allo schermo", istantanea(1, (2, 3, 0)))
    check("senza sospendere ne' uscire dal gioco", bri() != "0" and region(fb(), 100, 40, 820, 600) == region(g, 100, 0, 820, 600))
    check("Home poi Power: seconda istantanea", istantanea(2, (1, 3, 0)) and bri() != "0")
    shot("a14-istantanea")
    # ---- sfondo
    jpg("0x2080c0", "1600x1200", DOC+"/mare.jpg"); jpg("0xc08020", "600x1200", DOC+"/sole.jpg")
    tap(*HOME); tap(*FOTOA); foto = lambda i: (137+i % 4*250, 154+i//4*220)
    check("le istantanee si vedono in Foto", wait(lambda: vic(pix(322, 99), ruolo("PRIMARY"), 24), 6) and wait(lambda: vic(pix(*foto(0)), 0x2080c0, 12), 6), (hex(pix(*foto(0))), hex(pix(*foto(1)))))
    shot("a15-foto"); tap(*foto(0)); wait(lambda: vic(pix(512, 370), 0x2080c0, 12), 4); tap(352, 740)
    scuro = 0x1e7bb9                            # 0x2080c0 scurito finche' le scritte bianche hanno contrasto 4,5
    lum = lambda c: sum(k*((v/12.92) if v <= .04045 else ((v+.055)/1.055)**2.4) for k, v in zip((.2126, .7152, .0722), ((c >> s & 255)/255 for s in (16, 8, 0))))
    check("Sfondo: la scelta e' scritta nei Documenti", wait(lambda: rd(DOC+"/.sfondo") == DOC+"/mare.jpg"), rd(DOC+"/.sfondo"))
    check("immagine preparata a misura", wait(lambda: os.path.exists(RUN+"/sfondo.raw") and os.path.getsize(RUN+"/sfondo.raw") == W*H*4, 6))
    time.sleep(.5); tap(*HOME); check("la Home ha la foto come sfondo, scurita quanto basta", wait(lambda: vic(pix(3, 600), scuro, 8), 4) and 1.05/(lum(pix(3, 600))+.05) >= 4.4, (hex(pix(3, 600)), hex(scuro))); shot("a16-sfondo")
    wr(RUN+"/sensori", "300 0 16000"); check("girando in verticale lo sfondo si rifa'", wait(lambda: vic(pix(700, 763), scuro, 8) and vic(pix(400, 763), scuro, 8), 6), (hex(pix(700, 763)), hex(pix(400, 763))))
    wr(RUN+"/sensori", "300 -16000 0"); time.sleep(1.5); os.remove(RUN+"/sensori"); check("e tornando diritto", wait(lambda: vic(pix(3, 600), scuro, 8), 6), hex(pix(3, 600)))
    for f in (1, 2): os.remove(DOC+f"/schermata-{f}.png")
    # ---- blocco con impegno; lo sfondo resta dopo il riavvio
    tap(500, 15); tap(*bi("B_CCLOCK")); time.sleep(.4); senza = region(fb(), 0, 412, 1024, 26); check("blocco con la foto", vic(pix(8, 600), scuro, 8), hex(pix(8, 600)))
    p.kill(); p.wait(); os.remove(RUN+"/sfondo.raw")
    open(DOC+"/agenda.txt", "w").write(time.strftime("%Y-%m-%d", time.gmtime())+" 23:59 Cena a casa\n")
    p = avvia(); time.sleep(1.5); check("dopo il riavvio lo sfondo c'e' ancora", wait(lambda: vic(pix(3, 600), scuro, 8), 6), hex(pix(3, 600)))
    tap(500, 15); tap(*bi("B_CCLOCK")); time.sleep(.4); shot("a17-blocco"); check("nel blocco compare il prossimo impegno", region(fb(), 0, 412, 1024, 26) != senza); sblocca()
    # ---- presentazione
    tap(*FOTOA); check("griglia", wait(lambda: vic(pix(*foto(0)), 0x2080c0, 12) and vic(pix(*foto(1)), 0xc08020, 12), 6))
    tap(505, 740); check("Presentazione: si apre la prima", wait(lambda: vic(pix(512, 300), 0x2080c0, 12), 3), hex(pix(512, 300)))
    check("dopo 4 secondi la seconda", wait(lambda: vic(pix(512, 300), 0xc08020, 12), 6), hex(pix(512, 300))); check("e poi di nuovo la prima", wait(lambda: vic(pix(512, 300), 0x2080c0, 12), 6))
    tap(900, 300); time.sleep(5); check("un tocco la ferma", vic(pix(512, 300), 0x2080c0, 12), hex(pix(512, 300)))
    # ---- togliere lo sfondo
    tap(*HOME); tap(*SYS); time.sleep(.3); shot("a18-sistema"); tap(*bi("B_LOOK")); time.sleep(.3); shot("a18b-aspetto"); tap(*bi("B_LKPHOTO")); check("da Aspetto si toglie", wait(lambda: not os.path.exists(DOC+"/.sfondo")))
    tap(*HOME); check("torna il colore del tema", wait(lambda: pix(8, 600) == ruolo("SURFACE")), hex(pix(8, 600)))
    check("ancora attiva", alive())
finally:
    p.poll() is None and p.kill()
    subprocess.run(["pkill", "-f", RUN+"/ns/foto"])
print("ERRORI:", bad); sys.exit(bad != 0)
