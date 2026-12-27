#!/usr/bin/env python3
"""Prova i PDF nell'interfaccia: Libri, File, indice, testo, collegamenti, zoom, password, file rotti. Stessi strumenti e argomenti di
test_ipadui.py; il programma e' quello vero (pdf/pdf.c), compilato per il PC con MuPDF (M = cartella dei sorgenti di MuPDF gia' compilati)."""
import os
QUI = os.path.dirname(os.path.abspath(__file__))
_s = open(QUI+"/test_ipadui.py", encoding="utf-8").read()
exec(compile(_s[:_s.index("p = subprocess.Popen([EXE]")], "test_ipadui.py", "exec"))
sys.path.insert(0, QUI); import pdf_finto
_z = open(QUI+"/test_zoom.py", encoding="utf-8").read(); exec(compile(_z[_z.index("def due("):_z.index("def grigi(")], "test_zoom.py", "exec"))
MU = os.environ.get("MU", os.path.join(os.path.dirname(os.path.abspath(__file__)), "../../terzi/lavoro/pdf/src/mupdf-1.28.7-source"))
subprocess.run(["gcc", "-O1", "-w", "-I", MU+"/include", "-o", RUN+"/ns/pdf", RAD+"/pdf/pdf.c", MU+"/build/pc/libmupdf.a", MU+"/build/pc/libmupdf-third.a", "-ljpeg", "-lpng", "-lz", "-lm"], check=True)
C = [(200, 30, 30), (30, 160, 40), (40, 60, 200), (200, 160, 20), (150, 40, 160)]
def foglio(i, **k): return {"colore": C[i % 5], "area": (0, 0, 595, 300), "testo": [(60, 760, 24, f"Capitolo {i+1}"), (60, 700, 12, "Questa è la prima riga di un capoverso abbastanza lungo da andare a"), (60, 685, 12, "capo due volte, con gli accenti giusti: perché, città, più."), (60, 650, 12, f"Parola{i+1} per cercare.")]} | k
shutil.rmtree(DOC, ignore_errors=True); os.makedirs(DOC+"/Libri"); BUONO = pdf_finto.pdf([foglio(i) | ({"link": [(60, 600, 300, 640, 4), (60, 550, 300, 590, "https://www.esempio.it/a?b=1")]} if i == 0 else {}) for i in range(9)],
    [(0, "Però uno", 0), (1, "Sotto uno", 1), (1, "Sotto due", 2), (0, "Capitolo quattro", 3)])
