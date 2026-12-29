#!/usr/bin/env python3
"""Prova la meta' di Internet che usa Chrome (il modulo navigatore): l'interfaccia col programma nv vero (AppStorEight/navigatore/nv.c, coi controlli di gcc) e un PC finto, che e' questa prova:
si collega, manda immagini e guarda che cosa arriva. Stessi strumenti e argomenti di test_ipadui.py; la parte del PC, con Chrome vero: test_navigatore_pc.py."""
import os, socket
_s = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "test_verticale.py"), encoding="utf-8").read()
exec(compile(_s[:_s.index("os.makedirs(DOC, exist_ok=True)")], "test_verticale.py", "exec"))
import ctypes, random
sys.path.insert(0, RAD+"/navigatore"); sys.dont_write_bytecode = True; from schermo import Jpeg
subprocess.run(["gcc", "-O1", "-g", "-fsanitize=address,undefined", "-Wall", "-Wextra", "-Werror", "-o", RUN+"/ns/nv.vero", RAD+"/navigatore/nv.c", "-ljpeg"], check=True)
wr(RUN+"/ns/nv", f"#!/bin/sh\nASAN_OPTIONS=log_path={RUN}/asan:abort_on_error=0 UBSAN_OPTIONS=log_path={RUN}/ubsan:print_stacktrace=1 exec {RUN}/ns/nv.vero\n"); os.chmod(RUN+"/ns/nv", 0o755)
CAVO = SYS_+"/net/usb0/carrier"; B_NV = NB["B_APP"]+720; KBD, MENO, PIU, PIENO, RIAPRI = range(B_NV+1, B_NV+6)
os.makedirs(DOC, exist_ok=True)
class Foglio:                                   # al posto dello schermo di Chrome: un'immagine da spedire a pezzi
    def __init__(s, w, h, c=0xffffff): s.W, s.H = w, h; s.px = bytearray(struct.pack("<I", c)*(w*h)); s.m = (ctypes.c_char*len(s.px)).from_buffer(s.px); s.base = ctypes.addressof(s.m)
    def riempi(s, x, y, w, h, c): r = struct.pack("<I", c)*w; [s.px.__setitem__(slice(((y+j)*s.W+x)*4, ((y+j)*s.W+x+w)*4), r) for j in range(h)]
class PC:
    def __init__(s, saluta=True, attesa=3, porta=3132):
        s.r, s.b, s.s, s.j = [], b"", None, Jpeg(); fine = time.time()+attesa
        while time.time() < fine and not s.s:
            x = socket.socket(); x.settimeout(1)
            try: x.connect(("127.0.0.1", porta)); s.s = x
            except OSError: x.close(); time.sleep(.05)
        if s.s: s.s.setblocking(False); saluta and s.manda("I", b"1 pc-di-prova")
    def leggi(s):
        try:
            while True:
                b = s.s.recv(65536)
                if not b: s.r.append("CHIUSO"); s.s.close(); s.s = None; break
                s.b += b
        except (BlockingIOError, AttributeError, OSError): pass
        *v, s.b = s.b.split(b"\n"); s.r += [x.decode("utf-8", "replace") for x in v]; return s.r
    def crudo(s, b):
        if not s.s: return
        s.s.settimeout(3)
        try: s.s.sendall(b)
        except OSError: pass
        if s.s: s.s.setblocking(False)
    def manda(s, t, b=b""): s.crudo(struct.pack("<IB", len(b), ord(t))+(b.encode() if isinstance(b, str) else b)) if not isinstance(b, str) else s.manda(t, b.encode())
    def quadro(s, F, x=0, y=0, w=None, h=None, ult=1, q=90, WH=None):
        w, h = w or F.W, h or F.H; d = s.j(F, x, y, w, h, q, 0 if q > 80 else 2); W_, H_ = WH or (F.W, F.H); s.manda("F", struct.pack("<HHHHBHH", x, y, w, h, ult, W_, H_)+d)
    def aspetta(s, f, t=3): return wait(lambda: any(f(x) for x in s.leggi()), t)
    def dopo(s, n, *att, t=2): return wait(lambda: [x for x in s.leggi()[n:] if x != "a"][:len(att)] == list(att), t)
    def via(s):
        if s.s: s.s.close(); s.s = None
