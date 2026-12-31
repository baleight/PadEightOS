#!/usr/bin/env python3
"""Prova ipadui sul PC: framebuffer, touch.dat e /proc finti; shell vera su pty.

Uso: test_ipadui.py <ipadui.host> <cartella> [cartella-screenshot]
La cartella e' quella compilata nel binario: fb, run/, proc/ (vedi build-userland.sh).
I segnali ai processi finiscono in run/kills, non a processi veri."""
import os, re, shutil, signal, struct, subprocess, sys, threading, time, urllib.request, zlib
signal.signal(signal.SIGINT, signal.SIG_DFL)     # lanciata in sottofondo lo eredita ignorato, e il ^C del terminale finto non funzionerebbe
EXE, D = map(os.path.abspath, sys.argv[1:3]); SHOT = sys.argv[3] if len(sys.argv) > 3 else None
W, H = 1024, 768; FB, RUN, PROC = D+"/fb", D+"/run", D+"/proc"; TD = RUN+"/touch.dat"
if os.access("/dev/tty0", os.W_OK): sys.exit("rifiuto: /dev/tty0 scrivibile")
SYS_ = D+"/sys"
for d in (RUN, PROC, SYS_): shutil.rmtree(d, True); os.makedirs(d)
for d, f in (("power_supply/battery", {"capacity": 87, "status": "Charging", "voltage_now": 3980000, "temp": 281}), ("backlight/backlight", {"max_brightness": 63, "brightness": 63})):
    os.makedirs(f"{SYS_}/{d}"); [open(f"{SYS_}/{d}/{k}", "w").write(f"{v}\n") for k, v in f.items()]
DOC = RUN+"/doc"
with open(RUN+"/bb", "w") as f:                 # busybox finto: ping e httpd
    f.write(f"""#!/bin/sh
case $1 in
ping) echo "PING $7"; sleep 1; echo "4 packets received" ;;
httpd) exec {sys.executable} -I -m http.server --bind 127.0.0.1 -d $6 $4 ;;
esac
""")
os.chmod(RUN+"/bb", 0o755)
os.makedirs(RUN+"/ns")
open(RUN+"/internet.conf", "w").write("1 2 1 0 0\n\n")       # Internet: apre la nostra pagina iniziale e non mostra la barra; la barra e le scelte: test_internet.py
with open(RUN+"/ns/nsfb", "w") as f:            # browser finto: stesso dialogo di ipad_gui.h
    f.write(f"""#!{sys.executable} -I
import os, sys
if sys.argv[1:3] == ["--app", "meteo"]:         # il meteo: risposta finta, subito
    import time; proxy, _, city, out = sys.argv[3:7]; open(os.path.dirname(out)+"/meteo.arg", "a").write(proxy+"|"+city+"\\n"); time.sleep(.3)
    g = [time.strftime("%Y-%m-%d", time.gmtime(time.time()+86400*i)) for i in range(6)]
    open(out, "w").write("ERR Città non trovata\\n" if city.startswith("Ness") else "OK\\n%s\\nProva, Italia\\nT %d 62 59 90 %d 1\\n" % (city, 94 if city == "Roma" else -36, 3 if city == "Roma" else 71)
                         + "".join("D %s %d %d %d %d\\n" % (d, c, 120+i*10, -5+i*10, i*10) for i, (d, c) in enumerate(zip(g, (3, 0, 61, 95, 45, 75)))))
    os._exit(0)
if sys.argv[1:2] in (["--testo"], ["--app"]):   # la pagina in forma di testo, o quello che chiede un'app
    import time; proxy, mode, url, out = a = sys.argv[3:7] if sys.argv[1] == "--app" else [sys.argv[2], "art", *sys.argv[3:5]]; open(os.path.dirname(out)+"/leggi.arg", "a").write("|".join(a[:3])+"\\n"); time.sleep(.3)
    open(out, "w").write("ERR In questa pagina non c'è un testo da leggere\\n" if "192.168" in url else "OK\\nTitolo della pagina\\n" + "Un capoverso di prova che riempie la pagina e va a capo più volte.\\n" * 40); os._exit(0)
S = os.environ["NSIPAD_SHM"]; R = os.path.dirname(S)
def ev(s): os.write(3, (s+"\\n").encode())
G = [int(sys.argv[sys.argv.index(k)+1]) for k in ("-w", "-h")]
def paint(c): f = open(S, "r+b" if os.path.exists(S) else "wb"); f.truncate(768*932*4); f.write(bytes((c, c, c, 0))*(G[0]*G[1])); f.close(); ev("D 0 0 %d %d" % tuple(G))
open(R+"/web.arg", "w").write(sys.argv[-1]); pos = 0; cur = sys.argv[-1]; ev("L 1"); paint(200); ev("U "+sys.argv[-1]); ev("M Pagina iniziale"); ev("N 0 0"); ev("P 0 2000"); ev("L 0")
TB = {{0: [cur, 200, "Pagina iniziale"]}}; on = 0                         # le schede (schede.h): indirizzo, colore, titolo
def elenco(): ev("J %d %s" % (on, " ".join(map(str, TB)))); [ev("j %d 0 %s %s" % (i, v[0], v[2])) for i, v in TB.items()]
elenco()
for l in sys.stdin:
    open(R+"/web.cmd", "a").write(l); c, _, a = l.strip().partition(" ")
    if c in ("n", "b", "t", "x"):
        i = int(a.split()[0]); TB[on][0] = cur
        if c in "nb": TB[i] = [a.split()[1], 130+10*i, "Scheda %d" % i]
        if c in "nt": on = i
        if c == "x": on = int(a.split()[1]) if on == i else on; del TB[i]
        elenco()
        if c != "b": cur = TB[on][0]; pos = 0; ev("U "+cur); ev("M "+TB[on][2]); ev("L 0"); ev("z 100"); ev("N 0 0"); ev("P 0 2000"); ev("C 0 0 0 0"); paint(TB[on][1])
        continue
    if c == "G": ev("U "+cur); cur = a; TB[on] = [a, 120, "Titolo di prova"]; ev("L 1"); ev("U "+a); ev("M Titolo di prova"); paint(120); ev("N 1 0"); ev("L 0"); elenco()
    if c == "T": ev("C 1 100 640 20" if int(a.split()[1]) > 300 else "C 0 0 0 0")
    if c == "V": pos = max(0, min(2000, pos+int(a.split()[2]))); paint(50+pos//20); ev(f"P {{pos}} 2000")
    if c == "B": ev("U "+cur); ev("N 0 1"); cur = "file:///inizio"; ev("U "+cur)      # come NetSurf: prima riannuncia la pagina che lascia
    if c == "W": G = [int(x) for x in a.split()]; ev("W "+a); paint(170)
    if c == "Z": paint(90); ev("Z 1")
    if a == "crash": os._exit(3)
""")
os.chmod(RUN+"/ns/nsfb", 0o755)
with open(RUN+"/ns/video", "w") as f:           # lettore finto: stesso dialogo di video.c
    f.write(f"""#!{sys.executable} -I
import os, select, sys, time
S = os.environ["NSIPAD_SHM"]; R = os.path.dirname(S); f = open(S, "r+b")
def ev(s): os.write(3, (s+"\\n").encode())
G = [int(x) for x in sys.argv[6:8]]
def paint(c):
    if G[0] == 1024: f.seek(50*4096); f.write(bytes((c, c, c, 255))*(1024*576)); f.flush(); ev("D 0 50 1024 576")
    else: f.seek(0); f.write((bytes((200, 0, 0, 255))*384+bytes((c, c, c, 255))*384)*432); f.flush(); ev("D 0 0 768 432")
open(R+"/video.arg", "w").write(sys.argv[3])
if "rotto" in sys.argv[3]:                      # esce dopo il primo evento: rispondere "N" non deve chiudere l'interfaccia
    os.close(0); ev("D 0 0 %d %d" % tuple(G)); ev("E Il file e' rovinato"); ev("F"); time.sleep(.6); os._exit(1)
if "finisce" in sys.argv[3]:                    # quando il test lo dice, saluta ed esce subito
    paint(90)
    while not os.path.exists(R+"/video.via"): time.sleep(.02)
    ev("P 1000 1000"); ev("F"); os._exit(0)
ev("L 1"); ev("L 0"); ev("P 10000 100000"); paint(90); pa = 0
while (b := os.read(0, 4096)):
    for l in b.decode().split("\\n")[:-1]:
        open(R+"/video.cmd", "a").write(l+"\\n")
        if l[:2] == "P ": pa = int(l[2:]); ev(f"S {{pa}}")
        if l[0] == "J": ev("L 0")
        if l[0] == "O": G = [int(x) for x in l[2:].split()]; ev("W "+l[2:]); paint(90)
    if not pa: select.select([], [], [], .04); paint(90)
""")
os.chmod(RUN+"/ns/video", 0o755)
with open(RUN+"/ns/wifi", "w") as f:            # /bin/wifi finto
    f.write(f"""#!/bin/sh
echo "$1" >>{RUN}/wifi.cmd
case $1 in cerca) echo "S Cerco le reti..."; sleep .5
 printf '00:11:22:33:44:55\\t2412\\t-70\\t[WPA2-PSK-CCMP][ESS]\\tCasa \\\\xc3\\\\xa8 mia\\n00:11:22:33:44:56\\t2412\\t-50\\t[WPA2-PSK-CCMP][ESS]\\tVicino\\n00:11:22:33:44:57\\t2412\\t-60\\t[ESS]\\tBar\\n00:11:22:33:44:58\\t5180\\t-40\\t[WPA2-PSK-CCMP][ESS]\\tCasa \\\\xc3\\\\xa8 mia\\n00:11:22:33:44:59\\t5180\\t-80\\t[WPA2-EAP-CCMP][ESS]\\tUfficio\\n'
 echo "S Tocca una rete per collegarti";;
collega) echo "S Mi collego..."; sleep .3; if grep -q sbagliata {RUN}/wpa.conf; then rm -f {RUN}/wifi.ok; echo "E Collegamento non riuscito: controlla la password"; exit; fi
 echo 10.0.0.7 >{RUN}/wifi.ok; echo "K 10.0.0.7"; echo "N $(sed -n 's/^ ssid=//p;/ssid/q' {RUN}/wpa.conf | sed 's/../\\\\x&/g')";;
pausa) rm -f {RUN}/wifi.ok; : >{RUN}/wifi.pausa;;
riprendi) sleep .3; echo 10.0.0.7 >{RUN}/wifi.ok; rm -f {RUN}/wifi.pausa; echo "K 10.0.0.7"; echo "N Vicino";;
spegni) rm -f {RUN}/wifi.ok;; esac
""")
os.chmod(RUN+"/ns/wifi", 0o755)
with open(RUN+"/ns/alim", "w") as f: f.write(f'#!/bin/sh\necho "$1" >>{RUN}/alim.cmd\n')
os.chmod(RUN+"/ns/alim", 0o755)
RAD = os.path.dirname(os.path.abspath(os.environ.get("APP") or os.path.dirname(os.path.abspath(__file__))+"/../app"))       # la cartella con app/, foto/, musica/, video/, pdf/: questi sorgenti, o AppStorEight
FOTO = RAD+"/foto/foto.c"
subprocess.run(["gcc", "-O2", "-w", "-o", RUN+"/ns/foto", FOTO, "-ljpeg", "-lpng"], check=True)     # quello vero, con le librerie del PC
def vc(): return (rd(RUN+"/video.cmd") or "").split("\n")[:-1]
def vk(): return [c for c in vc() if c != "N"]      # senza le conferme dei fotogrammi
open(FB, "wb").write(bytes(W*H*4)); open(TD, "wb").close()

