#!/usr/bin/env python3
"""Prova il programma dell'app Cornice (AppStorEight/cornice/cornice.c) e, con lui, l'apertura delle foto di foto/foto.c: verso EXIF, ordine, giri a caso,
foto affiancate, ritagli, file rovinati, righe a caso. Uso: test_cornice_prog.py <cornice> <foto> <cartella>, compilati per il PC coi controlli di gcc."""
import mmap, os, random, select, shutil, struct, subprocess, sys, time
EXE, FOTO, D = map(os.path.abspath, sys.argv[1:4]); shutil.rmtree(D, True); os.makedirs(D+"/lib"); L = D+"/lib"; bad = 0
def check(name, ok, extra=""):
    global bad; bad += not ok; print("OK  " if ok else "ERR ", name, extra if not ok else "", flush=True)
def jpg(p, w, h, f, exif=None, q=2, fmt="mjpeg", piu=()):          # f(x, y) -> (r, g, b)
    raw = b"".join(bytes(f(x, y)) for y in range(h) for x in range(w))
    b = subprocess.run(["ffmpeg", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{w}x{h}", "-i", "-", "-frames:v", "1", *(["-pix_fmt", "yuvj444p", "-q:v", str(q)] if fmt == "mjpeg" else []), *piu, "-f", "image2pipe", "-c:v", fmt, "-"], input=raw, capture_output=True, check=True).stdout
    if exif: b = b[:2]+b"\xff\xe1"+struct.pack(">H", len(exif)+2)+exif+b[2:]
    os.makedirs(os.path.dirname(p), exist_ok=True); open(p, "wb").write(b)
def exif(verso, data=b"2019:08:12 10:20:30\0", E="<"):
    i0 = struct.pack(E+"HHHIHHHHII", 2, 0x112, 3, 1, verso, 0, 0x8769, 4, 1, 38)+struct.pack(E+"I", 0); ex = struct.pack(E+"HHHIII", 1, 0x9003, 2, len(data), 56, 0)+data
    return b"Exif\0\0"+(b"II*\0" if E == "<" else b"MM\0*")+struct.pack(E+"I", 8)+i0+ex
class C:
    A = 1024*768
    def __init__(s, *dirs):
        s.shm = D+"/fb"; open(s.shm, "wb").truncate(s.A*12); r, w = os.pipe(); s.r = r; s.b = b""; s.W, s.H = 1024, 768
        s.p = subprocess.Popen([EXE, *dirs], stdin=subprocess.PIPE, stderr=open(D+"/err", "ab"), env={"NSIPAD_SHM": s.shm}, preexec_fn=lambda: os.dup2(w, 3), close_fds=False); os.close(w); s.m = mmap.mmap(os.open(s.shm, os.O_RDWR), s.A*12)
    def di(s, *c): s.p.stdin.write("".join(x+"\n" for x in c).encode()); s.p.stdin.flush()
    def ev(s, t=20):
        while b"\n" not in s.b:
            if not select.select([s.r], [], [], t)[0]: return None
            d = os.read(s.r, 65536)
            if not d: return None
            s.b += d
        l, s.b = s.b.split(b"\n", 1); return l.decode("utf-8", "replace")
    def fino(s, c, t=20):
        o = []
        while (e := s.ev(t)):
            o.append(e)
            if e[0] in c: return o
        return o
    def misura(s, w, h, *k): s.W, s.H = w, h; s.di("C %d %d %d %d" % (w, h, *k))
    def px(s, a, x, y): v = struct.unpack_from("<I", s.m, (a*s.A+y*s.W+x)*4)[0]; return v >> 16 & 255, v >> 8 & 255, v & 255
    def chiudi(s): s.p.stdin.close(); r = s.p.wait(10); os.close(s.r); return r
vic = lambda a, b, t=14: all(abs(x-y) <= t for x, y in zip(a, b)); R, G, B, Y = (200, 40, 40), (40, 170, 60), (40, 60, 200), (220, 200, 40)
quadri = lambda w, h: lambda x, y: (R if x < w//2 else G) if y < h//2 else (B if x < w//2 else Y)          # rosso e verde sopra, blu e giallo sotto
# ---- il verso: otto foto che, viste diritte, sono tutte uguali
for o in range(1, 9):
    f = quadri(480, 360); W, H = 480, 360           # la foto diritta; nel file ci sono i pixel come li ha visti il sensore
    g = {1: lambda x, y: (x, y), 2: lambda x, y: (W-1-x, y), 3: lambda x, y: (W-1-x, H-1-y), 4: lambda x, y: (x, H-1-y), 5: lambda x, y: (y, x), 6: lambda x, y: (W-1-y, x), 7: lambda x, y: (W-1-y, H-1-x), 8: lambda x, y: (y, H-1-x)}[o]
    jpg(f"{L}/versi/v{o}.jpg", *((W, H) if o < 5 else (H, W)), lambda x, y: f(*g(x, y)), exif(o, E="<>"[o & 1]))
c = C(L+"/versi"); c.di("R"); e = c.fino("T"); check("un album di otto foto", e == [f"A 0 8 versi\t{L}/versi", "T 1 8"], e); c.misura(1024, 768, 0, 1); c.di("V 0 1"); check("tutte scelte", c.ev() == "N 8")
for k in range(8):
    c.di(f"P {k%3} {k}"); e = c.ev(); q = [c.px(k % 3, x, y) for x, y in ((100, 100), (900, 100), (100, 700), (900, 700))]; check(f"verso {k+1}: diritta, con la sua data", e == f"P {k%3} {k} 1 20190812 v{k+1}.jpg" and all(vic(a, b) for a, b in zip(q, (R, G, B, Y))), (e, q))
check("e si chiude quando non serve piu'", c.chiudi() == 0)
for o in (1, 6, 7): subprocess.run([FOTO, "sfondo", "400", "300", D+"/s", f"{L}/versi/v{o}.jpg"], check=True, env={"ASAN_OPTIONS": "detect_leaks=0"}); s = open(D+"/s", "rb").read(); p = lambda x, y: (s[(y*400+x)*4+2], s[(y*400+x)*4+1], s[(y*400+x)*4]); check(f"anche per lo sfondo, verso {o}", p(50, 50)[0] > p(50, 50)[1]*2 and p(350, 50)[1] > p(350, 50)[0]*2 and p(50, 250)[2] > p(50, 250)[0]*2, (p(50, 50), p(350, 50), p(50, 250)))
# ---- album, ordine naturale, nomi difficili
T = lambda v: (lambda x, y: v)
for n in ("foto 10", "foto 2", "Foto 1", "città à\ttab" if False else "città è"): jpg(f"{L}/ordine/{n}.jpg", 64, 48, T(R))
jpg(L+"/ordine/dentro/più giù/x.png", 40, 30, T(G), fmt="png"); os.makedirs(L+"/ordine/.nascosta"); os.makedirs(L+"/ordine/Un libro.pagine"); shutil.copy(L+"/ordine/foto 2.jpg", L+"/ordine/Un libro.pagine/0001.jpg"); shutil.copy(L+"/ordine/foto 2.jpg", L+"/ordine/.nascosta/"); shutil.copy(L+"/ordine/foto 2.jpg", L+"/ordine/schermata-9.jpg"); open(L+"/ordine/testo.txt", "w").write("no")
c = C(L+"/ordine", "/non/esiste"); c.di("R"); e = c.fino("T"); check("sottocartelle si', nascoste, schermate e pagine dei libri no", e == [f"A 0 4 ordine\t{L}/ordine", f"A 1 1 più giù\t{L}/ordine/dentro/più giù", "T 2 5"], e)
c.misura(1024, 768, 0, 1); c.di("V 0 1"); c.ev(); n = []
for k in range(5): c.di(f"P 0 {k}"); n.append(c.ev().split(" ", 5)[5])
check("in ordine: 1, 2, 10", n == ["città è.jpg", "Foto 1.jpg", "foto 2.jpg", "foto 10.jpg", "x.png"], n); c.di("X", f"+ {L}/ordine/dentro/più giù", "V 0 1"); check("solo un album", c.ev() == "N 1"); c.di("P 0 0"); check("la sua foto", c.ev().endswith("x.png") and vic(c.px(0, 512, 384), G)); c.di("P 0 7"); check("e poi sempre quella", (c.ev() or "").startswith("P 0 7 1 ")); c.chiudi()
# ---- in piedi: due alla volta; larghe: intere col fondo
for i, (n, w, h, v) in enumerate((("a", 300, 400, R), ("b", 400, 300, G), ("c", 300, 400, B), ("d", 900, 200, Y), ("e", 300, 400, G), ("f", 400, 390, R))): jpg(f"{L}/forme/{n}.jpg", w, h, T(v))
c = C(L+"/forme"); c.di("R"); c.fino("T"); c.misura(1024, 768, 0, 1); c.di("V 0 1"); c.ev(); o = []
for k in range(5): c.di(f"P 0 {k}"); o.append(c.ev().split()[3]+c.b.decode()); o[-1] = (o[-1], c.px(0, 200, 384), c.px(0, 800, 384), c.px(0, 511, 384), c.px(0, 512, 20))
check("la prima in piedi si prende la terza", o[0][0] == "2" and vic(o[0][1], R) and vic(o[0][2], B) and o[0][3] == (0, 0, 0), o[0]); check("poi quella saltata", o[1][0] == "1" and vic(o[1][1], G) and vic(o[1][2], G), o[1]); check("quella larga e' intera, col fondo piu' scuro", vic(o[2][1], Y) and vic(o[2][4], [x//2 for x in Y], 18), o[2])
check("l'ultima in piedi e' sola: intera, al centro", o[3][0] == "1" and vic(o[3][3], G) and vic(o[3][1], [x//2 for x in G], 18), o[3]); check("quella quasi quadrata si ritaglia", vic(o[4][1], R) and vic(o[4][4], R), o[4]); c.di("P 1 0"); check("tornando indietro sono le stesse", c.ev().split()[3] == "2" and vic(c.px(1, 200, 384), R) and vic(c.px(1, 800, 384), B))
c.misura(1024, 768, 1, 0); c.di("Q 0", "P 0 0"); check("una alla volta e intere", c.ev().split()[3] == "1" and vic(c.px(0, 512, 384), R) and vic(c.px(0, 100, 384), [x//2 for x in R], 18), c.px(0, 100, 384)); c.misura(768, 1024, 0, 1); c.di("Q 1", "P 0 1"); e = c.ev(); check("girando si ridecide dalla foto che si guardava", e.split()[3] == "2" and vic(c.px(0, 400, 200), G), (e, c.px(0, 400, 200)))
c.di("Z 2", "I 2 10 20 300 400 0"); check("l'anteprima, solo nel suo posto", c.ev() == "D 2 10 20 300 400" and c.px(2, 5, 25) == (0, 0, 0) and c.px(2, 312, 100) == (0, 0, 0) and c.px(2, 100, 200) != (0, 0, 0)); c.di("Z 1", "M 1 16 30 242 150 0"); check("la copertina", c.ev() == "D 1 16 30 242 150" and vic(c.px(1, 30, 40), R)); c.di("M 1 700 1000 242 150 0", "M 1 0 0 10 10 99", "I 2 0 0 9999 10 0", "P 9 1", "P 0 -3"); a = c.ev(2); c.di("P 0 0"); e = c.ev(); check("fuori dallo schermo: niente", a in (None, "E 0 -3") and e.startswith("P 0 0"), (a, e)); c.chiudi()
# ---- a caso: ogni giro le mostra tutte una volta, i giri sono diversi, e a parita' di seme non cambia
for i in range(23): jpg(f"{L}/tante/{i:02d}.jpg", 32, 24, T((i*10, 255-i*10, 90)))
c = C(L+"/tante"); c.di("R"); c.fino("T"); c.misura(320, 240, 0, 1)
def giri(seme, n=69):
    c.di(f"V 1 {seme}"); c.fino("N"); o = []
    for k in range(n): c.di(f"P 0 {k}"); o.append(c.ev().split()[5])
    return o
a = giri(7); check("ogni giro tutte, una volta", all(sorted(a[i:i+23]) == [f"{k:02d}.jpg" for k in range(23)] for i in (0, 23, 46))); check("e ogni giro in un altro ordine", a[:23] != a[23:46] != a[46:] and a[:23] != sorted(a[:23])); c.di("P 1 5"); check("tornando a un giro prima si ritrova la stessa", c.ev().split()[5] == a[5]); check("stesso seme, stesso ordine", giri(7) == a and giri(8) != a)
c.di("Q 30", "P 0 30", ); check("ripartendo da meta' giro non si ripete niente", c.ev().split()[5] == a[30] if giri(7, 31) and not c.di("Q 30", "P 0 30") else False, a[30]); o = [a[k] for k in range(23, 30)]
for k in range(30, 46): c.di(f"P 0 {k}"); o.append(c.ev().split()[5])
check("e il giro finisce giusto", sorted(o) == [f"{k:02d}.jpg" for k in range(23)], sorted(o)); c.di(*[f"P 0 {k}" for k in range(60)], "P 1 0"); e = [c.ev()]; e.append(c.ev()); check("di tante richieste per la stessa area vale l'ultima", any(x.startswith("P 0 59") for x in e) or any((c.ev() or "").startswith("P 0 59") for _ in range(8)), e); c.chiudi()
# ---- file rovinati: si saltano, e il resto va avanti
os.makedirs(L+"/male"); buona = open(L+"/versi/v1.jpg", "rb").read(); random.seed(5)
for i in range(40):
    b = bytearray(buona); [b.__setitem__(random.randrange(2, len(b)), random.randrange(256)) for _ in range(random.choice((1, 5, 60, 900)))]; open(f"{L}/male/a{i:02d}.jpg", "wb").write(b[:random.randrange(3, len(b))] if i % 3 == 0 else b)
for i in range(30):                             # l'EXIF pieno di numeri a caso
    x = bytearray(exif(6)); [x.__setitem__(random.randrange(6, len(x)), random.randrange(256)) for _ in range(random.choice((1, 3, 20)))]; open(f"{L}/male/e{i:02d}.jpg", "wb").write(buona[:2]+b"\xff\xe1"+struct.pack(">H", len(x)+2)+x+buona[2:])
open(L+"/male/vuota.jpg", "w"); open(L+"/male/finta.png", "wb").write(b"\x89PNG\r\n\x1a\n"+bytes(30)); open(L+"/male/enorme.png", "wb").write(b"\x89PNG\r\n\x1a\n\0\0\0\rIHDR"+struct.pack(">IIBBBBB", 60000, 60000, 8, 2, 0, 0, 0)+bytes(40)); shutil.copy(L+"/versi/v3.jpg", L+"/male/z buona.jpg")
c = C(L+"/male"); c.di("R"); c.fino("T"); c.misura(1024, 768, 0, 1); c.di("V 0 1"); c.ev(); v = []
for k in range(75):
    c.di(f"P 0 {k}"); e = c.ev(60); v.append(e.split(" ", 5)[5] if e and e[0] == "P" else e)
    if v[-1] == "z buona.jpg": break
check("coi file rovinati non cade, e arriva a quella buona", v[-1] == "z buona.jpg" and vic(c.px(0, 100, 100), R), v[-3:]); check("le vuote e le finte non si vedono", not {"vuota.jpg", "finta.png", "enorme.png"} & set(v)); check("e si chiude bene", c.chiudi() == 0)
os.makedirs(L+"/solo-male"); open(L+"/solo-male/a.jpg", "wb").write(b"\xff\xd8no"); c = C(L+"/solo-male"); c.di("R"); c.fino("T"); c.misura(1024, 768, 0, 1); c.di("V 1 3", "P 1 0"); check("solo rovinate: lo dice", c.fino("E")[-1] == "E 1 0"); c.chiudi()
# ---- righe a caso
c = C(L+"/forme", L+"/versi"); c.di("R"); c.fino("T"); random.seed(9)
for i in range(1500): c.di(random.choice("CVQPIMZXR+?")+" "+" ".join(str(random.choice((0, 1, 2, 3, -1, 7, 40, 64, 320, 768, 1024, 99999, -2147483648))) for _ in range(random.randrange(7)))+random.choice(("", " x", "\0", "è")))
c.di("x"*5000, "R"); t = time.time(); e = c.fino("T", 60); check("con comandi a caso resta in piedi", c.p.poll() is None, (c.p.poll(), open(D+"/err").read()[-600:])); check("chiusa bene", c.chiudi() == 0); x = open(D+"/err").read(); check("nessun avviso dei controlli", x == "", x[:900])
print("ERRORI:", bad); sys.exit(bad != 0)
