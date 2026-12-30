#!/usr/bin/env python3
"""Prova i movimenti (desktop/moto.h), rallentati (MOTO=4): a meta' lo schermo non e' ne' quello di prima ne' quello di dopo, alla fine e' quello giusto,
un tocco li conclude, la foto dello schermo resta da parte 20 secondi e poi si libera, e "Riduci movimento" li toglie."""
import os
_s = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "test_ipadui.py"), encoding="utf-8").read()
exec(compile(_s[:_s.index("p = subprocess.Popen([EXE]")], "test_ipadui.py", "exec"))
os.makedirs(DOC, exist_ok=True); verso = 0; HOMEB, BACKB = (70, 740), (216, 740)
[wr(DOC+f"/nota-{i}.txt", f"Nota {i}\nriga") for i in range(1, 31)]
def parti(moto=4, conf_=None):
    global p, base
    if conf_: wr(RUN+"/ui.conf", conf_)
    p = subprocess.Popen([EXE], stdout=subprocess.DEVNULL, env={"MOTO": str(moto)} if moto else {}); wait(lambda: schermo() == "HOME"); time.sleep(.8); base = anon()
def ferma(): p.kill(); p.wait()
def schermata(): return region(fb(), 0, 40, 1024, 728)          # senza l'ora e la batteria
def anon(): return sum(int(b, 16)-int(a, 16) for l in open(f"/proc/{p.pid}/maps") if len(l.split()) == 5 for a, b in [l.split()[0].split("-")]) // 3000000
def foto(): return anon()-base
def tocca(x, y): global cnt; cnt += 1; put(x, y, 1, x, y); time.sleep(.03); put(x, y, 0, x, y)
def movimento(nome, fai, dove=None, dura=1.3, f=None):
    a = schermata(); m0 = foto(); fai(); time.sleep(.22); b = schermata(); m1 = foto(); shot("m-"+(f or nome.replace(" ", "-").replace("'", ""))); time.sleep(.13); c = schermata(); time.sleep(dura); quieto(); d = schermata()
    check(nome+": si muove", b != a and b != d, (b != a, c != b, c != d)); check(nome+": una foto sola", m1 == 1 and foto() <= 1, (m0, m1, foto()))
    if dove: check(nome+": arriva", schermo() == dove, schermo())
    return d
try:
    parti(0); casa = schermata(); tap(*NOTE); time.sleep(.3); note = schermata(); tap(*bi(B_ROW)); time.sleep(.3); nota = schermata(); ferma()          # com'e' senza movimenti
    parti(); check("la Home e' la stessa", schermata() == casa)
    d = movimento("si apre dall'icona", lambda: tocca(*NOTE), "NOTES"); senza = lambda d: b"".join(d[y*4096:y*4096+3960] for y in range(728)); check("la pagina e' quella giusta", senza(d) == senza(note))        # la barretta intanto e' svanita
    x = bi(B_ROW); d = movimento("avanti di lato", lambda: tocca(*x), "NOTE"); check("la nota e' quella giusta", d == nota)
    d = movimento("indietro di lato", lambda: (tocca(*BACKB), time.sleep(.3), schermo() == "NOTE" and tocca(*BACKB)), "NOTES", 1.8)
    d = movimento("si chiude nell'icona", lambda: tocca(*HOMEB), "HOME"); check("la Home torna uguale", d == casa)
    # un tocco lo conclude, e vale
    tocca(*NOTE); time.sleep(.2); m = schermata(); tocca(500, 20); time.sleep(.12); check("un tocco conclude subito", schermata() != m and schermo() == "NOTES")
    time.sleep(1.6); wr(RUN+"/tasti", "1"); time.sleep(.2); wr(RUN+"/tasti", "0"); wait(lambda: schermo() == "HOME"); time.sleep(1.6)
    if schermata() != casa: wr(RUN+"/tasti", "1"); time.sleep(.2); wr(RUN+"/tasti", "0"); time.sleep(1.6)
    check("e poi e' tutto a posto", schermata() == casa and foto() <= 1, foto())
    # il tasto Home mentre si sta ancora aprendo
    tocca(*NOTE); time.sleep(.3); wr(RUN+"/tasti", "1"); time.sleep(.2); wr(RUN+"/tasti", "0"); check("Home a meta' apertura", wait(lambda: schermo() == "HOME")); time.sleep(1.6); check("si torna alla Home giusta", schermata() == casa and foto() <= 1)
    # il centro di controllo e i riquadri
    d = movimento("centro di controllo", lambda: tocca(500, 15), "HOME"); check("coi suoi pulsanti", bool(bi("B_CCWIFI"))); d = movimento("e si richiude", lambda: tocca(100, 600), "HOME"); check("sotto c'e' ancora la Home", d == casa)
    x = bi("B_POWER"); movimento("un riquadro in dissolvenza", lambda: tocca(*x), "HOME", 1); x = bi("B_NO"); d = movimento("e se ne va", lambda: tocca(*x), "HOME", 1); check("come prima", d == casa)
    # chiudere col dito
    tocca(*NOTE); time.sleep(1.8); movimento("col dito in su torna nell'icona", lambda: drag((512, 750), (512, 420), 8, .02, 0), "HOME"); check("ed e' la Home", schermata() == casa)
    # girare a meta'
    wr(RUN+"/sensori", "300 -16000 0"); time.sleep(1.2); tocca(*NOTE); time.sleep(.1); wr(RUN+"/sensori", "300 0 16000"); time.sleep(2.2); check("girato a meta' movimento", p.poll() is None and schermo() == "NOTES" and foto() <= 1); shot("m-girato"); wr(RUN+"/sensori", "300 -16000 0"); time.sleep(1.2)
    # l'elenco: rimbalzo e barretta
    quieto(); a = schermata(); cnt += 1; [(put(500, 200+i*25, 1, 500, 200), time.sleep(.02)) for i in range(13)]; time.sleep(.1); b = schermata(); shot("m-gomma"); check("oltre l'inizio l'elenco cede", b != a); put(500, 500, 0, 500, 200); time.sleep(.1); check("e torna su", schermata() != b); time.sleep(2.6); quieto(); check("dov'era", schermata() == a)
    bar = lambda: region(fb(), 990, 60, 34, 640); drag((500, 600), (500, 500), 10, .03, 0); c = bar(); time.sleep(6); check("la barretta svanisce da ferma", bar() != c)
    [drag((500, 650), (500, 100), 5, .012, .1) for _ in range(5)]; time.sleep(4); quieto(); a = schermata(); drag((500, 650), (500, 300), 5, .012, 2); quieto(); check("in fondo non si va oltre", schermata() == a)
    check("la foto da parte dopo un po' si libera", wait(lambda: foto() == 0, 30), foto())
    check("viva fino alla fine", p.poll() is None and not rd(RUN+"/guasti"))
    # riduci movimento
    c = rd(RUN+"/ui.conf"); ferma(); n = (c or "0").split(); n += ["1"]*(29-len(n)); n[28] = "2"; wr(RUN+"/ui.conf", " ".join(n)+"\n"); wr(RUN+"/sensori", "300 -16000 0")
    parti(); tocca(*NOTE); time.sleep(.15); a = schermata(); time.sleep(.5); check("con Riduci movimento cambia subito", schermo() == "NOTES" and foto() <= 1 and schermata() == a)
finally: ferma()
print("ERRORI:", bad); sys.exit(bad != 0)
