#!/usr/bin/env python3
"""Prova il programma dell'app Wallpaper (AppStorEight/wallpaper/wall.c) da solo, coi controlli di gcc: dodici immagini grandi come quelle del sito, la sfocatura, la parte
scelta, misure strane, file rovinati. Sopra allo sfondo si deve leggere. Stessi strumenti e argomenti di test_ipadui.py; l'app: test_wallpaper.py."""
import os
_s = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "test_ipadui.py"), encoding="utf-8").read()
exec(compile(_s[:_s.index("p = subprocess.Popen([EXE]")], "test_ipadui.py", "exec"))
import random
shutil.rmtree(DOC, ignore_errors=True); os.makedirs(DOC); NS = RUN+"/ns"; IMG = RUN+"/fig"; OUT, CONF = DOC+"/.wallpaper.img", DOC+"/.wallpaper"; ENV = {"ASAN_OPTIONS": "detect_leaks=0"}
r = subprocess.run(["gcc", "-g", "-O1", "-w", "-fsanitize=address,undefined", "-o", NS+"/wall", RAD+"/wallpaper/wall.c", "-ljpeg", "-lpng", "-lm"], capture_output=True, text=True); check("wall si compila", r.returncode == 0, r.stderr[-400:])
def fai(q, colore, w, h): subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-f", "lavfi", "-i", f"{colore}:s={w}x{h}", "-frames:v", "1", "-q:v", "2", q], check=True)
os.makedirs(IMG); N = 12; ELENCO = [f"fig{i:03d}" for i in range(N)]              # figure con dettagli grandi e piccoli, dalle scure alle quasi bianche
def figura(i): subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-f", "lavfi", "-i", f"mandelbrot=s=1920x1038:r=1:start_scale={3/(1+i)**2}:start_x=-0.7436:start_y=-0.1318,hue=h={i*40}:b={i*.5-2},noise=alls=12:all_seed={i}", "-frames:v", "1", "-q:v", "3", f"{IMG}/{ELENCO[i]}.jpg"], check=True)
_f = [threading.Thread(target=figura, args=(i,)) for i in range(N)]; [x.start() for x in _f]; [x.join() for x in _f]; check("le figure ci sono", len(os.listdir(IMG)) == N)
def aspro(b, w, h):                             # quanto cambia da un punto a quello accanto: cala con la sfocatura
    g = b[1::4]; q = [abs(g[y*w+x]-g[y*w+x+1]) for y in range(3, h-3, 9) for x in range(3, w-3, 5)]; return sum(q)/len(q)
subprocess.run(["gcc", "-O2", "-w", "-o", NS+"/foto", FOTO, "-ljpeg", "-lpng"], check=True)

# ---- il programma da solo
class Wall:
    def __init__(s, k=0):
        s.d = f"{D}/w{k}"; shutil.rmtree(s.d, True); os.makedirs(s.d); s.shm = s.d+"/fb"; open(s.shm, "wb").truncate(768*932*8); open(s.shm+".w", "wb").truncate(2400*683*4); r, w = os.pipe(); s.err = open(s.d+"/err", "wb")
        s.p = subprocess.Popen(["sh", "-c", f"exec {NS}/wall 3>&{w}"], stdin=subprocess.PIPE, pass_fds=(w,), stderr=s.err, env={**ENV, "NSIPAD_SHM": s.shm}); os.close(w); s.f = os.fdopen(r)
    def di(s, c, l):
        s.p.stdin.write((c+"\n").encode()); s.p.stdin.flush()
        for x in s.f:
            if x[0] == l: return [int(v) for v in x[2:].split()]
        return None
    def vista(s, w, h): return open(s.shm+".w", "rb").read(w*h*4)
