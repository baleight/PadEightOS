"""yt_finto.py - fa la parte del programma yt (AppStorEight/youtube) per le prove dell'interfaccia: stessi comandi e stessi eventi, video e canali
inventati, immagini disegnate qui. Si copia col nome "yt" dove l'app cerca il suo programma. Accanto a se' scrive yt.cmd (i comandi ricevuti dai due
mestieri, con davanti s o g) e legge yt.modo, coi guasti da fingere: parole separate da spazi (muto, errore, vuoto, rotto, breve, lento, matto)."""
import os, random, select, sys, time
QUI = os.path.dirname(os.path.abspath(__file__)); T0 = time.monotonic()
def modo():
    try: return open(QUI+"/yt.modo").read().split()
    except OSError: return []
def nota(chi, l):
    with open(QUI+"/yt.cmd", "a", encoding="utf-8") as f: f.write(f"{chi} {l}\n")
def ev(s):
    d = (s+"\n").encode()
    while d:
        try: d = d[os.write(3, d):]
        except BlockingIOError: select.select([], [3], [], 1)
        except OSError: os._exit(0)

# ---- video e canali
CANALI = ["Quota Duemila", "La Bottega del Legno", "Cucina di Casa", "Stelle e Pianeti", "Storie di Mare", "Orto in Terrazza", "Fisica a Colazione", "Pianoforte Facile", "Motori d'Epoca", "Passo dopo Passo"]
TITOLI = [("Tre giorni a piedi sul crinale, col tempo che cambia", 0, 0), ("Un tavolo di rovere dall'inizio alla fine", 1, 2), ("Il pane senza impasto che viene sempre", 2, 3), ("Che cosa si vede stanotte a occhio nudo", 3, 4), ("La tempesta vista dal faro", 4, 1),
    ("Pomodori in vaso: gli errori da non fare", 5, 5), ("Perché il cielo è blu e il tramonto no", 6, 0), ("Imparare un notturno in un mese", 7, 6), ("Rimettere in moto un'auto ferma da trent'anni", 8, 7), ("La salita più bella dell'autunno", 0, 0),
    ("Incastri a coda di rondine, senza macchine", 1, 2), ("Lasagne della domenica: la ricetta di famiglia", 2, 3), ("Dentro una nube dove nascono le stelle", 3, 4), ("Una notte in peschereccio", 4, 1), ("Che cosa seminare a gennaio", 5, 5),
    ("Quanto pesa l'aria di una stanza?", 6, 6), ("Gli accordi che servono davvero", 7, 6), ("Il motore smontato pezzo per pezzo", 8, 7), ("Camminare sulla neve fresca all'alba", 9, 0), ("Il giro dell'isola in barca a vela", 4, 1),
    ("Una libreria per la casa piccola", 1, 2), ("Brodo, tortellini e pazienza", 2, 3), ("Saturno e i suoi anelli, spiegati bene", 3, 4), ("Il bosco in ottobre", 9, 0), ("Un balcone verde con poca spesa", 5, 5), ("Onde: le stesse nell'acqua e nella luce", 6, 1), ("Suonare con la mano sinistra", 7, 6), ("Strade di montagna, d'inverno", 8, 0)]
VISTE = ["12K", "340K", "1,2 Mln di", "87K", "5,4K", "2 Mln di", "640K", "33K"]; QUANDO = ["3 ore fa", "1 giorno fa", "4 giorni fa", "2 settimane fa", "1 mese fa", "8 mesi fa", "2 anni fa"]
DURATE = ["12:04", "8:37", "24:51", "1:02:18", "6:20", "17:45", "31:09", "10:00"]
def vid(k): return f"finto{k:06d}"
def cid(k): return "UC"+f"canale{k:02d}".ljust(22, "x")
def pid(k): return f"PLfinta{k:03d}"
def video(k, senza=False, tipo="V", dur=None):
    t, c, _ = TITOLI[k % len(TITOLI)]; giro = k//len(TITOLI)
    return "\t".join([tipo, vid(k), t+(f", parte {giro+1}" if giro else ""), "" if senza else CANALI[c], "" if senza else cid(c), dur or DURATE[k*5 % 8], VISTE[k*3 % 8]+" visualizzazioni", QUANDO[k*4 % 7], ""])
