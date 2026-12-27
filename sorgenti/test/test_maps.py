#!/usr/bin/env python3
"""Prova l'app Mappe con un servizio dei riquadri finto (al posto di "nsfb --mappa"): spostare, ingrandire in tutti i
modi, cercare, ricordare il posto, restare senza rete. Stessi strumenti e argomenti di test_ipadui.py."""
import os
_s = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "test_ipadui.py"), encoding="utf-8").read()
exec(compile(_s[:_s.index("p = subprocess.Popen([EXE]")], "test_ipadui.py", "exec"))
os.makedirs(DOC, exist_ok=True)
FINTO = r'''#!/usr/bin/python3 -I
import os, sys
R = %r
def nota(f, s):
    with open(R+"/"+f, "a") as h: h.write(s+"\n")
nota("maps.arg", "%%d|%%s" %% (os.getpid(), "|".join(["--mappa", *sys.argv[3:]])))
d = sys.argv[4]
for l in sys.stdin:
    l = l.rstrip("\n"); nota("maps.cmd", l); p = l.split(" ")
    if p[0] == "T":
        z, x, y = map(int, p[1:4])
        if os.path.exists(R+"/offline"): os.write(3, b"e %%d %%d %%d\n" %% (z, x, y)); continue
        c = bytes((40+(y%%5)*40, 40+(x%%5)*40, 40+(z*11)%%200, 255)); nero = bytes((0, 0, 0, 255))
        righe = (nero*16 + c*240)*16 + c*256*240
        open("%%s/%%d_%%d_%%d" %% (d, z, x, y), "wb").write(righe); os.write(3, b"t %%d %%d %%d\n" %% (z, x, y))
    elif p[0] == "G":
        os.write(3, b"n Luogo non trovato\n" if "ulla" in l else b"g 71000000 49000000 12 Posto di prova\n")
''' % RUN
open(RUN+"/ns/nsfb", "w").write(FINTO); os.chmod(RUN+"/ns/nsfb", 0o755)
for f in ("maps.arg", "maps.cmd", "offline"):
    if os.path.exists(RUN+"/"+f): os.remove(RUN+"/"+f)
MAPPE = CA["mappe"]; CERCA, MENO, PIU = (457, 740), (842, 740), (962, 740)
def pix(x, y): return struct.unpack_from("<I", fb(), (y*W+x)*4)[0] & 0xffffff
def atteso(x19, y19, z, sx, sy):                 # il colore del riquadro finto in quel punto dello schermo
    wx = (x19 >> (19-z)) - 512 + sx; wy = (y19 >> (19-z)) - 338 + sy - 36
    if wx % 256 < 16 and wy % 256 < 16: return 0
    tx = (wx >> 8) % (1 << z); ty = wy >> 8
    return (40+(z*11) % 200) << 16 | (40+(tx % 5)*40) << 8 | (40+(ty % 5)*40)
PUNTI = [(100, 100), (300, 250), (760, 180), (200, 560), (880, 600), (640, 420), (30, 690)]
def scarto(x19, y19, z):                         # le dita simulate possono cadere un pixel piu' in la': (dx, dy) che torna, o None
    for ox, oy in sorted(((a, b) for a in range(-3, 4) for b in range(-3, 4)), key=lambda o: abs(o[0])+abs(o[1])):      # col PC carico anche tre
        if all(pix(*q) == atteso(x19+ox*(1 << (19-z)), y19+oy*(1 << (19-z)), z, *q) for q in PUNTI): return ox, oy
def vista(x19, y19, z): return scarto(x19, y19, z) is not None
def diff(x19, y19, z): return [(q, hex(pix(*q)), hex(atteso(x19, y19, z, *q))) for q in PUNTI if pix(*q) != atteso(x19, y19, z, *q)]
def vista_e(x19, y19, z, nome, t=4):            # restituisce il centro vero
    check(nome, wait(lambda: vista(x19, y19, z), t), diff(x19, y19, z)[:3]); o = scarto(x19, y19, z) or (0, 0)
    return x19+o[0]*(1 << (19-z)), y19+o[1]*(1 << (19-z))
