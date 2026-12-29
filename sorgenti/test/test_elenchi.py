#!/usr/bin/env python3
"""Prova gli elenchi da cui cominciano Note e Disegno (ordine, date, titoli, miniature, Indietro, ritorni) e il movimento delle app recenti
(la pagina segue il dito, si torna, un tocco lo conclude). Stessi strumenti e argomenti di test_ipadui.py."""
import os
qui = os.path.dirname(os.path.abspath(__file__))
_s = open(qui+"/test_ipadui.py", encoding="utf-8").read()
exec(compile(_s[:_s.index("p = subprocess.Popen([EXE]")], "test_ipadui.py", "exec"))
import zlib
shutil.rmtree(DOC, ignore_errors=True); os.makedirs(DOC)
ORA = 1790000000                                # 21 settembre 2026, 14:13
def doc(nome, testo, m): open(DOC+"/"+nome, "wb").write(testo if isinstance(testo, bytes) else testo.encode()); os.utime(DOC+"/"+nome, (m, m))
doc("nota-1.txt", "Lista della spesa\n[ ] pane\n[x] latte\n", ORA-3600*5); doc("nota-2.txt", "\n\n  Vacanze a Rimini\nAlbergo per tre notti\n", ORA-86400); doc("nota-3.txt", "Regali di Natale", ORA-86400*30)
doc("idee.txt", "Idee vecchie\nuna\ndue", ORA-86400*500); doc("nota-7.txt", "Senza data, sette", 100); doc("nota-12.txt", "Senza data, dodici", 50); doc("nota-4.txt", "", ORA-86400*31)
doc("nota-5.txt", "perché così "*40, ORA-86400*32)
for n in ("agenda.txt", "preferiti.txt", "mappe.txt", "meteo.txt", "podcast.txt", "radio.txt", "notizie.txt", "collaudo.txt", ".nascosto.txt"): doc(n, "di un'app", ORA)
def png(w, h, f, liv=0):                        # come li scrive Disegno: niente compressione
    raw = b"".join(b"\0"+b"".join(bytes(f(x, y)) for x in range(w)) for y in range(h)) if callable(f) else (b"\0"+bytes(f)*w)*h
    z = zlib.compress(raw, liv) if liv else b"\x78\1"+b"".join(bytes([i+65535 >= len(raw)])+struct.pack("<HH", len(raw[i:i+65535]), len(raw[i:i+65535]) ^ 0xffff)+raw[i:i+65535] for i in range(0, len(raw), 65535))+struct.pack(">I", zlib.adler32(raw))
    c = lambda t, d: struct.pack(">I", len(d))+t+d+struct.pack(">I", zlib.crc32(t+d))
    return b"\x89PNG\r\n\x1a\n"+c(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0))+c(b"IDAT", z)+c(b"IEND", b"")
