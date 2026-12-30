#!/usr/bin/env python3
"""Prova l'app SendEight: mandare file e testi, i dispositivi vicini, uscire con un invio a meta'. Il programma finto e gli attrezzi sono quelli di test_sendeight.py; stessi argomenti di test_ipadui.py."""
import os
_t = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "test_sendeight.py"), encoding="utf-8").read()
exec(compile(_t[:_t.index("try:\n")], "test_sendeight.py", "exec"))
def pix(x, y): return fb()[(y*W+x)*4:(y*W+x)*4+3]
try:
    time.sleep(.8); tap(*bt("SendEight")); check("si apre", wait(lambda: ON in ids()), ids()); wait(lambda: ult("r") == "r1")
    # ---- mandare
    tap(*bi(V+1)); check("in Invia la porta e' chiusa, e si cerca", wait(lambda: ult("r") == "r0" and cm()[-1] == "c"), cm()[-3:]); shot("se08-invia-vuoto"); di(ANNA, ANNA, "D\t"+"CD"*32+"\t10.0.0.8\t53317\thttp\tdesktop\tPC è di Bruno"); check("due dispositivi, ognuno una volta", DV in ids() and DV+1 in ids() and DV+2 not in ids(), ids())
    tap(*bi(DV)); time.sleep(.3); check("senza niente da mandare non parte", not ult("v"), cm()[-2:]); tap(*bi(FILE)); check("si apre File", wait(lambda: ON not in ids() and FILE not in ids())); time.sleep(.5); shot("se09-file"); r = righe(); tap(r[-1][2]+100, r[-1][3]+20); time.sleep(.4); tap(*bt("Allega"))
    check("si torna con un file scelto", wait(lambda: VUOTA in ids()), ids()); check("e il programma non si e' chiuso", sum(x.startswith("AVVIO") for x in cm()) == 1); shot("se10-scelto"); check("si tocca bene", *bello()); tap(*bi(DV)); check("mandato a lei", wait(lambda: ult("v") == f"v 10.0.0.9 53317 https {FP}") and ult("f").startswith("f "+DOC+"/") and os.path.exists(ult("f")[2:]), cm()[-3:]); shot("se11-aspetta")
    di("V", "G\ts\t1000\t2000"); shot("se12-parte"); tap(*HOME); time.sleep(.6); check("uscendo l'invio continua", vivo()); di("G\ts\t2000\t2000", "K\ts"); check("e alla fine il programma si chiude", wait(lambda: not vivo()))
    tap(*bt("SendEight")); wait(lambda: V+1 in ids()); tap(*bi(V+1)); time.sleep(.3); di(ANNA); tap(*bi(TESTO)); time.sleep(.5); typ("ciao mondo"); shot("se13-scrivo"); typ("\n"); check("un testo scritto", wait(lambda: VUOTA in ids()), ids()); time.sleep(.4); check("l'anteprima del testo sta a sinistra, senza riempire la riga", wait(lambda: len({pix(x, y) for x in range(700, 980, 8) for y in range(140, 172, 4)}) == 1) and len({pix(x, y) for x in range(140, 240, 2) for y in range(140, 172, 2)}) > 3); shot("se15-testo"); tap(*bi(DV)); check("parte", wait(lambda: (ult("t ") or "").lower() == "t ciao mondo"), cm()[-3:]); di("Y\tRifiutato"); check("rifiutato: si puo' riprovare", VUOTA in ids() and DV in ids(), ids())
    tap(*bi(IND)); time.sleep(.4); typ("10.0.0.5\n"); check("un indirizzo a mano", wait(lambda: ult("i ") == "i 10.0.0.5"), cm()[-3:]); tap(*bi(CERCA)); check("cerca ancora", wait(lambda: cm()[-2:] == ["c", "g"]), cm()[-2:]); di("C"); di(*[f"D\t{i:064X}\t10.0.0.{i+20}\t53317\thttps\tdesktop\tPC {i}" for i in range(40)]); check("quaranta dispositivi: se ne tengono 24", DV+4 in ids()); drag((500, 600), (500, 380)); time.sleep(.8); shot("se14-tanti"); check("scorrono", alive())
finally:
    p.kill(); p.wait(); subprocess.run(["pkill", "-f", RUN+"/"])
print("ERRORI:", bad); sys.exit(bad != 0)
