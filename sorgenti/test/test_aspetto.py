#!/usr/bin/env python3
"""Prova l'aspetto (tema.h, sistema.h, pezzi.h). Quello che si sceglie in Sistema > Aspetto vale subito dappertutto e resta dopo il riavvio; il
tema automatico segue l'ora; il Terminale resta scuro; i pulsanti si toccano per almeno 48 pixel, in ogni app, in orizzontale e in verticale.
Prima: il contrasto di tutte le tavolozze (tinte.py), le tabelle generate aggiornate, nessun colore scritto a mano.
Stessi strumenti e argomenti di test_ipadui.py."""
import os
_s = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "test_ipadui.py"), encoding="utf-8").read()
exec(compile(_s[:_s.index("p = subprocess.Popen([EXE]")], "test_ipadui.py", "exec"))
import glob
QUI = os.path.dirname(os.path.abspath(__file__)); DESK = QUI+"/../desktop"; APPD = QUI+"/../app"
# ------------------------------------------------------------ senza schermo: tabelle e sorgenti
r = subprocess.run([sys.executable, "-I", DESK+"/tinte.py", "prova"], capture_output=True, text=True); check("contrasto: nessuna coppia sotto 4,5 (scritte) e 3 (simboli e contorni)", r.returncode == 0 and " 0 sotto il minimo" in r.stdout, r.stdout+r.stderr); print("    "+r.stdout.strip())
r = subprocess.run([sys.executable, "-I", DESK+"/tinte.py"], capture_output=True, text=True); check("tema_dati.h e' quello che fa tinte.py", r.stdout == open(DESK+"/tema_dati.h", encoding="utf-8").read(), "lanciare desktop/genera.sh")
nomi = [n[:-1]+"_f" if n.endswith("+") else n for l in open(DESK+"/simboli.txt", encoding="utf-8") if not l.startswith("#") for n in l.split()]
check("font_sy.h ha i simboli di simboli.txt, nello stesso ordine", [ord(SY[n]) for n in nomi if n in SY] == [0xE000+i for i in range(len(nomi))], (len(nomi), len(SY)))
MANO = {"leggi.h": 5, "disegno.c": 17, "libri.c": 3, "mappe.c": 1, "terminale.c": 16}            # la carta seppia; i colori del disegno e il foglio; le pagine in negativo; il mare delle mappe; i 16 colori del terminale
male = {}
for f in glob.glob(DESK+"/*.[ch]")+glob.glob(APPD+"/*/*.[ch]"):
    n = os.path.basename(f)
    if n.startswith("font_") or n in ("icona.h", "icone.h", "tema_dati.h", "gleam_dati.h", "icone_dati.h", "neon.h", "panel.h", "tabs.h", "zoom.h", "genfont.c", "fbdesk.c"): continue            # dati, o maschere di bit
    k = [v for l in open(f, encoding="utf-8") for v in re.findall(r"\b0x[0-9a-fA-F]{6}\b", l.split("//")[0]) if v.lower() not in ("0xffffff", "0x3f3f3f") or n in ("disegno.c", "terminale.c")]
    if len(k) > MANO.get(n, 0): male[n] = k
check("nessun colore scritto a mano nei sorgenti", not male, male)
# ------------------------------------------------------------ con lo schermo
GIORNO = 20814*86400; ORA = GIORNO+21*3600+1800          # le 21:30
PRONTI = [int(x) for x in re.findall(r'\{"[^"]+", (\d+)\}', _tema[_tema.index("as_ready[]"):])]
V = 0
def fis(x, y): return (y, 767-x) if V == 2 else (x, y)
def L(): return (768, 1024) if V == 2 else (1024, 768)
def col(x, y): a, b = fis(x, y); return struct.unpack_from("<I", fb(), (b*W+a)*4)[0] & 0xffffff
def t(q, *k): tap(*fis(*q), *k)
def casa(): t((36, 996) if V == 2 else (70, 740)); return wait(lambda: schermo() == "HOME")
def apri(n): t(cella(CASE.index(n), len(CASE)+1, V == 2), .05, .5)
def fondo(): return col(4, L()[1]-130)                    # il fondo della schermata, a sinistra
def parti(ora=ORA):
    global p
    p = subprocess.Popen([EXE], stdout=subprocess.DEVNULL, env={"ADESSO": str(ora)}); time.sleep(1); return p.poll() is None
def ferma(): p.kill(); p.wait()
def scatto(n):
    if not V: shot(n)
