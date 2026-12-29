#!/usr/bin/env python3
"""Prova le parole suggerite sopra la tastiera (desktop/sugg.h) con l'elenco vero di rootfs-overlay/etc: completamenti, accenti,
maiuscole, errori di battitura, punteggiatura, campi in cui non devono esserci. Stessi strumenti e argomenti di test_ipadui.py."""
import os
_s = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "test_ipadui.py"), encoding="utf-8").read()
exec(compile(_s[:_s.index("p = subprocess.Popen([EXE]")], "test_ipadui.py", "exec"))
QUI = os.path.dirname(os.path.abspath(__file__)); PAR = QUI+"/../rootfs-overlay/etc/parole.txt"
shutil.copy(PAR, RUN+"/parole.txt"); os.makedirs(DOC, exist_ok=True)
import unicodedata
righe = open(PAR, encoding="utf-8").read().split("\n"); vuota = righe.pop(); piatta = lambda w: "".join(c for c in unicodedata.normalize("NFD", w) if not unicodedata.combining(c)).lower()
check("elenco ben fatto", vuota == "" and len(righe) > 10000 and all("a" <= r[0] <= "p" and 3 <= len(r) < 40 for r in righe) and [piatta(r[1:]) for r in righe] == sorted(piatta(r[1:]) for r in righe) and os.path.getsize(PAR) < 320000, len(righe))
def pieni(): return [any(pix(180+i*335+dx, 393+dy) != pix(180+i*335-150, 378) for dx in range(-60, 60) for dy in (-3, 0, 3)) for i in range(3)]      # quali dei tre riquadri hanno una scritta
def pix(x, y): return struct.unpack_from("<I", fb(), (y*W+x)*4)[0] & 0xffffff
def s(i): tap(180+i*335, 393)
def nota(): time.sleep(1.9); return rd(DOC+"/nota-1.txt")
striscia = lambda: region(fb(), 0, 372, 1024, 42)
_f = open(RUN+"/ns/nsfb", encoding="utf-8").read(); _k = '    if c == "T": ev('; assert _f.count(_k) == 1; open(RUN+"/ns/nsfb", "w", encoding="utf-8").write(_f.replace(_k, '    if c == "T": import threading; threading.Timer(2.5, ev, ("C 1 100 640 20",)).start()\n'+_k))       # il sito muove il cursore da solo, poco dopo
p = subprocess.Popen([EXE], stdout=subprocess.DEVNULL, env={})
try:
    time.sleep(.8); check("avvio", p.poll() is None)
    nota_nuova(); time.sleep(.4); vuoto = striscia(); check("senza parole la riga e' vuota", len(set(vuoto[::4])) < 12); shot("g00-nota")
    scrivi("Citt"); time.sleep(.2); check("scrivendo compaiono le parole", striscia() != vuoto); shot("g01-citta"); s(0); check("Citt: Città, con lo spazio", nota() == "Città ", nota())
    check("dopo la parola la riga si svuota", striscia() == vuoto); scrivi("perche"); time.sleep(.2); s(0); tap(*IT["."]); check("accento corretto, e il punto va attaccato", nota() == "Città perché.", nota())
    scrivi(" buomgiorno"); time.sleep(.2); shot("g02-errore"); s(0); check("errore di battitura", nota() == "Città perché. buongiorno ", nota())
    scrivi("doma"); time.sleep(.2); s(0); scrivi("Ro"); time.sleep(.2); s(0); check("maiuscole", re.fullmatch("Città perché\\. buongiorno [a-z]+ [A-Z][a-zàèéìòù]+ ", nota() or ""), nota())
    a = nota(); scrivi("zzzz"); time.sleep(.2); check("niente da suggerire: riga vuota e nessun danno", striscia() == vuoto); s(1); check("toccarla vuota non fa nulla", nota() == a+"zzzz", nota())
    [tap(*IT["del"], .03, .04) for _ in range(6)]; tap(*IT["\n"]); scrivi("ital"); time.sleep(.2); s(0); check("nome proprio con la maiuscola", (nota() or "").endswith("\nItalia "), nota())
    tap(40, 60); time.sleep(.3); check("col cursore dentro una parola niente suggerimenti", striscia() == vuoto)
    # in verticale e nelle ricerche
    tap(*HOME); tap(*CA["wiki"]); time.sleep(.4); scrivi("divin"); time.sleep(.2); check("anche nella ricerca di Wiki", striscia() != vuoto); shot("g03-wiki"); s(0); shot("g04-wiki-scelta")
    tap(*HOME); tap(*WEB); time.sleep(.6); tap(602, 740); time.sleep(.3); scrivi("meteo ro"); time.sleep(.2); check("e nell'indirizzo di Internet", striscia() != vuoto); shot("g05-indirizzo")
    tap(210, 740); time.sleep(.3); tap(*HOME); tap(*TERM); time.sleep(.6); a = region(fb(), 0, 372, 1024, 42); scrivi_us = [tap(174+67*k, 621, .03, .05) for k in (0, 1, 2)]; time.sleep(.2); shot("g06-terminale"); check("nel Terminale no", p.poll() is None)
    # un campo in fondo a una pagina: mentre si scrive una nota il sito muove il cursore. Questa riga alza la tastiera delle note, non quella della pagina
    tap(*HOME); tap(*WEB); time.sleep(.4); tap(500, 600); time.sleep(.3); tap(*HOME); nota_nuova(); time.sleep(2.8); tap(*HOME); tap(*WEB); time.sleep(.5); check("tornando in Internet non si legge oltre la pagina", p.poll() is None); tap(300, 200)
    check("e la pagina e' spostata quanto serve", wait(lambda: vicino((rd(RUN+"/web.cmd") or "\n").split("\n")[-2], "T 300 460")), (rd(RUN+"/web.cmd") or "\n").split("\n")[-3:])
    check("ancora viva", p.poll() is None)
finally:
    p.kill(); p.wait()
# senza l'elenco tutto resta com'era
os.remove(RUN+"/parole.txt"); [os.remove(DOC+"/"+f) for f in os.listdir(DOC) if f.startswith("nota")]
p = subprocess.Popen([EXE], stdout=subprocess.DEVNULL, env={})
try:
    time.sleep(.8); nota_nuova(); time.sleep(.4); check("senza elenco: la nota arriva fino ai tasti", pix(500, 400) == pix(500, 300)); scrivi("ciao"); check("e si scrive come prima", nota() == "ciao", (nota(), os.listdir(DOC))); shot("g09-senza")
finally:
    p.kill(); p.wait()
print("ERRORI:", bad); sys.exit(bad != 0)