tick = 0
procs = {1: ("init", 0, 1), 2: ("kthreadd", 0, 2), 9: ("kworker/0:1", 2, 3), 56: ("init", 1, 90), 59: ("touchd", 56, 91),
         68: ("tcpsvd", 1, 95), 70: ("ipadui", 1, 96), 500: ("vittima", 1, 5000)}
procs.update({600+i: ("sleep", 68, 6000+i) for i in range(20)})
def wr(p, s): os.makedirs(os.path.dirname(p), exist_ok=True); open(p+"~", "w").write(s); os.replace(p+"~", p)
def fakeproc():
    global tick; tick += 1
    wr(PROC+"/uptime", f"{3700+tick}.10 1.0\n")
    wr(PROC+"/meminfo", "MemTotal: 228844 kB\nMemFree: 200000 kB\nMemAvailable: 160000 kB\n")
    wr(PROC+"/net/dev", f"Inter-|\n face |\n  lo: 1 1 0 0 0 0 0 0 1 1\n  usb0: {tick*50000} 9 0 0 0 0 0 0 {tick*200000} 9 0 0\n")
    wr(PROC+"/sys/kernel/osrelease", "6.17.0-prova\n")
    for d in os.listdir(PROC):
        if d.isdigit() and int(d) not in procs: shutil.rmtree(PROC+"/"+d)
    for p, (n, pp, st) in list(procs.items()):
        c = tick*{"vittima": 25, "calmo": 15}.get(n, 0)
        wr(f"{PROC}/{p}/stat", f"{p} ({n}) S {pp} 1 1 0 -1 0 0 0 0 0 {c} 0 0 0 20 0 1 0 {st} 1000 {p} 0\n")
    # il totale per ultimo: questo orologio e quello dell'interfaccia vanno ognuno per conto suo, e chi legge a meta'
    # deve vedere il totale fermo, non il totale avanti e i processi ancora fermi (la "vittima" risultava allo 0%)
    wr(PROC+"/stat", f"cpu  {tick*30} 0 {tick*10} {tick*60} 0 0 0 0 0 0\ncpu0 1 1 1\n")
cal = [0, 14744, 0, 19660]
def sens(x, y): return round((767-y)*14744/767), round((1023-x)*19660/1023)
cnt = 0
def put(x, y, dn, x0, y0, lost=False, due=None):       # due = (x, y) del secondo dito
    r = [*sens(x, y), dn, cnt, *((-30000, -30000) if lost else sens(x0, y0))]; k = r[0]^r[1]^r[2]^r[3]^r[4]^r[5]
    q = [*sens(*due), 1] if due else [0, 0, 0]
    with open(TD, "r+b") as f: f.write(struct.pack("<11i", *r, k, *q, k^q[0]^q[1]^q[2]))
class Cel(int):                                 # una coordinata di una casella della Home: sa anche in quale pagina sta (.pg)
    def __new__(c, v, pg): o = int.__new__(c, v); o.pg = pg; return o
    def __rsub__(s, a): return Cel(a-int(s), s.pg)       # da verticale a schermo vero (fis)
def pagina_home(): r = (rd(RUN+"/pagina_home") or "").split(); return [int(x) for x in r] if len(r) == 3 else [-1, 1, 5]
def alla_pagina(x, y):                          # se x, y e' una casella di un'altra pagina, ci si va coi pallini
    global cnt; pg = getattr(x, "pg", getattr(y, "pg", None))
    if pg is None or schermo() != "HOME": return
    for _ in range(8):
        q, n, co = pagina_home()
        if q == pg or pg >= n: return
        px = -55 if q > pg else 55; a = (512+px, 737) if co == 5 else (993, 767-384-px) if globals().get("verso", 2) == 2 else (30, 384+px)
        cnt += 1; put(*a, 1, *a); time.sleep(.04); put(*a, 0, *a); wait(lambda: pagina_home()[0] != q, 1); time.sleep(.12)
def tap(x, y, hold=.05, after=.25):
    global cnt; alla_pagina(x, y)
    cnt += 1; put(x, y, 1, x, y); time.sleep(hold); put(x, y, 0, x, y); time.sleep(after)
def drag(a, b, n=12, dt=.02, after=.3):
    global cnt; cnt += 1
    for i in range(n+1): put(a[0]+(b[0]-a[0])*i//n, a[1]+(b[1]-a[1])*i//n, 1, *a); time.sleep(dt)
    put(*b, 0, *a); time.sleep(after)
def sblocca(): drag((310, 650), (760, 650))
def fb(): return open(FB, "rb").read()
def region(d, x, y, w, h): return b"".join(d[((y+j)*W+x)*4:((y+j)*W+x+w)*4] for j in range(h))
def shot(name):
    if not SHOT: return
    d = fb(); rows = b"".join(b"\0"+b"".join(bytes((d[o+2], d[o+1], d[o])) for o in range(y*W*4, (y+1)*W*4, 4)) for y in range(H))
    ch = lambda t, b: struct.pack(">I", len(b))+t+b+struct.pack(">I", zlib.crc32(t+b))
    open(f"{SHOT}/{name}.png", "wb").write(b"\x89PNG\r\n\x1a\n"+ch(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))+ch(b"IDAT", zlib.compress(rows))+ch(b"IEND", b""))
bad = 0
def check(name, ok, extra=""):
    global bad; bad += not ok; print("OK  " if ok else "ERR ", name, extra if not ok else "", flush=True)
def wait(f, t=3):
    e = time.time()+t
    while time.time() < e:
        if f(): return True
        time.sleep(.03)
    return False
def kills(): return open(RUN+"/kills").read().split("\n")[:-1] if os.path.exists(RUN+"/kills") else []

