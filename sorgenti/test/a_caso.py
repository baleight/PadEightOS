#!/usr/bin/env python3
"""a_caso.py ESEGUIBILE CARTELLA - l'interfaccia usata a caso: i pulsanti che ci sono davvero, tocchi, trascinamenti, due dita, tastiera, tasti fisici, rotazioni.
Intanto i file si rovinano, i programmi muoiono, le app si aggiornano, il Wi-Fi va e viene; il PC, Google e i siti rispondono anche cose senza senso.
Si lancia con a-caso.sh, che compila coi controlli di gcc: alla prima cosa storta l'interfaccia si chiude e dice dove (desktop/guasti.h); qui si segna e si riparte.
Dall'ambiente: SECONDI, SEME (lo stesso seme rifa' le stesse scelte, non gli stessi tempi), SOLO = le app da aprire, per nome (tutte)."""
import os
QUI = os.path.dirname(os.path.abspath(__file__)); _a = open(QUI+"/test_google_app.py", encoding="utf-8").read()
exec(compile(_a[_a.index("import os\n"):_a.rindex("gira(-16000, 0); p = subprocess.Popen")], "test_google_app.py", "exec"))
SEC, SEME, SOLO = int(os.environ.get("SECONDI") or 60), int(os.environ.get("SEME") or 1), [x for x in (os.environ.get("SOLO") or "").split(",") if x]
random.seed(SEME); R, ri, una = random.random, random.randrange, random.choice; ARC, APP = RUN+"/arc", D+"/app"; T0 = time.time()

# ------------------------------------------------ roba rovinata
def spazza(n): return bytes(ri(256) for _ in range(n))
def storto(b):                                  # la stessa cosa, ma: byte cambiati, un pezzo in meno, ripetuto o di troppo, tagliata a meta'
    b = bytearray(b); k = ri(7); i = ri(len(b)+1)
    if not b or k == 0: return spazza(ri(4000))
    if k < 3: [b.__setitem__(ri(len(b)), ri(256)) for _ in range(ri(1, 20))]
    elif k == 3: del b[i:]
    elif k == 4: del b[i:i+ri(200)]
    elif k == 5: b[i:i] = bytes(b[i:i+ri(3000)])*ri(1, 20)
    else: b[i:i] = una([b"\n"*300, b"\t"*300, b" "*300, b"x"*5000, "è".encode()*900, b"-99999999999", b"99999999999", b"%s%n", b"\0", b"\xff\xfe"])
    return bytes(b)
def metti(p, b): os.makedirs(os.path.dirname(p), exist_ok=True); open(p+"~", "wb").write(b); os.replace(p+"~", p)
def parole(n): return " ".join(una(["città", "però", "così", "una", "notizia", "x"*ri(1, 90), "<b>", "https://a.it/b?c=1", "«ciao»", "12:30"]) for _ in range(ri(1, n)))