def px(x, y): return struct.unpack_from("<I", fb(), (y*W+x)*4)[0] & 0xffffff
def simile(a, b, d=6): return all(abs((a >> k & 255)-(b >> k & 255)) <= d for k in (0, 8, 16))
def vic(a, b, d=3): a, b = a.split(), b.split(); return a[:3] == b[:3] and all(abs(int(x)-int(y)) <= d for x, y in zip(a[3:], b[3:]))       # la stessa riga, coi punti vicini
def apri(): tap(*HOME); time.sleep(.2); tap(*CA["web"]); time.sleep(.3)
def ce_n(n): return any(b[0] == n for b in pulsanti())
def etichetta(n): return next((b[6] for b in pulsanti() if b[0] == n), None)
def rifiuta():
    x = socket.socket(); x.settimeout(1)
    try: x.connect(("127.0.0.1", 3132)); return False
    except OSError: return True
    finally: x.close()
def guai(): return [open(RUN+"/"+f).read()[:1500] for f in os.listdir(RUN) if f.startswith(("asan", "ubsan"))]
ROSSO, VERDE, BLU, GIALLO = 0xd02020, 0x20a040, 0x2040c0, 0xe0c020
gira(-16000, 0); p = subprocess.Popen([EXE], stdout=subprocess.DEVNULL, env={})
def alive(): return p.poll() is None
try:
    time.sleep(.8); check("avvio", alive()); check("finche' l'app e' chiusa la porta non c'e'", rifiuta())
    # ---- senza PC si usa NetSurf; col cavo si prova prima il PC
    S_NV = 196; scr_n = lambda: int((rd(RUN+"/pulsanti") or "\nfine|-1\n").split("\n")[-2][5:]); S_WEB = 8
    check("nella Home c'e' solo Internet", not ce("Navigatore") and ce("Internet")); apri(); check("senza cavo Internet usa il browser dell'iPad", wait(lambda: scr_n() == S_WEB), scr_n()); wr(CAVO, "1\n"); time.sleep(1.2); apri(); check("col cavo cerca il PC", wait(lambda: scr_n() == S_NV), scr_n()); time.sleep(.3); shot("n02-attesa")
    check("i pulsanti in basso sono spenti", all(b[1] == 17 for b in pulsanti() if b[0] in (KBD, MENO, PIU, PIENO)), pulsanti()); check("se non risponde torna da solo a quello dell'iPad", wait(lambda: scr_n() == S_WEB, 6), scr_n()); t = time.time(); apri(); check("e la volta dopo senza aspettare", scr_n() == S_WEB, scr_n())
    # ---- il collegamento e la prima immagine
    c = PC(); time.sleep(.3); apri(); check("col PC Internet si apre in Chrome", wait(lambda: scr_n() == S_NV), scr_n()); check("che, se non ha niente, mostra la pagina di apertura", c.aspetta(lambda x: x == "p https://duckduckgo.com/"), c.r); check("e sa quale motore usare", "m 0" in c.r, c.r)
    check("il PC si collega", c.s is not None); check("l'iPad dice misure e colori", c.aspetta(lambda x: re.fullmatch(r"V 1 1024 676 [01] [0-9a-f]{6}", x)), c.r); check("e che si vede", c.aspetta(lambda x: x == "v 1"), c.r); check("con la tinta della barra", c.r[0].split()[5] == "%06x" % ruolo("BOX"), c.r[0])
    time.sleep(.3); shot("n03-apro"); F = Foglio(1024, 676, 0xf0f0f0); F.riempi(100, 100, 200, 100, ROSSO); F.riempi(700, 500, 200, 100, BLU); n = len(c.r); c.quadro(F); check("un fotogramma: si risponde", c.aspetta(lambda x: x == "a"), c.r); time.sleep(.25); shot("n04-pagina")
    check("e si vede al suo posto", simile(px(200, 40+150), ROSSO) and simile(px(800, 40+550), BLU) and simile(px(500, 40+300), 0xf0f0f0), [hex(px(200, 190)), hex(px(800, 590)), hex(px(500, 340))]); check("adesso i pulsanti si accendono", all(b[1] != 17 for b in pulsanti() if b[0] in (KBD, MENO, PIU, PIENO)))
    F.riempi(96, 96, 64, 64, VERDE); F.riempi(400, 400, 64, 64, GIALLO); f0 = fb(); n = c.leggi().count("a"); c.quadro(F, 96, 96, 64, 64, 0); c.quadro(F, 400, 400, 64, 64, 1); check("un pezzo alla volta", wait(lambda: simile(px(128, 168), VERDE) and simile(px(432, 472), GIALLO))); time.sleep(.2)
    check("una risposta sola per fotogramma", c.leggi().count("a") == n+1, c.r[-4:]); check("il resto non si tocca", region(fb(), 500, 100, 500, 200) == region(f0, 500, 100, 500, 200))
    for k in range(30): F.riempi(300, 200, 64, 64, 0x010101*(k*8)); c.quadro(F, 300, 200, 64, 64)
    check("trenta di fila: si vede l'ultimo", wait(lambda: simile(px(332, 272), 0xe8e8e8, 8)) and c.leggi().count("a") == n+31, (hex(px(332, 272)), c.r.count("a")-n))
    # ---- immagini rovinate: si saltano, e si risponde lo stesso
    n = c.leggi().count("a"); f0 = fb(); c.manda("F", struct.pack("<HHHHBHH", 0, 0, 64, 64, 1, 1024, 676)+b"non e' un JPEG"); c.quadro(F, 0, 0, 64, 64, 1, 90, (768, 932)); d = c.j(F, 96, 96, 64, 64, 90, 0)
    c.manda("F", struct.pack("<HHHHBHH", 1000, 600, 64, 64, 1, 1024, 676)+d); c.manda("F", struct.pack("<HHHHBHH", 0, 0, 128, 64, 1, 1024, 676)+d); c.manda("F", struct.pack("<HHHHBHH", 0, 0, 64, 64, 1, 1024, 676)+d[:len(d)//2])
    check("rovinate o fuori misura", wait(lambda: c.leggi().count("a") == n+5) and alive() and not guai(), (c.r.count("a")-n, guai())); check("la pagina resta quella", region(fb(), 64, 40, 960, 660) == region(f0, 64, 40, 960, 660))
    # ---- le dita
    n = len(c.leggi()); tap(200, 190); check("un tocco, nelle coordinate della pagina", wait(lambda: [x[:3] for x in c.leggi()[n:]] == ["t g", "t s"]) and all(vic(x, "t _ 0 200 154".replace("_", x[2])) for x in c.r[n:]), c.r[n:])
    n = len(c.leggi()); drag((500, 600), (500, 300), 14, .02, .1); v = [x.split() for x in c.leggi()[n:]]; check("trascinando arrivano tutti i passi, subito", v[0][1] == "g" and v[-1][1] == "s" and len([x for x in v if x[1] == "m"]) >= 8 and vic(" ".join(v[-1]), "t s 0 500 264"), v)
    n = len(c.leggi()); cnt += 1; put(400, 400, 1, 400, 400); time.sleep(.05); put(400, 400, 1, 400, 400, due=(600, 400)); time.sleep(.05); [(put(400-k*10, 400, 1, 400, 400, due=(600+k*10, 400)), time.sleep(.03)) for k in range(1, 8)]; put(330, 400, 0, 400, 400); time.sleep(.2)
    v = [x.split() for x in c.leggi()[n:]]; check("due dita: tutt'e due", {x[2] for x in v if x[1] == "g"} == {"0", "1"} == {x[2] for x in v if x[1] == "s"} == {x[2] for x in v if x[1] == "m"}, v); n = len(c.r); tap(500, 20); tap(500, 755); check("le barre dell'iPad non sono della pagina", c.leggi()[n:] == [], c.r[n:])
    # ---- la tastiera
    n = len(c.leggi()); c.manda("K", "1 normale 100 600 0 20"); time.sleep(1.5); check("un campo che si apre da solo non la fa comparire", etichetta(KBD) and not any(b[0] >= 9000 for b in pulsanti()) and simile(px(800, 590), BLU))
    c.manda("K", "0"); time.sleep(.4); tap(500, 640); c.manda("K", "1 normale 100 600 0 20"); check("uno toccato si'", wait(lambda: not simile(px(800, 590), BLU))); time.sleep(.3); shot("n05-tastiera"); su = 600+20+40-(416-36); check("e la pagina si alza per non coprirlo", simile(px(800, 36+550-su), BLU) and not simile(px(800, 36+550-su-60), BLU), hex(px(800, 36+550-su)))
    n = len(c.leggi()); scrivi("caffè è."); check("le lettere, accenti compresi", c.dopo(n, *[f"x {x}" for x in "caffè è."]), c.r[n:]); n = len(c.r); tap(*IT["\b"]); tap(*IT["\n"]); check("cancella e invio", c.dopo(n, "k cancella", "k invio"), c.r[n:])
    n = len(c.leggi()); tap(800, 200); v = c.leggi()[n:]; check("con la pagina alzata i tocchi vanno al posto giusto", len(v) >= 1 and abs(int(v[0].split()[4])-(200-36+su)) <= 3, (v, su)); c.manda("K", "0"); c.manda("K", "1 normale 100 100 0 20"); time.sleep(.5); check("passando a un altro campo resta", not simile(px(800, 590), BLU))
    c.manda("K", "0"); check("finito di scrivere se ne va", wait(lambda: simile(px(800, 590), BLU)), hex(px(800, 590))); tap(*bi(KBD)); check("il pulsante la fa comparire", wait(lambda: not simile(px(800, 590), BLU))); tap(*BACK); check("Indietro la toglie, e basta", wait(lambda: simile(px(800, 590), BLU)) and "k indietro" not in c.leggi() and schermo() != "HOME")
    # ---- barre, titolo, avvisi
    n = len(c.leggi()); tap(*bi(MENO)); tap(*bi(PIU)); tap(*bi(PIENO)); check("grandezza e pagina intera", c.dopo(n, "k meno", "k piu", "k intero"), c.r[n:]); check("come e' andata lo dice il PC", etichetta(PIENO) == "Pagina intera"); c.manda("G", "1"); check("a tutto schermo il pulsante cambia", wait(lambda: etichetta(PIENO) == "Mostra le barre"), etichetta(PIENO))
    n = len(c.leggi()); tap(*BACK); check("e Indietro ne esce", c.dopo(n, "k intero"), c.r[n:]); c.manda("G", "0"); wait(lambda: etichetta(PIENO) == "Pagina intera"); f0 = fb(); c.manda("T", "Un titolo è qui"); check("il titolo della pagina", wait(lambda: region(fb(), 300, 0, 400, 36) != region(f0, 300, 0, 400, 36))); f0 = fb(); c.manda("M", "Scaricato sul PC"); check("un avviso", wait(lambda: region(fb(), 200, 560, 600, 140) != region(f0, 200, 560, 600, 140))); shot("n06-avviso")
    c.manda("B", "1"); time.sleep(.2); n = len(c.leggi()); tap(*BACK); check("Indietro torna alla pagina di prima", c.dopo(n, "k indietro") and schermo() != "HOME", c.r[n:]); c.manda("B", "0"); time.sleep(.2); n = len(c.leggi()); tap(*BACK); check("dalla prima si esce", wait(lambda: schermo() == "HOME") and c.dopo(n, "v 0"), (schermo(), c.r[n:]))
    n = len(c.leggi()); F.riempi(700, 500, 200, 100, GIALLO); c.quadro(F); time.sleep(.3); check("da fuori la pagina si aggiorna ma non si disegna sulla Home", c.leggi()[n:] == ["a"] and schermo() == "HOME" and not simile(px(800, 590), GIALLO), c.r[n:]); tap(*CA["web"]); check("rientrando si rivede subito", wait(lambda: simile(px(800, 590), GIALLO)) and c.dopo(n+1, "z 0", "v 1") or "v 1" in c.leggi()[n:], c.r[n:])
    # ---- appunti, nei due versi
    c.manda("C", "copiato sul PC\nè così"); time.sleep(.3); tap(*HOME); time.sleep(.3); n = len(c.leggi()); tap(*CA["web"]); check("gli appunti del PC arrivano all'iPad, e rientrando tornano", c.aspetta(lambda x: x == "c copiato sul PC\x1fè così"), c.r[n:])
    # ---- lo schermo che si spegne, l'app che gira
    n = len(c.leggi()); wr(RUN+"/tasti", "2"); time.sleep(.25); wr(RUN+"/tasti", "0"); check("a schermo spento non si vede", c.dopo(n, "v 0"), c.r[n:]); wr(RUN+"/tasti", "2"); time.sleep(.25); wr(RUN+"/tasti", "0"); time.sleep(.4); sblocca(); check("riacceso si'", c.aspetta(lambda x: x == "v 1") and c.leggi()[-1] == "v 1" or "v 1" in c.r[n+1:], c.r[n:])
    n = len(c.leggi()); gira(0, 16000); check("girando l'iPad dice le misure nuove", c.dopo(n, "s 768 932"), c.r[n:]); V = Foglio(768, 932, 0xf0f0f0); V.riempi(100, 700, 200, 100, ROSSO); c.quadro(F); c.quadro(V); check("e arriva la pagina girata", wait(lambda: simile(pv(200, 40+750) & 0xffffff, ROSSO)), hex(pv(200, 790))); vshot("n07-verticale")
    n = len(c.leggi()); vtap(200, 790); check("i tocchi in verticale", wait(lambda: len(c.leggi()) >= n+2) and vic(c.r[n], "t g 0 200 754"), c.r[n:]); d = PC(); check("se il programma riparte vale quello nuovo, con le misure di adesso", d.aspetta(lambda x: x.startswith("V 1 768 932 ")) and c.aspetta(lambda x: x == "CHIUSO"), d.r); c = d; gira(-16000, 0)
    # ---- guasti e chiusure
    c.quadro(F); wait(lambda: simile(px(200, 190), ROSSO)); c.manda("E", "Chrome non parte: prova"); check("un guasto si legge", wait(lambda: ce_n(RIAPRI))); shot("n08-guasto"); n = len(c.leggi()); tap(*bi(RIAPRI)); check("Riapri", c.dopo(n, "v 1"), c.r[n:]); c.manda("X"); check("chiuso dal suo menu", wait(lambda: ce_n(RIAPRI))); time.sleep(.2); shot("n09-chiuso"); tap(*bi(RIAPRI)); c.quadro(F); check("e riaperto", wait(lambda: simile(px(200, 190), ROSSO)))
    c.via(); check("se il PC sparisce, si torna ad aspettare", wait(lambda: ce("Continua senza PC"))); c = PC(); check("e al suo ritorno si ricomincia", c.aspetta(lambda x: x == "v 1")); c.quadro(F); check("dalla pagina", wait(lambda: simile(px(200, 190), ROSSO)))
    c.crudo(struct.pack("<IB", 1 << 30, 70)); check("un messaggio enorme chiude il collegamento", c.aspetta(lambda x: x == "CHIUSO")); c = PC(); c.crudo(b"GET / HTTP/1.1\r\nHost: x\r\n\r\n"); check("e cosi' chi parla un'altra lingua", c.aspetta(lambda x: x == "CHIUSO")); check("nessun guaio", alive() and not guai(), guai())
    # ---- il suono: al servizio audio
    if os.path.exists(RUN+"/suono.sock"): os.unlink(RUN+"/suono.sock")
    srv = socket.socket(socket.AF_UNIX); srv.bind(RUN+"/suono.sock"); srv.listen(8); srv.settimeout(3); c = PC(); c.aspetta(lambda x: x == "v 1"); suono = bytes(range(256))*15; c.manda("A", suono); k, _ = srv.accept(); k.settimeout(2); d = b""
    while len(d) < len(suono): d += k.recv(65536)
    check("i campioni arrivano interi", d == suono); time.sleep(1.6); k.settimeout(1); check("se tace, il servizio si libera", k.recv(10) == b""); c.manda("A", suono); k, _ = srv.accept(); check("e poi riprende", len(k.recv(65536)) > 0); srv.close()
    # ---- righe e messaggi a caso
    R = random.Random(5)
    for giro in range(60):
        if not c.s or "CHIUSO" in c.leggi()[-3:]: c = PC()
        for _ in range(R.randint(1, 12)): c.manda(R.choice("FATMEXCKBGIz\x00\xff"), bytes(R.choice([R.randint(0, 255), 32, 49, 10]) for _ in range(R.choice([0, 1, 5, 20, 300, 5000]))))
        if R.random() < .3: c.quadro(F, R.randint(0, 60)*16, R.randint(0, 40)*16, 16*R.randint(1, 4), 16*R.randint(1, 2), R.randint(0, 1))
        tap(R.randint(0, 1023), R.randint(60, 690), .02, .02)
        if not alive() or guai(): break
        if schermo() == "HOME": tap(*CA["web"])
    check("messaggi a caso: tutto resta in piedi", alive() and not guai(), (giro, guai())); c.via(); time.sleep(.3)
    # ---- da un'altra app: i collegamenti, e l'account di AppStorEight
    L_ACC = NB["B_ACC"]; L_IN, L_OUT, L_NV, L_SV = (NB[x] for x in ("B_ACCIN", "B_ACCOUT", "B_ACCNV", "B_ACCSV"))
    tap(*HOME); time.sleep(.2); tap(*bt("AppStorEight")); time.sleep(.4); tap(*bi(L_ACC)); check("la pagina Account", wait(lambda: ce_n(L_IN) and ce_n(L_SV) and not ce_n(L_OUT))); time.sleep(.2); shot("n11-account"); c = PC(); c.aspetta(lambda x: x == "v 0")
    n = len(c.leggi()); tap(*bi(L_IN)); check("Entra apre la pagina di Google, in Chrome", wait(lambda: scr_n() == S_NV) and c.aspetta(lambda x: x == "o https://accounts.google.com/"), (schermo(), c.r[n:])); c.quadro(F); c.manda("W", "1"); time.sleep(.3); tap(*BACK); check("Indietro torna alla pagina Account", wait(lambda: ce_n(L_OUT)), schermo()); time.sleep(.2); shot("n12-entrato"); check("se lo ricorda", rd(DOC+"/.navigatore") == "google 1\n", rd(DOC+"/.navigatore"))
    n = len(c.leggi()); tap(*bi(L_SV)); check("Gmail", c.aspetta(lambda x: x == "o https://mail.google.com/"), c.r[n:]); time.sleep(.2); tap(*BACK); wait(lambda: ce_n(L_OUT)); n = len(c.leggi()); tap(*bi(L_OUT)); time.sleep(.3); tap(*bt("Esci", -1)); check("Esci chiede conferma, e poi esce", c.aspetta(lambda x: x == "o https://accounts.google.com/Logout"), c.r[n:]); c.manda("W", "0"); time.sleep(.2); check("e se lo ricorda", rd(DOC+"/.navigatore") == "google 0\n")
    c.via(); time.sleep(.2); tap(*BACK); wait(lambda: ce_n(L_IN)); tap(*bi(L_SV+3)); time.sleep(.3); check("senza PC ci va lo stesso, e aspetta", scr_n() == S_NV); time.sleep(4.5); check("quanto serve", scr_n() == S_NV); c = PC(); check("e appena il PC risponde apre la pagina", c.aspetta(lambda x: x == "o https://photos.google.com/"), c.r)
    def cerca(t): tap(*HOME); time.sleep(.2); tap(*bt("Cerca")); time.sleep(.3); scrivi(t); time.sleep(.4); tap(355, 740)          # "Internet", nella barra di Cerca
    apri(); n = len(c.leggi()); cerca("gatti neri"); check("dalle altre app i collegamenti si aprono in Chrome", c.aspetta(lambda x: x == "o https://duckduckgo.com/?kl=it-it&q=gatti%20neri") and scr_n() == S_NV, c.r[n:])
    c.quadro(F); c.manda("T", "gatti neri"); c.manda("B", "1"); time.sleep(.2); n = len(c.leggi()); tap(*BACK); check("Indietro resta nel sito, se c'e' una pagina prima", c.dopo(n, "k indietro") and scr_n() == S_NV, c.r[n:]); c.manda("T", "Nuova scheda"); check("ma se prima c'era la scheda vuota torna all'app", wait(lambda: scr_n() != S_NV), scr_n())
    apri(); c.quadro(F); c.manda("T", "uno"); c.manda("B", "1"); time.sleep(.2); tap(*BACK); time.sleep(.2); c.manda("T", "Nuova scheda"); time.sleep(.4); check("aprendo Internet da se', la scheda vuota e' una pagina come le altre", scr_n() == S_NV, scr_n()); c.manda("B", "0"); time.sleep(.2)
    c.via(); time.sleep(.3); cerca("cani"); time.sleep(.5); check("se il PC non c'e' piu', si aspetta un poco", scr_n() == S_NV, scr_n()); check("e poi si apre in Internet", wait(lambda: "q=cani" in (rd(RUN+"/web.arg") or "")+(rd(RUN+"/web.cmd") or ""), 6), (rd(RUN+"/web.arg"), rd(RUN+"/web.cmd")))
    cerca("topi"); check("e la volta dopo subito", wait(lambda: "q=topi" in (rd(RUN+"/web.arg") or "")+(rd(RUN+"/web.cmd") or ""), 1.5), rd(RUN+"/web.cmd"))
    # ---- si chiude davvero: Chrome lo sa, e la porta non c'e' piu'
    apri(); c = PC(); c.aspetta(lambda x: x == "v 1"); c.quadro(F); tap(*HOME); time.sleep(.3); n = len(c.leggi())
    time.sleep(.9); [(wr(RUN+"/tasti", str(m)), time.sleep(.12)) for m in (1, 0, 1, 0)]; check("e' fra le app recenti", wait(lambda: px(52+150, 150+4) == ruolo("CARD")), hex(px(202, 154))); time.sleep(.2); shot("n10-recenti"); tap(52+261, 150+24)       # due volte Home; la crocetta della prima scheda (vedi test_recenti.py)
    check("dalle app recenti si chiude, e Chrome lo sa", c.aspetta(lambda y: y == "q") and wait(rifiuta), c.r[n:]); check("e la memoria si libera", not os.path.exists(RUN+"/navi.fb"))
    # ---- dal browser dell'iPad a Chrome, e ritorno
    wr(CAVO, "0"); time.sleep(1.2); apri(); check("staccato il cavo, quello dell'iPad", wait(lambda: scr_n() == S_WEB), scr_n()); wr(CAVO, "1\n"); time.sleep(1.2)
    tap(*bi(B_ROW+301)); time.sleep(.3); tap(*bi(B_ROW+2)); tap(*BACK); time.sleep(.3); check("dalle impostazioni si torna alla pagina", scr_n() == S_WEB, scr_n()); tap(*bi("B_WADDR")); scrivi("gatti neri\n"); c = PC()
    check("motore Google: cerca in Chrome", c.aspetta(lambda x: x == "o https://www.google.com/search?q=gatti%20neri") and scr_n() == S_NV, c.r); c.quadro(F); time.sleep(.2); tap(*BACK); check("Indietro torna alla pagina di prima", wait(lambda: scr_n() == S_WEB), scr_n()); tap(*bi("B_WADDR")); scrivi("example.org/a\n"); time.sleep(.4)
    n = len(c.leggi()); tap(*bi(B_ROW+302)); check("e il pulsante ci porta la pagina aperta", c.aspetta(lambda x: x == "o https://example.org/a") and scr_n() == S_NV, c.r[n:]); tap(*HOME); c.via(); time.sleep(.3)
    # ---- barra dei preferiti, stella e impostazioni: le stesse
    STELLA = B_NV+7; FAV = DOC+"/preferiti.txt"; open(FAV, "w").write("https://uno.it/\tUno\n"); apri(); c = PC(); c.quadro(F); check("Internet di nuovo in Chrome", wait(lambda: ce_n(STELLA)) and scr_n() == S_NV, scr_n()); check("col motore scelto", c.aspetta(lambda x: x == "m 2"), c.r); n = len(c.leggi())
    tap(*bi(B_ROW+301)); time.sleep(.3); check("l'ingranaggio porta alle impostazioni di Internet", ce_n(B_ROW+16), pulsanti()); shot("n13-impostazioni"); tap(*bi(B_ROW+10)); tap(*BACK); check("e Indietro di nuovo in Chrome", wait(lambda: scr_n() == S_NV), scr_n()); check("con la barra la pagina e' piu' bassa", c.aspetta(lambda x: x == "s 1024 636"), c.r[n:])
    B = Foglio(1024, 636, 0xf0f0f0); B.riempi(100, 100, 200, 100, ROSSO); c.quadro(B); check("e sta sotto la barra", wait(lambda: simile(px(200, 76+150), ROSSO)) and not simile(px(200, 76+60), ROSSO) and ce_n(B_ROW+200), hex(px(200, 226))); time.sleep(.2); shot("n14-barra")
    n = len(c.leggi()); tap(200, 226); check("i tocchi tornano giusti", wait(lambda: len(c.leggi()) >= n+2) and vic(c.r[n], "t g 0 200 150"), c.r[n:]); n = len(c.r); tap(*bi(B_ROW+200)); check("un preferito si apre in Chrome", c.aspetta(lambda x: x == "o https://uno.it/"), c.r[n:])
    c.manda("T", "Due"); time.sleep(.2); tap(*bi(STELLA)); check("la stella chiede che pagina e'", c.aspetta(lambda x: x == "u"), c.r[n:]); c.manda("O", "pagina https://due.it/x"); check("e la mette fra i preferiti", wait(lambda: rd(FAV) == "https://uno.it/\tUno\nhttps://due.it/x\tDue\n"), rd(FAV)); check("e nella barra", wait(lambda: ce_n(B_ROW+201))); shot("n15-stella")
    c.manda("O", "pagina https://tre.it/"); time.sleep(.3); check("non richiesto non si aggiunge", "tre.it" not in rd(FAV), rd(FAV)); time.sleep(.3); tap(*bi(STELLA)); time.sleep(.2); c.manda("O", "pagina -"); time.sleep(.3); check("una pagina senza indirizzo nemmeno", rd(FAV).count("\n") == 2, rd(FAV)); tap(*bi(STELLA)); time.sleep(4.6); shot("n16-pc-vecchio"); tap(*bi(STELLA)); time.sleep(.2); c.manda("O", "pagina https://due.it/x"); check("ritoccata la toglie", wait(lambda: rd(FAV) == "https://uno.it/\tUno\n"), rd(FAV))
    gira(0, 16000); time.sleep(.4); check("in verticale, con la barra", c.leggi()[-1] == "s 768 892" or "s 768 892" in c.r, c.r[-4:]); V = Foglio(768, 892, 0xf0f0f0); c.quadro(V); time.sleep(.3); vshot("n17-verticale-barra"); L = [b for b in pulsanti()]; check("niente fuori dallo schermo, ne' sovrapposto", all(b[2] >= 0 and b[2]+b[4] <= 768 for b in L) and not [(a, b) for i, a in enumerate(L) for b in L[i+1:] if a[2] < b[2]+b[4] and b[2] < a[2]+a[4] and a[3] < b[3]+b[5] and b[3] < a[3]+a[5]], L); gira(-16000, 0); time.sleep(.3)
    n = len(c.leggi()); tap(*bi(B_ROW+301)); time.sleep(.3); tap(*bi(B_ROW+16)); check("Chrome si puo' non usare", wait(lambda: rd(RUN+"/internet.conf").startswith("3 2 2 1 1 1") or rd(RUN+"/internet.conf").split()[5] == "1"), rd(RUN+"/internet.conf")); tap(*BACK); check("e si torna al browser dell'iPad", wait(lambda: scr_n() == S_WEB), scr_n()); tap(*HOME); time.sleep(.2); tap(*WEB); time.sleep(.4); check("anche col PC collegato", scr_n() == S_WEB, scr_n())
    tap(*bi(B_ROW+301)); time.sleep(.3); tap(*bi(B_ROW+16)); tap(*BACK); check("riacceso, subito Chrome", wait(lambda: scr_n() == S_NV), scr_n()); c.quadro(B); wr(CAVO, "0"); c.via(); check("staccato il cavo, si puo' continuare senza PC", wait(lambda: ce("Continua senza PC"), 4)); time.sleep(.3); shot("n18-staccato"); tap(*bt("Continua senza PC")); check("con quello dell'iPad", wait(lambda: scr_n() == S_WEB), scr_n())
    # ---- da solo il cavo: niente porte sul Wi-Fi
    N = open(RAD+"/navigatore/nv.c", encoding="utf-8").read(); check("sull'iPad ascolta solo sul cavo", '"192.168.7.2"' in N and 'SO_BINDTODEVICE, "usb0"' in N and "INADDR_ANY" not in N)
    check("viva fino alla fine", alive())
finally:
    p.kill(); p.wait()
print("ERRORI:", bad); sys.exit(bad != 0)