doc("disegno-1.png", png(932, 676, lambda x, y: (x*255//931, y*255//675, 0)), ORA-7200); doc("disegno-2.png", png(676, 932, (0, 0, 255)), 100); doc("disegno-3.png", png(932, 676, (0, 200, 0)), ORA-86400)
doc("foto.png", png(932, 676, (9, 9, 9), 6), ORA); doc("rotto.png", b"\x89PNG\r\n\x1a\n"+bytes(2000), ORA)
def pix(x, y): return struct.unpack_from("<I", fb(), (y*W+x)*4)[0] & 0xffffff
def vic(a, b, t=12): return all(abs((a >> s & 255)-(b >> s & 255)) <= t for s in (0, 8, 16))
def tasti(*seq):
    for m in seq: wr(RUN+"/tasti", str(m)); time.sleep(.12)
riga = lambda i: (300, 48+64*i+32); titolo = lambda i: region(fb(), 76, 48+64*i, 600, 64)
def righe(): return sum(b[0] >= NB["B_ROW"] for b in pulsanti())
CX, CY = (lambda i: 12+i % 4*249), (lambda i: 46+i//4*234)
mini = lambda i, x=117, y=94: pix(CX(i)+x, CY(i)+y)
p = subprocess.Popen([EXE], stdout=subprocess.DEVNULL, env={"ADESSO": str(ORA)})
def alive(): return p.poll() is None
def dove(n): return wait(lambda: schermo() == n, 3)
try:
    time.sleep(.8); home = region(fb(), 0, 120, 1024, 560)
    # ---- Note
    tap(*NOTE); check("Note comincia dall'elenco", dove("NOTES"), schermo()); time.sleep(.3); shot("e01-note"); check("otto note: quelle delle app non ci sono", righe() == 8, righe())
    tap(*riga(0)); check("la piu' recente e' la prima", dove("NOTE")); time.sleep(.2); shot("e02-nota"); el = region(fb(), 0, 44, 700, 200); tap(500, 200); time.sleep(.3); scrivi("x")
    time.sleep(1.9); s = open(DOC+"/nota-1.txt").read(); check("ed e' la spesa", "Lista della spesa" in s and s != "Lista della spesa\n[ ] pane\n[x] latte\n", s)
    tap(*BACK); time.sleep(.2); check("Indietro prima chiude la tastiera", schermo() == "NOTE"); tap(*BACK); check("poi torna all'elenco", dove("NOTES")); tap(*BACK); check("e poi alla Home", dove("HOME"))
    tap(*NOTE); dove("NOTES"); tap(*riga(7)); dove("NOTE"); tap(500, 600); time.sleep(.2); scrivi("z"); time.sleep(1.9); check("senza data in fondo, il numero piu' alto prima", open(DOC+"/nota-7.txt").read() != "Senza data, sette" and open(DOC+"/nota-12.txt").read() == "Senza data, dodici")
    tap(*HOME); tap(*NOTE); dove("NOTES"); tap(931, 740); check("Nuova nota", dove("NOTE")); time.sleep(.2); scrivi("nuova"); tap(*BACK); tap(*BACK); dove("NOTES"); time.sleep(.2); check("salvata, e subito nell'elenco", righe() == 9 and open(DOC+"/nota-6.txt").read() == "nuova", righe())
    tap(*bi("B_NNEW")); dove("NOTE"); tap(*BACK); tap(*BACK); dove("NOTES"); time.sleep(.2); check("una nota vuota non resta", righe() == 9 and not os.path.exists(DOC+"/nota-8.txt"))
    a = {f: open(DOC+"/"+f, "rb").read() for f in os.listdir(DOC) if f.endswith(".txt")}; tap(*riga(1)); dove("NOTE"); time.sleep(.2); tap(*bi("B_NDEL")); time.sleep(.3); tap(*bi("B_YES")); check("Elimina riporta all'elenco", dove("NOTES")); time.sleep(.3)
    b = os.listdir(DOC); check("e ne toglie una", len([f for f in a if f not in b]) == 1 and righe() == 8, [f for f in a if f not in b]); shot("e03-tolta")
    for i in range(40): doc(f"nota-{100+i}.txt", f"Numero {100+i}\nriga", ORA-86400*(40+i))
    tap(*HOME); tap(*NOTE); dove("NOTES"); time.sleep(.3); a = fb(); drag((500, 600), (500, 200)); time.sleep(.3); check("l'elenco scorre", region(fb(), 20, 60, 600, 500) != region(a, 20, 60, 600, 500)); shot("e04-scorre"); time.sleep(.8); a = region(fb(), 20, 60, 600, 500)
    tap(*riga(4)); check("si apre anche scorrendo", dove("NOTE")); tap(*BACK); dove("NOTES"); time.sleep(.3); check("e si torna allo stesso punto", region(fb(), 20, 60, 600, 500) == a)
    # ---- App recenti: la nota che era aperta, non l'elenco
    tap(*riga(4)); dove("NOTE"); time.sleep(.2); a = region(fb(), 0, 40, 1024, 600); tap(*HOME); dove("HOME"); tasti(1, 0, 1, 0); time.sleep(.5); shot("e05-recenti"); tap(190, 290); check("dalle recenti si torna alla nota aperta", dove("NOTE")); time.sleep(.2); check("la stessa", region(fb(), 0, 40, 1024, 600) == a)
    tap(*BACK); dove("NOTES"); tap(*HOME)
    # ---- Disegno
    tap(*DRAW); check("Disegno comincia dalle miniature", dove("140") or schermo() == "140", schermo()); time.sleep(.6); shot("e10-disegni"); check("tre disegni: le altre immagini no", righe() == 3, righe())
    check("la prima e' la piu' recente, coi suoi colori", vic(mini(0), 0x7f7f00, 20) and vic(mini(0, 20, 20), 0x080800, 26), (hex(mini(0)), hex(mini(0, 20, 20)))); check("poi quella di ieri", vic(mini(1), 0x00c800), hex(mini(1))); check("in fondo quella senza data, in piedi", vic(mini(2), 0x0000ff) and not vic(mini(2, 20), 0x0000ff), hex(mini(2)))
    tap(CX(1)+100, CY(1)+80); check("un tocco lo apre", dove("DRAW")); time.sleep(.2); check("ed e' quello", vic(pix(400, 400), 0x00c800)); drag((100, 300), (700, 320)); tap(*BACK); check("Indietro torna alle miniature", dove("140")); time.sleep(.6)
    shot("e11-cambiato"); check("salvato, e' diventato il primo", vic(mini(0, 30, 30), 0x00c800) and righe() == 3, hex(mini(0, 30, 30))); check("la miniatura mostra il tratto", any(not vic(mini(0, 100, y), 0x00c800, 20) for y in range(60, 110)))
    tap(931, 740); check("Nuovo disegno", dove("DRAW")); time.sleep(.2); check("foglio bianco", pix(400, 400) == 0xffffff); tap(*BACK); dove("140"); time.sleep(.3); check("se resta bianco non si salva", righe() == 3 and not os.path.exists(DOC+"/disegno-4.png"))
    tap(931, 740); dove("DRAW"); drag((100, 100), (800, 600)); tap(*BACK); dove("140"); time.sleep(.6); check("uno nuovo si salva da solo", righe() == 4 and os.path.exists(DOC+"/disegno-4.png"), righe()); shot("e12-nuovo")
    tap(*HOME); tap(*FILE); time.sleep(.4); fl = sorted(os.listdir(DOC), key=lambda s: s.encode()); i = [x for x in fl if x[0] != "."].index("disegno-4.png"); tap(*riga_file(i)); time.sleep(.2); tap(*bt("Elimina")); time.sleep(.3); tap(*bi("B_YES")); time.sleep(5)
    check("eliminato da File non torna da solo", not os.path.exists(DOC+"/disegno-4.png")); tap(*riga_file(i-1)); time.sleep(.2); tap(*bt("Apri")); check("da File si apre direttamente", dove("DRAW")); tap(*BACK); check("e Indietro torna a File", dove("FILE")); tap(*HOME)
    # ---- il movimento
    tap(*NOTE); dove("NOTES"); time.sleep(.3); pag = fb(); cnt += 1; x, da = 512, 740
    for i in range(11): put(x, da-(da-440)*i//10, 1, x, da); time.sleep(.02)
    time.sleep(.12); seg = fb(); shot("e20-segue"); check("la pagina segue il dito, piu' piccola", region(seg, 0, 200, 60, 300) != region(pag, 0, 200, 60, 300) and region(seg, 0, 0, 1024, 30) != region(pag, 0, 0, 1024, 30))
    put(x+120, 440, 1, x, da); time.sleep(.08); check("anche di lato", fb() != seg); time.sleep(.55); shot("e21-fermo"); a = fb(); time.sleep(.4); check("tenendo fermo diventa la sua scheda", fb() == a and not vic(a and pix(180, 170), 0) and schermo() == "NOTES"); put(x+120, 440, 0, x, da); time.sleep(.3); check("e resta quando si alza il dito", fb() == a)
    tap(1005, 400); check("fuori: si torna alla pagina, intera", wait(lambda: fb() == pag, 2)); drag((512, 740), (512, 480)); check("su senza fermarsi: la Home", dove("HOME")); time.sleep(.3); check("intera", region(fb(), 0, 120, 1024, 560) == home)
    tap(*NOTE); dove("NOTES"); time.sleep(.2); cnt += 1
    for y in (740, 730, 715, 700, 690): put(512, y, 1, 512, 740); time.sleep(.03)
    put(512, 690, 0, 512, 740); check("poco e poi via: si resta dov'era", wait(lambda: fb() == pag, 2)); check("nella stessa schermata", schermo() == "NOTES")
    tap(*HOME); time.sleep(.3); tasti(1, 0, 1, 0); tap(190, 290, .02, .02); time.sleep(.6); check("toccando mentre si muovono la scheda si apre", schermo() in ("NOTES", "DRAW", "FILE"), schermo()); tap(*HOME); time.sleep(.3)
    for g in range(12):                         # gesti a raffica, anche interrotti a meta'
        tap(*(NOTE, DRAW, FILE)[g % 3], .02, .05); cnt += 1
        for y in range(740, 300, -90): put(512, y, 1, 512, 740); time.sleep(.01)
        if g % 2: time.sleep(.38)
        put(512, 380, 0, 512, 740); time.sleep(.05*(g % 4)); tap(190+316*(g % 3), 290, .02, .03); g % 4 == 3 and tasti(1, 0)
    time.sleep(.6); check("ancora viva", alive()); tasti(1, 0); time.sleep(.6); tap(*HOME); time.sleep(.5); check("e la Home e' a posto", schermo() == "HOME" and region(fb(), 0, 120, 1024, 560) == home, schermo()); shot("e30-fine")
finally:
    p.kill(); p.wait()
print("ERRORI:", bad); sys.exit(bad != 0)