# posizione dei tasti, dalla stessa disposizione di ipadui.c
KEY = {"left": (10+50*67//4-3, 422+4*58+26), "del": (10+58*67//4-3, 422+3*58+26)}
for y, (x0, s) in enumerate([(0, "`1234567890-="), (6, "qwertyuiop[]"), (7, "asdfghjkl;'"), (8, "zxcvbnm,./~")]):
    for i, c in enumerate(s): KEY[c] = (10+(x0+4*i+2)*67//4-3, 422+y*58+26)
for c, u, y in (("\\", 57, 1), ("\b", 56, 0), ("\t", 3, 1), ("ctrl", 3, 2), ("\n", 55, 2), ("shift", 4, 3), ("up", 54, 3), ("|", 8, 4), ("^C", 13, 4), (" ", 30, 4), ("hide", 46, 4)):
    KEY[c] = (10+u*67//4-3, 422+y*58+26)
SH = dict(zip('~!@#$%^&*()_+{}:"<>?', "`1234567890-=[];',./"))
def typ(s):
    for c in s:
        if c in KEY: tap(*KEY[c], .03, .04)
        else: tap(*KEY["shift"], .03, .04); tap(*KEY[SH.get(c, c.lower())], .03, .04)

HOME, BACK = (70, 740), (210, 740)
SY = {n: bytes(int(o, 8) for o in c.split("\\")[1:]).decode() for n, c in re.findall(r'^#define SY_(\w+) "((?:\\[0-7]{3})+)"', open(os.path.dirname(os.path.abspath(__file__))+"/../desktop/font_sy.h", encoding="utf-8").read(), re.M)}
def pulsanti():                                 # cio' che si puo' toccare adesso, dall'interfaccia: [(numero, aspetto, x, y, w, h, scritta, simbolo)]
    for _ in range(50):
        r = (rd(RUN+"/pulsanti") or "").split("\n")
        if len(r) > 1 and r[-2].startswith("fine|"): break
        time.sleep(.01)
    o = []
    for l in r[:-2]:
        *n, t = l.split("|", 6); o.append((*map(int, n), "".join(c for c in t if not 0xE000 <= ord(c) < 0xF900).strip(), next((k for k, v in SY.items() if v[0] in t), "")))
    return o
def quieto(t=5):                                # aspetta che lo schermo smetta di muoversi (un elenco che rallenta)
    a, k, fine = fb(), 0, time.time()+t
    while k < 3 and time.time() < fine: time.sleep(.08); b = fb(); k = k+1 if b[W*160:] == a[W*160:] else 0; a = b
def bt(t, n=0, attesa=3):                       # il centro dell'n-esimo pulsante con la scritta t, o col simbolo SY_t; nella Home lo cerca in tutte le pagine
    if schermo() == "HOME" and not ce(t):
        q, m, _ = pagina_home()
        for g in range(m):
            if g != q: alla_pagina(Cel(0, g), 0)
            if ce(t): break
    L = []; wait(lambda: L.append([b for b in pulsanti() if t in (b[6], b[7])]) or len(L[-1]) > n or -n > len(L[-1]) > 0, attesa)
    if not L or len(L[-1]) <= n: check(f"c'e' il pulsante {t}", False, [b[6] or b[7] for b in pulsanti()]); return (1, 1)
    b = L[-1][n]; return (b[2]+b[4]//2, b[3]+b[5]//2)
def ce(t): return any(t in (b[6], b[7]) for b in pulsanti())
def aspetto(t): return next(("norm acc red key mod on tile row sw off out txt ico find chip chon fab dis".split()[b[1]] for b in pulsanti() if t in (b[6], b[7])), None)
_ui = open(os.path.dirname(os.path.abspath(__file__))+"/../desktop/ipadui.c", encoding="utf-8").read(); NB = {}; [NB.__setitem__(n, eval(e, dict(NB)) if e else max(NB.values(), default=-1)+1 if not NB else NB[list(NB)[-1]]+1) for n, e in re.findall(r"\b(B_\w+)(?: = ([\w +]+))?", re.search(r"enum \{ B_NONE.*?\};", _ui, re.S).group(0))]; B_ROW = NB["B_ROW"]; SCHERMI = re.search(r"enum \{ (S_HOME, .*?)\}", _ui, re.S).group(1).replace("S_", "").split(", ")
def schermo(): r = (rd(RUN+"/pulsanti") or "").split("\n"); n = int(r[-2][5:]) if len(r) > 1 and r[-2].startswith("fine|") else -1; return SCHERMI[n] if 0 <= n < len(SCHERMI) else str(n)       # la schermata di adesso: "HOME", "READ"...
def riga_file(k, x=300): return (x, 120+56*k)   # la riga k di File (F_Y, F_ROW)
def bi(n, attesa=3):                            # il centro del pulsante col numero n, anche per nome: bi("B_SWMODE")
    n = NB[n] if isinstance(n, str) else n; L = []; wait(lambda: L.append([b for b in pulsanti() if b[0] == n]) or L[-1], attesa)
    if not L or not L[-1]: check(f"c'e' il pulsante numero {n}", False, [b[0] for b in pulsanti()]); return (1, 1)
    b = L[-1][0]; return (b[2]+b[4]//2, b[3]+b[5]//2)
def riga_n(i): return bi(B_ROW+i)               # la riga i di un elenco
CASE = "web posta tube video foto wallpaper cornice sendeight musica spotifeight libri giochi agenda contatti note meteo mappe notizie wiki orol calc draw file net sys mon term pannello".split()
def cella(i, n=28, v=0):                         # il centro della casella i della Home, che sa la sua pagina; v: in verticale (come in casa.h)
    co, ro, w, h = (4, 5, 192, (968-112)//5) if v else (5, 4, 204, (712-112)//4); k = i % 20
    return Cel((2 if not v else 0)+k % co*w+w//2, i//20), Cel(112+k//co*h+h//2-14, i//20)
CA = {n: cella(i) for i, n in enumerate(CASE)}  # le caselle della Home, con tutte le app
API = int(re.search(r"^#define APP_API (\d+)", open(os.path.dirname(os.path.abspath(__file__))+"/../desktop/app.h", encoding="utf-8").read(), re.M).group(1))
_tema = open(os.path.dirname(os.path.abspath(__file__))+"/../desktop/tema_dati.h", encoding="utf-8").read(); RUOLI = re.search(r"enum \{ (.*?), C_N \}", _tema).group(1).replace("C_", "").split(", ")
_nums = lambda k: [int(x, 16) for x in re.findall(r"0x([0-9a-f]{6})", _tema[_tema.index(k):])]; _ruoli, _icone = _nums("as_roles["), _nums("as_icon[")
def ruolo(n, scuro=0, tinta=0): return _ruoli[(tinta*2+scuro)*len(RUOLI)+RUOLI.index(n)]        # il colore di un ruolo della tavolozza: ruolo("ACCENT")
def tinta(h, sopra=0, scuro=0): return _icone[(h*2+scuro)*2+sopra]                              # le tinte delle icone: il fondo, o quello che ci sta sopra
WEB, TUBE, VIDEOA, FOTOA, MUSICA, LIBRI, GIOCHI, CALEND, FILE, NOTE, DRAW, OROL, CALC, TERM, MON, NET, SYS = [CA[n] for n in "web tube video foto musica libri giochi agenda file note draw orol calc term mon net sys".split()]
# "Nuova nota" e "Nuovo disegno", negli elenchi da cui si comincia
def nota_nuova(): tap(*NOTE); time.sleep(.15); tap(931, 740)
def foglio_nuovo(): tap(*DRAW); time.sleep(.15); tap(931, 740)
IT = dict(KEY)                                  # tastiera italiana delle Note
for y, (x0, s) in enumerate([(0, "\\1234567890'ì"), (6, "qwertyuiopè+"), (7, "asdfghjklòà"), (8, "zxcvbnm,.-<")]):
    for i, c in enumerate(s): IT[c] = (10+(x0+4*i+2)*67//4-3, 422+y*58+26)
IT["ù"] = (10+57*67//4-3, 422+58+26); IT["del"] = (10+58*67//4-3, 422+3*58+26); IT["left"] = (10+50*67//4-3, 422+4*58+26)
IT["~"] = (10+18*67//4-3, 422+4*58+26); IT["/"] = (10+3*67//4-3, 422+4*58+26); IT[":"] = (10+8*67//4-3, 422+4*58+26)
def vicino(a, b):                               # stesso comando, coordinate entro 2 pixel
    a, b = a.split(), b.split(); return a[0] == b[0] and all(abs(int(x)-int(y)) <= 2 for x, y in zip(a[1:], b[1:]))
def scrivi(s):
    for c in s:
        if c in IT: tap(*IT[c], .03, .04)
        else: tap(*IT["shift"], .03, .04); tap(*IT[{"é": "è", "!": "1", ":": "."}.get(c, c.lower())], .03, .04)
def rd(p): return open(p, encoding="utf-8").read() if os.path.exists(p) else None
def ff(*a): subprocess.run(["ffmpeg", "-loglevel", "error", "-y", *a], check=True)
def jpg(colore, misura="320x240", file=None):
    f = file or RUN+"/c.jpg"; ff("-f", "lavfi", "-i", f"color=c={colore}:s={misura}", "-frames:v", "1", f); return open(f, "rb").read()
def ipv(path, colori, fps):      # un .ipv senza audio: un fotogramma per colore della lista
    j = {c: jpg(c) for c in set(colori)}; n = len(colori); off = [40+8*(n+1)]
    for c in colori: off.append(off[-1]+len(j[c]))
    open(path, "wb").write(struct.pack("<4sHHIIIIQQ", b"IPV1", 320, 240, fps, n, 0, 0, 40, off[-1]) + struct.pack(f"<{n+1}Q", *off) + b"".join(j[c] for c in colori))
fakeproc()
def ticker():
    while True: time.sleep(1); fakeproc()
threading.Thread(target=ticker, daemon=True).start()
def conf(k): return int((rd(RUN+"/ui.conf") or "0").split()[k])
def cursore(chi, f): x, y = 512+64, 48+432+(chi == 1)*56+28; tap(x+int(f*356), y)               # in Sistema: porta il cursore 2 (volume) o 1 (luminosita') alla parte f, da 0 a 1
def porta(k):                                   # scorre l'elenco finche' la riga k si vede tutta, e ne da' il centro
    for _ in range(12):
        b = next((b for b in pulsanti() if b[0] == B_ROW+k and b[5] > 40), None)
        if b: return (b[2]+b[4]//2, b[3]+b[5]//2)
        drag((300, 600), (300, 330)); quieto()
    check(f"la riga {k} si trova scorrendo", False); return (1, 1)
def righe(): return [b for b in pulsanti() if B_ROW <= b[0] < B_ROW+900]                         # le righe dell'elenco che si vede
p = subprocess.Popen([EXE], stdout=subprocess.DEVNULL, env={})
def alive(): return p.poll() is None
try:
    time.sleep(.8); check("avvio", alive()); home = fb(); check("Home disegnata", len(set(region(home, 60, 120, 180, 200))) > 20); shot("1-home")
    # effetto pressione
    alla_pagina(*TERM); seconda = fb()
    cnt += 1; put(*TERM, 1, *TERM); time.sleep(.15); pr = fb()
    check("bottone: cambia aspetto da premuto", region(pr, TERM[0]-40, TERM[1]-40, 80, 80) != region(seconda, TERM[0]-40, TERM[1]-40, 80, 80)); shot("2-premuto")
    fuori = (TERM[0]+(250 if TERM[0] < 512 else -250), 700)         # almeno 120 di lato: un dito dritto in giu' apre Cerca
    put(*fuori, 1, *TERM); time.sleep(.15); put(*fuori, 0, *TERM); time.sleep(.3)
    check("uscire dal bottone annulla", region(fb(), 38, 110, 948, 470) == region(seconda, 38, 110, 948, 470))
    cnt += 1; put(*TERM, 1, *TERM); time.sleep(.1); put(*TERM, 0, *TERM, True); time.sleep(.3)
    check("rilascio perso: nessuna azione", region(fb(), 38, 110, 948, 470) == region(seconda, 38, 110, 948, 470))
    # terminale
    tap(*TERM); time.sleep(.5); shot("3-terminale")
    k0 = region(fb(), 0, 420, 1024, 230); f = RUN+"/out"; typ(f"echo Ciao_{{1,2}} \"x|y\" > {f}\n")
    check("tastiera: maiuscole e simboli arrivano alla shell", wait(lambda: os.path.exists(f) and open(f).read().endswith("\n")) and open(f).read() in ("Ciao_1 Ciao_2 x|y\n", "Ciao_{1,2} x|y\n"), os.path.exists(f) and open(f).read())
    time.sleep(.2); check("nessun tasto resta illuminato", region(fb(), 0, 420, 1024, 230) == k0)
    typ("stty size > "+f+"2\n"); wait(lambda: os.path.exists(f+"2") and os.path.getsize(f+"2")); check("dimensioni del terminale", open(f+"2").read() == "18 100\n", open(f+"2").read())
    typ("echo abcx"); tap(*KEY["\b"], .03, .05); typ(" > "+f+"3\n"); wait(lambda: os.path.exists(f+"3") and os.path.getsize(f+"3")); check("cancella", open(f+"3").read() == "abc\n")
    typ("echo ab"); tap(*KEY["left"], .03, .1); tap(*KEY["del"], .03, .1); typ("c > "+f+"9\n"); wait(lambda: os.path.exists(f+"9") and os.path.getsize(f+"9")); check("frecce e Canc nel terminale", rd(f+"9") == "ac\n", rd(f+"9"))
    typ("cat > "+f+"4\n"); tap(*KEY["z"], .95, .1); typ("\n"); tap(*KEY["ctrl"]); tap(*KEY["d"]); wait(lambda: os.path.getsize(f+"4") > 0)
    z = open(f+"4").read().strip(); check("tasto tenuto premuto si ripete", 4 <= len(z) <= 12 and set(z) == {"z"}, z)
    typ("sleep 60\n"); time.sleep(.2); tap(*KEY["^C"]); typ("echo dopo > "+f+"5\n"); check("^C interrompe", wait(lambda: os.path.exists(f+"5")))
    typ("seq 1 200\n"); time.sleep(.5); a = fb(); shot("4-seq")
    drag((500, 100), (500, 300)); b = fb(); check("scorrimento nello storico", region(a, 0, 40, 600, 300) != region(b, 0, 40, 600, 300)); shot("5-storico")
    time.sleep(1.2); tap(573, 740); time.sleep(.2); check("In fondo", region(fb(), 0, 40, 600, 300) == region(a, 0, 40, 600, 300))
    drag((500, 100), (500, 350), 4, .02, .05); b = fb(); time.sleep(.25); check("inerzia", region(fb(), 0, 40, 600, 300) != region(b, 0, 40, 600, 300)); time.sleep(1.5); tap(573, 740)
    typ("clear; printf '\\033[1;31mrosso \\033[7minv\\033[0m \\033[3;5Hqui \\342\\224\\200 \\303\\250'\n"); time.sleep(.3); shot("6-colori")
    tap(944, 740); shot("7-senza-tastiera"); typ_rows = f+"6"; tap(944, 740)
    tap(814, 740); typ("stty size > "+typ_rows+"\n"); wait(lambda: os.path.exists(typ_rows) and os.path.getsize(typ_rows)); check("Testo A cambia dimensione", open(typ_rows).read() == "14 77\n", open(typ_rows).read()); tap(814, 740); tap(814, 740)
    if shutil.which("vi"):
        typ("vi "+f+"\n"); time.sleep(.8); shot("8-vi"); typ(":q!\n"); time.sleep(.3)
    typ("yes 1234567890\n"); time.sleep(1.5); t = time.time(); tap(*KEY["^C"], .05, .1); typ("clear; echo fine > "+f+"7\n"); check("output continuo: resta comandabile", wait(lambda: os.path.exists(f+"7"), 5) and alive())
    typ("exit\n"); time.sleep(2); typ("echo di nuovo > "+f+"8\n"); check("shell chiusa: se ne apre un'altra", wait(lambda: os.path.exists(f+"8")))
    # monitor
    tap(*HOME); check("Home dal terminale", region(fb(), 38, 110, 948, 470) == region(seconda, 38, 110, 948, 470))
    tap(*MON)
    time.sleep(6)
    shot("9-monitor"); a = fb()
    tap(937, 740); check("Termina senza selezione: niente", kills() == [])
    tap(700, 132); shot("10-selezione"); tap(937, 740); shot("11-conferma"); tap(382, 470); check("Annulla non chiude nulla", kills() == [])
    tap(937, 740); tap(642, 470); check("Termina: SIGTERM al processo scelto", kills() == ["500 15"], kills()); shot("12-messaggio")
    tap(937, 740); tap(642, 470); check("seconda volta: SIGKILL", kills() == ["500 15", "500 9"], kills())
    tap(937, 740); procs[500] = ("altro", 1, 9999); time.sleep(1.3); tap(642, 470); check("PID riusato: nessun segnale", len(kills()) == 2, kills())
    tap(775, 740); tap(775, 740); time.sleep(.3); tap(700, 132); tap(937, 740); shot("13-protetto"); tap(642, 470); tap(512, 470); check("init protetto", len(kills()) == 2, kills())
    a = fb(); wr(RUN+"/memoria.stato", "ok 2621440 30171136\n"); time.sleep(1.3); shot("9-monitor-memoria"); check("Monitor: memoria interna aggiornata", region(fb(), 28, 620, 360, 70) != region(a, 28, 620, 360, 70))
    a = fb(); wr(RUN+"/nand.parti", "14336 1024\n"); time.sleep(1.3); shot("9-monitor-parti"); check("Monitor: le parti di iOS e di Linux", region(fb(), 28, 600, 360, 40) != region(a, 28, 600, 360, 40)); b = fb(); wr(RUN+"/nand.parti", "52801 8192\n"); time.sleep(1.3); check("e cambiano con l'iPad", region(fb(), 28, 600, 360, 40) != region(b, 28, 600, 360, 40))
    a = fb(); drag((700, 600), (700, 200)); check("lista: scorre", region(fb(), 420, 120, 400, 400) != region(a, 420, 120, 400, 400)); shot("14-lista")
    # riaprendo il Monitor le percentuali valgono su tutto il tempo passato, non tutti al 100%: la piu' attiva resta prima
    time.sleep(2); tap(775, 740); procs[400] = ("calmo", 1, 7000); procs[500] = ("vittima", 1, 8000); time.sleep(2.5)
    tap(*HOME); time.sleep(8); tap(*MON, .05, .08); tap(700, 132, .03, .2); tap(937, 740); tap(642, 470)
    check("Monitor riaperto: percentuali sull'intervallo giusto", kills()[-1:] == ["500 15"], kills()[-1:]); shot("14-riaperto")
    # note
    tap(*HOME); nota_nuova(); shot("20-nota-vuota"); scrivi("Perché sì, è così: città!\nriga 2x\b")
    n1 = DOC+"/nota-1.txt"; check("nota salvata da sola, accenti in UTF-8", wait(lambda: rd(n1) == "Perché sì, è così: città!\nriga 2"), rd(n1)); shot("21-nota")
    tap(24, 54); scrivi("x"); tap(*IT["del"]); check("tocco nel testo sposta il cursore; Canc", wait(lambda: rd(n1) == "xerché sì, è così: città!\nriga 2"), rd(n1))
    tap(*IT["up"]); tap(*IT["\b"]); scrivi("P"); tap(944, 740)
    tap(*HOME); check("si salva anche uscendo", rd(n1) == "Perché sì, è così: città!\nriga 2", rd(n1))
    nota_nuova(); scrivi("parola "*60); time.sleep(1.8); check("nuova nota: secondo file", rd(DOC+"/nota-2.txt") == "parola "*60 and rd(n1).startswith("P")); shot("22-a-capo")
    # file
    open(DOC+"/strano <b>&ò.txt", "w").write("ciao\n"); open(DOC+"/lungo.txt", "w").write("".join(f"riga {i}\n" for i in range(9000))); open(DOC+"/dati.bin", "wb").write(bytes(500)); os.mkdir(DOC+"/sotto")
    tap(*bt("Apri")); time.sleep(.3); shot("23-file")
    riga = riga_file                            # ordine: sotto, dati.bin, lungo, nota-1, nota-2, strano
    tap(*riga(3)); shot("24-scelto"); time.sleep(.2); check("il nome scelto e' in evidenza, Apri diventa pieno", aspetto("Apri") == "acc" and struct.unpack_from("<I", fb(), (riga(3)[1]*W+700)*4)[0] & 0xffffff == ruolo("PRIMARY_BOX")); tap(*riga(3)); time.sleep(.3); a = fb(); shot("25-nota-riaperta"); check("la nota si riapre", schermo() == "NOTE"); scrivi(""); tap(*BACK)
    tap(*riga(2)); tap(*bt("Apri")); time.sleep(.4); b = fb(); shot("26-lettore"); drag((500, 600), (500, 200)); check("lettore: scorre", region(fb(), 0, 60, 300, 500) != region(b, 0, 60, 300, 500)); tap(*BACK)
    a = fb(); tap(*riga(1)); tap(*bt("Apri")); shot("27-binario"); check("file binario: resta in File", alive() and schermo() == "FILE"); time.sleep(2.6)
    tap(*bt("Elimina")); tap(*bi("B_NO")); check("Annulla non elimina", os.path.exists(DOC+"/dati.bin")); tap(*bt("Elimina")); shot("28-elimina"); tap(*bi("B_YES")); check("Elimina toglie il file scelto", not os.path.exists(DOC+"/dati.bin") and len(os.listdir(DOC)) == 5, os.listdir(DOC))
    tap(*riga(0)); a = fb(); tap(*BACK); check("cartella aperta e Indietro", region(fb(), 20, 100, 600, 300) != region(a, 20, 100, 600, 300))
    tap(*BACK); time.sleep(.2); f7 = sorted(os.listdir(RUN)); dirs = sorted(x for x in f7 if os.path.isdir(RUN+"/"+x)); fl = dirs+[x for x in sorted(f7, key=lambda s: s.encode()) if x not in dirs]
    shot("29-sistema"); tap(*porta(fl.index("out"))); tap(*bt("Copia nei Documenti")); check("Copia nei Documenti", rd(DOC+"/out") == rd(RUN+"/out")); n = rd(RUN+"/out")
    # disegno
    tap(*HOME); foglio_nuovo(); time.sleep(.3); white = fb(); tap(*(933+22+45, 42+34+72)); tap(955, 484)
    import math
    global_pts = [(450+int(200*math.cos(i/5)), 350+int(200*math.sin(i/5))) for i in range(33)]
    cnt += 1
    for q in global_pts: put(*q, 1, *global_pts[0]); time.sleep(.02)
    put(*global_pts[-1], 0, *global_pts[0]); time.sleep(.3); circ = fb(); shot("30-disegno")
    ok = sum(struct.unpack_from("<I", circ, (y*W+x)*4)[0] != 0xffffff for x, y in [(450+int(200*math.cos(i/7)), 350+int(200*math.sin(i/7))) for i in range(44)])
    check("il tratto segue il dito senza buchi", ok == 44, ok)
    tap(352, 740); check("Annulla toglie il tratto", region(fb(), 0, 40, 900, 600) == region(white, 0, 40, 900, 600))
    drag((300, 300), (500, 320)); auto = wait(lambda: os.path.exists(DOC+"/disegno-1.png"), 7); check("disegno salvato da solo", auto)
    if auto: tap(465, 740); os.remove(DOC+"/disegno-1.png")
    drag((100, 100), (800, 600)); drag((20, 600), (400, 60)); drag((900, 200), (1010, 300)); d1 = region(fb(), 0, 36, 932, 676); shot("31-tratti"); tap(720, 740); d = DOC+"/disegno-1.png"
    check("Salva crea il PNG", wait(lambda: os.path.exists(d)))
    b = open(d, "rb").read(); i = 8; z = b""; good = True
    while i < len(b):
        n_, = struct.unpack(">I", b[i:i+4]); c = b[i+4:i+8+n_]; good &= struct.unpack(">I", b[i+8+n_:i+12+n_])[0] == zlib.crc32(c); z += c[4:] if c[:4] == b"IDAT" else b""; i += n_+12
    raw = zlib.decompress(z); px = b"".join(raw[y*2797+1:(y+1)*2797] for y in range(676))
    check("PNG valido e uguale allo schermo", good and px == b"".join(bytes((d1[k+2], d1[k+1], d1[k])) for k in range(0, len(d1), 4)))
    time.sleep(2.7); tap(480, 740); time.sleep(.2); check("Nuovo: foglio bianco", region(fb(), 0, 40, 900, 600) == region(white, 0, 40, 900, 600))
    tap(600, 740); time.sleep(.2); tap(*riga(1)); tap(*riga(1)); time.sleep(.4); check("disegno riaperto identico", region(fb(), 0, 36, 932, 676) == d1); shot("32-riaperto")
    for k in range(12): drag((100+k*40, 100), (100+k*40, 300), 4, .01, .05)
    for k in range(12): tap(352, 740, .04, .1)
    check("molti annulla: nessun crash", alive())
    # rete
    tap(*HOME); tap(*NET); shot("33-rete"); tap(*bi("B_PCIN")); check("accesso dal PC: si spegne", wait(lambda: conf(27) == 2), rd(RUN+"/ui.conf")); shot("33b-accesso-spento"); time.sleep(.6); tap(*bi("B_PCIN")); check("e si riaccende", wait(lambda: conf(27) == 1), rd(RUN+"/ui.conf")); tap(*bi("B_PING")); time.sleep(1.6); shot("34-ping"); a = fb()
    tap(*bi("B_WEB")); u = "http://127.0.0.1:8080/"
    def get(x):
        try: return urllib.request.urlopen(u+x, timeout=2).read()
        except OSError: return b""
    check("condivisione: elenco dei file", wait(lambda: b"nota-1.txt" in get(""), 6)); h = get("").decode(); shot("35-condivisione")
    check("condivisione: solo per chi viene dal cavo", rd(RUN+"/httpd.conf") == "A:192.168.7.\nD:*\n", rd(RUN+"/httpd.conf"))
    links = re.findall(r'href="([^"]+)"', h); check("nomi strani: collegamenti funzionanti", "<b>" not in h and any(get(l) == b"ciao\n" for l in links), links)
    check("scarico il disegno", get("d/disegno-1.png") == b)
    open(DOC+"/nuovo.txt", "w").write("x"); check("nuovi file compaiono", wait(lambda: b"nuovo" in get("").replace(b"%", b"") or b">nuovo.txt" in get(""), 4))
    tap(*bi("B_WEB")); check("condivisione spenta", wait(lambda: get("") == b""))
    tap(*bi("B_WEB")); wait(lambda: get("") != b""); web = True
    # internet
    def cmds(): return (rd(RUN+"/web.cmd") or "").split("\n")[:-1]
    def px(x, y): return fb()[(y*W+x)*4]
    tap(*HOME); shot("40-home"); tap(*WEB); check("Internet: la pagina compare", wait(lambda: px(500, 400) == 200)); check("pagina iniziale con la ricerca", "duckduckgo" in rd(RUN+"/inizio.html"))
    tap(*bi("B_WADDR")); shot("41-indirizzo"); scrivi("example.org/a-b\n"); check("indirizzo: aggiunge https", wait(lambda: cmds()[-1:] == ["G https://example.org/a-b"]), cmds()); check("pagina nuova", wait(lambda: px(500, 400) == 120)); shot("42-pagina")
    tap(*bi("B_WFAV")); check("Preferito salva titolo e indirizzo", rd(DOC+"/preferiti.txt") == "https://example.org/a-b\tTitolo di prova\n", rd(DOC+"/preferiti.txt")); check("compare nella pagina iniziale", "Titolo di prova</a>" in rd(RUN+"/inizio.html")); tap(*bi("B_WFAV")); check("secondo tocco: lo toglie", rd(DOC+"/preferiti.txt") == "")
    tap(*bi("B_WADDR")); scrivi("perché così?\n".replace("?", "")); check("parole: ricerca in UTF-8", wait(lambda: cmds()[-1] == "G https://html.duckduckgo.com/html/?kl=it-it&q=perch%C3%A9%20cos%C3%AC"), cmds()[-1])
    tap(*bi("B_WADDR")); scrivi("192.168.7.1:8000\n"); check("indirizzo numerico: http", wait(lambda: cmds()[-1] == "G http://192.168.7.1:8000"), cmds()[-1])
    tap(*bi("B_WREAD")); check("Leggi: chiede il testo della pagina aperta", wait(lambda: rd(RUN+"/leggi.arg") == "http://127.0.0.1:3128|art|http://192.168.7.1:8000\n"), rd(RUN+"/leggi.arg")); time.sleep(.6); check("se non c'e' testo resta la pagina", px(500, 400) == 120); shot("42b-non-si-legge")
    tap(*bi("B_WADDR")); scrivi("example.org/a\n"); wait(lambda: cmds()[-1] == "G https://example.org/a"); tap(*bi("B_WREAD")); check("Leggi: si apre il testo", wait(lambda: schermo() == "READ"), schermo()); time.sleep(.3); shot("42c-leggi"); a = region(fb(), 0, 60, W, 600); tap(*bi("B_BNEXT")); time.sleep(.3); check("e si sfoglia", region(fb(), 0, 60, W, 600) != a); tap(*BACK); check("Indietro: di nuovo la pagina", wait(lambda: px(500, 400) == 120)); tap(*bi("B_WREAD")); wait(lambda: schermo() == "READ"); tap(*bt("Sito")); check("Sito: di nuovo la pagina, senza ricaricarla", wait(lambda: px(500, 400) == 120) and cmds()[-1] == "G https://example.org/a", cmds()[-1])
    tap(200, 200); check("tocco: coordinate della pagina", wait(lambda: vicino(cmds()[-1], "T 200 164")), cmds()[-1])
    drag((500, 600), (500, 300), 12, .03, .05); time.sleep(3); v = [c.split() for c in cmds() if c[0] == "V"]; t = sum(int(c[3]) for c in v); check("scorrimento con inerzia", t >= 290 and len(v) > 3 and px(500, 400) == 50+min(2000, t)//20, (t, len(v)))
    tap(500, 600); check("campo di testo: compare la tastiera", wait(lambda: px(15, 700) != px(15, 300))); shot("43-tastiera"); scrivi("è\b"); tap(*IT["\n"]); check("tasti alla pagina", wait(lambda: cmds()[-3:] == ["K 232", "K 8", "K 13"]), cmds()[-3:])
    tap(300, 200); check("tocco con la pagina spostata", wait(lambda: vicino(cmds()[-1], f"T 300 {200-36+640+20+24-386}")), cmds()[-1])
    tap(*BACK); time.sleep(.3); check("Indietro: prima chiude la tastiera", cmds()[-1][0] == "T", cmds()[-1]); tap(*BACK); time.sleep(.3); check("Indietro nella pagina", "B" in cmds()[-2:], cmds()[-2:]); tap(*BACK); time.sleep(.3); check("senza pagine precedenti: Home", schermo() == "HOME" and region(fb(), 40, 130, 900, 30) == region(home, 40, 130, 900, 30))
    tap(*WEB); check("riaprendo la pagina c'e' ancora", wait(lambda: 50 <= px(500, 400) <= 200)); tap(*bi("B_WADDR")); scrivi("crash\n"); os.write(os.open(RUN+"/web.cmd", os.O_WRONLY | os.O_APPEND), b""); check("browser vivo", alive())
    subprocess.run(["pkill", "-9", "-f", RUN+"/ns/nsfb"]); time.sleep(.5); shot("44-crash"); check("se il browser si chiude l'interfaccia resta", alive())
    # un video dei Documenti, col lettore finto a due colori (l'app YouTube ha il suo: test_youtube.py)
    ipv(DOC+"/clip.ipv", ["lime"], 1); tap(*HOME); tap(*VIDEOA); time.sleep(.6); shot("44b-video"); tap(*riga_n(0))
    check("il video parte", wait(lambda: px(500, 300) == 90), px(500, 300)); time.sleep(.3); shot("45-video"); check("fotogrammi fluidi", (lambda a: (time.sleep(1), len(vc())-a)[1])(len(vc())) > 10, len(vc()))
    tap(*bi("B_VPAUSE")); check("pausa", wait(lambda: "P 1" in vc()) and px(500, 370) != 90); shot("46-pausa"); time.sleep(.4); col = lambda x, y: struct.unpack_from("<I", fb(), (y*W+x)*4)[0] & 0xffffff; check("icona di pausa: un cerchio tondo coi colori del tema scuro", wait(lambda: col(480, 374) == ruolo("PRIMARY_BOX", 1)) and col(501, 374) == ruolo("ON_PRIMARY_BOX", 1) and px(476, 338) == 90, (hex(col(480, 374)), hex(col(501, 374)), px(476, 338))); tap(500, 300); check("tocco sul video: riprende", wait(lambda: "P 0" in vc()) and wait(lambda: px(512, 374) == 90)); time.sleep(.5); n = len(vk()); tap(*bi("B_VPAUSE"), .03, .06); tap(*bi("B_VPAUSE"), .03, .5); check("contatto doppio del dito: resta in pausa", vk()[n:] == ["P 1"] and px(500, 370) != 90, vk()[n:]); tap(*bi("B_VPAUSE")); check("riprende", vk()[-1] == "P 0", vk()[-1])
    tap(512, 690); check("tocco sulla barra: salta a meta'", wait(lambda: any(c[0] == "J" and 37 <= int(c[2:]) <= 42 for c in vc())), vc()[-3:]); tap(*bi("B_VSND")); check("audio spento", wait(lambda: "A 0" in vc())); tap(*bi("B_VSIZE")); check("schermo piccolo", wait(lambda: "Z 640" in vc()))
    tap(*BACK); check("Indietro: di nuovo i video", wait(lambda: schermo() == "VIDEOS"), schermo()); check("il lettore si chiude", wait(lambda: subprocess.run(["pgrep", "-f", RUN+"/ns/video"], capture_output=True).returncode == 1)); check("lo schermo del video non resta", wait(lambda: px(500, 300) != 90)); shot("47-dopo"); time.sleep(.6); check("il video non riparte da solo", subprocess.run(["pgrep", "-f", RUN+"/ns/video"], capture_output=True).returncode == 1)
    # wi-fi
    tap(*HOME); tap(*NET); tap(*bi("B_WIFI")); tap(*bi("B_WFSCAN")); time.sleep(1); shot("51-wifi"); tap(500, 150); shot("52-password"); scrivi("prova"); tap(*bi("B_WFGO")); check("password corta: rifiutata", not os.path.exists(RUN+"/wpa.conf"))
    scrivi("-1/2~X"); tap(*bi("B_WFGO")); wc = rd(RUN+"/wpa.conf") or ""; check("le password del Wi-Fi le legge solo root", os.stat(RUN+"/wpa.conf").st_mode & 0o777 == 0o600); check("Wi-Fi: rete piu' forte in cima, nome e password giusti", " ssid="+"Casa è mia".encode().hex()+"\n" in wc and ' psk="prova-1/2~X"' in wc and wc.count("network") == 1, wc)
    time.sleep(.8); shot("53-collegato"); check("collega eseguito", (rd(RUN+"/wifi.cmd") or "").split() == ["stato", "cerca", "collega"], rd(RUN+"/wifi.cmd"))
    # reti ricordate: la seconda va in cima, la prima resta; ritoccandola non richiede la password; una sbagliata si'
    reti = lambda: [(bytes.fromhex(re.search(r"ssid=(\w+)", b)[1]).decode(), "priority=1" in b, (re.search(r'psk="(.*)"', b) or [0, ""])[1]) for b in (rd(RUN+"/wpa.conf") or "").split("network=")[1:]]; mia = ("Casa è mia", True, 'prova-1/2~X')
    wc = lambda: (rd(RUN+"/wifi.cmd") or "").split(); tap(*bi("B_WFSCAN")); time.sleep(1); shot("53b-ricordata"); n = len(wc()); tap(500, 212); scrivi("vicino99\n"); check("seconda rete: in cima, l'altra resta", wait(lambda: reti() == [("Vicino", True, "vicino99"), (mia[0], False, mia[2])]), reti()); time.sleep(.8)
    tap(*bi("B_WFSCAN")); time.sleep(1); n = len(wc()); tap(500, 150); check("rete ricordata: si collega senza chiedere", wait(lambda: wc()[n:] == ["collega"]) and reti() == [mia, ("Vicino", False, "vicino99")], (wc()[n:], reti())); time.sleep(.8); shot("53c-due-reti")
    tap(*bi("B_WFDEL")); shot("53d-dimentica"); tap(*bi("B_NO")); time.sleep(.3); check("Dimentica: Annulla non tocca nulla", len(reti()) == 2, reti()); tap(*bi("B_WFDEL")); tap(*bi("B_YES")); check("Dimentica: resta l'altra e ci si collega", wait(lambda: reti() == [("Vicino", False, "vicino99")]) and wait(lambda: wc()[-1] == "collega"), (reti(), wc()[-1])); time.sleep(.8)
    tap(*bi("B_WFSCAN")); time.sleep(1); tap(500, 150); scrivi("sbagliata\n"); wait(lambda: len(reti()) == 2); time.sleep(.8); shot("53e-errata"); tap(*bi("B_WFSCAN")); time.sleep(1); n = len(wc()); tap(500, 150); time.sleep(.4); check("password rifiutata: la richiede", wc()[n:] == [], wc()[n:]); scrivi("prova-1/2~X\n"); check("e si corregge", wait(lambda: reti() == [mia, ("Vicino", False, "vicino99")]), reti()); time.sleep(.8)
    tap(*HOME); tap(*WEB); check("col Wi-Fi il browser non passa dal PC", wait(lambda: "--http_proxy=0" in subprocess.run(["pgrep", "-af", RUN+"/ns/nsfb"], capture_output=True, text=True).stdout))
    # orologio
    tap(*HOME); tap(*OROL); time.sleep(.2); shot("72-ora"); tap(924, 740); a = region(fb(), 200, 170, 600, 190); tap(367, 556); time.sleep(1.2); b1 = region(fb(), 200, 170, 600, 190); tap(367, 556); time.sleep(.2); b2 = region(fb(), 200, 170, 600, 190); time.sleep(.5)
    check("cronometro: corre e si ferma", a != b1 and region(fb(), 200, 170, 600, 190) == b2); shot("73-cronometro"); tap(657, 556); check("azzera", region(fb(), 200, 170, 600, 190) == a)
    wr(RUN+"/ns/suono", "#!/bin/sh\necho $1 >>"+RUN+"/suono.sveglia\n"); os.chmod(RUN+"/ns/suono", 0o755); wr(RUN+"/suono.stato", "pronto\n")
    tap(742, 740); tap(657, 556); tap(444, 452); shot("74-timer"); tap(367, 556); time.sleep(1.3); shot("75-timer-corre"); tap(657, 556)
    while time.time() % 60 > 45: time.sleep(.5)     # senno' il minuto cambia mentre la si imposta, e suona subito
    tap(560, 740); al = time.gmtime(time.time()+60); cur = 420; want = al.tm_hour*60+al.tm_min
    for _ in range(al.tm_hour-7): tap(309, 452, .03, .05)
    for _ in range(7-al.tm_hour): tap(174, 452, .03, .05)
    for _ in range(al.tm_min//5): tap(849, 452, .03, .05)
    for _ in range(al.tm_min%5): tap(714, 452, .03, .05)
    shot("76-sveglia"); check("sveglia impostata e salvata", rd(RUN+"/ui.conf").split()[11] == str(1+want*4+1), (rd(RUN+"/ui.conf"), want))
    v0 = rd(RUN+"/suono.vol"); wr(RUN+"/tasti", "2"); time.sleep(.2); wr(RUN+"/tasti", "0"); time.sleep(.4); check("sospesa con la sveglia attiva", rd(SYS_+"/backlight/backlight/brightness").split()[0] == "0")
    check("la sveglia suona e riaccende lo schermo", wait(lambda: (rd(RUN+"/suono.sveglia") or "").count("tono") >= 2, 65) and rd(SYS_+"/backlight/backlight/brightness").split()[0] != "0"); shot("77-suona"); check("suona anche col volume basso", int(rd(RUN+"/suono.vol")) >= 11)
    tap(512, 470); time.sleep(.3); n = rd(RUN+"/suono.sveglia"); time.sleep(2); check("Va bene la ferma, volume di prima", rd(RUN+"/suono.sveglia") == n and rd(RUN+"/suono.vol") == v0, rd(RUN+"/suono.vol")); sblocca(); check("una volta sola: si disattiva", (int(rd(RUN+"/ui.conf").split()[11])-1) % 2 == 0); os.remove(RUN+"/ns/suono"); os.remove(RUN+"/suono.stato")
    # foto
    F = lambda i: DOC+f"/foto-{i:02}.jpg"
    for i in range(14): subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-f", "lavfi", "-i", f"color=c=0x{20+i*15:02x}40a0:s={'1600x1200' if i%2 else '600x1200'}", "-frames:v", "1", F(i)], check=True)
    open(DOC+"/rotta.jpg", "wb").write(b"\xff\xd8\xffniente"); rgb = lambda x, y: struct.unpack_from("<I", fb(), (y*W+x)*4)[0]
    tap(*HOME); tap(*FOTOA); ord_ = sorted(x for x in os.listdir(DOC) if x.endswith((".jpg", ".png"))); k = ord_.index("foto-03.jpg"); cx, cy = 137+k%4*250, 154+k//4*220
    vic = lambda c, i: abs((c >> 16)-(20+i*15)) < 8 and abs((c & 255)-0xa0) < 8
    check("foto: le miniature compaiono", wait(lambda: vic(rgb(cx, cy), 3), 6), hex(rgb(cx, cy))); time.sleep(.6); shot("78-foto"); tap(cx, cy); check("si apre a tutto schermo", wait(lambda: vic(rgb(150, 100), 3), 4), hex(rgb(150, 100))); shot("79-foto")
    drag((700, 300), (300, 310)); check("scorrendo si passa alla successiva", wait(lambda: vic(rgb(512, 300), 4)) and rgb(150, 100) == 0, hex(rgb(512, 300))); drag((300, 300), (700, 310)); check("e alla precedente", wait(lambda: vic(rgb(150, 100), 3)))
    tap(*bi("B_PHDEL")); tap(*bi("B_YES")); check("elimina la foto aperta e mostra la successiva", not os.path.exists(F(3)) and os.path.exists(F(4)) and wait(lambda: vic(rgb(512, 300), 4)))
    tap(*BACK); time.sleep(.5); drag((700, 300), (300, 310)); time.sleep(1); shot("80-pagina-2"); r = sorted(x for x in os.listdir(DOC) if x.endswith((".jpg", ".png"))).index("rotta.jpg")-12
    tap(137+r%4*250, 154+r//4*220); time.sleep(.5); shot("81-rotta"); check("immagine rovinata: avviso, nessun blocco", alive() and subprocess.run(["pgrep", "-f", RUN+"/ns/foto"], capture_output=True).returncode == 0)
    tap(*HOME); check("uscendo si libera la memoria", wait(lambda: not os.path.exists(RUN+"/foto.fb") and subprocess.run(["pgrep", "-f", RUN+"/ns/foto"], capture_output=True).returncode == 1))
    # archivio dei file grandi: cartella in sola lettura che /bin/archivio monta, segnalandolo in archivio.stato
    ARC = RUN+"/arc"; os.makedirs(ARC+"/Film"); os.makedirs(ARC+"/lost+found"); vic2 = lambda c, i: abs((c >> 16)-(200-i*60)) < 8 and abs((c & 255)-0xc0) < 8
    for i in range(3): subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-f", "lavfi", "-i", f"color=c=0x{200-i*60:02x}80c0:s=800x600", "-frames:v", "1", ARC+f"/Film/p{i}.jpg"], check=True)
    ARCB = (364, 740); tap(*HOME); tap(*FILE); time.sleep(.3); a = fb(); tap(*ARCB); time.sleep(.3)
    check("senza archivio non c'e' il pulsante", not ce("Archivio") and region(fb(), 30, 100, 900, 500) == region(a, 30, 100, 900, 500))
    wr(RUN+"/archivio.stato", "ok 1000000\n"); tap(*HOME); tap(*FILE); time.sleep(.3); check("il pulsante Archivio compare", ce("Archivio") and region(fb(), 300, 718, 130, 44) != region(a, 300, 718, 130, 44)); ARCB = bt("Archivio")
    tap(*ARCB); time.sleep(.4); shot("82-archivio"); check("lost+found non si mostra", len(righe()) == 1, righe())
    tap(*riga(0)); time.sleep(.4); tap(*riga(0)); tap(*riga(0)); check("la foto dell'archivio si apre", wait(lambda: vic2(rgb(512, 300), 0), 5), hex(rgb(512, 300)))
    drag((700, 300), (300, 310)); check("e si passa alla successiva", wait(lambda: vic2(rgb(512, 300), 1), 5), hex(rgb(512, 300))); [tap(*bi("B_PHDEL")) for b in pulsanti() if b[0] == NB["B_PHDEL"]]; time.sleep(.3); shot("83-archivio-foto")
    check("nell'archivio non si elimina", vic2(rgb(512, 300), 1) and os.path.exists(ARC+"/Film/p1.jpg"))
    tap(*BACK); time.sleep(.3); tap(*riga(2)); time.sleep(.2); tap(*bt("Copia nei Documenti")); check("copia nei Documenti", wait(lambda: os.path.exists(DOC+"/p2.jpg")) and open(DOC+"/p2.jpg", "rb").read() == open(ARC+"/Film/p2.jpg", "rb").read()); os.remove(DOC+"/p2.jpg")
    tap(*BACK); time.sleep(.3); shot("84-archivio-radice"); tap(*BACK); check("dalla radice dell'archivio si torna alla Home", wait(lambda: schermo() == "HOME", 2) and ce("File"))
    # video .ipv dell'archivio: li apre il lettore, senza passare dal browser
    os.makedirs(ARC+"/Video")
    for n in ("film.ipv", "finisce.ipv", "rotto.ipv"): open(ARC+"/Video/"+n, "w").write("finto")
    tap(*HOME); tap(*FILE); tap(*ARCB); time.sleep(.3); tap(*riga(1)); time.sleep(.4); lista = region(fb(), 30, 146, 900, 130); shot("85-video-lista"); nb = len(cmds())
    grigio = lambda: all(v == 90 for v in region(fb(), 300, 650, 420, 8)[0::4])      # il video, senza un avviso sopra
    tap(*riga(0)); tap(*riga(0)); check("il video dell'archivio si apre", wait(lambda: px(500, 300) == 90, 5), px(500, 300)); check("il lettore riceve il percorso", rd(RUN+"/video.arg") == ARC+"/Video/film.ipv", rd(RUN+"/video.arg")); shot("86-video-archivio")
    tap(*BACK); time.sleep(.4); check("Indietro torna alla cartella, senza toccare il browser", region(fb(), 30, 146, 900, 130) == lista and len(cmds()) == nb and subprocess.run(["pgrep", "-f", RUN+"/ns/video"], capture_output=True).returncode == 1, cmds()[nb:])
    tap(*riga(1)); tap(*riga(1)); check("secondo video", wait(lambda: px(500, 300) == 90, 5)); time.sleep(.5)
    os.kill(p.pid, signal.SIGSTOP); wr(RUN+"/video.via", ""); time.sleep(1); os.kill(p.pid, signal.SIGCONT); time.sleep(.6); shot("87-video-fine")
    check("fine del video, non 'si e' interrotto'", alive() and grigio()); os.remove(RUN+"/video.via")
    wr(RUN+"/sensori", "-1 0 16000"); time.sleep(1.5); tap(990, 582); time.sleep(1.2); check("video aperto in orizzontale, Rivedi in verticale: l'interfaccia resta", alive() and subprocess.run(["pgrep", "-f", RUN+"/ns/video"], capture_output=True).returncode == 0); wr(RUN+"/sensori", "-1 -16000 0"); time.sleep(1.5); os.remove(RUN+"/sensori")
    tap(*BACK); time.sleep(.4); tap(*riga(2)); tap(*riga(2)); time.sleep(1.2); shot("88-video-rotto"); check("lettore gia' uscito: l'interfaccia resta", alive())
    tap(*BACK); time.sleep(.4); check("e si torna alla cartella", region(fb(), 30, 146, 900, 40) == lista[:900*40*4]); tap(*HOME)
    shutil.rmtree(ARC); os.remove(RUN+"/archivio.stato")
    # calcolatrice
    CK = {c: (299+i%4*142, 252+i//4*100) for i, c in enumerate("CD%/789*456-123+n0,=")}
    def conto(s):
        for c in s: tap(*CK[c], .03, .05)
        time.sleep(.15); return region(fb(), 240, 70, 540, 110)
    tap(*HOME); tap(*CALC); r = {s: conto("C"+s) for s in ("12,5*4=", "50", "50=", "200+10%=", "220=", "7/0=", "0,1+0,2=", "0,3=", "2+3*4=", "20=", "5n=", "1/3=", "100000*100000*100000=")}
    check("calcolatrice: 12,5 x 4 = 50", r["12,5*4="] == r["50="] == r["50"]); check("200 + 10% = 220", r["200+10%="] == r["220="]); check("0,1 + 0,2 = 0,3", r["0,1+0,2="] == r["0,3="]); check("2 + 3 x 4 = 20 in sequenza", r["2+3*4="] == r["20="]); check("divisione per zero segnalata", r["7/0="] != r["50"])
    conto("C1/3="); shot("48-calcolo"); conto("C100000*100000*100000="); shot("49-calcolo"); conto("C200+")
    shot("50-calcolo")
    # sistema
    time.sleep(1); tap(*BACK); tap(*SYS); shot("15-sistema"); a = fb()
    tap(*bi("B_CURSOR")); check("mostra il tocco: salvato", conf(1) == 1); tap(*bi("B_CURSOR")); check("e si toglie", conf(1) == 0)
    a = fb(); tap(393, 250); check("senza gestione della ricarica non c'e' il pulsante", conf(12) == 1 and not [b for b in pulsanti() if b[0] == NB["B_FAST"]], rd(RUN+"/ui.conf"))
    wr(RUN+"/carica.stato", "pc 500\n"); time.sleep(1.4); shot("15-ricarica"); check("riga Ricarica e interruttore", region(fb(), 380, 226, 110, 50) != region(a, 380, 226, 110, 50))
    tap(*bi("B_FAST")); check("carica veloce: salvata come 13o numero", wait(lambda: rd(RUN+"/ui.conf").split()[12] == "2"), rd(RUN+"/ui.conf")); shot("15-veloce"); tap(*bi("B_FAST")); check("carica normale", wait(lambda: rd(RUN+"/ui.conf").split()[12] == "1"), rd(RUN+"/ui.conf"))
    CAL = bi("B_CALIB"); tap(*CAL, .05, .5); shot("16-calibra")
    T = [(80, 80), (943, 80), (943, 687), (80, 687)]
    for x, y in T: tap(x+20, y-10, .05, .4)
    c = [int(v) for v in open(RUN+"/touch.cal").read().split()] if os.path.exists(RUN+"/touch.cal") else []
    exp = [sens(0, 767-10)[0], sens(0, 0-10)[0], sens(1023+20, 0)[1], sens(0+20, 0)[1]]
    check("calibrazione calcolata", len(c) == 4 and all(abs(i-j) < 40 for i, j in zip(c, exp)), (c, exp))
    os.path.exists(RUN+"/touch.cal") and os.remove(RUN+"/touch.cal")
    tap(CAL[0]+20, CAL[1]-10, .05, .5)
    for x, y in [(500, 400)]*4: tap(x, y, .05, .4)
    check("calibrazione sbagliata: rifiutata", not os.path.exists(RUN+"/touch.cal")); shot("17-rifiutata")
    tap(CAL[0]+20, CAL[1]-10, .05, .5)
    for x, y in T: tap(x, y, .05, .4)
    c = [int(v) for v in (rd(RUN+"/touch.cal") or "").split()]; check("calibrazione giusta: i tocchi tornano al loro posto", len(c) == 4 and all(abs(i-j) < 60 for i, j in zip(c, (0, 14744, 0, 19660))), c); os.remove(RUN+"/touch.cal")
    cursore(1, .8); bl = rd(SYS_+"/backlight/backlight/brightness"); check("cursore della luminosita' all'80%", bl.split()[0] == str(63*8//10), bl); drag((576+int(.8*356), 564), (576+int(.9*356), 564)); check("trascinato al 90%", rd(SYS_+"/backlight/backlight/brightness").split()[0] == str(63*9//10), rd(SYS_+"/backlight/backlight/brightness")); check("e' salvata", conf(4) == 63*9//10, conf(4)); shot("18-luminosita")
    # sensori: luce automatica e rotazione
    BL = SYS_+"/backlight/backlight/brightness"; lum = lambda: int((rd(BL) or "0").split()[0]); l0 = lum(); time.sleep(3)
    wr(RUN+"/sensori", "2 0"); check("al buio la luce cala", wait(lambda: lum() <= 8, 5), lum()); l1 = lum(); cursore(1, .8); check("il cursore alza la curva, non la spegne", wait(lambda: lum() > l1, 3), lum())
    cursore(1, .5); wr(RUN+"/sensori", "20000 0"); check("al sole va al massimo", wait(lambda: lum() == 63, 5), lum()); dritto = fb()
    giro = lambda d: b"".join(struct.pack("<%dI" % (W*H), *struct.unpack("<%dI" % (W*H), d)[::-1]) for _ in [0])
    fermo = lambda a, b: region(a, 560, 60, 430, 460) == region(b, 560, 60, 430, 460)
    wr(RUN+"/sensori", "20000 16000"); check("capovolto: l'immagine si gira di 180 gradi", wait(lambda: fermo(giro(fb()), dritto), 3)); shot("71-girato")
    x, y = bi("B_CURSOR"); tap(W-1-x, H-1-y); check("i tocchi seguono l'immagine", conf(1) == 1, rd(RUN+"/ui.conf")); tap(W-1-x, H-1-y); check("e l'interruttore torna spento", conf(1) == 0)
    wr(RUN+"/sensori", "20000 1000"); time.sleep(1); check("in piano resta com'e'", fermo(giro(fb()), dritto)); wr(RUN+"/sensori", "20000 -16000"); check("torna dritto", wait(lambda: fermo(fb(), dritto), 3))
    tap(*bi("B_ROT")); wr(RUN+"/sensori", "20000 16000"); time.sleep(1.2); check("rotazione disattivata: non gira", region(fb(), 560, 60, 430, 80) == region(dritto, 560, 60, 430, 80)); wr(RUN+"/sensori", "20000 -16000"); tap(*bi("B_ROT"))
    tap(*bi("B_AUTOBL")); check("luce automatica disattivata e salvata", rd(RUN+"/ui.conf").split()[7] == "1", rd(RUN+"/ui.conf")); os.remove(RUN+"/sensori"); time.sleep(.3)
    cursore(1, .9); check("la luminosita' torna quella di prima", lum() == l0, (lum(), l0))
    # sospensione, tasti fisici, spegnimento
    BL = SYS_+"/backlight/backlight/brightness"; bri = lambda: (rd(BL) or "0").split()[0]
    def tasto(m, giu=.2, dopo=.4): wr(RUN+"/tasti", str(m)); time.sleep(giu); wr(RUN+"/tasti", "0"); time.sleep(dopo)
    b0 = bri(); check("tempo dello schermo: parte da 5 min", (tap(*bi("B_AUTOS")), rd(RUN+"/ui.conf").split()[5])[1] == "2", rd(RUN+"/ui.conf")); shot("60-sistema")
    tasto(2); check("Power: luce spenta e touch fermo", bri() == "0" and kills()[-1:] == [f"59 {int(signal.SIGSTOP)}"], (bri(), kills()[-2:])); check("sospesa: anche il pannello va a riposo", (rd(RUN+"/pannello") or "").endswith("giu\n"), rd(RUN+"/pannello"))
    f0 = fb(); tap(95, 730); check("sospesa: ignora i tocchi", fb() == f0 and bri() == "0" and alive())
    tasto(2); check("Power: si risveglia con la luce di prima", bri() == b0 and kills()[-1:] == [f"59 {int(signal.SIGCONT)}"], (bri(), b0, kills()[-2:])); check("e il pannello si riaccende", (rd(RUN+"/pannello") or "").endswith("giu\nsu\nacceso\n"), rd(RUN+"/pannello")); time.sleep(.5); check("lo stesso tasto non la rispegne", bri() == b0)
    shot("70-blocco"); f1 = fb(); check("schermata di blocco al risveglio", region(f1, 300, 600, 400, 90) != region(f0, 300, 600, 400, 90)); tap(*HOME); tasto(1); drag((310, 650), (450, 650)); check("tocchi, Home e scorrimento corto non sbloccano", region(fb(), 300, 600, 400, 90) == region(f1, 300, 600, 400, 90))
    sblocca(); check("scorrendo si sblocca, sulla stessa schermata", region(fb(), 560, 60, 430, 80) == region(f0, 560, 60, 430, 80))
    vv = lambda: int((rd(RUN+"/suono.vol") or "-1").split()[0]); check("volume di partenza", vv() == 10, vv())
    tasto(4); check("volume su: audio, non luce", vv() == 11 and bri() == b0, (vv(), bri())); check("volume salvato", rd(RUN+"/ui.conf").split()[6] == "12", rd(RUN+"/ui.conf")); wr(RUN+"/suono.stato", "pronto\n"); tasto(8, .2, .1); shot("64-volume"); check("volume giu'", vv() == 10, vv())
    tasto(8, 1.2); check("tenuto premuto: si ripete", 1 <= vv() <= 5, vv()); tasto(8, 1.2); check("si ferma a zero", vv() == 0, vv()); shot("65-muto"); wr(RUN+"/ns/suono", "#!/bin/sh\necho $1 >"+RUN+"/suono.cmd\n"); os.chmod(RUN+"/ns/suono", 0o755)
    tap(*HOME); tap(*SYS); os.path.exists(RUN+"/suono.cmd") and os.remove(RUN+"/suono.cmd")
    tap(*bi("B_VOLT")); check("a zero non suona", rd(RUN+"/suono.cmd") is None); cursore(2, .5); check("cursore del volume a meta'", vv() == 8, vv()); cursore(2, .0625); check("e al minimo", vv() == 1, vv()); check("volume del cursore salvato", conf(6) == 2, conf(6)); tap(*bi("B_VOLT")); check("prova audio", wait(lambda: rd(RUN+"/suono.cmd") == "tono\n")); shot("66-sistema-volume")
    tasto(1); check("Home: torna alla Home", region(fb(), 40, 130, 900, 200) == region(home, 40, 130, 900, 200) or region(fb(), 40, 130, 100, 40) != region(f0, 40, 130, 100, 40)); shot("61-home")
    tasto(2, 1.9); shot("62-menu"); check("Power tenuto: menu, non sospende", bri() == b0); tap(*bi("B_NO")); check("Annulla", rd(RUN+"/alim.cmd") is None)
    tap(*bi("B_POWER")); tap(*bi("B_PSLEEP")); check("Sospendi dal menu", bri() == "0"); tasto(1); check("Home risveglia", bri() == b0, bri()); sblocca()
    B_ = SYS_+"/power_supply/battery/status"; st0 = rd(B_); wc = lambda: (rd(RUN+"/wifi.cmd") or "").split(); n = len(wc()); wr(B_, "Charging\n"); tasto(2); time.sleep(1.2); check("in carica il Wi-Fi resta acceso", wc()[n:] == [], wc()[n:]); wr(B_, "Discharging\n"); check("sospesa a batteria: Wi-Fi in pausa", wait(lambda: wc()[n:] == ["pausa"]), wc()[n:]); time.sleep(.6); tasto(2); check("al risveglio riprende, una volta sola", wait(lambda: wc()[n:] == ["pausa", "riprendi"]) and (time.sleep(1.3) or True) and wc()[n:] == ["pausa", "riprendi"], wc()[n:]); sblocca(); wr(B_, st0)
    wr(RUN+"/auto", "1"); check("senza tocchi si sospende da sola", wait(lambda: bri() == "0")); os.remove(RUN+"/auto"); tasto(2); check("e si risveglia", bri() == b0, bri()); sblocca()
    tap(*bi("B_POWER")); tap(*bi("B_POFF")); check("Spegni", wait(lambda: rd(RUN+"/alim.cmd") == "spegni\n"), rd(RUN+"/alim.cmd")); shot("63-spegni")
    tasto(1); tap(*SYS)
    tap(*bi("B_RTOUCH")); tap(*bi("B_YES")); check("riavvio touch: SIGTERM a touchd", kills()[-1:] == ["59 15"], kills())
    # touchd riavviato e tocchi velocissimi
    open(TD, "wb").close(); time.sleep(.2); cnt = 0; tap(95, 730); time.sleep(.2); check("tocco dopo riavvio di touchd", region(fb(), 40, 130, 900, 30) != region(a, 40, 130, 900, 30))
    p.send_signal(signal.SIGSTOP); cnt += 1; put(169, 213, 0, 169, 213); p.send_signal(signal.SIGCONT); time.sleep(.5)
    check("tocco avvenuto durante un blocco: non perso", region(fb(), 0, 420, 1000, 200) != region(home, 0, 420, 1000, 200)); check("ancora attiva", alive())
    tap(95, 730); tap(*SYS); tap(*bi("B_LOOK")); tap(*bi(NB["B_LKMODE"]+1)); tap(*BACK); tap(*bi("B_RUI")); tap(*bi("B_YES")); check("riavvia interfaccia: esce con 0", wait(lambda: not alive()) and p.returncode == 0, p.returncode); check("il server web muore con lei", wait(lambda: get("") == b""))
    p = subprocess.Popen([EXE], stdout=subprocess.DEVNULL, env={}); time.sleep(.5); check("riparte con le impostazioni salvate: tema scuro", alive() and struct.unpack_from("<I", fb(), (740*W+10)*4)[0] & 0xffffff == ruolo("SURFACE", 1), hex(struct.unpack_from("<I", fb(), (740*W+10)*4)[0]))
    p.send_signal(signal.SIGSTOP); time.sleep(21); p.send_signal(signal.SIGCONT); time.sleep(.5); check("bloccata per 20 s: si chiude da sola", p.poll() == 128+signal.SIGALRM, p.returncode)
finally:
    p.poll() is None and p.kill()
sys.exit(bad != 0)
