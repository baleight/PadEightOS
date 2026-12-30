#!/usr/bin/env python3
"""Seconda parte di test_ascolto.py: comandi fuori dall'app, schermo spento e blocco, radio a fine coda, riavvio, verticale, guasti. Stessi strumenti e
argomenti di test_ipadui.py; il programma vero si prova con test_yt_brani.py."""
import os
exec(compile(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "spe_testa.py"), encoding="utf-8").read(), "spe_testa.py", "exec"))
def a_(da=0): return [" ".join(l.split()[1:]) for l in righe_()[da:] if re.match(r"a\d", l)]          # "brano000001 P 1"
def dice(t, da=0, s=4): return wait(lambda: any(t in l for l in a_(da)), s)
def coda(): return [f[1] for f in file_("coda.txt")]
def chi(): return suona()[0] if len(suona()) == 1 else suona()
def LK(i): L = open(qui+"/../desktop/lock.h").read(); v = lambda n: eval(re.search(r"#define "+n+r" (\(.*?\)|\S+)", L).group(1).replace("/", "//"), {"W": W, "H": H, "LKW": 520}); return v("LKX")+520-190+i*58+28, v("LKY")-122+46          # i comandi sul blocco (suona.h)
def in_coda(): return serie(X["SQ"])
try:
    time.sleep(1); sblocca() if not ce("SpotifEight") else 0; tap(*bt("SpotifEight")); wait(lambda: ce_n(X["SV"]+4)); SV, SM, CHIP, TAB = X["SV"], X["SM"], X["SCHIP"], X["STAB"]; time.sleep(.5)
    tap(*bi(SM+1)); time.sleep(.3); tap(*bt("Nei preferiti")); tap(*bi(SV+1)); check("suona", wait(lambda: suona() == [ident(1)]) and arriva("R ")); time.sleep(.5)
    # ---- fuori dall'app, centro di controllo, schermo spento e blocco
    tap(*HOME); time.sleep(.4); check("fuori dall'app continua", len(suona()) >= 1); drag((900, 4), (900, 300), 8); time.sleep(.6); check("nel centro di controllo", ce_n(NB["B_CCPLAY"]), titolo()); shot("a11-centro"); n = quanti(); tap(*bi("B_CCPLAY")); check("pausa da li'", dice("P 1", n)); time.sleep(.2); tap(*bi("B_CCPLAY")); check("e riprende", dice("P 0", n)); tap(*bi("B_CCMUSIC")); check("un tocco sul titolo apre In ascolto", wait(lambda: S() == S_SA), S())
    tasto(2); time.sleep(1); check("a schermo spento continua", len(suona()) >= 1); check("chi cerca si chiude", wait(lambda: not vivi("brani"), 2), vivi("brani")); n = quanti(); tasto(2); time.sleep(.8); shot("a12-blocco"); check("sul blocco", schermo() != "HOME" and alive())
    a0 = avviati(n); tap(*LK(2)); time.sleep(.3); check("Avanti dal blocco", wait(lambda: len(avviati(n)) > len(a0)), righe_()[n:]); sblocca(); time.sleep(.5); check("sbloccato", S() == S_SA, S())
    # ---- finita la coda, la radio; e senza
    tap(*BACK); time.sleep(.3); tap(*bi(TAB+2)); time.sleep(.4); tap(*bi(CHIP)); time.sleep(.4); modo("corto"); q = quanti(); tap(*bi(SV)); wait(lambda: avviati(q)); tap(*bi(X["SMINI"])); time.sleep(.6); check("nei preferiti e' solo", len(avviati(q)) == 1, avviati(q)); drag((60, 586), (455, 586), 8); check("prima della fine si chiede la radio", arriva("R ", da=q, t=6)); check("e continua", wait(lambda: len(avviati(q)) >= 2, 8), avviati(q)); modo()
    # ---- si riprende dopo il riavvio
    time.sleep(1); tap(*bi(X["STOC"])); time.sleep(.3); wait(lambda: rd(SPD+"/punto.txt").split()[1] != "0", 6); time.sleep(5); d = [coda()[int(rd(SPD+"/punto.txt").split()[1])]]; riavvia(); check("chiusa l'interfaccia non suona piu' niente", wait(lambda: not suona(), 3), suona()); tap(*bt("SpotifEight")); wait(lambda: ce_n(X["SMINI"])); check("la coda c'e' ancora, ferma", ce_n(X["SMINI"]) and not suona()); q = quanti(); tap(*bi(X["STOC"])); check("e riprende dal brano di prima", wait(lambda: avviati(q)[:1] == d[:1]), (d, avviati(q)))
    # ---- in verticale
    tap(*bi(X["SMINI"])); time.sleep(.4); gira(0, 16000); time.sleep(.6); shot("a13-verticale"); check("in verticale la coda sta sotto", in_coda() and in_coda()[0][3] > 560 and all(b[2]+b[4] <= 768 for b in pulsanti()), in_coda()[:2]); vt = lambda n: (lambda x, y: (y, 767-x))(*bi(n)); tap(*vt(X["STESTO"])); time.sleep(1); shot("a14-testo-verticale"); tap(*vt(X["SCODA"])); gira(-16000, 0)
    # ---- guasti
    modo("errore"); q = quanti(); tap(*bi(X["SNEXT"])); time.sleep(2.5); check("brani che non si possono sentire: tre tentativi e ci si ferma", len(avviati(q)) == 3 and not suona(), avviati(q)); shot("a15-errore"); modo("rotto"); q = quanti(); tap(*bi(X["STOC"])); time.sleep(2.5); check("il lettore si rompe: l'app resta", alive() and 1 <= len(avviati(q)) <= 3, avviati(q)); modo(); q = quanti(); tap(*bi(X["STOC"])); check("e poi riparte", wait(lambda: suona()))
    tap(*bi(X["SOPZ"])); time.sleep(.2); tap(*bi(X["SO3"])); time.sleep(.2); tap(*bi("B_NO")); tap(*HOME); time.sleep(.3); tap(*HOME); check("in tutto nessun errore dell'interfaccia", alive() and not rd(RUN+"/guasti"), rd(RUN+"/guasti"))
finally: fine()
