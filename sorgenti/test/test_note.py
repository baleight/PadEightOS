#!/usr/bin/env python3
"""Prova gli elenchi da spuntare nelle Note: caselle, Invio, tocchi con e senza tastiera, file salvato e riaperto. Stessi strumenti e
argomenti di test_ipadui.py."""
import os
_s = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "test_ipadui.py"), encoding="utf-8").read()
exec(compile(_s[:_s.index("p = subprocess.Popen([EXE]")], "test_ipadui.py", "exec"))
shutil.rmtree(DOC, ignore_errors=True); os.makedirs(DOC)
ELENCO, APRI, NUOVA, TAST, INVIO, CANC = (352, 740), (603, 740), (721, 740), (944, 740), (936, 563), (944, 447)
nota = lambda n=1: rd(f"{DOC}/nota-{n}.txt")
def salvata(testo, n=1): return wait(lambda: nota(n) == testo, 6)
riga = lambda i, x=300: (x, 36+8+i*28+14)
def pix(x, y): return struct.unpack_from("<I", fb(), (y*W+x)*4)[0] & 0xffffff
p = subprocess.Popen([EXE], stdout=subprocess.DEVNULL, env={})
try:
    time.sleep(.8); nota_nuova(); time.sleep(.3); tap(*ELENCO); scrivi("pane"); tap(*INVIO); scrivi("latte"); tap(*INVIO); scrivi("uova"); tap(*INVIO); shot("n01-elenco"); check("Elenco: Invio mette una casella a ogni voce", salvata("[ ] pane\n[ ] latte\n[ ] uova\n[ ] "), nota())
    tap(*INVIO); scrivi("fine"); check("Invio in una voce vuota chiude l'elenco", salvata("[ ] pane\n[ ] latte\n[ ] uova\nfine"), nota()); tap(*INVIO)
    tap(*riga(1, 36)); check("si spunta toccando la casella", salvata("[ ] pane\n[x] latte\n[ ] uova\nfine\n"), nota()); time.sleep(.2); shot("n02-spuntata"); check("casella piena e testo barrato", pix(28, 36+8+28+6) == ruolo("PRIMARY") and pix(62, 36+8+28+15) == ruolo("ON_SURFACE_VAR"), (hex(pix(28, 78)), hex(pix(62, 87))))
    tap(*riga(0, 300)); time.sleep(.2); scrivi("x"); check("con la tastiera aperta il testo si scrive e non si spunta", salvata("[ ] panex\n[x] latte\n[ ] uova\nfine\n"), nota()); tap(*CANC)
    tap(*TAST); time.sleep(.3); tap(*riga(0, 500)); tap(*riga(1, 200)); check("a tastiera chiusa basta toccare la voce", salvata("[x] pane\n[ ] latte\n[ ] uova\nfine\n"), nota()); shot("n03-senza-tastiera")
    tap(500, 600); time.sleep(.3); check("un tocco nel vuoto riapre la tastiera e non spunta niente", region(fb(), 0, 420, 1024, 290) != region(fb(), 0, 100, 1024, 290) and nota() == "[x] pane\n[ ] latte\n[ ] uova\nfine\n", nota())
    tap(*riga(3, 300)); tap(*ELENCO); check("Elenco su una riga gia' scritta", salvata("[x] pane\n[ ] latte\n[ ] uova\n[ ] fine\n"), nota()); tap(*ELENCO); check("e di nuovo: torna testo", salvata("[x] pane\n[ ] latte\n[ ] uova\nfine\n"), nota())
    tap(*NUOVA); time.sleep(.3); tap(*ELENCO); L = "una voce molto lunga che non sta in una riga sola e quindi va a capo da sola quando arriva al bordo dello schermo e poi continua"; scrivi(L); check("una voce lunga va a capo", salvata("[ ] "+L, 2), nota(2)); tap(*TAST); time.sleep(.3); tap(*riga(1, 60)); check("si spunta anche dalla seconda riga", salvata("[x] "+L, 2), nota(2)); shot("n04-lunga")
    tap(*HOME); p.kill(); p.wait(); p = subprocess.Popen([EXE], stdout=subprocess.DEVNULL, env={}); time.sleep(.8); nota_nuova(); time.sleep(.2); tap(*APRI); time.sleep(.4); shot("n05-apri")
    # un file vuoto e' un testo: si apre, e non resta quello della nota di prima (che si coprirebbe)
    open(DOC+"/aaa.txt", "w").close(); prima = nota(2); tap(*HOME); tap(*FILE); time.sleep(.4); tap(*riga_file(0)); time.sleep(.2); tap(*riga_file(0)); time.sleep(.4); shot("n06-vuoto"); tap(300, 200); time.sleep(.3); scrivi("nuovo"); check("un file vuoto si apre e si scrive", wait(lambda: (rd(DOC+"/aaa.txt") or "").lower() == "nuovo", 5) and nota(2) == prima, (rd(DOC+"/aaa.txt"), nota(2)))
    check("ancora viva", p.poll() is None)
finally:
    p.kill(); p.wait()
print("ERRORI:", bad); sys.exit(bad != 0)
