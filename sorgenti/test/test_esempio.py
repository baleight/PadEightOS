#!/usr/bin/env python3
"""Prova l'app d'esempio del README di AppStorEight (la compila prove.sh): si carica, ha la sua icona, si apre, conta i tocchi.
Stessi strumenti e argomenti di test_ipadui.py."""
import os
_s = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "test_ipadui.py"), encoding="utf-8").read()
exec(compile(_s[:_s.index("p = subprocess.Popen([EXE]")], "test_ipadui.py", "exec"))
APP = D+"/app"; shutil.rmtree(APP); os.makedirs(APP); shutil.copytree(D+"/app.prova/ciao", APP+"/ciao"); wr(APP+"/ciao/app.txt", "app ciao\nnome Ciao\nversione 1.0\napi 1\nbreve Saluta\n")
CIAO = cella(6, 8); ANCORA = (372, 740); parte = lambda: region(fb(), 0, 300, 1024, 200)       # dopo quelle del sistema; AppStorEight e' sempre l'ultima
p = subprocess.Popen([EXE], stdout=subprocess.DEVNULL, env={})
try:
    time.sleep(.8); shot("y01-home"); check("ha la sua icona nella Home", struct.unpack("<I", region(fb(), CIAO[0]-34, CIAO[1], 1, 1))[0] & 0xffffff != ruolo("SURFACE") and ce("Ciao"), [b[6] for b in pulsanti()]); home = parte()
    tap(*CIAO); time.sleep(.3); a = parte(); shot("y02-aperta"); check("si apre", a != home); tap(*ANCORA); time.sleep(.2); b = parte(); check("il bottone conta", b != a); tap(*ANCORA); time.sleep(.2); check("e conta ancora", parte() not in (a, b))
    tap(216, 740); time.sleep(.3); check("Indietro torna alla Home", parte() == home); tap(*CIAO); time.sleep(.3); tap(*HOME); time.sleep(.3); check("e Home anche", parte() == home); check("ancora viva", p.poll() is None)
finally:
    p.kill(); p.wait()
print("ERRORI:", bad); sys.exit(bad != 0)