open(DOC+"/Orario però.pdf", "wb").write(BUONO); open(DOC+"/Libri/Romanzo.txt", "w").write("# Uno\nTesto.\n"); open(DOC+"/nota-1.txt", "w").write("non e' un libro\n")
open(DOC+"/protetto.pdf", "wb").write(pdf_finto.protetto()); open(DOC+"/rotto.pdf", "wb").write(os.urandom(3000)); open(DOC+"/scansione.pdf", "wb").write(pdf_finto.pdf([{"colore": C[2]}]))
ARC_ = RUN+"/arc"; os.makedirs(ARC_+"/Libri", exist_ok=True); [os.remove(ARC_+"/Libri/"+f) for f in os.listdir(ARC_+"/Libri") if os.path.isfile(ARC_+"/Libri/"+f)]
def pix(x, y): return struct.unpack_from("<I", fb(), (y*W+x)*4)[0] & 0xffffff
def col(x, y, i): c = C[i % 5]; v = pix(x, y); return all(abs((v >> s & 255)-k) < 4 for s, k in zip((16, 8, 0), c))
pag = lambda i: wait(lambda: col(256, 640, i) and col(768, 640, i+1), 4)          # le pagine i e i+1, affiancate
def letture(): return rd(DOC+"/.letture") or ""
def vivo(): return subprocess.run(["pgrep", "-f", RUN+"/ns/pdf"], capture_output=True).returncode == 0
INDICE, TESTO, PAGINE = (936, 740), (629, 740), (964, 740); libro = lambda i: (400, 128+72*i); chiaro = lambda: schermo() == "READ"
p = subprocess.Popen([EXE], stdout=subprocess.DEVNULL, env={})
def alive(): return p.poll() is None
try:
    time.sleep(.8); tap(*LIBRI); time.sleep(.4); shot("d01-libri"); lib = region(fb(), 0, 60, 1024, 640)       # Orario, Romanzo, protetto, rotto, scansione
    tap(*libro(0)); check("si apre dal Libri, due pagine affiancate", pag(0), (hex(pix(256, 640)), hex(pix(768, 640)))); time.sleep(.3); shot("d02-pagine")
    t = time.time(); tap(950, 200); check("un tocco a destra: le due dopo", pag(2)); shot("d03-dopo"); tap(100, 200); check("a sinistra si torna", pag(0)); drag((800, 300), (300, 310)); check("anche trascinando", pag(2)); tap(357, 740); check("col bottone Pagina", pag(0))
    # ---- indice
    tap(*INDICE); time.sleep(.4); shot("d04-indice"); tap(400, 116+52*3+26); check("dall'indice a un capitolo", pag(2), hex(pix(256, 640))); tap(*INDICE); time.sleep(.3); shot("d05-indice"); tap(980, 82); time.sleep(.2); tap(*BACK); check("con la barra all'ultima pagina", wait(lambda: col(256, 640, 8), 4), hex(pix(256, 640))); shot("d06-ultima")
    tap(950, 200); time.sleep(.3); check("oltre l'ultima non si va", col(256, 640, 8)); tap(*INDICE); time.sleep(.3); tap(400, 116+26); check("e si torna all'inizio", pag(0))
    # ---- collegamenti: nella pagina 1 (x 17..493, alta 676, punti 595x842)
    P = lambda x, y: (17+x*477//595, 36+(842-y)*676//842); tap(*P(180, 620)); check("un collegamento interno", pag(4), hex(pix(256, 640))); tap(*BACK); check("Indietro: la pagina del collegamento", pag(0) and vivo()); tap(*P(180, 620)); pag(4); tap(100, 200); tap(100, 200); check("indietro di quattro", pag(0)); tap(*P(180, 450)); check("dove non ce n'e' si gira pagina", pag(2) or pag(0)); time.sleep(.3)
    tap(*INDICE); time.sleep(.3); tap(400, 116+26); pag(0); time.sleep(.2)
    # ---- zoom
    a = fb(); pizzico((256, 400), 100, 300); time.sleep(1); shot("d07-zoom"); check("due dita ingrandiscono", region(fb(), 0, 100, 1024, 500) != region(a, 0, 100, 1024, 500) and alive()); pizzico((256, 400), 300, 60); time.sleep(.6); check("e rimpiccioliscono", pag(0)); shot("d08-intera")
    # ---- il testo
    tap(950, 200); pag(2); tap(*TESTO); check("Testo: si legge come un libro", wait(chiaro, 6), hex(pix(8, 400))); time.sleep(.3); shot("d09-testo"); check("il lettore delle pagine si chiude", wait(lambda: not vivo(), 3)); tap(*PAGINE); check("Pagine: dove si era", pag(2), hex(pix(256, 640))); tap(*TESTO); wait(chiaro, 4); time.sleep(.2); shot("d10-testo"); tap(786, 740); time.sleep(.5); shot("d11-capitoli")
    tap(*BACK); time.sleep(.3); tap(869, 740); time.sleep(.4); L_ = os.listdir(DOC+"/Libri"); check("Salva: il testo resta fra i libri", "Orario però - Testo del PDF.txt" in L_, L_); tap(950, 400); tap(950, 400); time.sleep(.2); tap(*BACK); check("Indietro: alle pagine", wait(lambda: any(col(256, 640, i) for i in (4, 6, 8)), 4), hex(pix(256, 640))); tap(*BACK); time.sleep(.5); shot("d12-libreria")
    check("il segno resta", " 9 "+DOC+"/Orario però.pdf\n" in letture(), letture()); check("uscendo il programma si chiude", wait(lambda: not vivo(), 3))
    # ---- file che non vanno: Orario - Testo del PDF.txt, Orario, Romanzo, protetto, rotto, scansione
    tap(*libro(3)); time.sleep(1); shot("d13-protetto"); check("con la password: un avviso e si torna ai libri", not vivo() and alive()); tap(*libro(4)); time.sleep(1); shot("d14-rotto"); check("rotto: lo stesso", not vivo() and alive()); time.sleep(1.5); tap(*libro(5)); check("una scansione", wait(lambda: col(256, 300, 2), 4), hex(pix(256, 300))); tap(*TESTO); time.sleep(1); shot("d15-scansione"); check("non ha testo: si resta alle pagine", col(256, 300, 2))
    # ---- da File
    tap(*HOME); tap(*FILE); time.sleep(.5); shot("d16-file"); n = sorted(x for x in os.listdir(DOC) if x[0] != "." ); n = [x for x in n if os.path.isdir(DOC+"/"+x)]+[x for x in n if not os.path.isdir(DOC+"/"+x)]; y = 120+56*n.index("Orario però.pdf"); tap(300, y); time.sleep(.3); tap(300, y); check("da File", wait(lambda: any(col(256, 640, i) for i in (0, 2, 4, 6, 8)), 5), (n, hex(pix(256, 640)))); shot("d17-da-file"); tap(*BACK); time.sleep(.4); shot("d18-file"); check("e Indietro torna a File", not vivo() and region(fb(), 0, 712, 1024, 56) != b"" and pix(256, 640) not in (0xc81e1e,))
    # ---- eliminare
    tap(*HOME); tap(*LIBRI); time.sleep(.4); tap(575, 740); time.sleep(.2); tap(*libro(4)); time.sleep(.3); shot("d19-elimina"); tap(640, 491); time.sleep(.4); check("un PDF si elimina da Libri", not os.path.exists(DOC+"/rotto.pdf") and os.path.exists(DOC+"/protetto.pdf"), os.listdir(DOC))
    # ---- il programma cade mentre si legge; il collegamento a un sito
    tap(*libro(1)); wait(vivo, 3); time.sleep(.5); subprocess.run(["pkill", "-9", "-f", RUN+"/ns/pdf"]); time.sleep(.6); shot("d20-caduto"); tap(950, 200); time.sleep(1); check("cade: riparte girando pagina", vivo() and alive()); shot("d21-riparte")
    tap(*INDICE); time.sleep(.4); tap(400, 116+26); pag(0); time.sleep(.2); tap(*P(180, 570)); time.sleep(1); shot("d22-sito"); w_ = (rd(RUN+"/web.arg") or "")+(rd(RUN+"/web.cmd") or ""); check("un sito si apre in Internet", "https://www.esempio.it/a?b=1" in w_, w_[-300:]); check("ancora viva", alive()); tap(*BACK); check("Indietro dal sito: di nuovo il PDF, alla stessa pagina", pag(0) and vivo(), hex(pix(256, 640))); shot("d22b-ritorno"); tap(*BACK); time.sleep(.4); check("e poi i libri", not vivo())
    # ---- senza il programma (l'immagine dei programmi grandi non c'e')
    os.rename(RUN+"/ns/pdf", RUN+"/ns/pdf-via"); tap(*HOME); tap(*LIBRI); time.sleep(.4); shot("d23-senza"); tap(*libro(1)); time.sleep(.5); check("senza MuPDF i PDF non compaiono e non si blocca niente", alive() and not vivo())
finally:
    p.kill(); p.wait(); subprocess.run(["pkill", "-f", RUN+"/"])
print("ERRORI:", bad); sys.exit(bad != 0)
