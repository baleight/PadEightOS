#!/usr/bin/env python3
"""Prova copia e incolla: scelta nelle Note (menu, pallini, taglia, incolla, Annulla), nei testi di Notizie e Wiki, in Internet, nel Terminale,
e la proposta di incollare sopra la tastiera. Stessi strumenti e argomenti di test_ipadui.py; il browser finto capisce I, i, e, c."""
import os
_s = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "test_ipadui.py"), encoding="utf-8").read()
exec(compile(_s[:_s.index("p = subprocess.Popen([EXE]")], "test_ipadui.py", "exec"))
shutil.rmtree(DOC, ignore_errors=True); os.makedirs(DOC)
f = open(RUN+"/ns/nsfb", encoding="utf-8").read(); a = '    if c == "Z": paint(90); ev("Z 1")\n'; assert f.count(a) == 1
# sotto il dito: a sinistra un testo, al centro un'immagine con collegamento, a destra un collegamento, in basso un campo
f = f.replace(a, a+'''    if c == "I":
        x, y = map(int, a.split())
        if y > 500: ev("X f")
        elif x > 700: ev("X l https://esempio.it/pagina?a=1")
        elif x > 400: open(R+"/web.img", "wb").write(b"\\xff\\xd8finta immagine"); ev("X i jpg https://esempio.it/foto")
        elif x > 200: ev("X n")
        else: ev("X t")
    if c == "e": open(R+"/web.clip", "w").write("  The cat is on\\n\\n\\n\\nthe table \\u2014 and it\\u2019s black  "); ev("Y 40")
'''); open(RUN+"/ns/nsfb", "w", encoding="utf-8").write(f)
ELENCO, APRI, NUOVA, ANNULLA, TAST, INVIO, CANC = (352, 740), (603, 740), (721, 740), (841, 740), (944, 740), (936, 563), (944, 447)
nota = lambda n=1: rd(f"{DOC}/nota-{n}.txt")
def salvata(testo, n=1): return wait(lambda: nota(n) == testo, 6)
riga = lambda i, x=300: (x, 36+8+i*28+14)
def pix(x, y): return struct.unpack_from("<I", fb(), (y*W+x)*4)[0] & 0xffffff
def tieni(a, b=None, t=.75, passi=6):           # dito fermo in a, poi (se c'e') trascinato fino a b
    global cnt; cnt += 1; b = b or a; put(*a, 1, *a); time.sleep(t)
    for i in range(1, passi+1): put(a[0]+(b[0]-a[0])*i//passi, a[1]+(b[1]-a[1])*i//passi, 1, *a); time.sleep(.05)
    put(*b, 0, *a); time.sleep(.3)
def menu(): return {l.split("|")[0]: tuple(map(int, l.split("|")[1:])) for l in (rd(RUN+"/menu") or "").splitlines()}
def voce(n):
    m = menu()
    if n not in m: check(f"nel menu manca {n}", False, list(m)); return
    tap(*m[n]); time.sleep(.15)
def comandi(): return [c for c in (rd(RUN+"/web.cmd") or "").split("\n")[:-1]]
def nuova(testo=""): tap(*HOME); tap(*NOTE); tap(*NUOVA); time.sleep(.2); testo and scrivi(testo)
def incollato():                                # cosa c'e' negli appunti: si incolla in una nota nuova e si legge il file
    global nn; tap(*HOME); tap(*NOTE); tap(*NUOVA); time.sleep(.2); tieni((300, 200)); voce("Incolla"); nn = max([int(re.search(r"\d+", f)[0]) for f in os.listdir(DOC) if f.startswith("nota-")] or [0])
    time.sleep(2); fs = sorted((int(re.search(r"\d+", f)[0]) for f in os.listdir(DOC) if re.fullmatch(r"nota-\d+\.txt", f))); return nota(fs[-1]) if fs and fs[-1] > nn else None
CHIP = (80, 393); VAI, INDIR = (954, 392-22), (602, 740)
open(RUN+"/parole.txt", "w").write("acasa\nadue\nauno\n"); os.makedirs(DOC+"/Libri"); LIBRO = "Il gatto nero dorme sul tetto della casa rossa e non si sveglia mai prima di sera. " * 6
open(DOC+"/Libri/Prova - Autore.txt", "w").write("# Capitolo primo\n"+LIBRO.strip()+"\n")
p = subprocess.Popen([EXE], stdout=subprocess.DEVNULL, env={})
def alive(): return p.poll() is None
try:
    time.sleep(.8); tap(*NOTE); time.sleep(.3); scrivi("uno due tre"); tieni(riga(0, 34)); shot("c01-parola"); check("dito fermo su una parola: il menu", list(menu()) == ["Copia", "Taglia", "Tutto"], menu())
    voce("Taglia"); check("Taglia", salvata(" due tre"), nota()); check("il menu si chiude", not menu()); tap(*ANNULLA); check("Annulla la rimette", salvata("uno due tre"), nota())
    tieni(riga(0, 34), riga(0, 400)); shot("c02-trascinata"); voce("Copia"); check("copiare non cambia la nota", nota() == "uno due tre", nota())
    tap(*riga(0, 600)); tap(*INVIO); time.sleep(.2); shot("c03-proposta"); tap(*CHIP); check("si incolla dalla riga sopra la tastiera", salvata("uno due tre\nuno due tre"), nota())
    tap(*INVIO); time.sleep(.2); b = region(fb(), 10, 375, 300, 36); check("la proposta compare una volta sola", len(set(b[i:i+4] for i in range(0, len(b), 4))) < 4)
    tieni(riga(0, 500)); check("oltre la fine della riga: si incolla li', senza sostituire", list(menu()) == ["Incolla", "Tutto"], menu()); voce("Incolla")
    check("incollato in fondo alla riga", salvata("uno due treuno due tre\nuno due tre\n"), nota()); tap(*ANNULLA); check("e tolto", salvata("uno due tre\nuno due tre\n"), nota())
    tieni((500, 250)); check("dove non c'e' testo: Incolla e Tutto", list(menu()) == ["Incolla", "Tutto"], menu()); voce("Tutto"); check("Tutto", list(menu()) == ["Copia", "Taglia", "Incolla"], menu()); shot("c04-tutto")
    scrivi("x"); check("scrivendo si sostituisce", salvata("x"), nota()); tap(*ANNULLA); check("e Annulla riporta tutto", salvata("uno due tre\nuno due tre\n"), nota())
    # i pallini: quello di destra, dalla fine di "uno" alla fine della riga
    tieni(riga(0, 34)); xs = [x for x in range(20, 400) if pix(x, 82) == ruolo("ACCENT")]; check("due pallini", xs and xs[-1]-xs[0] > 30, xs[:1]+xs[-1:]); drag((xs[-1]-9, 82), (500, 84)); shot("c05-pallino"); voce("Copia"); r = incollato(); check("il pallino allarga la scelta", r == "uno due tre", r)
    tieni(riga(0, 34)); tap(700, 250); check("un tocco altrove toglie la scelta", not menu()); tieni(riga(0, 34)); tap(*CANC); check("Cancella toglie il testo scelto", wait(lambda: any(nota(k) == " due tre" for k in range(1, 9)), 6))
    # indirizzi e campi
    tap(*HOME); tap(*WEB); time.sleep(1.2); tap(*INDIR); time.sleep(.3); shot("c06-indirizzo"); tap(*CHIP); time.sleep(.2); shot("c07-incollato"); tap(*INVIO); time.sleep(.5); check("si incolla nell'indirizzo", any("uno" in c and "due" in c for c in comandi() if c[:2] == "G "), comandi()[-3:])
    # testo di una pagina
    n = len(comandi()); tap(100, 300); check("un tocco breve resta un tocco", comandi()[n:] == ["T 100 264"] or vicino((comandi()[n:] or ["x"])[0], "T 100 264"), comandi()[n:])
    n = len(comandi()); tieni((100, 300), (150, 420)); time.sleep(.3); c = comandi()[n:]; check("dito fermo e trascinato: I, i, e", c and vicino(c[0], "I 100 264") and any(x[0] == "i" for x in c) and vicino(c[-1], "e 150 384") and not any(x[0] in "TV" for x in c), c)
    check("menu del testo scelto", list(menu()) == ["Copia", "Traduci", "Cerca"], menu()); shot("c08-pagina"); voce("Copia"); check("scelta tolta dalla pagina", comandi()[-1] == "c", comandi()[-2:])
    r = incollato(); check("il testo della pagina, senza righe vuote ripetute", r == "The cat is on\n\nthe table \u2014 and it\u2019s black", r)
    tap(*HOME); tap(*WEB); time.sleep(.4); n = len(comandi()); tieni((100, 300), (150, 420)); time.sleep(.3); tap(300, 600); check("toccando altrove il menu si chiude e basta", not menu() and comandi()[-1] == "c" and not any(x[0] == "T" for x in comandi()[n:]), comandi()[n:])
    tieni((800, 300)); time.sleep(.2); check("menu di un collegamento", list(menu()) == ["Apri", "Nuova scheda", "Copia indirizzo"], menu()); shot("c09-collegamento"); voce("Copia indirizzo"); n = len(comandi()); tieni((800, 300)); time.sleep(.2); voce("Apri"); check("Apri", "G https://esempio.it/pagina?a=1" in comandi()[n:], comandi()[n:])
    time.sleep(.4); tieni((500, 300)); time.sleep(.2); check("menu di un'immagine", list(menu()) == ["Apri", "Nuova scheda", "Copia indirizzo", "Salva in Foto"], menu()); voce("Salva in Foto"); shot("c10-salvata"); check("immagine salvata", os.path.exists(DOC+"/immagine-1.jpg") and open(DOC+"/immagine-1.jpg", "rb").read() == b"\xff\xd8finta immagine", os.listdir(DOC))
    n = len(comandi()); tieni((800, 600)); time.sleep(.3); check("menu di un campo", list(menu()) == ["Incolla"], menu()); voce("Incolla"); time.sleep(.3); k = "".join(chr(int(c[2:])) for c in comandi()[n:] if c[:2] == "K "); check("si incolla in un campo della pagina", k == "https://esempio.it/pagina?a=1", (k, comandi()[n:n+4]))
    tap(*BACK); time.sleep(.2); tieni((300, 300)); time.sleep(.2); check("dove non c'e' niente: nessun menu", not menu())
    n = len(comandi()); tieni((100, 300), (150, 420)); time.sleep(.3); voce("Traduci"); time.sleep(.6); a = rd(RUN+"/leggi.arg") or ""; check("Traduci riconosce l'inglese", "|tr|en|it" in a and "The cat is on" in a, a[-200:]); shot("c11-traduci"); tap(*BACK); time.sleep(.4)
    n = len(comandi()); tap(100, 300); check("Indietro riporta alla pagina", len(comandi()) > n, comandi()[n:])
    tieni((100, 300), (150, 420)); time.sleep(.3); voce("Cerca"); time.sleep(.2); check("Cerca", any("duckduckgo.com/html/?q=The%20cat%20is%20on%20the%20table" in c for c in comandi()[-3:]), comandi()[-3:])
    # un libro
    tap(*HOME); tap(*LIBRI); time.sleep(.3); tap(300, 140); time.sleep(.5); shot("c12-libro"); n0 = fb(); tieni((120, 200), (330, 260)); shot("c13-scelto"); check("menu nel libro", list(menu()) == ["Copia", "Traduci", "Cerca"], menu()); voce("Copia"); r = incollato(); check("il testo del libro", r and len(r.split()) > 4 and r in LIBRO, r)
    tap(*HOME); tap(*LIBRI); time.sleep(.3); tap(300, 140); time.sleep(.5); a = fb(); tieni((120, 200), (330, 260)); tap(900, 400); check("un tocco chiude il menu e non gira pagina", not menu() and region(fb(), 0, 40, W, 640) == region(a, 0, 40, W, 640)); tieni((120, 200), (330, 260)); voce("Traduci"); time.sleep(.5); a = rd(RUN+"/leggi.arg") or ""; check("dall'italiano: verso l'inglese", "|tr|it|en" in a, a[-160:]); tap(*BACK); time.sleep(.4); shot("c14-tornati")
    tieni((120, 200), (330, 260)); check("Indietro riporta al libro", list(menu()) == ["Copia", "Traduci", "Cerca"], menu())
    # terminale
    tap(*HOME); tap(*TERM); time.sleep(.4); typ("clear\n"); time.sleep(.3); typ("echo ciao mondo\n"); time.sleep(.4); tieni((28, 71)); check("menu nel terminale", list(menu()) == ["Copia", "Incolla"], menu()); shot("c15-terminale"); voce("Copia"); typ("echo "); tieni((700, 300)); check("nel vuoto si incolla e basta", list(menu()) == ["Incolla"], menu()); voce("Incolla"); typ(">"+RUN+"/t\n"); check("incollato nella riga di comando", wait(lambda: rd(RUN+"/t") == "ciao\n"), rd(RUN+"/t"))
    typ("clear\n"); time.sleep(.3); typ("echo uno; echo due\n"); time.sleep(.4); tieni((12, 71), (28, 91)); voce("Copia"); r = incollato(); check("due righe del terminale", r == "uno\ndue", r)
    # testo in sola lettura e note lunghe
    check("ancora viva", alive())
finally:
    p.kill(); p.wait(); subprocess.run(["pkill", "-f", RUN+"/ns/"])
print("ERRORI:", bad); sys.exit(bad != 0)
