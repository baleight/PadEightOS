#!/usr/bin/env python3
"""Prova pdf/pdf.c da solo, compilato per il PC con MuPDF: test_pdf_motore.py PROGRAMMA. Comandi su stdin, eventi sul descrittore 3."""
import mmap, os, select, struct, subprocess, sys, tempfile, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import pdf_finto
PROG = sys.argv[1]; D = tempfile.mkdtemp(prefix="pdf-"); AREA = 768*932; bad = n = 0
def ok(c, s, x=""):
    global bad, n
    n += 1
    if not c: bad += 1; print("ERR ", s, repr(x)[:600], flush=True)
class Lettore:
    def __init__(s):
        s.fb = D+"/fb"; open(s.fb, "wb").truncate(AREA*8); open(s.fb+".z", "wb").truncate(6000000*4); r, w = os.pipe(); s.r = r; s.b = b""
        def pre(): os.dup2(w, 3) if w != 3 else os.set_inheritable(3, True)
        s.p = subprocess.Popen([PROG], stdin=subprocess.PIPE, env={"NSIPAD_SHM": s.fb}, preexec_fn=pre, close_fds=False); os.close(w)
    def di(s, c): s.p.stdin.write(c.encode()+b"\n"); s.p.stdin.flush()
    def ev(s, ini, t=5):
        """gli eventi fino a uno che comincia con ini"""
        o = []; fine = time.time()+t
        while time.time() < fine:
            while b"\n" in s.b:
                l, s.b = s.b.split(b"\n", 1); l = l.decode("utf-8", "replace"); o.append(l)
                if l.startswith(ini): return o
            if select.select([s.r], [], [], .1)[0]:
                d = os.read(s.r, 65536)
                if not d: break
                s.b += d
        return o+["(niente)"]
    def px(s, x, y, w=1024, z=False):
        with open(s.fb+(".z" if z else ""), "rb") as f: f.seek((y*w+x)*4); return struct.unpack("<I", f.read(4))[0]
    def fine(s):
        s.p.stdin.close()
        try: r = s.p.wait(5)
        except subprocess.TimeoutExpired: s.p.kill(); r = "bloccato"
        os.close(s.r); return r
C = [(200, 30, 30), (30, 160, 40), (40, 60, 200), (200, 160, 20), (150, 40, 160)]; rgb = lambda c: 0xff000000 | c[0] << 16 | c[1] << 8 | c[2]
vic = lambda a, b: all(abs((a >> k & 255)-(b >> k & 255)) < 3 for k in (0, 8, 16))
def pagina(i, **k): return {"colore": C[i % 5], "area": (0, 0, 595, 300), "testo": [(60, 760, 24, f"Capitolo {i+1}"), (60, 700, 12, "Questa è la prima riga di un capoverso abbastanza lungo da andare a"), (60, 685, 12, "capo due volte, con gli accenti giusti: perché, città, più."), (60, 650, 12, "Secondo capoverso."), (290, 30, 10, str(i+1))]} | k
A = D+"/con spazi e però.pdf"; open(A, "wb").write(pdf_finto.pdf([pagina(i) | ({"link": [(60, 600, 300, 640, 4), (60, 550, 300, 590, "https://www.esempio.it/a?b=1"), (60, 500, 300, 540, "mailto:lia@x.it")]} if i == 0 else {}) for i in range(9)],
    [(0, "Però uno", 0), (1, "Sotto uno", 1), (1, "Sotto due", 2), (0, "Capitolo quattro", 3)]))