# ------------------------------------------------ i documenti
for d in (ARC+"/Musica/Album", ARC+"/Video", ARC+"/Libri", ARC+"/Foto/Gita", DOC+"/Vuota"): os.makedirs(d, exist_ok=True)
for i in range(2): ff("-f", "lavfi", "-i", f"sine=frequency={400+i*90}:duration=6", f"{ARC}/Musica/Album/{i} brano.mp3")
for i in range(5): ff("-f", "lavfi", "-i", f"testsrc=s={una(['640x480', '300x900', '1600x1200'])}", "-frames:v", "1", f"{ARC}/Foto/Gita/{i}.jpg")
for i in range(6): shutil.copy(f"{ARC}/Foto/Gita/{i % 5}.jpg", f"{DOC}/foto-{i}.jpg")
metti(ARC+"/Musica/rotto.mp3", spazza(9000)); metti(DOC+"/rotta.jpg", spazza(3000)); metti(DOC+"/vuota.png", b""); metti(ARC+"/Musica/"+"nome lungo "*18+".mp3", spazza(50))
ipv(ARC+"/Video/gita.ipv", ["red"]*20, 1); metti(ARC+"/Video/rotto.ipv", b"IPV1"+spazza(400))
import pdf_finto
_f = lambda i: {"testo": [(60, 760, 24, f"Capitolo {i+1}")]+[(60, 700-k*14, 12, "Una riga di prova, con le parole città e perché.") for k in range(20)], "colore": None, "link": [], "misura": (595, 842)}
metti(DOC+"/Orario.pdf", pdf_finto.pdf([_f(i) for i in range(4)], [(0, "Uno", 0), (1, "Due", 2)])); metti(DOC+"/Storto.pdf", storto(pdf_finto.pdf([_f(0)], [])))
metti(ARC+"/Libri/Lungo.txt", "".join(f"# Capitolo {c}\n\n"+(parole(60)+"\n")*20 for c in range(20)).encode()); metti(ARC+"/Libri/Storto.epub", spazza(300)); metti(DOC+"/nota-1.txt", "Riga città\n".encode()*300)
metti(DOC+"/nota-2.txt", spazza(5000)); metti(DOC+"/radio.txt", b"Mia|http://radio/mia\n|\nsenza barra\n"+spazza(300)); metti(DOC+"/podcast.txt", b"Mio|http://feed/1?\n"+spazza(200)); metti(DOC+"/notizie.txt", b"Mio|http://feed/mio\n"+spazza(100))
metti(DOC+"/.cornice", una([b"10 0 0 1 1 1 0\n", spazza(200), b"999999999 -5 77 8 9 9 9 9\n"+b"/x"*900])); shutil.copy(QUI+"/../rootfs-overlay/etc/Guida.txt", RUN+"/Guida.txt"); metti(RUN+"/parole.txt", b"acasa\nadue\nauno\n")
metti(RUN+"/memoria.stato", b"ok 77408 30171136"); metti(RUN+"/suono.stato", b"ok\n"); metti(RUN+"/carica.stato", b"pc 500"); metti(RUN+"/app.stato", b"ok 9000000 30000000"); metti(RUN+"/negozio.conf", b"https://negozio.prova\n")
def _ics():                                     # impegni con date strane: prima del 1970, nell'anno 1, fra ottomila anni, senza fine
    g = lambda: una(["20270115", "19400229", "00010101", "99991231", "20261399", "2027", "x"])
    return "BEGIN:VCALENDAR\n"+"".join(f"BEGIN:VEVENT\nDTSTART{una([':', ';VALUE=DATE:', ';TZID=Europe/Rome:'])}{g()}{una(['', 'T093000', 'T256199Z'])}\nDTEND:{g()}T{ri(99):02}0000\n{una(['', 'RRULE:FREQ='+una(['DAILY', 'WEEKLY', 'MONTHLY', 'YEARLY', 'BOH'])+una(['', ';COUNT=99999', ';UNTIL='+g(), ';INTERVAL=0', ';BYDAY=MO,-1SU,99TU', ';BYMONTHDAY=-31,31'])+chr(10)])}SUMMARY:{parole(30)}\nLOCATION:{parole(9)}\nEND:VEVENT\n" for _ in range(ri(1, 40)))+"END:VCALENDAR\n"
for i in range(3): metti(f"{DOC}/invito-{i}.ics", _ics().encode() if i else storto(_ics().encode()))
metti(DOC+"/altri.vcf", storto(b"".join(b"BEGIN:VCARD\nVERSION:3.0\nFN:%s %d\nTEL:%d\nBDAY:%s\nADR:;;Via Roma 1;Modena;MO;41121;Italia\nEND:VCARD\n" % (una([b"Anna", b"x"*200, b""]), i, ri(10**10), una([b"1980-02-30", b"--0229", b"00000000", b"99991231", b"x"])) for i in range(ri(1, 400)))))
metti(DOC+"/agenda-vecchia.txt", b""); open(DOC+"/agenda.txt", "a").write("1940-02-29 Prima del 1970\n0000-00-00 x\n-123-45-67 y\n9999-99-99 99:99 strano\n2026-12-99999999999 z\n"+f"{og.isoformat()} riga "*30+"\n")
metti(DOC+"/iscrizioni.csv", "ID canale,URL canale,Titolo canale\n".encode()+b"".join(b"UC%022d,http://www.youtube.com/channel/UC%022d,Canale %d\n" % (i, i, i) for i in range(ri(300))))