def canale(k): return "\t".join(["C", cid(k), CANALI[k], "", cid(k), "", f"{12+k*31}K iscritti", "", f"finta:canale{k}"])
def playlist(k): return "\t".join(["P", pid(k), ["I video migliori", "Da guardare con calma", "Tutta la serie"][k % 3], CANALI[k % 10], cid(k % 10), f"{12+k} video", "", "", f"finta:{k*3}"])

# ---- i disegni: una fila di tratti orizzontali per ogni riga
def col(r, g, b): return bytes((max(0, min(255, int(b))), max(0, min(255, int(g))), max(0, min(255, int(r))), 255))
def mescola(a, b, t): return [x+(y-x)*t for x, y in zip(a, b)]
def disegno(k, w, h, t=0.0):
    """righe di w pixel: il paesaggio numero k (il terzo numero di TITOLI), all'istante t in secondi"""
    scena = TITOLI[k % len(TITOLI)][2]; r = random.Random(k); su, giu = [((92, 148, 214), (250, 214, 170)), ((38, 78, 122), (150, 196, 214)), ((92, 62, 44), (178, 128, 84)), ((236, 208, 168), (250, 238, 214)), ((10, 12, 40), (54, 34, 92)), ((178, 214, 190), (236, 244, 224)), ((36, 32, 44), (92, 78, 110)), ((150, 160, 172), (224, 226, 228))][scena]
    sx, sy = w*(.25+.5*r.random()), h*(.24+.1*r.random()); f = [r.random()*6 for _ in range(6)]; import math; o = []
    colline = [[h*(.52+.13*s+.10*math.sin(x/w*5+f[s]+math.sin(t*.1)*.4)+.04*math.sin(x/w*13+f[s+3])) for x in range(0, w+8, 8)] for s in range(3)]
    stelle = {(r.randrange(h)): (r.randrange(w-3), 1+r.randrange(2)) for _ in range(h//2)}
    for y in range(h):
        p = bytearray(col(*mescola(su, giu, y/h))*w)
        def tratto(a, b, c):
            a, b = max(0, int(a)), min(w, int(b))
            if b > a: p[a*4:b*4] = c*(b-a)
        def tondo(cx, cy, q, c):
            d = q*q-(y-cy)*(y-cy)
            if d > 0: d = math.sqrt(d); tratto(cx-d, cx+d, c)
        if scena in (0, 1):
            tondo(sx+math.sin(t*.2)*w*.1, sy, h*.11, col(255, 240, 200))
            for s, cc in enumerate([((112, 132, 160), (70, 104, 96), (38, 66, 58)), ((60, 128, 160), (40, 100, 138), (22, 70, 108))][scena]):
                a = None
                for i, q in enumerate(colline[s]):
                    if y >= q and a is None: a = i*8
                    if y < q and a is not None: tratto(a, i*8, col(*cc)); a = None
                if a is not None: tratto(a, w, col(*cc))
        elif scena == 2:
            for q in range(9, 0, -1): tondo(w*.5+math.sin(t*.4)*w*.1, h*.55, h*.075*q, col(*(((202, 152, 98), (170, 118, 70))[q & 1])))
        elif scena == 3:
            tondo(w*.5, h*.54, h*.40, col(248, 248, 244)); tondo(w*.5, h*.54, h*.30, col(214, 156, 84)); [tondo(w*.5+math.cos(q*1.05+t*.3)*h*.17, h*.54+math.sin(q*1.05+t*.3)*h*.17, h*.055, col(*((190, 60, 44), (84, 128, 62))[q & 1])) for q in range(6)]
        elif scena == 4:
            if y in stelle: tratto(stelle[y][0], stelle[y][0]+stelle[y][1], col(240, 240, 255))
            d = abs(y-h*.5-(0))/(h*.05); d < 1 and tratto(w*.5-h*.46*math.sqrt(1-d*d), w*.5+h*.46*math.sqrt(1-d*d), col(196, 172, 128)); tondo(w*.5, h*.5, h*.24, col(226, 188, 122) if int(y/h*22) & 1 else col(210, 166, 104)); (0 < y-h*.5 < h*.035) and tratto(w*.5-h*.40, w*.5+h*.40, col(226, 204, 160))
        elif scena == 5:
            for q in range(5): x = w*(.14+.18*q); tondo(x, h*.42+q % 2*h*.08, h*.13, col(72+q*8, 142, 74)); tondo(x+h*.05, h*.46+q % 2*h*.08, h*.045, col(206, 62, 46)); y > h*.70 and tratto(x-h*.11+(y-h*.7)*.12, x+h*.11-(y-h*.7)*.12, col(176, 98, 62))
        elif scena == 6:
            if y > h*.38: [tratto(w*q/14+1, w*(q+1)/14-1, col(244, 242, 236) if (int(t*2)+k) % 14 != q or y < h*.6 else col(168, 200, 240)) for q in range(14)]
            if h*.38 < y < h*.74: [tratto(w*q/14-w*.018, w*q/14+w*.018, col(28, 26, 32)) for q in range(1, 14) if q % 7 not in (0, 3)]
        else:
            y > h*.74 and tratto(0, w, col(92, 94, 98)); h*.86 < y < h*.88 and [tratto((q*w*.2-t*60) % (w*1.2)-w*.1, (q*w*.2-t*60) % (w*1.2), col(236, 232, 210)) for q in range(6)]; h*.50 < y < h*.72 and tratto(w*.2, w*.8, col(170, 44, 40)); d = h*.50-y; 0 < d < h*.16 and tratto(w*.34+d*.6, w*.66-d*.4, col(188, 214, 224) if d < h*.13 else col(150, 38, 34)); [tondo(w*q, h*.72, h*.085, col(24, 24, 28)) or tondo(w*q, h*.72, h*.045, col(190, 192, 196)) for q in (.32, .68)]
        o.append(bytes(p))
    return o
def foto_canale(k, w, h):
    a, b = [((68, 110, 160), "Q"), ((150, 98, 54), "B"), ((190, 78, 60), "C"), ((70, 60, 130), "S"), ((34, 104, 132), "M"), ((72, 128, 74), "O"), ((190, 140, 50), "F"), ((96, 70, 110), "P"), ((130, 50, 46), "E"), ((80, 100, 90), "N")][k % 10]; import math; o = []
    for y in range(h):
        p = bytearray(col(*a)*w)
        for q, c in ((.34, mescola(a, (255, 255, 255), .75)), (.22, a), (.10+k % 3*.04, mescola(a, (255, 255, 255), .9))):
            d = (h*q)**2-(y-h*.5)**2
            if d > 0: d = math.sqrt(d); x0, x1 = int(w*.5-d), int(w*.5+d); p[x0*4:x1*4] = col(*c)*(x1-x0)
        o.append(bytes(p))
    return o

# ---- yt servizio
def servizio():
    import mmap, re
    N, MW, MH = 24, 360, 204; f = os.open(os.environ["YT_MINI"], os.O_RDWR | os.O_CREAT, 0o600); os.ftruncate(f, N*MW*MH*4); m = mmap.mmap(f, N*MW*MH*4); buf = b""; attesa = []
    def voci(n, L, segno=None):
        for v in L: ev(f"v {n}\t{v}")
        if segno: ev(f"k {n} {segno}")
        ev(f"f {n} {len(L)}")
    def fai(l):
        c, n, a = l[0], int(l[2:].split(" ")[0] or 0), (l[2:].split(" ", 1)+[""])[1]; M = modo()
        if c in "HCIPDAF":
            if "muto" in M: return
            if "errore" in M: ev(f"e {n} Internet non risponde"); return
            if "vuoto" in M: ev(f"f {n} 0"); return
            if "matto" in M:                    # righe che non vogliono dire niente
                for q in ("", "v", "v x", f"v {n}", f"v {n}\t", f"v {n}\tV", f"v {n}\tV\t", f"v {n}\tV\t{'x'*900}\t{'y'*3000}", f"v {n}\tV\tstorto\t\t\t\t\t\t\t\t\t\t\t", f"k {n}", f"k {n} ", f"k {n} b", f"m 99 1", "m -1 4", "q", "u", f"d {n}", f"D {n}", f"c {n}", "e", "f", f"v {n}\tV\t%s%n%d\t%s%s%s%n", f"d {n}\t%n%n"): ev(q)
        if c == "H": voci(n, [video(k) if k % 7 != 3 else video(k, tipo="S", dur="0:41") for k in range(28)], "b SEGNO-CASA-1")
        elif c == "C":
            q = sum(map(ord, a[2:]))
            if a[0] == "c": voci(n, [canale(k) for k in range(10)])
            elif a[0] == "p": voci(n, [playlist(k) for k in range(9)])
            elif "niente" in a: voci(n, [])
            else: voci(n, [canale(q % 10)]*(a[0] == "t")+[video((q+k*5) % 60, dur=None if k != 4 else "In diretta") for k in range(17)]+[playlist(q % 9)]*(a[0] == "t"), "s SEGNO-CERCA-1")
        elif c == "I":
            k = int(re.search(r"\d+", a).group()) if "canale" in a else 0; ev(f"c {n}\t{CANALI[k % 10]}\t{a}\t{12+k*31}K iscritti\tfinta:canale{k}"); voci(n, [video(x, senza=True) for x in range(60) if TITOLI[x % len(TITOLI)][1] == k % 10])
        elif c == "P": voci(n, [video(x*3+int(a[-3:])) for x in range(8)])
        elif c == "D":
            k = int(a[5:]) if a[5:].isdigit() else 0; t, cc, _ = TITOLI[k % len(TITOLI)]
            ev("\t".join([f"d {n}", t, f"{(k*7919) % 900+31}.{(k*7331) % 900+100} visualizzazioni", "14 dic 2026", f"{k % 40+2}K", CANALI[cc], cid(cc), f"{12+cc*31}K iscritti", f"finta:canale{cc}"]))
            ev(f"D {n}\t{t}.\x1f\x1fIn questo video lo facciamo con calma, un passo alla volta, e alla fine rispondiamo alle domande dei commenti.\x1f\x1f0:00 Prima di partire\x1f2:40 Quello che serve\x1f7:15 Il momento difficile\x1f11:30 Com'è venuto\x1f\x1fLe musiche sono di chi le ha scritte, le riprese sono nostre.")
            voci(n, [video((k+1+x*3) % 60) for x in range(18)], "n SEGNO-SIMILI-1")
        elif c == "A": z = a.split("-")[-1]; voci(n, [video(30+k+20*(int(z)-1)) for k in range(20)], f"{a[0]} {a[2:-len(z)]}{int(z)+1}" if int(z) < 3 else None)
        elif c == "F":
            L = [r.split("\t")[1] for r in open(a, encoding="utf-8") if r.startswith("C\t")]; K = [int(re.search(r"\d+", r).group()) for r in L if "canale" in r]
            voci(n, [video(x) for x in range(56) if TITOLI[x % len(TITOLI)][1] in K][:30])
        elif c == "U": ev("\t".join([f"u {n}"]+([a+x for x in ("", " facile", " in casa", " per principianti", " passo dopo passo", " 2026")] if "muto" not in M else [])))
    def mini(l):
        k, g, w, h, u = l[2:].split(" ", 4); k, g, w, h = int(k), int(g), int(w), int(h); q = u.split("/"); M = modo()
        if "errore" in M or "senzafoto" in M: ev(f"q {k} {g}"); return
        r = foto_canale(int(u[12:]), w, h) if u.startswith("finta:canale") else disegno(int(u[6:]) if u.startswith("finta:") else int(q[4][5:]) if q[4][5:].isdigit() else 0, w, h)
        for y, x in enumerate(r): o = (k*MW*MH+y*MW)*4; m[o:o+w*4] = x
        ev(f"m {k} {g}")
    while True:
        r = select.select([0], [], [], 0 if attesa else None)[0]
        if r:
            d = os.read(0, 65536)
            if not d: return
            buf += d
            while b"\n" in buf:
                l, buf = buf.split(b"\n", 1); l = l.decode("utf-8", "replace"); nota("s", l)
                if l[:1] == "M": attesa.append(l)
                elif l[:1] == "Z": attesa.clear()
                elif l[1:2] == " " and l[0] != "X": "lento" in modo() and time.sleep(.6); fai(l)
        elif attesa: mini(attesa.pop(0))

# ---- yt guarda
def guarda(ide, alt, da):
    import mmap
    AREA = 768*932; f = os.open(os.environ["NSIPAD_SHM"], os.O_RDWR | os.O_CREAT, 0o600); os.ftruncate(f, AREA*4); m = mmap.mmap(f, AREA*4); k = int(ide[5:]) if ide[5:].isdigit() else 0; M = modo()
    dur = 6000 if "breve" in M else 600000; pos = float(da); pausa = solo = 0; W, H, x, y, w, h = 1024, 676, 0, 0, 1024, 676; buf = b""; libero = True; ult = ultp = time.monotonic(); fresco = True; fps = 12
    ev("L 1")
    if "muto" in M: time.sleep(60)
    if "errore" in M: time.sleep(.2); ev("E Questo video non è disponibile"); ev("F"); return 1
    if "rotto" in M: time.sleep(.3); os._exit(3)
    time.sleep(.8 if "lento" in M else .15); ev(f"K {alt or 360} {alt} 480 360 240 144"); ev(f"P {int(pos)} {dur} {int(pos)}"); ev("L 0"); ev("S 0")
    while True:
        ora = time.monotonic(); r = select.select([0], [], [], .02)[0]
        if r:
            d = os.read(0, 4096)
            if not d: return 0
            buf += d
            while b"\n" in buf:
                l, buf = buf.split(b"\n", 1); l = l.decode(); c, a = l[:1], l[2:]
                if c != "N": nota("g", l)
                if c == "N": libero = True
                elif c == "Q": return 0
                elif c == "P": pausa = int(a); ev(f"S {pausa}")
                elif c == "J": pos = max(0, min(dur-1000, pos+int(a)*1000)); fresco = True; ev("L 1"); ev("L 0"); ev(f"P {int(pos)} {dur} {int(pos)}")
                elif c == "G": pos = max(0, min(dur-1000, int(a))); fresco = True; ev("L 1"); ev("L 0"); ev(f"P {int(pos)} {dur} {int(pos)}")
                elif c == "K": alt = int(a); ev(f"K {alt or 360} {alt} 480 360 240 144")
                elif c == "V": solo = int(a); ev(f"L {1-solo}"); time.sleep(.1); ev("L 0"); fresco = not solo
                elif c == "O":
                    W, H, x, y, w, h = map(int, a.split()); assert W*H <= AREA and w >= 32 and h >= 32 and x+w <= W and y+h <= H, l
                    m[0:AREA*4] = bytes(AREA*4); ev(f"W {W} {H}"); ev(f"D 0 0 {W} {H}"); libero = False; fresco = True
        ora2 = time.monotonic(); pausa or "fermo" in M or (pos := pos+(ora2-ult)*1000); ult = ora2
        if pos >= dur: ev(f"P {dur} {dur} {dur}"); ev("F"); return 0
        if libero and not solo and (fresco or (not pausa and "fermo" not in M and ora2-T0 > 1/fps)):
            for j, r in enumerate(disegno(k, w, h, pos/1000)): o = ((y+j)*W+x)*4; m[o:o+w*4] = r
            globals()["T0"] = ora2; ev(f"D {x} {y} {w} {h}"); libero = fresco = False
        if ora2-ultp > .5 and not pausa: ultp = ora2; ev(f"P {int(pos)} {dur} {int(min(dur, pos+40000))}")

if __name__ == "__main__":
    a = sys.argv[1:]; nota("avvio", " ".join(a)); os.set_blocking(3, False)
    sys.exit(servizio() if a[:1] == ["servizio"] else guarda(a[1], int(a[2]), int(a[3])) if a[:1] == ["guarda"] and len(a) == 4 and len(a[1]) == 11 else 2)