l = Lettore(); l.di("P "+A); r = l.ev("P"); ok(r[-1] == "P 9", "quante pagine", r)
l.di("C 1024 676"); l.di(f"M 0 0 512 676 {A}#0"); l.di(f"M 512 0 512 676 {A}#1"); r = l.ev("D 0 0"); r = l.ev("D 0"); r += l.ev("D 0"); f = [x for x in r if x.startswith("F")]; ok(len(f) == 2, "due pagine", r)
v = [int(x) for x in f[0].split()[2:]]; ok(v == [17, 0, 477, 676], "la prima a sinistra, intera e in mezzo", v); ok(vic(l.px(256, 600), rgb(C[0])) and vic(l.px(768, 600), rgb(C[1])), "i colori", (hex(l.px(256, 600)), hex(l.px(768, 600)))); ok(l.px(30, 10) == 0xffffffff, "il foglio e' bianco", hex(l.px(30, 10))); ok(l.px(5, 300) == 0, "fuori dal foglio niente", hex(l.px(5, 300)))
time.sleep(.6); t = time.time(); l.di("C 1024 676"); l.di(f"M 0 0 512 676 {A}#2"); l.di(f"M 512 0 512 676 {A}#3"); l.ev("D 0 0"); l.ev("D 0"); l.ev("D 0"); ok(vic(l.px(256, 600), rgb(C[2])) and vic(l.px(768, 600), rgb(C[3])), "le due dopo"); print("     girare pagina: %.0f ms" % ((time.time()-t)*1000))
l.di("C 768 932"); l.di(f"M 0 0 768 932 {A}#8"); r = l.ev("W"); l.ev("D 0 0"); r = l.ev("D 0"); ok(vic(l.px(384, 900, 768), rgb(C[3])), "in verticale", hex(l.px(384, 900, 768)))
l.di(f"H 5 {A}#1"); r = l.ev("H"); q = r[-1].split(); w, h = int(q[2]), int(q[3]); ok(q[1] == "5" and 5e6 < w*h <= 6e6 and abs(w/h-595/842) < .01, "la grande", r[-1]); ok(vic(l.px(w//2, h-100, w, True), rgb(C[1])), "col suo colore", hex(l.px(w//2, h-100, w, True)))
l.di("I "+D+"/idx"); r = l.ev("I"); ok(r[-1] == "I 4" and open(D+"/idx", encoding="utf-8").read() == "0\t0\tPerò uno\n1\t1\tSotto uno\n1\t2\tSotto due\n0\t3\tCapitolo quattro\n", "l'indice", (r, open(D+"/idx").read()))
l.di("T "+D+"/txt"); r = l.ev("T -"); x = open(D+"/txt", encoding="utf-8").read(); righe = x.split("\n"); ok(int(r[-1][3:]) == len(x.encode()), "il testo, coi suoi byte", r[-1])
ok(righe[:3] == ["# Capitolo 1", "Questa è la prima riga di un capoverso abbastanza lungo da andare a capo due volte, con gli accenti giusti: perché, città, più.", "Secondo capoverso."] and righe[3] == "# Capitolo 2" and righe.count("Secondo capoverso.") == 9, "titoli, capoversi uniti, niente numeri di pagina", righe[:6])
o = [int(z) for z in open(D+"/txt.p").read().split()]; ok(len(o) == 9 and all(x.encode()[k:].startswith(b"# Capitolo %d" % (i+1)) for i, k in enumerate(o)), "dove comincia ogni pagina", o)
yy = lambda y: round((842-y)*1000/842)
for y, att in ((620, "L 4"), (570, "L -1 https://www.esempio.it/a?b=1"), (520, "L -1 mailto:lia@x.it"), (450, "L -2")): l.di(f"L 0 300 {yy(y)}"); r = l.ev("L"); ok(r[-1] == att, "collegamento a "+str(y), r)
ok(l.p.poll() is None, "ancora vivo")
# ---- file che non vanno
B = D+"/protetto.pdf"; open(B, "wb").write(pdf_finto.protetto()); l.di("P "+B); r = l.ev("P"); ok(r[-1] == "P -1", "con la password", r); l.di("C 1024 676"); l.di(f"M 0 0 512 676 {B}#0"); r = l.ev("E"); ok(r[-1] == "E 0", "e non si disegna", r)
open(B, "wb").write(pdf_finto.protetto(b"")); l.di("P "+A); l.ev("P"); l.di("P "+B); r = l.ev("P"); ok(r[-1] == "P 1", "cifrato ma senza password: si apre", r)
R = D+"/rotto.pdf"; open(R, "wb").write(os.urandom(5000)); l.di("P "+R); r = l.ev("P"); ok(r[-1] == "P 0", "non e' un PDF", r); l.di("P "+D+"/manca.pdf"); r = l.ev("P"); ok(r[-1] == "P 0", "non c'e'", r)
open(R, "wb").write(pdf_finto.pdf([pagina(i) for i in range(6)], rotto=True)); l.di("P "+R); r = l.ev("P"); ok(r[-1].startswith("P ") and l.p.poll() is None, "tagliato a meta'", r)
G = D+"/foglio.pdf"; open(G, "wb").write(pdf_finto.pdf([{"misura": (3000, 400), "colore": C[0]}, {"misura": (100, 9000), "colore": C[1]}])); l.di("P "+G); l.ev("P"); l.di("C 1024 676"); l.di(f"M 0 0 512 676 {G}#0"); l.di(f"M 512 0 512 676 {G}#1"); l.ev("D 0 0"); r = l.ev("D"); r += l.ev("D"); ok([x for x in r if x[0] == "F"] == ["F 0 0 304 512 68", "F 0 764 0 7 676"], "fogli larghi e lunghi", r)
l.di("P "+A); ok(l.ev("P")[-1] == "P 9", "e si torna a uno buono"); ok(l.fine() == 0, "chiude bene")
# ---- a caso: PDF veri rovinati qua e la', e comandi storti
import random; random.seed(3); buono = open(A, "rb").read()
for g in range(25):
    l = Lettore(); b = bytearray(buono)
    for _ in range(random.randrange(1, 40)): b[random.randrange(len(b))] = random.randrange(256)
    open(R, "wb").write(bytes(b)); l.di("P "+R); r = l.ev("P", 10); k = int(r[-1].split()[1]) if r[-1][:2] == "P " else None; ok(k is not None, "rovinato %d: risponde" % g, (r, l.p.poll()))
    l.di("C 1024 676"); [l.di(f"M {i*512} 0 512 676 {R}#{i}") for i in range(2)]; l.di("I "+D+"/idx"); l.di("T "+D+"/txt"); l.di("L 0 500 500"); l.di(random.choice(["L", "T", "P", "H 1", "M 1 2", "L 99 1 1", "I ", "L -1 0 0", "H 3 x#99999", "V "+R+"#0", "M 0 0 9 9 #1"])); l.di("C 512 512"); l.ev("W 512", 8); f = l.fine(); ok(f == 0, "rovinato %d: chiude bene" % g, f)
print(f"{n-bad} controlli superati, {bad} errori"); sys.exit(bad > 0)