def tondo(v, z): return v >> (19-z) << (19-z)     # due dita ripartono dal pixel intero del livello di prima
def comandi(): return (rd(RUN+"/maps.cmd") or "").split("\n")[:-1]
def avvii(): return (rd(RUN+"/maps.arg") or "").split("\n")[:-1]
def trascina(a, b, n=10, fermo=.2):             # si ferma prima di alzare il dito: niente inerzia
    global cnt; cnt += 1
    for i in range(n+1): put(a[0]+(b[0]-a[0])*i//n, a[1]+(b[1]-a[1])*i//n, 1, *a); time.sleep(.02)
    time.sleep(fermo); put(*b, 0, *a); time.sleep(.3)
def due(a, b, c, d, n=8, dt=.02, after=.4):      # due dita: la prima da a a b, la seconda da c a d
    global cnt; cnt += 1; lerp = lambda u, v, i: (u[0]+(v[0]-u[0])*i//n, u[1]+(v[1]-u[1])*i//n)
    put(*a, 1, *a); time.sleep(.04)
    for i in range(n+1): put(*lerp(a, b, i), 1, *a, due=lerp(c, d, i)); time.sleep(dt if i else .08)     # le dita ferme un momento: e' la misura di partenza
    put(*b, 1, *a); time.sleep(.04); put(*b, 0, *a); time.sleep(after)
def pizzico(centro, da, a): x, y = centro; due((x-da//2, y), (x-a//2, y), (x+da//2, y), (x+a//2, y))
X0, Y0 = 71769201, 49723411
p = subprocess.Popen([EXE], stdout=subprocess.DEVNULL, env={})
try:
    time.sleep(.8); check("avvio", p.poll() is None); shot("m00-home")
    tap(*MAPPE); check("il servizio parte, passando dal PC", wait(lambda: len(avvii()) == 1 and avvii()[0].endswith("|--mappa|http://127.0.0.1:3128|"+RUN+"/mappa")), avvii())
    vista_e(X0, Y0, 6, "la prima volta: l'Italia, riquadri al loro posto"); shot("m01-italia")
    check("si chiedono solo i riquadri che si vedono", 1 < len([c for c in comandi() if c.startswith("T 6 ")]) <= 30, comandi())
    check("i file dei riquadri non restano", wait(lambda: not os.listdir(RUN+"/mappa")), os.listdir(RUN+"/mappa"))
    trascina((700, 300), (400, 380))
    x, y = vista_e(X0 + 300*8192, Y0 - 80*8192, 6, "un dito sposta la mappa sotto il dito")
    prima = fb(); drag((300, 300), (700, 300), n=5, dt=.015, after=.05); a = fb(); time.sleep(.25); b = fb()
    check("lanciata, continua a scorrere", region(a, 0, 40, 1024, 600) != region(b, 0, 40, 1024, 600))
    time.sleep(1.6); a = fb(); time.sleep(.3); check("e poi si ferma", region(a, 0, 40, 1024, 600) == region(fb(), 0, 40, 1024, 600))
    tap(*HOME); posto = (rd(DOC+"/mappe.txt") or "").split()
    check("uscendo il posto resta nei Documenti", len(posto) == 3 and posto[2] == "6" and int(posto[0]) < x, (posto, x))
    x, y = int(posto[0]), int(posto[1])
    tap(*MAPPE); vista_e(x, y, 6, "riaperta: stesso posto")
    tap(*PIU); vista_e(x, y, 7, "+ ingrandisce tenendo il centro"); tap(*MENO); vista_e(x, y, 6, "- rimpicciolisce")
    check("cambiando livello si lascia perdere la coda", "X" in comandi())
    tap(200, 200, .05, .08); tap(200, 200, .05, .4)
    dx, dy = 200-512, 200-36-338; x7, y7 = x + dx*8192 - dx*4096, y + dy*8192 - dy*4096
    x, y = vista_e(x7, y7, 7, "doppio tocco: ingrandisce nel punto toccato")
    pizzico((512, 374), 100, 210); x, y = tondo(x, 7), tondo(y, 7); x, y = vista_e(x, y, 8, "due dita che si allargano: un livello in piu'"); shot("m02-pizzico")
    pizzico((512, 374), 400, 100); x, y = vista_e(x, y, 6, "che si stringono: due in meno")
    pizzico((300, 500), 200, 420); x, y = tondo(x, 6), tondo(y, 6); dx, dy = 300-512, 500-36-338; x, y = x + dx*8192 - dx*4096, y + dy*8192 - dy*4096
    x, y = vista_e(x, y, 7, "il punto fra le dita resta li'")
    a = fb(); pizzico((512, 374), 200, 206); x, y = vista_e(x, y, 7, "un movimento minimo lascia tutto com'era")
    cnt += 1; put(412, 374, 1, 412, 374); time.sleep(.05)       # a meta' del gesto si vede l'anteprima ingrandita
    put(412, 374, 1, 412, 374, due=(612, 374)); time.sleep(.05)
    for i in range(1, 6): put(412-i*10, 374, 1, 412, 374, due=(612+i*10, 374)); time.sleep(.03)
    time.sleep(.2)
    check("durante il gesto la mappa segue le dita", region(fb(), 0, 40, 1024, 600) != region(a, 0, 40, 1024, 600)); shot("m03-anteprima")
    put(362, 374, 0, 412, 374); time.sleep(.5); x, y = tondo(x, 7), tondo(y, 7); vista_e(x, y, 8, "alzando le dita arrivano i riquadri nuovi")
    # ---- cerca
    tap(*CERCA); time.sleep(.3); shot("m04-tastiera"); scrivi("colosseo"); shot("m05-scritto"); tap(*IT["\n"])
    check("la ricerca arriva al servizio, con la maiuscola", wait(lambda: "G Colosseo" in comandi()), comandi()[-3:])
    vista_e(71000000, 49000000, 12, "trovato: la mappa va li'")
    check("con la puntina sul posto", pix(512, 36+338-30) == ruolo("ERROR") and pix(512, 36+338-24) == ruolo("ON_ERROR"), (hex(pix(512, 344)), hex(pix(512, 350)))); shot("m06-trovato")
    trascina((500, 300), (600, 300)); check("la puntina si sposta con la mappa", pix(612, 344) == ruolo("ERROR") and pix(512, 344) != ruolo("ERROR"), (hex(pix(612, 344)), hex(pix(512, 344))))
    tap(*CERCA); time.sleep(.2); scrivi("nulla"); tap(*IT["\n"]); time.sleep(.5); shot("m07-non-trovato")
    check("luogo inesistente: la mappa resta dov'e'", vista(71000000 - 100*128, 49000000, 12), diff(71000000 - 100*128, 49000000, 12)[:3])
    tap(*CERCA); time.sleep(.2); tap(*BACK); time.sleep(.3); check("Indietro chiude solo la tastiera", wait(lambda: vista(71000000 - 100*128, 49000000, 12)), diff(71000000 - 100*128, 49000000, 12)[:3])
    # ---- uscire, rete che manca, servizio che si ferma
    tap(*HOME); check("uscendo il servizio si chiude", wait(lambda: subprocess.run(["pgrep", "-f", RUN+"/ns/nsfb"], capture_output=True).returncode == 1))
    check("e la memoria si libera", not os.listdir(RUN+"/mappa"))
    wr(RUN+"/offline", "1"); tap(*MAPPE); time.sleep(1); shot("m08-senza-rete")
    check("senza rete: un avviso, non una pagina vuota", pix(262, 36+338-40) not in (0xe6e3dd, 0xd4d0c8), hex(pix(262, 334)))
    os.remove(RUN+"/offline"); check("tornata la rete si riprova da soli", wait(lambda: vista(71000000 - 100*128, 49000000, 12), 14), diff(71000000 - 100*128, 49000000, 12)[:3])
    n = len(avvii()); subprocess.run(["pkill", "-f", RUN+"/ns/nsfb"]); check("se il servizio si ferma, riparte", wait(lambda: len(avvii()) == n+1, 9), avvii())
    tap(*PIU); vista_e(71000000 - 100*128, 49000000, 13, "e funziona ancora")
    n = len(avvii()); wr(RUN+"/wifi.ok", "10.0.0.7\n"); check("col Wi-Fi si va diretti", wait(lambda: len(avvii()) == n+1 and "|--mappa|-|" in avvii()[-1], 4), avvii()[-1:])
    os.remove(RUN+"/wifi.ok"); check("e senza si torna al PC", wait(lambda: len(avvii()) == n+2 and ":3128" in avvii()[-1], 4), avvii()[-1:])
    # ---- verticale
    n = len(comandi()); wr(RUN+"/sensori", "300 0 16000"); time.sleep(1.8); shot("m09-verticale")
    check("girando l'iPad la mappa riempie lo schermo alto", p.poll() is None and any(c.startswith("T 13 ") for c in comandi()[n:]), comandi()[n:][:6])
    wr(RUN+"/sensori", "300 -16000 0"); time.sleep(1.8); vista_e(71000000 - 100*128, 49000000, 13, "tornata orizzontale")
    tap(*HOME); check("alla fine: ancora attiva", p.poll() is None)
finally:
    p.send_signal(signal.SIGTERM); time.sleep(.2); p.kill()
print("ERRORI:", bad); sys.exit(1 if bad else 0)