# ------------------------------------------------ i programmi: quelli veri delle app, e i finti che ogni tanto rispondono male
def compila(o, *a): return subprocess.run(["gcc", "-O1", "-w", "-o", RUN+"/ns/"+o, *a], capture_output=True).returncode == 0
compila("cornice", RAD+"/cornice/cornice.c", "-ljpeg", "-lpng", "-lm"); compila("musica", RAD+"/musica/musica.c", "-lm"); _m = os.environ.get("MUPDF") or ""
if _m: compila("pdf", "-I", _m+"/include", RAD+"/pdf/pdf.c", _m+"/build/pc/libmupdf.a", _m+"/build/pc/libmupdf-third.a", "-ljpeg", "-lpng", "-lz", "-lm")
os.makedirs(D+"/gleam", exist_ok=True); SG = os.path.dirname(os.path.abspath(__file__))+"/../gleam"; compila("../../gleam/sfondo", SG+"/sfondo.c", "-ljpeg", "-lm"); [shutil.copy(SG+"/"+x, D+"/gleam/") for x in os.listdir(SG) if x.endswith((".jpg", ".raw"))]; metti(DOC+"/.gleam", una([b"1 2 0 1 1\n", b"0 0 0 1 1\n", spazza(200), b"1 5 3 1 0\n"+DOC.encode()+b"/foto-1.jpg"]))
_y = open(RUN+"/ns/yt", encoding="utf-8").read(); _k = "    d = (s+\"\\n\").encode()\n"; assert _y.count(_k) == 1           # ogni tanto una riga di yt arriva rovinata
open(RUN+"/ns/yt", "w", encoding="utf-8").write(_y.replace(_k, _k+"    if random.random() < .02: d = random.choice([d[:random.randrange(len(d))]+b'\\n', os.urandom(60).replace(b'\\n', b' ')+b'\\n', d[:2]+b'9'*300+b'\\n', d.replace(b'\\t', b'\\t\\t\\t'), d.replace(b'\\t', b' '), d[:1]+b' -5 99999999999 -7 x\\n'])\n"))
_y = open(RUN+"/ns/yt", encoding="utf-8").read(); _k = "# ---- yt servizio"; assert _y.count(_k) == 1          # i mestieri di SpotifEight: brani e ascolta
shutil.copy(QUI+"/spe_finto.py", RUN+"/ns/spe_finto.py"); open(RUN+"/ns/yt", "w", encoding="utf-8").write(_y.replace(_k, f"if sys.argv[1:2] in (['brani'], ['ascolta']): exec(compile(open({RUN+'/ns/spe_finto.py'!r}, encoding='utf-8').read(), 'spe_finto.py', 'exec'))\n"+_k))
_f = open(RUN+"/ns/nsfb", encoding="utf-8").read(); _k = 'if sys.argv[1:3] == ["--app", "meteo"]:'; CAT = open(RAD+"/catalogo", "rb").read(); ICO = next((RAD+"/"+x for x in os.listdir(RAD) if x.startswith("icone-")), "")
metti(RUN+"/cat.finto", CAT); metti(RUN+"/cat.icone", spazza(72*72*4*3))
open(RUN+"/ns/nsfb", "w", encoding="utf-8").write(_f.replace(_k, f'''import random; _r = random.random()
if sys.argv[1:2] == ["--negozio"]:              # l'elenco delle app, e i pacchetti
    import shutil, time; time.sleep(_r*.3); es = sys.argv[-1]
    if sys.argv[3] == "catalogo": d = sys.argv[5]; os.makedirs(d, exist_ok=True); [(shutil.copy("{RUN}/cat."+a, d+"/~"), os.rename(d+"/~", d+"/"+b)) for a, b in (("finto", "catalogo"), ("icone", "icone"))]
    else: [(os.write(3, b"p %d\\n" % i), time.sleep(.05)) for i in range(0, 101, 25)]; open(sys.argv[-2], "wb").write(b"x")
    open(es, "w").write("OK\\n" if _r < .8 else "ERR "+"non va "*random.randrange(60)); os._exit(0)
if sys.argv[1:2] in (["--testo"], ["--app"]) and sys.argv[2:3] != ["posta"] and _r < .5:       # articoli, notizie, mappe, meteo, voci: a volte rotti, a volte niente
    o = sys.argv[-1]; b = b"OK\\n"+b"".join(b"\\t".join(random.choice([b"Titolo", b"http://s/1", b"testo "*random.randrange(60), b"", b"-9", b"99999999999", os.urandom(9)]) for _ in range(random.randrange(1, 7)))+b"\\n" for _ in range(random.randrange(120)))
    if _r > .46: os._exit(1)
    if o.startswith("{RUN}"): open(o, "wb").write(b if _r < .3 else b[:random.randrange(len(b)+1)] if _r < .4 else b"ERR "+os.urandom(200)); os._exit(0)
'''+_k))
open(RUN+"/ns/app", "w").write(f"#!{sys.executable} -IS\nimport os, random, time; time.sleep(.1); os.write(1, random.choice([b'', b'fatto\\n', b'Non va '*60+b'\\n', os.urandom(150)]))\n"); os.chmod(RUN+"/ns/app", 0o755)
srv = socket.socket(socket.AF_UNIX); srv.bind(RUN+"/suono.sock"); srv.listen(8)
def _beve(c):
    try:
        while c.recv(65536): time.sleep(.02)
    except OSError: pass
