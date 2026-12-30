#!/usr/bin/env python3
"""Prova la Home a pagine (desktop/casa.h): si gira col dito e coi pallini, il dito in giu' apre Cerca, il tasto Home torna alla prima."""
import os
_s = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "test_ipadui.py"), encoding="utf-8").read()
exec(compile(_s[:_s.index("p = subprocess.Popen([EXE]")], "test_ipadui.py", "exec"))
os.makedirs(DOC, exist_ok=True); verso = 0
def pg(): return pagina_home()[0]
def nomi(): return [b[6] for b in pulsanti() if b[1] == 6]
def gira(x, y): wr(RUN+"/sensori", f"300 {x} {y}"); time.sleep(1.2)
def fis(x, y): return (y, 767-x)
for moto in (0, 1):
    q = "coi movimenti: " if moto else ""; wr(RUN+"/sensori", "300 -16000 0")
    p = subprocess.Popen([EXE], stdout=subprocess.DEVNULL, env={"MOTO": "1"} if moto else {})
    def va(n, t=2): return wait(lambda: pg() == n, t)
    try:
        wait(lambda: schermo() == "HOME"); time.sleep(.6); a = nomi(); tot, per = pagina_home()[1:]
        check(q+"venti icone nella prima pagina", len(a) == 20 and tot == 2 and per == 5, (len(a), pagina_home())); shot(f"h{moto}1-prima")
        drag((800, 400), (300, 410)); check(q+"dito a sinistra: la seconda", va(1)); time.sleep(.1); b = nomi(); check(q+"le altre icone, nessuna due volte", b and not set(a) & set(b) and len(a)+len(b) == len(CASE)+1, b); shot(f"h{moto}2-seconda")
        drag((800, 400), (300, 410)); check(q+"dopo l'ultima si resta li'", va(1) and schermo() == "HOME" and nomi() == b)
        drag((300, 400), (800, 390)); check(q+"dito a destra: la prima", va(0) and nomi() == a)
        drag((300, 400), (800, 390)); check(q+"prima della prima non c'e' niente", va(0) and nomi() == a)
        drag((500, 400), (470, 402), 6, .1); check(q+"un trascinamento corto torna indietro", va(0) and schermo() == "HOME" and nomi() == a)
        tap(567, 737); check(q+"i pallini: avanti", va(1)); tap(457, 737); check(q+"e indietro", va(0))
        tap(567, 737); va(1); tap(*bt(b[0])); check(q+"dalla seconda pagina si apre un'app", wait(lambda: schermo() != "HOME")); time.sleep(.4); tap(70, 740); check(q+"tornando si resta alla seconda", wait(lambda: schermo() == "HOME") and va(1))
        wr(RUN+"/tasti", "1"); time.sleep(.3); wr(RUN+"/tasti", "0"); check(q+"il tasto Home, nella Home: la prima pagina", va(0)); time.sleep(.8)
        drag((500, 250), (510, 480)); check(q+"il dito in giu' apre Cerca", wait(lambda: schermo() == "FIND")); tap(70, 740) if ce("Home") else None; wr(RUN+"/tasti", "1"); time.sleep(.3); wr(RUN+"/tasti", "0"); wait(lambda: schermo() == "HOME"); time.sleep(.8)
        if moto:
            cnt += 1; put(700, 400, 1, 700, 400); time.sleep(.05); m = fb(); [(put(700-i*30, 400, 1, 700, 400), time.sleep(.03)) for i in range(16)]; f = fb()
            check("la pagina segue il dito", bool(set(nomi()) & set(b)) and region(f, 0, 120, 200, 500) != region(m, 0, 120, 200, 500), len(nomi())); shot("h13-a-meta"); put(250, 400, 0, 700, 400); check("e poi va al suo posto", va(1)); time.sleep(.2); check("quella giusta", nomi() == b); tap(457, 737); va(0)
        gira(0, 16000); check(q+"in verticale quattro per riga", pagina_home()[2] == 4 and len(nomi()) == 20, pagina_home()); drag(fis(600, 500), fis(150, 500)); check(q+"in verticale si gira", va(1)); shot(f"h{moto}4-verticale")
        check(q+"viva fino alla fine", p.poll() is None and not rd(RUN+"/guasti"))
    finally: p.kill(); p.wait()
print("ERRORI:", bad); sys.exit(bad != 0)