def raw(jpg, w, h): return subprocess.run(["ffmpeg", "-loglevel", "error", "-f", "jpeg_pipe", "-i", jpg, "-f", "rawvideo", "-pix_fmt", "bgr0", "-"], capture_output=True, check=True).stdout
_l = [v/12.92 if v <= .04045 else ((v+.055)/1.055)**2.4 for v in (i/255 for i in range(256))]; lum = lambda b, i: .2126*_l[b[i+2]]+.7152*_l[b[i+1]]+.0722*_l[b[i]]
def leggibile(jpg, r):                             # come in test_gleam.py: le scritte bianche sopra lo sfondo che fa davvero foto.c, dritto e in piedi
    for w, h in ((1024, 768), (768, 1024)):
        subprocess.run([NS+"/foto", "sfondo", str(w), str(h), r, jpg], check=True); b = open(r, "rb").read(); k = sorted(1.05/(lum(b, i)+.05) for i in range(0, len(b), 4*97))
        if len(b) != w*h*4 or k[len(k)//40] < 4.3: return False
    return True
male = []; pesi = []; sfoca = []; J = 6
def alcune(k):                                  # le immagini k, k + J... : ognuno col suo programma
    w = Wall(k)
    for i in range(k, N, J):
        n = ELENCO[i]; a = w.di(f"A 0 {IMG}/{n}.jpg", "A"); l = i % 4
        if not a or a[0] != 0 or a[2] != 512 or not 940 < a[1] < 955: male.append((n, a)); break
        g = [aspro(w.vista(a[1], 512), a[1], 512)]
        if i % 6 == 0: g += [w.di(f"B {z}", "A") and aspro(w.vista(a[1], 512), a[1], 512) for z in (1, 2, 3)]; sfoca.append(g)
        w.di(f"B {l}", "A"); q = w.di(f"Q {(a[1]-683)//2} 0 {w.d}/o.jpg", "Q"); pesi.append(os.path.getsize(w.d+"/o.jpg"))
        if q[0] != 1 or not leggibile(w.d+"/o.jpg", w.d+"/s.raw"): male.append((n, l, q))
    w.p.kill(); w.p.wait(); e = open(w.d+"/err").read(); e and male.append(e[-300:])
f_ = [threading.Thread(target=alcune, args=(k,)) for k in range(J)]; [x.start() for x in f_]; [x.join() for x in f_]; w = Wall()
check(f"le {N} immagini: anteprima, sfondo, e ci si legge sopra", not male and len(pesi) == N, male[:3]); check("piu' si sfoca, meno dettagli restano", all(g[0] > g[1] > g[2] > g[3] for g in sfoca), sfoca); check("lo sfondo pronto pesa meno di 800 KB", max(pesi) < 800000, max(pesi))
# dove si e' scelto: l'anteprima e lo sfondo fanno vedere la stessa parte
n = ELENCO[6]; a = w.di(f"A 0 {IMG}/{n}.jpg", "A")
for l in (0, 2):
    for x in (0, 133, a[1]-683):
        w.di(f"B {l}", "A"); w.di(f"Q {x} 0 {w.d}/o.jpg", "Q"); v = w.vista(a[1], 512); o = raw(w.d+"/o.jpg", 1366, 1024); d = [abs(v[(y*a[1]+x+u)*4+c]-o[(2*y*1366+2*u)*4+c]) for y in range(8, 500, 24) for u in range(8, 670, 22) for c in range(3)]
        check(f"da {x}, livello {l}: lo sfondo e' quello dell'anteprima", len(o) == 1366*1024*4 and sum(d)/len(d) < (9 if l == 0 else 3), sum(d)/len(d))
for nome, c, x, y, vw, vh in (("alta.jpg", "testsrc=r=1", 600, 2000, 683, 2277), ("piccola.png", "testsrc=r=1", 90, 40, 1152, 512), ("altissima.jpg", "testsrc=r=1", 100, 3000, 683, 2400), ("pano.jpg", "testsrc=r=1", 6000, 300, 2400, 512), ("quadro.jpg", "testsrc=r=1", 1366, 1024, 683, 512)):
    fai(w.d+"/"+nome, c, x, y); a = w.di(f"A 1 {w.d}/{nome}", "A"); q = w.di(f"Q 99999 -5 {w.d}/o.jpg", "Q"); q0 = w.di("B 0", "A") and w.di(f"Q 99999 99999 {w.d}/o.jpg", "Q"); check(f"{nome} {x}x{y}", a and a[0] == 1 and abs(a[1]-vw) < 3 and abs(a[2]-vh) < 6 and q[0] == q0[0] == 1, (a, q, q0))
random.seed(5); b = open(f"{IMG}/{ELENCO[9]}.jpg", "rb").read(); male = []
for k in range(24):
    c = bytearray(b[:random.randrange(len(b))] if k % 3 == 0 else b)
    for _ in range(k if len(c) else 0): c[random.randrange(min(len(c), 900 if k % 2 else len(c)))] = random.randrange(256)
    open(w.d+"/rotta.jpg", "wb").write(c); a = w.di(f"A {k % 4} {w.d}/rotta.jpg", "A"); q = w.di(f"Q 10 10 {w.d}/o.jpg", "Q")
    if a is None or q is None: male.append(k); break
e = open(w.d+"/err").read(); check("24 immagini rovinate: mai un errore di memoria", not male and w.p.poll() is None and "runtime error" not in e and "Sanitizer" not in e, (male, e[-500:]))
a = w.di("A 0 /non/esiste.jpg", "A"); q = w.di(f"Q 0 0 {w.d}/o.jpg", "Q"); check("un'immagine che non c'e'", a == [-1, 0, 0] and q[0] == 0, (a, q)); w.p.kill(); w.p.wait()
print("ERRORI:", bad); sys.exit(bad != 0)