threading.Thread(target=lambda: [threading.Thread(target=_beve, args=(srv.accept()[0],), daemon=True).start() for _ in iter(int, 1)], daemon=True).start()

# ------------------------------------------------ il PC: Chrome per il Navigatore, e le pagine del Pannello
W_ = random.Random(SEME+1); fermo = False       # per conto loro, su altri fili: numeri a caso separati, cosi' le mosse restano le stesse
def _numero(a=0, b=700): return str(W_.choice([0, 1, -1, -50, 1024, 5000, 99999999999, "", "x"]) if W_.random() < .12 else W_.randrange(a, b))
def _testo(): return W_.choice(["", "Una riga", "città "*W_.randrange(40), "x"*W_.randrange(900), "a\x1fb\x1fc", "•…‹›←↑→↓", "\U0001f600 così", "12%"])
def pc_navi(porta=3132):                        # Chrome, e con 3133 Geary
    F = Foglio(1024, 676)
    while not fermo:
        c = PC(attesa=2, saluta=W_.random() < .95, porta=porta); t = time.time()+W_.random()*25
        while c.s and time.time() < t and not fermo:
            k = W_.random(); c.leggi()
            try:
                if k < .35: x, y = W_.randrange(0, 1000, 8), W_.randrange(0, 660, 8); c.quadro(F, x, y, W_.randrange(8, 1025-x), W_.randrange(8, 677-y), W_.randrange(2), WH=W_.choice([None, None, None, (768, 932), (1024, 676), (100, 100), (9000, 9000)]))
                elif k < .7: c.manda(W_.choice("TMEKBGWCOX") if W_.random() < .96 else W_.choice("XZ\x01"), W_.choice([_testo(), "1", "0", "1 text 300 200 2 20", "1 "+" ".join(_numero() for _ in range(5)), "pronto", "manca", "pagina https://a.it/"+_testo(), "pagina -", "no "+_testo(), "si a b", "manca geary"]))
                elif k < .72: c.crudo(struct.pack("<IB", W_.choice([0, 5, 1 << 31, 4 << 20, 70000]), W_.randrange(256))+os.urandom(W_.randrange(400)))
                elif k < .8: c.manda("A", bytes(W_.randrange(9000)*4))
            except (OSError, ValueError): break
            time.sleep(W_.choice([.01, .05, .2]))
        c.via(); time.sleep(W_.random()*2)
_COL = "abcdefghijklmnopqrstuvwxyzABCDEFG"
def _riga():
    n = _numero; c = lambda: W_.choice(_COL) if W_.random() < .95 else W_.choice("Z ?9"); f = lambda: W_.choice("01234569"); i = lambda: W_.choice(["id1", "id2", "sfondo", "x"*W_.randrange(60), "-"])
    return W_.choice([lambda: f"r {c()} {n(0, 40)} {n()} {n()} {n()} {n()}", lambda: f"l {n()} {n()} {n()}", lambda: f"t {f()} {n(0, 3)} {c()} {n()} {n()} {n()} {_testo()}", lambda: f"+ {f()} {c()} {n(0, 20)} {_testo()}", lambda: f"p {f()} {c()} {n()} {n()} {n()} {n(0, 9)} {_testo()}",
        lambda: f"s {c()} {n()} {n()} {n(-1, 60)}", lambda: f"b {c()} {c()} {n()} {n()} {n(-1, 60)}", lambda: f"g {c()} {n()} {n()} {n()} {n(0, 1000)}", lambda: f"G {c()} {n(0, 2)} {n()} {n()} {n()} {n()} "+"".join(W_.choice("0123456789abcdefXz") for _ in range(W_.randrange(400))),
        lambda: f"i {n()} {n()} {n()} {n()} {n(0, 30)}", lambda: f"B {n(0, 7)} {n()} {n()} {n()} {n()} {n(-1, 60)} {i()} {_testo()}", lambda: f"T {n()} {n()} {n()} {n()} {n(-1, 60)} {i()} {_testo()}", lambda: f"L {n()} {n()} {n(0, 2)} {i()}",
        lambda: f"H {n(0, 30)} {n()} {n()} {n()} {n()} {i()}", lambda: f"V {n()} {n()} {n()} {n(0, 1001)} {i()}", lambda: os.urandom(30).decode("latin1").replace("\n", " ")])()