def sistema(): casa(); apri("sys"); t(bi("B_LOOK")); return wait(lambda: schermo() == "LOOK")
def prova_aspetto(v):
    global V
    V = v; q = "verticale: " if v else ""
    casa(); check(q+"all'inizio e' chiaro", fondo() == ruolo("SURFACE"), hex(fondo())); check(q+"Aspetto si apre da Sistema", sistema())
    t(bi(NB["B_LKMODE"]+1)); check(q+"Scuro: subito, e salvato", fondo() == ruolo("SURFACE", 1) and conf(21) == 2, (hex(fondo()), conf(21))); scatto("as1-scuro")
    t(bi(NB["B_LKMODE"])); check(q+"Chiaro", fondo() == ruolo("SURFACE") and conf(21) == 1, conf(21))
    ok = []
    for i, h in enumerate(PRONTI):
        t(bi(NB["B_LKHUE"]+i)); x, y = bi(NB["B_LKMODE"]); ok.append((conf(22) == h+1, col(x-70, y) == ruolo("PRIMARY", 0, h), fondo() == ruolo("SURFACE", 0, h)))
    check(q+"gli otto colori pronti: pulsanti e fondo cambiano, e la scelta e' salvata", all(map(all, ok)), ok); scatto("as2-grafite")
    w = (736 if v else 624)-32; tira = lambda a, b: drag(fis(32+int(a*w), 436), fis(32+int(b*w), 436))
    tira(.5, .5); check(q+"la barra delle tinte: un tocco a meta'", conf(22) == 12+1, conf(22)); tira(.5, .99); check(q+"e trascinando si arriva all'ultima", conf(22) == 23+1, conf(22)); tira(.9, .01); check(q+"e alla prima", conf(22) == 1, conf(22))
    # automatico: sono le 21:30, scuro dalle 20 alle 7
    m, piu = lambda i: bi(NB["B_LKHOUR"]+2*i), lambda i: bi(NB["B_LKHOUR"]+2*i+1)
    a = [b[1] for b in pulsanti() if NB["B_LKHOUR"] <= b[0] < NB["B_LKHOUR"]+4]; t(bi(NB["B_LKMODE"]+2)); b_ = [b[1] for b in pulsanti() if NB["B_LKHOUR"] <= b[0] < NB["B_LKHOUR"]+4]
    check(q+"Automatico, di sera: scuro; solo adesso le ore si possono cambiare", fondo() == ruolo("SURFACE", 1) and conf(21) == 3 and a != b_, (hex(fondo()), a, b_)); scatto("as3-automatico")
    t(piu(0)); t(piu(0)); check(q+"dalle 22: ancora chiaro", fondo() == ruolo("SURFACE") and conf(24) == 23, (hex(fondo()), conf(24))); t(m(0)); check(q+"dalle 21: scuro", fondo() == ruolo("SURFACE", 1) and conf(24) == 22, conf(24))
    for _ in range(10): t(m(1), .04, .08)
    check(q+"fino alle 21, che e' anche l'inizio: mai scuro", wait(lambda: conf(25) == 22) and fondo() == ruolo("SURFACE"), (conf(24), conf(25)))
    # icone in tinta col tema: tutte uguali, nella Home
    x, y = cella(CASE.index("note"), len(CASE)+1, v == 2); u, z = cella(CASE.index("file"), len(CASE)+1, v == 2); casa(); a, b = col(x-38, y), col(u-38, z); check(q+"icone, ognuna col suo colore", a != b and a in _icone and b in _icone, (hex(a), hex(b)))
    sistema(); t(bi(NB["B_LKICON"]+1)); casa(); check(q+"icone in tinta col tema", col(x-38, y) == col(u-38, z) == ruolo("PRIMARY_BOX") and conf(23) == 2, (hex(col(x-38, y)), hex(col(u-38, z)))); scatto("as4-in-tinta")
    # dopo il riavvio
    sistema(); t(bi(NB["B_LKHUE"]+3)); t(bi(NB["B_LKMODE"]+1)); casa(); a = col(x-38, y); prima = rd(RUN+"/ui.conf").split()[21:26]; ferma(); check(q+"riavvio: stessi colori", parti() and fondo() == ruolo("SURFACE", 1, PRONTI[3]) and col(x-38, y) == a and rd(RUN+"/ui.conf").split()[21:26] == prima, (hex(fondo()), prima))
    # il Terminale e' scuro anche nel tema chiaro, e uscendo tutto torna chiaro
    sistema(); t(bi(NB["B_LKMODE"])); casa(); apri("term"); check(q+"Terminale: scuro anche nel tema chiaro", col(4, 6) == ruolo("SURFACE", 1, PRONTI[3]), hex(col(4, 6))); casa(); check(q+"e la Home di nuovo chiara", fondo() == ruolo("SURFACE", 0, PRONTI[3]), hex(fondo()))
    # dal centro di controllo il tema gira: scuro, automatico, chiaro
    ok = []; t((L()[0]//2, 15)); [(t(bi("B_CCDARK")), ok.append(conf(21))) for _ in range(3)]; check(q+"centro di controllo: scuro, automatico, chiaro", ok == [2, 3, 1], ok); t((20, L()[1]-200)); casa()
    sistema(); t(bi("B_LKRESET")); check(q+"Ripristina aspetto iniziale", rd(RUN+"/ui.conf").split()[21:26] == ["1", "1", "1", "21", "8"] and fondo() == ruolo("SURFACE"), rd(RUN+"/ui.conf")); casa()
FORME = "norm acc red key mod on tile row sw off out txt ico find chip chon fab dis".split()
def piccoli(dove):                                      # i pulsanti che si toccano per meno di 48 pixel, da una parte o dall'altra. I tasti della tastiera no: in verticale ce ne stanno dieci in 768 pixel
    o = []
    for b in pulsanti():
        n, st, x, y, w, h, s, k = b; st = FORME[st]
        if st in ("key", "mod", "on", "tile") or (st == "row" and n >= B_ROW) or (dove == "draw" and st == "sw" and w >= 44 and h >= 60): continue        # le righe a meta', in fondo a un elenco; i colori del Disegno, stretti accanto al foglio ma alti
        w, h = max(w, 48) if st not in ("row", "sw") else w, 56 if y >= L()[1]-56 else max(h, 48) if st not in ("row", "sw") else h       # touch_btn li allarga fino a 48
        if w < 48 or h < 48: o.append((dove, s or k or n, st, b[4], b[5]))
    return o
def prova_misure(v):
    global V
    V = v; male, viste = [], 0; casa(); male += piccoli("home")
    for n in CASE:
        apri(n); time.sleep(.3); viste += schermo() != "HOME"; male += piccoli(n)
        if schermo() == "VID": time.sleep(.3)
        casa()
    sistema(); male += piccoli("aspetto"); t(bi("B_BACK")); male += piccoli("sistema"); t((L()[0]//2, 15)); male += piccoli("centro"); t((20, L()[1]-200)); casa(); t(bi("B_POWER")); male += piccoli("spegni"); t(bi("B_NO"))
    check(("verticale: " if v else "")+"in tutte le app i pulsanti si toccano per almeno 48 pixel", not male and viste >= 22, (viste, male))
try:
    os.makedirs(DOC, exist_ok=True); check("avvio", parti()); prova_aspetto(0); prova_misure(0)
    wr(RUN+"/sensori", "300 0 16000"); time.sleep(1.5); prova_aspetto(2); prova_misure(2); check("ancora viva", p.poll() is None)
    # l'interfaccia di prima salvava 21 numeri, e il primo era lo sfondo: si riparte da quelli
    V = 0; os.remove(RUN+"/sensori"); wr(RUN+"/sensori", "300 -16000 0"); time.sleep(1.5); casa(); apri("sys"); b = next(b for b in pulsanti() if b[0] == NB["B_RTOUCH"]); x = b[2]+b[4]//2
    ok = []
    for y in (b[3]-1, b[3]+b[5], b[3]-6): t((x, y)); ok.append(ce("Annulla")); ok[-1] and t(bi("B_NO"))
    check("un pulsante alto 44 si tocca anche appena fuori, non di piu'", b[5] == 44 and ok == [True, True, False], (b, ok))
    ferma(); os.remove(RUN+"/sensori"); wr(RUN+"/ui.conf", "3 0 1 1 40 1 11 0 0 1 10 0 1 1 2 2 1 1 1 1 1 "); check("con le impostazioni della versione di prima: chiaro, e il resto c'e'", parti() and fondo() == ruolo("SURFACE") and rd(SYS_+"/backlight/backlight/brightness").split()[0] == "40", hex(fondo()))
finally:
    p.kill(); p.wait()
print("ERRORI:", bad); sys.exit(bad != 0)
