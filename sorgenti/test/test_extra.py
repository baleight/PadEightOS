#!/usr/bin/env python3
"""Prova la levetta laterale (rotazione o muto). Stessi strumenti e argomenti di test_ipadui.py."""
import os
_s = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "test_ipadui.py"), encoding="utf-8").read()
exec(compile(_s[:_s.index("p = subprocess.Popen([EXE]")], "test_ipadui.py", "exec"))
os.makedirs(DOC, exist_ok=True)
for n, t in (("suono", "#!/bin/sh\n"),): open(f"{RUN}/ns/{n}", "w").write(t); os.chmod(f"{RUN}/ns/{n}", 0o755)
wr(RUN+"/suono.stato", "ok\n")
def conf(i):
    v = (rd(RUN+"/ui.conf") or "").split(); return v[i] if len(v) > i else None
def vol(): return (rd(RUN+"/suono.vol") or "").split()[:1]
def tasti(m, t=.25): wr(RUN+"/tasti", str(m)); time.sleep(t)
def gira(x, y): wr(RUN+"/sensori", f"300 {x} {y}"); time.sleep(1.4)
def diritto(): d = fb(); return region(d, 0, 0, 200, 36) == barra
def avvia(): return subprocess.Popen([EXE], stdout=subprocess.DEVNULL, env={})
BOTTONE = "B_SWMODE"; p = avvia()
try:
    time.sleep(.8); check("avvio", p.poll() is None); barra = region(fb(), 0, 0, 200, 36)
    tap(*SYS); a = NB[BOTTONE] in [b[0] for b in pulsanti()]; tap(*HOME)
    tasti(0); tap(*SYS); time.sleep(.3); check("con la levetta leggibile, in Sistema c'e' il pulsante", bi(BOTTONE) and not a); shot("x01-sistema")
    tasti(16); check("levetta inserita: rotazione bloccata e salvata", conf(8) == "1", conf(8)); shot("x02-bloccata")
    tap(*HOME); gira(0, 16000); check("girando lo schermo resta diritto", diritto())
    tasti(0, .4); check("levetta a riposo: gira di nuovo", conf(8) == "0" and wait(lambda: not diritto(), 3), conf(8))
    gira(-16000, 0); os.remove(RUN+"/sensori"); check("tornato diritto", wait(diritto, 3))
    tap(*SYS); tap(*bi(BOTTONE)); check("in Sistema la levetta passa a fare il muto", wait(lambda: conf(17) == "2"), conf(17)); shot("x03-muto")
    v = vol(); tasti(16, .4); check("inserita: volume a zero per chi suona", vol() == ["0"] and conf(6) == str(int(v[0])+1), (vol(), conf(6), v)); check("la rotazione non c'entra", conf(8) == "0")
    tasti(20); tasti(16); check("col muto i tasti volume cambiano solo il valore ricordato", vol() == ["0"] and conf(6) == str(int(v[0])+2), (vol(), conf(6)))
    tasti(0, .4); check("a riposo: torna il volume scelto", vol() == [str(int(v[0])+1)], (vol(), v))
    tasti(16, .4); p.kill(); p.wait(); p = avvia(); time.sleep(1.2); check("all'avvio con la levetta inserita: muto", vol() == ["0"], vol())
    tap(*SYS); tap(*bi(BOTTONE)); check("cambiando funzione con la levetta inserita: audio ridato, rotazione bloccata", wait(lambda: conf(17) == "1" and conf(8) == "1" and vol() != ["0"]), (conf(17), conf(8), vol()))
    tap(*bi(BOTTONE)); check("e al contrario", wait(lambda: conf(17) == "2" and conf(8) == "0" and vol() == ["0"]), (conf(17), conf(8), vol()))
    tasti(0, .4)
    # ---- meteo
    METEO = CA["meteo"]; tap(*HOME); time.sleep(.3); home0 = region(fb(), 0, 74, 1024, 36); shot("x04-home")
    def arg(): return (rd(RUN+"/meteo.arg") or "").split("\n")[:-1]
    tap(*METEO); time.sleep(.4); vuoto = fb(); shot("x05-meteo-vuoto"); check("senza citta' si chiede quale, con la tastiera", not arg() and region(vuoto, 0, 400, 1024, 300) != region(vuoto, 0, 0, 1024, 36))
    typ("nessuna"); tap(*KEY["\n"]); check("citta' chiesta al programma, passando dal PC", wait(lambda: arg() == ["http://127.0.0.1:3128|Nessuna"]), arg()); time.sleep(.8); shot("x06-non-trovata")
    tap(387, 740); time.sleep(.3); typ("roma"); tap(*KEY["\n"]); check("un'altra citta': la maiuscola e' automatica, salvata nei Documenti", wait(lambda: rd(DOC+"/meteo.txt") == "Roma" and arg()[-1].endswith("|Roma")), (rd(DOC+"/meteo.txt"), arg()))
    time.sleep(1); meteo = fb(); shot("x07-meteo")
    check("arrivano le previsioni", region(meteo, 0, 440, 1024, 240) != region(vuoto, 0, 440, 1024, 240))
    tap(565, 740); check("Aggiorna richiede di nuovo", wait(lambda: len(arg()) == 3), arg()); time.sleep(.8)
    tap(*HOME); time.sleep(.3); shot("x08-home-meteo"); check("la Home mostra citta' e gradi", region(fb(), 0, 74, 1024, 36) != home0)
    tap(*METEO); time.sleep(.8); check("riaprendo non si riscarica subito", len(arg()) == 3, arg())
    open(RUN+"/wifi.ok", "w").write(""); tap(565, 740); check("col Wi-Fi si va diretti", wait(lambda: len(arg()) == 4 and arg()[-1] == "-|Roma"), arg()); os.remove(RUN+"/wifi.ok"); time.sleep(.6)
    wr(RUN+"/sensori", "300 0 16000"); time.sleep(1.5); shot("x09-verticale"); wr(RUN+"/sensori", "300 -16000 0"); time.sleep(1.5); os.remove(RUN+"/sensori")
    # ---- la batteria letta da usb-guardia
    bcol = lambda: region(fb(), 924, 2, 96, 32); b0 = bcol(); wr(RUN+"/batteria", f"{3700+tick} 42 Discharging 3700000 -15\n"); check("batteria presa dal file di usb-guardia", wait(lambda: bcol() != b0, 18)); os.remove(RUN+"/batteria"); check("senza file si legge dal kernel", wait(lambda: bcol() == b0, 18))
    # ---- comodino
    bri = lambda: (rd(SYS_+"/backlight/backlight/brightness") or "0").split()[0]; tap(*HOME); tap(*OROL); time.sleep(.3); l0 = bri(); prima = region(fb(), 0, 600, 1024, 168); tap(512, 572); time.sleep(.4); shot("x10-comodino")
    nero = lambda: not any(region(fb(), 0, 0, 1024, 100)) and any(region(fb(), 300, 180, 424, 160)); check("Comodino: solo l'ora sul nero, con la luce al minimo", nero() and bri() == "1" and l0 != "1", (bri(), l0))
    wr(RUN+"/sensori", "300 -16000 0"); time.sleep(2.2); check("la luce automatica non la rialza", bri() == "1", bri()); os.remove(RUN+"/sensori"); tap(512, 740); time.sleep(.3)
    check("un tocco: di nuovo l'orologio, con la sua luce", not nero() and region(fb(), 0, 600, 1024, 168) == prima and int(bri()) > 1, bri()); tap(512, 572); time.sleep(.3); tasti(2, 1.9); check("i messaggi lo fanno uscire", not nero() and int(bri()) > 1, bri()); tasti(0); shot("x11-menu"); tasti(1); tasti(0)
    tap(*HOME); tap(*OROL); tap(512, 572); time.sleep(.3); tasti(1); tasti(0); time.sleep(.3); check("Home: si esce sulla Home", not nero() and int(bri()) > 1 and region(fb(), 0, 74, 1024, 36) != home0, bri())
    p.kill(); p.wait(); p = avvia(); time.sleep(1.2); tap(*METEO); check("dopo il riavvio la citta' c'e' e si riscarica", wait(lambda: len(arg()) == 5 and arg()[-1].endswith("|Roma")), arg())
    check("ancora attiva", p.poll() is None)
finally:
    p.poll() is None and p.kill()
print("ERRORI:", bad); sys.exit(bad != 0)