def pc_pan():
    import base64
    while not fermo:
        x = socket.socket(); x.settimeout(1)
        try: x.connect(("127.0.0.1", 3131))
        except OSError: x.close(); time.sleep(.2); continue
        x.settimeout(.02); t = time.time()+W_.random()*25; o = ["V 1 pc-di-prova" if W_.random() < .95 else "V 9 nuovo", "N 4 0"]+[f"n {i} {W_.choice(['home', 'lock', '-', 'niente'])} Pagina {i}" for i in range(4)]+["Z"]
        while time.time() < t and not fermo:
            for _ in range(W_.randrange(1, 4)):
                k = W_.random()
                if k < .7: o += [f"Q {_numero(0, 24)} {_numero()} {_numero()} {_numero(1, 700)} {_numero(1, 600)}"]+[_riga() for _ in range(W_.randrange(20))]+["."]
                else: o.append(W_.choice([f"X {_numero(0, 24)}", "A 1", "A 0", "M "+_testo(), f"N {_numero(0, 13)} {_numero(0, 12)}", f"n {_numero(0, 13)} home "+_testo(), "Z", "K 5", f"I {_numero(1, 128)} 8 "+base64.b64encode(os.urandom(W_.randrange(2000))).decode(), "I 16 16 "+base64.b64encode(os.urandom(512)).decode(), "", ".", _riga()]))
            try: x.sendall(("\n".join(o)+"\n").encode("utf-8", "replace")); o = []
            except OSError: break
            try:
                if not x.recv(4096): break
            except socket.timeout: pass
            except OSError: break
            time.sleep(W_.choice([.02, .1, .4]))
        x.close(); time.sleep(W_.random())
for f in (pc_navi, lambda: pc_navi(3133), pc_pan): threading.Thread(target=f, daemon=True).start()

# ------------------------------------------------ le mosse
fuori = {}                                      # le app tolte, che poi tornano
def tocco(x, y, h=.015, a=.015): tap(max(0, min(1023, x)), max(0, min(767, y)), h, a)
qui = lambda: (ri(1024), ri(768))
def di_un(b): return (b[2]+ri(max(1, b[4])), b[3]+ri(max(1, b[5])))
def fis_(x, y): v = VERSO[0]; return (x, y) if v == 0 else (1023-x, 767-y) if v == 1 else (y, 767-x) if v == 2 else (1023-y, x)        # i pulsanti sono come li si guarda, i tocchi come sullo schermo
VERSO = [0]
def pulsante(quanti=1, tieni=.015):
    for _ in range(quanti):
        b = [b for b in pulsanti() if b[0] >= 0]
        if b: tocco(*fis_(*di_un(una(b))), tieni); time.sleep(una([0, 0, .02, .08]))
