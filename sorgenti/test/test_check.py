#!/usr/bin/env python3
"""Prova il collaudo guidato (desktop/check.h) facendo tutto quello che chiede: dita, tasti, levetta, suono, luce, giri, cavo.
Stessi strumenti e argomenti di test_ipadui.py."""
import os
_s = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "test_ipadui.py"), encoding="utf-8").read()
exec(compile(_s[:_s.index("p = subprocess.Popen([EXE]")], "test_ipadui.py", "exec"))
os.makedirs(DOC, exist_ok=True); open(RUN+"/ns/suono", "w").write(f"#!/bin/sh\necho $1 >>{RUN}/suoni\n"); os.chmod(RUN+"/ns/suono", 0o755)
def tasti(m, t=.25): wr(RUN+"/tasti", str(m)); time.sleep(t)
def sens_(l, x, y): wr(RUN+"/sensori", f"{l} {x} {y}")
def due(c, r0, r1):
    global cnt; cnt += 1; a = (c[0]-r0//2, c[1])
    for i in range(9): r = r0+(r1-r0)*i//8; put(c[0]-r//2, c[1], 1, *a, due=(c[0]+r//2, c[1])); time.sleep(.05)
    put(c[0]-r1//2, c[1], 0, *a); time.sleep(.2)
def conf(i): v = (rd(RUN+"/ui.conf") or "").split(); return v[i] if len(v) > i else None
esito = lambda: dict(l.split(": ", 1) for l in (rd(DOC+"/collaudo.txt") or "").split("\n")[1:] if ": " in l)
passo = lambda: next((i for i in range(13) if region(fb(), 30+i*74+20, 56, 2, 1)[:3] == ruolo("PRIMARY").to_bytes(3, "little")), 13)      # la tacca del colore principale, in alto
def fino(n, t=4): return wait(lambda: passo() == n, t)
sens_(300, -16000, 0); tasti(0); wr(RUN+"/suono.stato", "ok\n"); wr(RUN+"/carica.stato", "pc 500\n")
shutil.copy(os.path.join(os.path.dirname(os.path.abspath(__file__)), "../rootfs-overlay/etc/Guida.txt"), RUN+"/Guida.txt"); AVANTI = (490, 740)
fis = lambda x, y: (y, 767-x); fi2 = lambda x, y: (1023-y, x); p = subprocess.Popen([EXE], stdout=subprocess.DEVNULL, env={})
try:
    time.sleep(.8); tap(*SYS); time.sleep(.3); shot("h00-sistema")
    # ---- la Guida: la legge il sistema, senza l'app Libri
    pag = lambda: region(fb(), 0, 40, 1024, 640); sis = region(fb(), 560, 60, 450, 200); tap(*bt("Guida")); time.sleep(.5); g = pag(); shot("h00-guida"); check("Guida: si apre da Sistema", schermo() == "READ", schermo())
    tap(*AVANTI); time.sleep(.2); g2 = pag(); check("si gira pagina", g2 != g); tap(880, 740); time.sleep(.3); shot("h00-indice"); check("ha l'indice", pag() != g2); tap(150, 740); time.sleep(.2); check("Indietro chiude l'indice", pag() == g2)
    tap(150, 740); time.sleep(.3); check("Indietro torna a Sistema", region(fb(), 560, 60, 450, 200) == sis)
    tap(*bt("Collaudo guidato")); time.sleep(.3); shot("h01-elenco"); check("Collaudo: prima l'elenco", passo() == 13); tap(*bt("Comincia")); check("Comincia", fino(0)); shot("h02-tocco")
    tap(500, 300); check("un tocco lontano dal cerchio non conta", passo() == 0)
    for x, y in ((170, 166), (853, 166), (170, 632), (853, 632), (512, 482)): tap(x+6, y-8)
    check("cinque tocchi: si passa alle due dita", fino(1)); due((512, 500), 300, 330); check("allargare poco non basta", passo() == 1); due((512, 500), 120, 420); shot("h03-due"); check("due dita viste", fino(2))
    tasti(8); tasti(0); check("un altro tasto non vale", passo() == 2); v0 = rd(RUN+"/suono.vol"); tasti(1); tasti(0); check("tasto Home, senza uscire", fino(3)); tasti(4); tasti(0); tasti(4); tasti(0); check("volume: serve anche l'altro", passo() == 3); tasti(8); tasti(0); check("volume", fino(4)); check("e il volume non e' cambiato", rd(RUN+"/suono.vol") == v0)
    tasti(2); tasti(0, .5); check("accensione: lo schermo resta acceso", int((rd(SYS_+"/backlight/backlight/brightness") or "0").split()[0]) > 0 and fino(5)); shot("h04-levetta")
    tasti(0); tap(*bt("Fatto")); tasti(16, .5); tap(*bt("Fatto")); check("levetta letta al contrario: si corregge e si ricorda", fino(6) and conf(19) == "2", conf(19)); tasti(0); tasti(16, .5)
    tap(*bt("Suona")); check("altoparlante: suona", wait(lambda: "tono" in (rd(RUN+"/suoni") or ""))); time.sleep(.2); shot("h05-suono"); tap(*bt("No")); check("non si sente: segnato", fino(7)); wr(RUN+"/cuffie", ""); time.sleep(.7); check("cuffie: suona da se'", (rd(RUN+"/suoni") or "").count("tono") == 2); tap(*bt("Sì, si sente")); check("cuffie", fino(8))
    os.remove(RUN+"/cuffie"); time.sleep(.6); sens_(20, -16000, 0); check("sensore coperto", fino(9)); sens_(300, 0, 16000); time.sleep(1.6); tap(*fis(*bt("Sì"))); time.sleep(1.4); sens_(300, 0, -16000); time.sleep(1.7); tap(*fi2(*bt("Sì"))); time.sleep(1.4); sens_(300, -16000, 0); time.sleep(1); check("rotazioni", fino(11)); shot("h06-cavo")
    wr(RUN+"/carica.stato", "batteria 500\n"); time.sleep(.8); wr(RUN+"/carica.stato", "pc 500\n"); check("cavo staccato e riattaccato", fino(12)); tap(*bt("Salta")); check("alla fine l'elenco", fino(13)); time.sleep(.2); shot("h07-fine"); e = esito()
    check("esito scritto nei Documenti", len(e) == 13 and e["Precisione del tocco"].startswith("va (scarto medio") and e["Due dita"].startswith("va (da 12") and e["Altoparlante"] == "non va (non si sente)" and e["Caricatore da muro"] == "saltata" and all(e[k].startswith("va") for k in ("Tasto Home", "Volume", "Tasto di accensione", "Levetta sul fianco", "Cuffie", "Sensore di luce", "Rotazione", "Rotazione al contrario", "Cavo USB")), e)
    tap(500, 110+6*48+20); check("toccando una riga si rifa' solo quella", fino(6)); tap(*bt("Suona")); time.sleep(.3); tap(*bt("Sì, si sente")); check("e si torna all'elenco", fino(13)); check("con l'esito nuovo", esito().get("Altoparlante") == "va", esito().get("Altoparlante"))
    tap(500, 110+2*48+20); fino(2); tap(*bt("Non funziona")); check("Non funziona: segnato", fino(13) and esito().get("Tasto Home") == "non va", esito().get("Tasto Home")); tasti(17); tasti(16); check("fuori dalle prove il tasto Home torna alla Home", wait(lambda: region(fb(), 0, 0, 1024, 36) != b"" and passo() == 13 and not region(fb(), 20, 720, 100, 1) == b""))
    check("ancora viva", p.poll() is None)
finally:
    p.kill(); p.wait()
print("ERRORI:", bad); sys.exit(bad != 0)