def tira(a, b, n=None, dt=.01, a_=.012): drag(a, b, n or ri(2, 14), dt, a_)
def due():
    global cnt; c, r0, r1 = qui(), ri(20, 400), ri(5, 500); a = (c[0]-r0//2, c[1]); cnt += 1; put(*a, 1, *a); time.sleep(.012)
    for i in range(ri(2, 12)): r = r0+(r1-r0)*i//11; put(c[0]-r//2, c[1], 1, *a, due=(c[0]+r//2+ri(-20, 21), c[1]+ri(-60, 61))); time.sleep(.012)
    put(*c, 0, *a); time.sleep(.012)
def casa(): wr(RUN+"/tasti", "1"); time.sleep(.12); wr(RUN+"/tasti", "0"); time.sleep(.15)
def apri_app():                                 # da qualunque punto: accende, sblocca, va alla Home e apre un'app, tutte con la stessa probabilita'
    if VERSO[0]: VERSO[0] = 0; wr(RUN+"/sensori", "300 -16000 0"); time.sleep(1)
    casa(); tira((310, 650), (760, 650), 8)
    if schermo() != "HOME": time.sleep(.5); casa()               # due volte di fila sarebbero le app recenti
    b = [b for b in pulsanti() if (b[6] in SOLO if SOLO else b[0] > 0 and b[5] > 90)]
    if b: b = una(b); tocco(*di_un(b)); aperte[b[6]] = aperte.get(b[6], 0)+1; time.sleep(una([.05, .2, .5]))
    if R() < .2: ruota()
def tastiera():
    for _ in range(ri(3, 25)): tocco(ri(10, 1014), ri(425, 705) if R() < .85 else ri(372, 416), .01, .01)
def tasto():
    for m in (ri(16) if R() < .3 else una([1, 1, 1, 2, 4, 8, 3]), 0): wr(RUN+"/tasti", str(m)); time.sleep(una([.03, .05, .1, 1.7 if R() < .2 else .1]))
def ruota(): VERSO[0] = una([1, 2, 2, 3]); wr(RUN+"/sensori", "%d %d %d" % (una([5, 300, 60000]), *[(-16000, 0), (16000, 0), (0, 16000), (0, -16000)][VERSO[0]])); time.sleep(1)
def file_rovinato():                            # quello che un'app o il sistema legge: suo, dell'utente, o arrivato da Google e dallo store
    v = [d+"/"+x for d, _, f in os.walk(RUN) for x in f if "/ns" not in d and "/tls" not in d and not x.endswith("~") and x not in ("pulsanti", "touch.dat", "wifi.ok", "bb", "tasti", "sensori", "cat.finto", "web.img") and not x.startswith(("asan", "ubsan"))]
    f = una([x for x in v if una(("google", "YouTube", "SpotifEight", "negozio", "posta", "doc/", ".conf", "agenda", "contatti")) in x] or v)
    try: metti(f, storto(open(f, "rb").read()) if R() < .9 else b"") if R() < .93 else os.remove(f)
    except OSError: pass
def app_via():                                  # come aggiornando o togliendo un'app mentre la si usa
    if fuori and R() < .7: i = una(list(fuori)); os.rename(fuori.pop(i), APP+"/"+i)
    elif len(fuori) < 4: i = una(sorted(os.listdir(APP))); d = D+"/via-"+i; os.rename(APP+"/"+i, d); fuori[i] = d
    else: i = una(sorted(os.listdir(APP))); os.utime(f"{APP}/{i}/{i}.mod"); os.utime(APP)
def google_():
    k = ri(5); q = ",".join(x for x in ("posta", "agenda", "contatti", "youtube") if R() < .7) or "agenda"
    if k < 3: metti(RUN+"/google.nuovo", (si(g.rinnovo(), q)[3:]+"\n").encode() if k else storto(si(g.rinnovo(), q)[3:].encode()))
    elif k == 3: metti(RUN+"/google.gettone", una([b"OK 99999999999 abc\n", b"ERR "+spazza(90), spazza(3000), b"OK\n"]))
    else: open(RUN+"/google.vuole", "wb").write(una([b"", b"1", spazza(50)]))
def mondo():
    k = ri(12)
    if k == 0: metti(WIFI, b"10.0.0.7\n")
    elif k == 1: os.path.exists(WIFI) and os.remove(WIFI)
    elif k == 2: wr(SYS_+"/power_supply/battery/capacity", str(una([4, 9, 19, 50, 100, 101, -3]))+"\n"); wr(SYS_+"/power_supply/battery/status", una(["Charging", "Discharging", "Full", ""])+"\n")
    elif k == 3: metti(RUN+"/memoria.stato", una([b"ok 77408 30171136", b"errore", b"pieno 30171136 30171136", b"salvo 1 1", b"ok 5 0", spazza(60)]))
    elif k == 4: metti(RUN+"/carica.stato", una([b"pc 500", b"alimentatore 1000", b"batteria 0", b"x", b""])); wr(CAVO, una(["1\n", "1\n", "0\n"]))
    elif k == 5: subprocess.run(["pkill", "-9", "-f", RUN+"/ns/"+una(["nsfb", "video", "foto", "musica", "pdf", "yt", "nv", "cornice"])])
    elif k == 6: modo(una(["", "", "", "errore", "vuoto", "rotto", "breve", "lento", "matto", "muto"])) if "modo" in globals() else wr(RUN+"/ns/yt.modo", una(["", "", "", "errore", "vuoto", "rotto", "breve", "lento", "matto", "muto"]))
    elif k == 7: google_()
    elif k == 8: app_via()
    elif k == 9: metti(RUN+"/cat.finto", CAT if R() < .5 else storto(CAT))
    else: file_rovinato()
MOSSE = [(60, "pulsante", lambda: pulsante(ri(1, 6))), (8, "tocco", lambda: tocco(*qui())), (6, "tira", lambda: tira(qui(), qui())), (3, "lancia", lambda: tira(qui(), qui(), 3, .008)), (4, "fermo", lambda: pulsante(1, una([.45, .6, .9]))), (3, "due", due), (7, "tastiera", tastiera),
    (1, "casa", casa), (2, "recenti", lambda: tira((ri(1024), 766), (ri(1024), ri(100, 640)), 6)), (2, "alto", lambda: tira((ri(1024), 2), (ri(1024), ri(100, 640)), 6)), (2, "tasto", tasto), (9, "mondo", mondo), (1, "aspetta", lambda: time.sleep(R()))]
aperte, visti, guasti, storia, n, avvii = {}, {}, {}, [], 0, 0; pesi = [m[0] for m in MOSSE]
def avvia():
    global p, avvii; avvii += 1; [os.path.exists(RUN+"/"+x) and os.remove(RUN+"/"+x) for x in ("app.guaste", "app.caduta", "pulsanti", "codice")]      # niente app messe da parte, e niente codice scelto a caso
    p = subprocess.Popen([EXE], stdout=open(D+"/uscita", "w"), stderr=subprocess.STDOUT, env={}); time.sleep(1.2)
def alive(): return p.poll() is None
wr(WIFI, "10.0.0.7\n"); wr(CAVO, "1\n"); wr(RUN+"/sensori", "300 -16000 0"); avvia(); dopo = ri(250, 700); cambio = 0; google_()
while time.time()-T0 < SEC:
    if not alive():
        u = open(D+"/uscita", errors="replace").read(); m = re.findall(r"guasto: (\S+) (\d+) ([0-9a-f]+)", u); k = m[-1] if m else ("uscita", str(p.returncode), "0")
        if m or p.returncode: guasti.setdefault(k, []).append(" ".join(storia[-14:])+" || "+" ".join(f"{a}:{b}" for a, b in re.findall(r"pila: (\S+) ([0-9a-f]+)", u))+" ## "+" ".join(re.findall(r"dato: .*", u)))
        avvia(); dopo = n+ri(250, 700); cambio = n
    elif n >= dopo:                             # ogni tanto da capo, coi file com'e' capitato che siano
        os.kill(p.pid, 15 if R() < .5 else 9); p.wait(); R() < .3 and metti(RUN+"/ui.conf", una([spazza(200), b" ".join(b"%d" % una([0, 1, 2, 3, 7, 40, -5, 999999]) for _ in range(28))])); avvia(); dopo = n+ri(250, 700); cambio = n
    if n >= cambio: storia.append("app"); apri_app(); cambio = n+ri(5, 45)
    m = random.choices(MOSSE, pesi)[0]; s_ = schermo(); visti[s_] = visti.get(s_, 0)+1; storia.append(f"{m[1]}@{s_}"); n += 1
    try: m[2]()
    except (OSError, ValueError) as e:
        if not isinstance(e, FileNotFoundError): print("la prova:", m[1], repr(e)[:200])
fermo = True
print(f"seme {SEME}: {n} mosse in {SEC} s, {avvii} avvii, {len(visti)} schermate: "+" ".join(f"{k}={v}" for k, v in sorted(visti.items(), key=lambda x: -x[1]))+" | aperte: "+" ".join(f"{k}={v}" for k, v in sorted(aperte.items())))
for (chi, seg, pc), s in guasti.items(): print(f"GUASTO {chi} {seg} {pc} volte={len(s)} | {s[0]}")
for x in guai(): print("PROGRAMMA", x)
sys.stdout.flush(); p.kill(); os._exit(1 if guasti or guai() else 0)
