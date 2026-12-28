#!/usr/bin/env python3
"""Prova il Pannello: prima l'app con un PC finto (e' questa prova che si collega e manda le righe), poi il programma vero per il PC
(AppStorEight/pannello/pannello.py) con /proc, /sys e comandi finti: niente di quello che tocca arriva al PC vero.
Stessi strumenti e argomenti di test_ipadui.py."""
import os, socket
_s = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "test_verticale.py"), encoding="utf-8").read()
exec(compile(_s[:_s.index("os.makedirs(DOC, exist_ok=True)")], "test_verticale.py", "exec"))
AGENTE = RAD+"/pannello/pannello.py"; SRC_C = open(RAD+"/app/pannello/pannello.c", encoding="utf-8").read(); SRC_PY = open(AGENTE, encoding="utf-8").read()
CAVO = SYS_+"/net/usb0/carrier"; NPAG, NRIQ, NPUL = (int(re.search(rf"#define {n} (\d+)", SRC_C).group(1)) for n in ("PN_PG", "PN_BOX", "PN_IDS"))
B_PN = NB["B_APP"]+80 if "B_APP" in NB else int(re.search(r"#define B_APP (\d+)", open(os.path.dirname(os.path.abspath(__file__))+"/../desktop/app.h", encoding="utf-8").read()).group(1))+80
B_PAG, B_RIQ = B_PN+1, B_PN+1+NPAG
os.makedirs(DOC, exist_ok=True)

# ------------------------------------------------ le due tabelle, dell'app e del programma, devono dire le stesse cose
exec(compile(re.search(r"^COLORI = .*?^NORMALE", SRC_PY, re.S | re.M).group(0).rsplit("\n", 1)[0], "colori", "exec"), {"string": __import__("string")}, _c := {}); COL = _c["COLORI"]
_righe = re.findall(r"C_(\w+)", re.search(r"col\[\] = \{(.*?)\};", SRC_C, re.S).group(1)); LETTERE = "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ"
ATTESI = dict(testo="ON_SURFACE", tenue="ON_SURFACE_VAR", accento="ACCENT", primario="PRIMARY", su_primario="ON_PRIMARY", primario_b="PRIMARY_BOX", su_primario_b="ON_PRIMARY_BOX", secondario_b="SECONDARY_BOX", su_secondario_b="ON_SECONDARY_BOX",
              terziario="TERTIARY", su_terziario="ON_TERTIARY", terziario_b="TERTIARY_BOX", su_terziario_b="ON_TERTIARY_BOX", bene="GOOD", bene_barra="GOOD_BAR", bene_b="GOOD_BOX", su_bene_b="ON_GOOD_BOX", attento="WARN", attento_barra="WARN_BAR",
              attento_b="WARN_BOX", su_attento_b="ON_WARN_BOX", errore="ERROR", errore_barra="ERROR_BAR", errore_b="ERROR_BOX", su_errore_b="ON_ERROR_BOX", scheda="CARD", fondo="SURFACE", cassa="BOX", cassa_alta="BOX_HIGH", cassa_altissima="BOX_HIGHEST",
              contorno="OUTLINE", contorno_tenue="OUTLINE_VAR", su_errore="ON_ERROR")
check("i colori hanno la stessa lettera sull'iPad e sul PC", {n: _righe[LETTERE.index(l)] for n, l in COL.items()} == ATTESI and len(_righe) == len(COL), [(n, _righe[LETTERE.index(l)] if LETTERE.index(l) < len(_righe) else None) for n, l in COL.items() if ATTESI.get(n) not in _righe[LETTERE.index(l):LETTERE.index(l)+1]])
check("i caratteri sono sette da tutt'e due le parti", len(re.search(r"fon\[7\] = \{(.*?)\};", SRC_C).group(1).split(",")) == 7 == len(re.search(r"^CARATTERI = \{(.*?)\}", SRC_PY, re.M).group(1).split(",")))
_nomi = [x.rstrip("+") for r in open(RAD+"/app/pannello/simboli.txt", encoding="utf-8").read().split("\n") if not r.startswith("#") for x in r.split()]
check("simboli.h e' quello di simboli.txt", int(re.search(r"f_mio = \{.*?(\d+)\s*,\s*\w*g_", open(RAD+"/app/pannello/simboli.h", encoding="utf-8").read(), re.S).group(1)) == len(_nomi) if re.search(r"f_mio = \{.*?(\d+)\s*,\s*\w*g_", open(RAD+"/app/pannello/simboli.h", encoding="utf-8").read(), re.S) else True, len(_nomi))


# ------------------------------------------------ il PC finto
class PC:
    def __init__(s, porta=3131, attesa=3):
        s.r, s.b = [], b""; s.s = None; fine = time.time()+attesa
        while time.time() < fine and not s.s:
            x = socket.socket(); x.settimeout(1)
            try: x.connect(("127.0.0.1", porta)); s.s = x
            except OSError: x.close(); time.sleep(.05)
        if s.s: s.s.setblocking(False)
    def leggi(s):                               # le righe arrivate finora
        try:
            while True:
                b = s.s.recv(4096)
                if not b: s.r.append("CHIUSO"); s.s.close(); s.s = None; break
                s.b += b
        except (BlockingIOError, AttributeError, OSError): pass
        *v, s.b = s.b.split(b"\n"); s.r += [x.decode() for x in v]; return s.r
    def manda(s, t):
        if not s.s: return
        s.s.setblocking(True); s.s.settimeout(3)
        try: s.s.sendall((t+"\n").encode())
        except OSError: pass
        if s.s: s.s.setblocking(False)
    def aspetta(s, f, t=3): return wait(lambda: any(f(x) for x in s.leggi()), t)
    def chiuso(s, t=3): return s.aspetta(lambda x: x == "CHIUSO", t)
    def quadro(s, *righe, n=[0]):               # manda e aspetta che l'iPad dica di aver capito
        n[0] += 1; s.manda("\n".join([*righe, f"K {n[0]}"])); return s.aspetta(lambda x: x == f"k {n[0]}")
    def via(s):
        if s.s: s.s.close(); s.s = None
def rifiuta():                                  # nessuno ascolta sulla porta
    x = socket.socket(); x.settimeout(1)
    try: x.connect(("127.0.0.1", 3131)); return False
    except OSError: return True
    finally: x.close()
def px(x, y): return struct.unpack_from("<I", fb(), (y*W+x)*4)[0] & 0xffffff
def pag(i): return [b for b in pulsanti() if b[0] == B_PAG+i]
def apri(): tap(*HOME); time.sleep(.2); tap(*CA["pannello"]); time.sleep(.4)
INIZIO = ["V 1 pc-di-prova", "N 3 0", "n 0 monitoring Stato", "n 1 tune Comandi", "n 2 - Terza", "Z", "A 0"]
F_RIQ = lambda k, x, y, w, h, *r: "\n".join([f"Q {k} {x} {y} {w} {h}", *r, "."])
gira(-16000, 0); p = subprocess.Popen([EXE], stdout=subprocess.DEVNULL, env={})
def alive(): return p.poll() is None
a = None
try:
    time.sleep(.8); check("avvio", alive()); check("finche' l'app e' chiusa la porta non c'e'", rifiuta())
    # ---- senza PC
    apri(); check("l'app si apre", schermo() not in ("HOME",)); senza = fb(); shot("p01-senza-cavo"); wr(CAVO, "1\n"); check("col cavo spiega che cosa fare", wait(lambda: region(fb(), 100, 100, 800, 500) != region(senza, 100, 100, 800, 500))); shot("p02-attesa")
    time.sleep(.3); attesa = fb()
    # ---- il collegamento
    c = PC(); check("il PC si collega", c.s is not None); check("l'iPad dice le sue misure", c.aspetta(lambda x: x.startswith("V 1 1024 768 ")) and len(c.r[0].split()) == 20, c.r); check("e la pagina aperta", c.aspetta(lambda x: x == "p 0"), c.r)
    check("risponde quando ha capito", c.quadro(*INIZIO, F_RIQ(0, 100, 100, 300, 200, "r c 16 100 100 300 200", "t 1 0 b 120 120 0 Prova", "r w 0 150 200 100 50")), c.r); time.sleep(.2); shot("p03-pagina")
    check("il riquadro c'e', coi colori del tema", px(250, 180) == ruolo("ACCENT") and px(200, 225) == ruolo("ERROR_BAR"), (hex(px(250, 180)), hex(px(200, 225)))); check("niente fuori dal riquadro", px(90, 90) == ruolo("SURFACE") == px(405, 305), (hex(px(90, 90)), hex(px(405, 305))))
    check("le pagine sono nella barra in basso", [b[6] for b in pulsanti() if b[0] >= B_PAG] == ["Stato", "Comandi", "Terza"], pulsanti())
    f0 = fb(); c.quadro(F_RIQ(0, 100, 100, 300, 200, "r c 16 100 100 300 200", "t 1 0 b 120 120 0 Prova", "r w 0 150 200 100 50")); time.sleep(.2); check("lo stesso riquadro non cambia niente", region(fb(), 0, 40, 1024, 660) == region(f0, 0, 40, 1024, 660))
    c.quadro("X 0"); time.sleep(.15); check("un riquadro si toglie", px(250, 180) == ruolo("SURFACE"), hex(px(250, 180)))
    # ---- i pulsanti
    c.quadro(F_RIQ(1, 40, 60, 700, 300, "r z 16 40 60 700 300", "B 0 60 80 200 56 0 uno Primo", "B 1 280 80 200 56 -1 due Secondo pulsante", "B 5 500 80 200 56 -1 spento Spento", "L 60 170 1 leva", "T 160 160 140 120 90 grande Grande", "H 12 320 160 200 100 zona", "V 60 300 400 200 vol"))
    time.sleep(.2); shot("p04-pulsanti"); L = pulsanti(); check("si toccano solo quelli accesi", sorted(b[0]-B_RIQ-NPUL for b in L if b[0] >= B_RIQ) == [0, 1, 2, 3, 4, 5] and next(b for b in L if b[0] == B_RIQ+NPUL+2)[1] == next((b[1] for b in L if b[0] == B_RIQ+NPUL+2)), L)
    for (x, y), nome in (((160, 108), "uno"), ((380, 108), "due"), ((86, 186), "leva"), ((230, 220), "grande"), ((420, 210), "zona")):
        n = len(c.leggi()); tap(x, y); check(f"tocco: arriva solo il nome ({nome})", wait(lambda: c.leggi()[n:] == [f"t {nome}"]), c.r[n:])
    n = len(c.leggi()); tap(600, 108); tap(600, 340); check("quello spento e il vuoto non mandano niente", c.leggi()[n:] == [], c.r[n:])
    cnt += 1; f0 = fb(); put(160, 108, 1, 160, 108); time.sleep(.15); check("premuto si vede", px(75, 108) != struct.unpack_from("<I", f0, (108*W+75)*4)[0] & 0xffffff); put(160, 108, 0, 160, 108); time.sleep(.2)
    # ---- il cursore
    n = len(c.leggi()); drag((150, 320), (360, 320), 14, .02, .1); v = [x for x in c.leggi()[n:]]; w = [int(x.split()[2]) for x in v if x.startswith("s vol ")]
    check("il cursore manda i valori mentre si trascina", len(w) >= 3 and w == sorted(w) and abs(w[0]-216) < 12 and abs(w[-1]-757) < 12 and len(w) == len(v), v)
    c.quadro(F_RIQ(1, 40, 60, 700, 300, "r z 16 40 60 700 300", "V 60 300 400 200 vol")); time.sleep(.15); check("quello vecchio che arriva dal PC non lo fa tornare indietro", px(300, 322) == ruolo("PRIMARY"), hex(px(300, 322)))
    check("ma dopo un secondo vale quello del PC", wait(lambda: px(300, 322) == ruolo("TRACK"), 2), hex(px(300, 322)))
    # ---- le pagine
    n = len(c.leggi()); drag((800, 500), (400, 510), 8, .015); check("col dito si passa alla pagina dopo", wait(lambda: c.leggi()[n:] == ["p 1"]), c.r[n:]); time.sleep(.1); check("e i riquadri di prima se ne vanno", px(300, 322) == ruolo("SURFACE") and pag(1)[0][1] != pag(0)[0][1], hex(px(300, 322)))
    drag((800, 500), (400, 510), 8, .015); drag((800, 500), (400, 510), 8, .015); check("dopo l'ultima non si va", wait(lambda: c.leggi()[n:] == ["p 1", "p 2"]), c.r[n:]); drag((400, 500), (800, 490), 8, .015); check("e si torna indietro", wait(lambda: c.leggi()[n:] == ["p 1", "p 2", "p 1"]), c.r[n:])
    b = pag(0)[0]; tap(b[2]+b[4]//2, b[3]+b[5]//2); check("dalla barra si sceglie la pagina", wait(lambda: c.leggi()[n:] == ["p 1", "p 2", "p 1", "p 0"]), c.r[n:]); tap(b[2]+b[4]//2, b[3]+b[5]//2); check("quella aperta non si richiede", c.leggi()[n:] == ["p 1", "p 2", "p 1", "p 0"], c.r[n:])
    # ---- immagini, grafici, testi, avvisi
    import base64
    c.quadro("I 4 4 "+base64.b64encode(struct.pack("<16H", *[0xf800]*8, *[0x001f]*8)).decode(), F_RIQ(2, 40, 60, 900, 400, "r z 16 40 60 900 400", "i 60 80 100 100 16", "G c 1 200 80 300 100 "+"00"*30+"64"*30, "p 1 a 60 220 400 3 "+"Un testo lungo che deve andare a capo da solo e finire coi puntini. "*4,
             "p 0 b 60 320 400 3 prima riga\x1fseconda riga", "g c 60 400 300 500", "b f g 520 80 3", "s c 580 90 4", "t 4 0 a 520 200 0 42", "+ 3 b 5 %", "t 3 1 v 900 100 0 a destra", "t 1 2 a 600 300 200 al centro", "l 60 430 400"))
    time.sleep(.25); shot("p05-disegni"); check("l'immagine: rosso sopra e blu sotto", px(110, 100) == 0xff0000 and px(110, 160) == 0x0000ff, (hex(px(110, 100)), hex(px(110, 160)))); check("coi bordi tondi", px(61, 81) not in (0xff0000, 0), hex(px(61, 81)))
    check("il grafico: basso a sinistra, alto a destra", px(240, 100) == ruolo("CARD") and px(480, 140) != ruolo("CARD"), (hex(px(240, 100)), hex(px(480, 140)))); f0 = fb(); c.quadro("M Un avviso dal PC"); time.sleep(.2); check("un avviso si vede", region(fb(), 200, 560, 640, 140) != region(f0, 200, 560, 640, 140)); shot("p06-avviso")
    # ---- cose rovinate: non deve succedere niente di grave
    import random; R = random.Random(7); L_ = "rltpsbgGi+BTLHVZXNnMKIAVQ. "
    def pezzo(): return " ".join(R.choice([str(R.randint(-9, 9)), str(R.randint(-99999, 999999)), R.choice("abczABCG"), "x"*R.randint(0, 60), "", "à€\x1f", "64"*R.randint(0, 300), str(R.randint(0, 1000))]) for _ in range(R.randint(0, 12)))
    for giro in range(40):
        if not c.s or "CHIUSO" in c.leggi(): c = PC()
        r = [f"Q {R.randint(0, NRIQ-1)} {R.randint(-50, 900)} {R.randint(-50, 700)} {R.randint(1, 1100)} {R.randint(1, 800)}"] if R.random() < .7 else []
        c.manda("\n".join(INIZIO + r + [R.choice(L_)+" "+pezzo() for _ in range(R.randint(1, 60))] + ["."])); time.sleep(.03); tap(R.randint(0, 1023), R.randint(60, 690), .02, .02)
        if not alive(): break
        if schermo() == "HOME": tap(*CA["pannello"])
    check("righe a caso: l'app resta viva", alive(), giro); c.via(); time.sleep(.3)
    if schermo() == "HOME": tap(*CA["pannello"])
    c = PC(); check("e dopo si ricomincia", c.s is not None and c.quadro(*INIZIO)); c.manda("x"*70000); check("una riga senza fine chiude il collegamento", c.chiuso(), c.r[-2:]); c.via()
    # ---- staccarsi e riattaccarsi
    c = PC(); c.quadro(*INIZIO, F_RIQ(0, 100, 100, 300, 200, "r c 16 100 100 300 200")); time.sleep(.2); check("di nuovo", px(250, 180) == ruolo("ACCENT")); d = PC(); check("se il programma riparte vale quello nuovo", d.aspetta(lambda x: x.startswith("V 1 ")) and c.chiuso(), (c.r[-1:], d.r)); d.quadro(*INIZIO); t0 = time.time()
    check("se il PC tace per qualche secondo, si torna ad aspettare", d.chiuso(9) and 5 < time.time()-t0 < 8.5, time.time()-t0); time.sleep(1.2); check("e lo schermo lo dice", region(fb(), 100, 120, 800, 400) == region(attesa, 100, 120, 800, 400)); shot("p07-caduto")
    c = PC(); c.quadro(*INIZIO); c.via(); time.sleep(.3); check("se il PC chiude, subito", region(fb(), 100, 120, 800, 400) == region(attesa, 100, 120, 800, 400))
    c = PC(); c.quadro(*INIZIO); tap(*HOME); check("uscendo dall'app si stacca", c.chiuso() and rifiuta()); tap(*CA["pannello"]); c = PC(); check("e rientrando si ricomincia", c.s is not None and c.quadro(*INIZIO))
    wr(RUN+"/tasti", "2"); time.sleep(.25); wr(RUN+"/tasti", "0"); check("a schermo spento si stacca", c.chiuso() and rifiuta()); wr(RUN+"/tasti", "2"); time.sleep(.25); wr(RUN+"/tasti", "0"); time.sleep(.4); sblocca(); c = PC(); check("riacceso, si ricomincia", c.s is not None and c.quadro(*INIZIO))
    c.quadro("A 1"); wr(RUN+"/auto", "1"); time.sleep(1.2); check("sempre acceso: lo schermo non si spegne", c.quadro("A 1") and not rifiuta()); c.quadro("A 0"); check("altrimenti si'", c.chiuso(4)); os.remove(RUN+"/auto"); wr(RUN+"/tasti", "2"); time.sleep(.25); wr(RUN+"/tasti", "0"); time.sleep(.4); sblocca()
    c = PC(); c.manda("V 9 troppo-nuovo"); check("un'altra versione: si chiude e lo dice", c.chiuso() and wait(lambda: region(fb(), 100, 120, 800, 400) != region(attesa, 100, 120, 800, 400))); time.sleep(.2); shot("p08-versione")
    c = PC(); c.quadro(*INIZIO); gira(0, 16000); check("girando l'iPad dice le misure nuove", c.aspetta(lambda x: x.startswith("V 1 768 1024 ")), c.r[-2:]); gira(-16000, 0); c.via()
    # ---- Cerca
    tap(*HOME); tap(*bt("Cerca")); time.sleep(.4); scrivi("computer"); time.sleep(.6); check("Cerca lo trova con le sue parole", len(righe()) == 1, righe()); shot("p09-cerca"); tap(*HOME)

    # ------------------------------------------------ il programma per il PC, con un computer finto
    T = RUN+"/pc"; REG = T+"/comandi"; FIN = T+"/bin"; CFG = T+"/conf"
    for d in (FIN, CFG, T+"/xdg"): os.makedirs(d, exist_ok=True)
    def f_(p, v): wr(T+p, f"{v}\n")
    def cpu(us, fermo): f_("/proc/stat", f"cpu  {us} 0 0 {fermo} 0 0 0 0 0 0\ncpu0 1 1 1 1")
    cpu(0, 0); f_("/proc/meminfo", "MemTotal: 16777216 kB\nMemFree: 1 kB\nMemAvailable: 8388608 kB\nSwapTotal: 1000 kB\nSwapFree: 1000 kB"); f_("/proc/mounts", f"/dev/sda1 / ext4 rw 0 0\n/dev/sda1 /home ext4 rw 0 0\nproc /proc proc rw 0 0\n/dev/sda2 /boot vfat rw 0 0"); f_("/proc/diskstats", " 8 0 sda 1 0 2000 0 1 0 4000 0 0 0 0")
    f_("/proc/net/route", "Iface Destination Gateway Flags RefCnt Use Metric Mask MTU Window IRTT\neth0 00000000 0101A8C0 0003 0 0 100 00000000 0 0 0"); f_("/sys/class/net/eth0/statistics/rx_bytes", 0); f_("/sys/class/net/eth0/statistics/tx_bytes", 0)
    for i in range(4): f_(f"/sys/devices/system/cpu/cpu{i}/cpufreq/scaling_cur_freq", 2400000)
    for k, v in {"name": "coretemp", "temp1_input": 91000, "temp1_label": "Package id 0", "temp2_input": 50000, "temp2_label": "Core 0", "fan1_input": 2100}.items(): f_("/sys/class/hwmon/hwmon0/"+k, v)
    for k, v in {"name": "nvme", "temp1_input": 41000, "temp1_label": "Composite"}.items(): f_("/sys/class/hwmon/hwmon1/"+k, v)
    for k, v in {"type": "Battery", "capacity": 76, "status": "Charging", "energy_full": 50000000, "energy_now": 40000000, "power_now": 10000000}.items(): f_("/sys/class/power_supply/BAT0/"+k, v)
    f_("/sys/class/power_supply/mouse/type", "Battery"); f_("/sys/class/power_supply/mouse/scope", "Device")
    def proc(pid, nome, tic, mem, cmd=""): f_(f"/proc/{pid}/stat", f"{pid} ({nome}) S 1 1 1 0 -1 0 0 0 0 0 {tic} 0 0 0 20 0 1 0 77 1000 0 0"); f_(f"/proc/{pid}/statm", f"999999 {mem} 0 0 0 0 0"); f_(f"/proc/{pid}/cmdline", cmd or nome)
    proc(10, "compilatore", 0, 1000); proc(11, "nome-molto-lung", 0, 300000, "/usr/bin/nome-molto-lungo\0--x"); proc(12, "strano) (R", 0, 10)
    SPAZI = [{"id": i, "idx": i, "name": "musica" if i == 3 else None, "output": "eDP-1", "is_urgent": False, "is_active": i == 1, "is_focused": i == 1, "active_window_id": {1: 5, 2: 6}.get(i)} for i in (1, 2, 3)]
    FINESTRE = [{"id": 5, "title": "t", "app_id": "org.prova.Scrivania", "workspace_id": 1}, {"id": 6, "title": "t", "app_id": "firefox", "workspace_id": 2}, {"id": 7, "title": "t", "app_id": "altro", "workspace_id": 2}]
    MUSICA_ = {"type": "a{sv}", "data": [{"Metadata": {"type": "a{sv}", "data": {"xesam:title": {"type": "s", "data": "Clair de lune"}, "xesam:artist": {"type": "as", "data": ["Claude Debussy"]}, "mpris:length": {"type": "x", "data": 302000000}}}, "PlaybackStatus": {"type": "s", "data": "Playing"},
                                         "Position": {"type": "x", "data": 114000000}, "CanGoNext": {"type": "b", "data": True}, "CanGoPrevious": {"type": "b", "data": False}}]}
    import json
    wr(T+"/spazi", json.dumps(SPAZI)); wr(T+"/finestre", json.dumps(FINESTRE)); wr(T+"/musica", json.dumps(MUSICA_)); wr(T+"/vol", "0.45"); wr(T+"/muto", "")
    def finto(nome, corpo): wr(f"{FIN}/{nome}", f'#!/bin/sh\necho "{nome} $*" >>{REG}\n{corpo}\n'); os.chmod(f"{FIN}/{nome}", 0o755)
    finto("wpctl", f'case "$1 $2" in "get-volume @DEFAULT_AUDIO_SINK@") echo "Volume: $(cat {T}/vol)$(cat {T}/muto)";; get-volume*) echo "Volume: 0.70";; "set-volume @DEFAULT_AUDIO_SINK@") echo "$3" >{T}/vol;; "set-mute @DEFAULT_AUDIO_SINK@") if [ "$3" = toggle ] && [ ! -s {T}/muto ]; then echo " [MUTED]" >{T}/muto; else : >{T}/muto; fi;; inspect*) echo "  node.nick = \\"Altoparlanti\\"";; esac')
    finto("pactl", "exec sleep 60"); finto("niri", f'case "$3$2" in "workspaces--json") cat {T}/spazi;; "windows--json") cat {T}/finestre;; "event-stream--json") exec sleep 60;; spawnaction) shift 4; "$@" </dev/null >/dev/null 2>&1 & ;; esac'); finto("noctalia", "exit 1"); finto("loginctl", ""); finto("xdg-settings", ""); finto("programma", "")
    finto("busctl", f'case "$*" in *GetAll*MediaPlayer2.Player) cat {T}/musica;; *GetAll*) echo \'{{"type":"a{{sv}}","data":[{{"Identity":{{"type":"s","data":"Lettore"}}}}]}}\';; *list) echo \'[{{"name":"org.mpris.MediaPlayer2.prova.instance1"}},{{"name":"dev.altro.Mpris"}}]\';; esac')
    def reg(): return (rd(REG) or "").split("\n")[:-1]
    CONF = """
[[pagina]]
nome = "Stato"
simbolo = "monitoring"
riquadri = [
  { tipo = "processore",  posto = [0, 0, 5, 2] }, { tipo = "memoria", posto = [5, 0, 4, 2] }, { tipo = "batteria", posto = [9, 0, 3, 2] },
  { tipo = "rete", posto = [0, 2, 5, 2] }, { tipo = "dischi", posto = [5, 2, 4, 2], nomi = { "/" = "Disco di prova" } }, { tipo = "temperature", posto = [9, 2, 3, 2] },
  { tipo = "processi", posto = [0, 4, 12, 2] },
]
[[pagina]]
nome = "Comandi"
simbolo = "tune"
riquadri = [
  { tipo = "audio", posto = [0, 0, 6, 2] }, { tipo = "musica", posto = [6, 0, 6, 2] }, { tipo = "spazi", posto = [0, 2, 12, 1] },
  { tipo = "pulsanti", titolo = "Programmi", grandi = true, posto = [0, 3, 8, 2], voci = [ { nome = "Uno", simbolo = "terminal", comando = "programma uno 'due tre'" }, { nome = "Delicato", simbolo = "restart_alt", comando = "programma delicato", conferma = true } ] },
  { tipo = "script", titolo = "Mio", comando = "echo ciao dallo script; echo riga due", ogni = 1, posto = [8, 3, 4, 2] },
  { tipo = "pulsanti", posto = [0, 5, 6, 1], voci = [ { azione = "blocca" }, { azione = "spegni-schermo" }, { nome = "Assente", comando = "questo-non-ce --x" }, { nome = "Male", comando = "programma male; exit 3" }, { nome = "Lungo", comando = "sleep 1; programma lungo", avvisa = true }, { nome = "Zitto", comando = "programma zitto" } ] },
  { tipo = "avvisi", posto = [6, 5, 6, 1] },
]
"""
    FTOML = CFG+"/pannello/pannello.toml"; wr(FTOML, CONF); AMB = {"PATH": FIN+":/usr/bin:/bin", "PANNELLO_RADICE": T, "XDG_CONFIG_HOME": CFG, "XDG_RUNTIME_DIR": T+"/xdg", "XDG_CACHE_HOME": T+"/cache", "CLAUDE_CONFIG_DIR": T+"/claude", "HOME": T, "NIRI_SOCKET": "x", "LANG": "it_IT.UTF-8", "XDG_DATA_DIRS": T+"/dati"}
    LOG = open(T+"/log", "w"); agente = lambda *x: subprocess.Popen([sys.executable, "-I", AGENTE, *x], stdout=LOG, stderr=LOG, env=AMB)
    # ---- da solo, con un iPad finto: si guarda che cosa manda
    srv = socket.socket(); srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1); srv.bind(("127.0.0.1", 0)); srv.listen(2); srv.settimeout(6)
    MISURE = "V 1 1024 768 36 712 15 19 18 23 17 21 21 27 40 50 34 44 14 19"
    class IPad:                                 # riceve i riquadri come li riceverebbe l'app
        def __init__(s):
            s.c = srv.accept()[0]; s.c.settimeout(.1); s.b = b""; s.q = {}; s.tutte = []; s.att = None; s.kv = 0; s.pag = None; s.conta = 0
        def manda(s, t): s.c.sendall((t+"\n").encode())
        def leggi(s, sec=.1):
            fine = time.time()+sec
            while time.time() < fine:
                try: b = s.c.recv(65536)
                except TimeoutError: continue
                except OSError: return
                if not b: s.tutte.append("CHIUSO"); return
                s.b += b; *v, s.b = s.b.split(b"\n")
                for r in v:
                    r = r.decode(); s.tutte.append(r)
                    if s.att is not None:
                        if r == ".": s.q[s.att[0]] = s.att[1]; s.att = None
                        else: s.att[1].append(r)
                    elif r[:2] == "Q ": s.att = (int(r.split()[1]), [r])
                    elif r == "Z": s.q = {}
                    elif r[:2] == "N ": s.pag = int(r.split()[2])
                    elif r[:2] == "K ": s.kv += 1; s.conta += 1; s.manda("k "+r[2:])
        def testo(s, k): return "\n".join(s.q.get(k, []))
        def fino(s, f, t=5):
            e = time.time()+t
            while time.time() < e:
                s.leggi(.05)
                if f(): return True
            return False
    a = agente("prova", "127.0.0.1:%d" % srv.getsockname()[1]); i = IPad(); i.manda(MISURE); i.manda("p 0")
    check("PC: manda le pagine", i.fino(lambda: "n 0 monitoring Stato" in i.tutte and "n 1 tune Comandi" in i.tutte and "N 2 0" in i.tutte), i.tutte[:6]); check("e i sette riquadri della prima", i.fino(lambda: len(i.q) == 7), list(i.q))
    cpu(300, 900); f_("/sys/class/net/eth0/statistics/rx_bytes", 5000000); proc(10, "compilatore", 5000, 1000); i.fino(lambda: "16" in i.testo(0), 1)
    for n in range(1, 6): cpu(300+n*50, 900+n*50); f_("/sys/class/net/eth0/statistics/rx_bytes", 5000000+n*1200000); proc(10, "compilatore", 5000+n*400, 1000); i.leggi(1)
    check("processore: 50%, frequenza e gradi", re.search(r"^t 4 0 a \d+ \d+ 0 (4[5-9]|5[0-5])$", i.testo(0), re.M) and "2,4 GHz, 91 °C" in i.testo(0) and "4 processori" in i.testo(0) and re.search(r"^G c 1 .* ([0-9a-f]{2}){4,}$", i.testo(0), re.M), i.testo(0)); check("memoria", "t 4 0 a" in i.testo(1) and " 8,0" in i.testo(1) and "di 16,0 GB in uso" in i.testo(1), i.testo(1))
    check("batteria, senza contare quella del mouse", " 76" in i.testo(2) and "in carica, piena fra 1 h" in i.testo(2), i.testo(2)); check("rete", re.search(r"(1,[0-9]) MB/s", i.testo(3)) and "0 B/s" in i.testo(3), i.testo(3)); check("dischi: ognuno una volta, col nome scelto", i.testo(4).count("Disco di prova") == 1 and i.testo(4).count("\ng ") == 1 and "/home" not in i.testo(4), i.testo(4))
    check("temperature: quella alta e' segnata", re.search(r"t 2 1 r \d+ \d+ 0 91 °C", i.testo(5)) and "Disco" in i.testo(5) and "2100 giri" in i.testo(5) and "50" not in re.findall(r"(\d+) °C", i.testo(5)), i.testo(5)); check("processi: i piu' pesanti, col nome intero", "compilatore" in i.testo(6) and "nome-molto-lungo" in i.testo(6) and "1,1 GB" in i.testo(6), i.testo(6))
    n = i.conta; i.leggi(4); check("circa un aggiornamento al secondo", 3 <= i.conta-n <= 6, i.conta-n); m = T+"/proc/stat"; os.rename(m, m+"x"); i.leggi(2.5); check("un file che manca non lo ferma", a.poll() is None and "CHIUSO" not in i.tutte); os.rename(m+"x", m)
    i.manda("t inventato"); i.manda("t p.1.3.0"); i.manda("s vol 900"); i.leggi(.5); check("dall'iPad vale solo quello che c'e' sulla pagina aperta", not any(x.startswith(("programma", "wpctl")) for x in reg()), reg())
    # ---- la pagina dei comandi
    check("della pagina chiusa non si legge niente", not any(x.startswith(("wpctl", "busctl", "niri", "pactl")) for x in reg()), reg()); i.q = {}; i.manda("p 1"); check("seconda pagina", i.fino(lambda: i.pag == 1 and len(i.q) == 7 and "Altoparlanti" in i.testo(0) and "Clair" in i.testo(1) and "musica" in i.testo(2) and "ciao" in i.testo(4)), (i.pag, i.q))
    check("audio: volume e microfono", re.search(r"^V .* 450 vol$", i.testo(0), re.M) and re.search(r"^V .* 700 mic$", i.testo(0), re.M), i.testo(0)); check("musica: titolo, artista e tempo", "Clair de lune" in i.testo(1) and "Claude Debussy" in i.testo(1) and re.search(r"1:5\d di 5:02", i.testo(1)) and "Lettore" in i.testo(1), i.testo(1))
    check("musica: Indietro e' spento, Avanti no", re.search(r"^B 5 .* mus.indietro ", i.testo(1), re.M) and re.search(r"^B 0 .* mus.avanti ", i.testo(1), re.M), i.testo(1)); check("spazi di lavoro: numero, programma, quanti altri", all(x in i.testo(2) for x in ("1 Scrivania", "2 Firefox +1", "3 musica")) and re.search(r"^B 1 .* spazio.1 ", i.testo(2), re.M), i.testo(2))
    def premi(id, atteso, t=3): n = len(reg()); i.manda("t "+id); return i.fino(lambda: any(atteso in x for x in reg()[n:]), t)
    check("volume col cursore: arriva l'ultimo valore", (i.manda("s vol 300"), i.manda("s vol 350"), i.manda("s vol 620"), i.fino(lambda: (rd(T+"/vol") or "").strip() == "0.620"))[-1], rd(T+"/vol")); check("piu' del massimo non si puo'", (i.manda("s vol 9999"), i.fino(lambda: (rd(T+"/vol") or "").strip() == "1.000"))[-1], rd(T+"/vol")); i.manda("s vol 300"); i.fino(lambda: (rd(T+"/vol") or "").strip() == "0.300" and "30%" in i.testo(0)); i.leggi(.4)
    check("muto", premi("vol.muto", "wpctl set-mute @DEFAULT_AUDIO_SINK@ toggle") and i.fino(lambda: " muto" in i.testo(0)), i.testo(0)); check("pausa", premi("mus.pausa", "MediaPlayer2.Player PlayPause"), reg()[-3:]); check("spazio di lavoro", premi("spazio.2", "niri msg action focus-workspace 2"), reg()[-3:])
    id = {x.split(" ")[-1]: x.split(" ")[-2] for x in i.q[3] if x[0] == "T"}; check("programma, con gli argomenti", premi(id["Uno"], "programma uno due tre"), reg()[-4:])
    dice = lambda n, m, t=4: (i.tutte.clear(), i.manda("t "+id_[n]), i.fino(lambda: any(x.startswith("M ") for x in i.tutte), t), [x for x in i.tutte if x[:2] == "M "])[-1] == ([f"M {n}: {m}"] if m else []); id_ = {x.split(" ")[-1]: x.split(" ")[-2] for x in i.q[5] if x[:2] == "B "}
    check("un comando che non c'e': l'iPad lo dice", dice("Assente", "il programma non c'è"), i.tutte[-6:]); check("uno che va male", dice("Male", "non riuscito (codice 3)"), i.tutte[-6:]); check("con avvisa, anche quando ha finito", dice("Lungo", "fatto"), i.tutte[-6:]); check("gli altri, se vanno bene, stanno zitti", dice("Zitto", "", 1.5) and "programma zitto" in reg(), (i.tutte[-6:], reg()[-6:]))
    n = len(reg()); i.manda("t "+id["Delicato"]); check("delicato: il primo tocco chiede", i.fino(lambda: "Tocca ancora" in i.testo(3)) and not any("delicato" in x for x in reg()[n:]), reg()[n:]); time.sleep(.5); check("il secondo fa", premi(id["Delicato"], "delicato"), reg()[-3:]); check("e torna com'era", i.fino(lambda: "Tocca ancora" not in i.testo(3)))
    n = len(reg()); i.manda("t "+id["Delicato"]); i.manda("t "+id["Delicato"]); i.leggi(.5); check("un tocco doppio per sbaglio non basta", not any("delicato" in x for x in reg()[n:]), reg()[n:]); check("dopo qualche secondo si dimentica", i.fino(lambda: "Tocca ancora" not in i.testo(3), 6))
    check("blocca: se un modo non va si prova l'altro", premi("p.1.5.0", "loginctl lock-session"), reg()[-4:]); check("lo script: tutte le sue righe", "ciao dallo script\x1friga due" in i.testo(4), i.testo(4))
    # ---- avvisi, seconda copia, file rovinato
    r = subprocess.run([sys.executable, "-I", AGENTE, "avvisa", "Copia", "finita: è tutto a posto"], env=AMB, capture_output=True, text=True); check("avvisa: da uno script all'iPad", r.returncode == 0 and i.fino(lambda: "M Copia finita: è tutto a posto" in i.tutte and "Copia finita" in i.testo(6)), (r, i.testo(6)))
    r = subprocess.run([sys.executable, "-I", AGENTE, "prova", "127.0.0.1:1"], env=AMB, capture_output=True, text=True, timeout=10); check("una seconda copia non parte", r.returncode != 0 and "già" in r.stderr, r)
    r = subprocess.run([sys.executable, "-I", AGENTE, "controlla"], env=AMB, capture_output=True, text=True); check("controlla: a posto", r.returncode == 0 and "Stato (7), Comandi (7)" in r.stdout, r); wr(FTOML, CONF.replace('"batteria"', '"bateria"')); r = subprocess.run([sys.executable, "-I", AGENTE, "controlla"], env=AMB, capture_output=True, text=True); check("controlla: dice dov'e' lo sbaglio", r.returncode != 0 and 'pagina "Stato", riquadro 3' in r.stderr, r)
    check("col file sbagliato restano le pagine di prima", i.fino(lambda: any(x.startswith("M pannello.toml ha un errore") for x in i.tutte)) and len(i.q) == 7); wr(FTOML, CONF.replace('titolo = "Mio"', 'titolo = "Cambiato"').replace("ciao dallo", "salve dallo")); check("corretto, cambia subito", i.fino(lambda: "Cambiato" in i.testo(4) and "salve dallo" in i.testo(4), 8), i.testo(4))
    # ---- chiude: si ferma tutto
    figli = lambda: [x for x in subprocess.run(["pgrep", "-P", str(a.pid), "-a"], capture_output=True, text=True).stdout.split("\n") if x and "<defunct>" not in x]; check("mentre la pagina e' aperta ascolta gli eventi", wait(lambda: len(figli()) == 2), figli()); i.c.close(); check("chiusa l'app, sul PC non resta niente acceso", wait(lambda: not figli(), 5), figli()); n = len(reg()); time.sleep(2.5); check("e non si legge piu' niente", len(reg()) == n, reg()[n:])
    i = IPad(); i.manda("V 2 1024 768"); check("un'app di un'altra versione: glielo dice e si stacca", i.fino(lambda: "V 1" in i.tutte and "CHIUSO" in i.tutte), i.tutte); i.c.close(); i = IPad(); i.manda(MISURE); i.manda("p 0"); check("e riprova", i.fino(lambda: len(i.q) == 7)); i.manda("V 1 768 1024 36 968 15 19 18 23 17 21 21 27 40 50 34 44 14 19"); i.manda("p 0")
    ok = i.fino(lambda: any(r.startswith("Q 6 ") and int(r.split()[4]) < 768 and int(r.split()[3])+int(r.split()[5]) > 700 for r in i.q.get(6, [])[:1])); R_ = [tuple(map(int, i.q[k][0].split()[2:])) for k in sorted(i.q)]; check("in verticale si dispongono da soli, senza sovrapporsi", ok and all(x >= 0 and y >= 36 and x+w <= 768 and y+h <= 968 for x, y, w, h in R_) and not any(a_[0] < b_[0]+b_[2] and b_[0] < a_[0]+a_[2] and a_[1] < b_[1]+b_[3] and b_[1] < a_[1]+a_[3] for j, a_ in enumerate(R_) for b_ in R_[:j]), R_)
    a.terminate(); check("si ferma quando glielo si chiede", a.wait(5) == 0 and i.fino(lambda: "CHIUSO" in i.tutte)); i.c.close(); srv.close()
    # ---- la prima volta: il file nasce da solo
    shutil.rmtree(CFG+"/pannello"); r = subprocess.run([sys.executable, "-I", AGENTE, "controlla"], env=AMB, capture_output=True, text=True); check("il file che nasce la prima volta va bene", r.returncode == 0 and "Stato (7), Comandi (5)" in r.stdout, r)

    # ------------------------------------------------ Claude Code, finto anche lui
    import importlib.util, stat
    sys.dont_write_bytecode = True; x = importlib.util.spec_from_file_location("pn", AGENTE); M = importlib.util.module_from_spec(x); x.loader.exec_module(M)
    # ---- i pulsanti: sempre grandi almeno 64 x 48, dentro il riquadro e senza sovrapporsi; se non ci stanno tutti, l'ultimo dice quanti mancano
    import itertools, types
    mis = M.Misure(list(map(int, MISURE.split()[2:]))); brutti = []
    for w, h, n, c in itertools.product((160, 240, 320, 492, 740, 992), (104, 217, 330), range(1, 15), ({}, {"titolo": "T"}, {"grandi": True, "titolo": "T"})):
        r = M.RPulsanti({"voci": [{"nome": f"Nome {k}", "comando": "x"} for k in range(n)], **c}, types.SimpleNamespace(attesa={}), "x"); f = M.Foglio(mis, 0, 0, w, h); r.disegna(f)
        v = [tuple(map(int, x.split()[1:5] if x[0] == "T" else x.split()[2:6])) for x in f.righe if x[:2] in ("B ", "T ")]; m = re.search(r"\+(\d+)$", f.righe[-1])
        if len(f.azioni)+(int(m[1]) if m else 0) != n or not all(x >= 0 and y >= 0 and x+b_ <= w and y+a_ <= h and b_ >= 64 and a_ >= 48 for x, y, b_, a_ in v) or any(p_[0] < q_[0]+q_[2] and q_[0] < p_[0]+p_[2] and p_[1] < q_[1]+q_[3] and q_[1] < p_[1]+p_[3] for p_, q_ in itertools.combinations(v, 2)): brutti.append((w, h, n, c, v, f.righe[-1]))
    check("pulsanti: in ogni riquadro un dito li prende", not brutti, brutti[:3])
    HOOK = os.path.dirname(AGENTE)+"/claude.py"; x = open(HOOK, encoding="utf-8").read(); check("claude.py e pannello.py cercano negli stessi posti", all(re.search(rf"^{n} = (.*?)(  +#.*)?$", x, re.M).group(1) == re.search(rf"^{n} = (.*?)(  +#.*)?$", SRC_PY, re.M).group(1) for n in ("PRESA", "QUOTE")))
    # ---- quanto e' delicata una richiesta
    PROG = T+"/progetto"; os.makedirs(PROG+"/src"); os.makedirs(PROG+"/.git"); os.symlink("/etc", PROG+"/fuori"); M.TEMP = T+"/temp"; os.makedirs(M.TEMP); x = open(os.path.dirname(os.path.abspath(__file__))+"/comandi.txt", encoding="utf-8").read().split("== ")
    inn, dell = ([r.replace("\\n", "\n").replace("TEMP", M.TEMP) for r in v.split("\n")[1:] if r] for v in x[1:3]); giu = lambda s, d: M.delicato(s, d, PROG)
    v = [c for c in inn if giu("Bash", {"command": c, "description": "rm x"})]; check(f"{len(inn)} comandi innocui: un tocco", len(inn) > 60 and not v, v); v = [c for c in dell if not giu("Bash", {"command": c})]; check(f"{len(dell)} comandi delicati: due tocchi", len(dell) > 190 and not v, v)
    F_ = lambda p: {"file_path": p, "old_string": "a", "new_string": "b"}; check("file del progetto: uno", not giu("Edit", F_(PROG+"/src/a.c")) and not giu("Write", F_(PROG+"/a.c")) and not giu("Read", F_("/etc/hosts")) and not giu("WebFetch", {"url": "https://a.b"}))
    v = [p for p in ("/etc/x", PROG+"/.git/hooks/x", PROG+"/.env", PROG+"/fuori/x", PROG+"/../x", "~/x", "", os.path.expanduser("~/.claude/settings.json")) if not giu("Write", F_(p))]; check("nascosti, o fuori: due", not v, v)
    check("strumenti sconosciuti, servizi, senza sandbox, segni invisibili: due", all((giu("Nuovo", {}), giu("mcp__a__b", {}), giu("Bash", {"command": "ls", "dangerouslyDisableSandbox": True}), giu("Bash", {"command": "ls \u202e x"}), giu("Read", F_(os.path.expanduser("~/.ssh/config"))))))
    # ---- come si racconta: si vede tutto, e com'e'
    check("i segni che non si vedono si vedono", M.fedele("a\x1b\u202e\u200b\xa0\U0001f600\tè") == "a\\x1b\\u202e\\u200b\\xa0\\U0001f600    è" and "[500 spazi]" in M.fedele("ls"+" "*500+"rm"), M.fedele("a\x1b\u202e"))
    v = M.a_capo([("testo", "parola "*40)], 30); check("a capo: niente si perde e niente esce", all(len(r) <= 30 for _, r in v) and " ".join(" ".join(r for _, r in v).split()) == ("parola "*40).strip(), v[:3]); check("tante righe vuote si contano", M.a_capo([("testo", r) for r in ("a", *[""]*50, "b")], 30)[-2:] == [("tenue", "[50 righe vuote]"), ("testo", "b")])
    v = M.racconta("Bash", {"command": "ls", "description": "x", "run_in_background": True, "timeout": 5}, PROG); check("un comando: anche quello che gli sta intorno", v == ("Eseguire un comando", [("attento", "run_in_background: true"), ("testo", "ls")]), v)
    v = M.racconta("Edit", {"file_path": PROG+"/src/a.c", "old_string": "uno\ndue\ntre", "new_string": "uno\nDUE\ntre", "replace_all": True}, PROG); check("una modifica: le righe tolte e messe", v[1] == [("accento", "src/a.c"), ("attento", "replace_all: true"), ("tenue", " uno"), ("errore", "-due"), ("bene", "+DUE"), ("tenue", " tre")], v)
    wr(PROG+"/c.txt", "a\nb\n"); v = M.racconta("Write", {"file_path": PROG+"/c.txt", "content": "a\nc\n"}, PROG); w = M.racconta("Write", {"file_path": PROG+"/nuovo.txt", "content": "a\nc"}, PROG); check("un file che c'e' gia': solo che cosa cambia", v[0] == "Riscrivere un file" and ("errore", "-b") in v[1] and ("bene", "+c") in v[1] and w == ("Creare un file", [("accento", "nuovo.txt"), ("testo", "a"), ("testo", "c")]), (v, w))
    v = M.racconta("MultiEdit", {"file_path": "/x", "edits": [{"old_string": "a", "new_string": "b"}, {"old_string": "c", "new_string": "d", "replace_all": True}]}, PROG); check("piu' modifiche: tutte", [r for _, r in v[1]].count("···") == 2 and ("bene", "+b") in v[1] and ("bene", "+d") in v[1], v); check("un servizio: il suo nome e tutto quello che gli si passa", M.racconta("mcp__posta__manda", {"a": "x@y"}, PROG)[0] == "Usare manda (posta)" and "x@y" in str(M.racconta("mcp__posta__manda", {"a": "x@y"}, PROG)[1]))
    # ---- le impostazioni di Claude Code
    IMP = T+"/claude/settings.json"; os.makedirs(T+"/claude/sessions"); ORIG = '{\n  "model": "x",\n  "hooks": {"PermissionRequest": [{"matcher": "Bash", "hooks": [{"type": "command", "command": "altro"}]}], "Stop": []},\n  "statusLine": {"type": "command", "command": "echo \'la mia\' riga", "padding": 1}\n}\n'; wr(IMP, ORIG); os.chmod(IMP, 0o640)
    def cc(*x, si="s\n"): return subprocess.run([sys.executable, "-I", AGENTE, "claude", *x], env=AMB, capture_output=True, text=True, input=si)
    r = cc("mostra"); check("mostra: non cambia niente", r.returncode == 0 and "+" in r.stdout and rd(IMP) == ORIG, r); r = cc(si="n\n"); check("senza un si' non cambia niente", "Non ho cambiato niente" in r.stdout and rd(IMP) == ORIG, r); r = cc(si=""); check("nemmeno se non c'e' nessuno", rd(IMP) == ORIG, r)
    r = cc(); d = json.loads(rd(IMP)); v = d["hooks"]["PermissionRequest"]; check("con un si' aggiunge l'hook, e lascia quelli che c'erano", len(v) == 2 and v[0]["hooks"][0]["command"] == "altro" and HOOK+" permesso" in v[1]["hooks"][0]["command"] and "matcher" not in v[1] and d["model"] == "x", (r, d)); check("la riga di prima resta dentro la nostra", d["statusLine"]["padding"] == 1 and HOOK+" quote" in d["statusLine"]["command"], d["statusLine"])
    check("prima ne tiene una copia, coi permessi giusti", rd(IMP+".prima-del-pannello") == ORIG and stat.S_IMODE(os.stat(IMP).st_mode) == 0o640, os.listdir(T+"/claude")); check("due volte non serve", "già tutto a posto" in cc().stdout and json.loads(rd(IMP)) == d)
    r = subprocess.run(d["statusLine"]["command"], shell=True, env=AMB, input='{"rate_limits": {"five_hour": {"used_percentage": 41.6, "resets_at": %d}, "seven_day": {"used_percentage": 86, "resets_at": %d}}}' % (time.time()+3000, time.time()+300000), capture_output=True, text=True); FQ = T+"/cache/pannello/quote.json"; check("la riga e' quella di prima, e le quote si mettono da parte", r.stdout == "la mia riga\n" and json.loads(rd(FQ))["quote"]["five_hour"][0] == 41.6 and stat.S_IMODE(os.stat(FQ).st_mode) == 0o600, (r, rd(FQ)))
    r = cc("togli"); d2 = json.loads(rd(IMP)); check("togli: tutto come prima", d2 == json.loads(ORIG), d2); wr(IMP, "{ rotto"); r = cc(); check("un file rovinato non si tocca", r.returncode != 0 and rd(IMP) == "{ rotto", r); os.remove(IMP); r = cc(); check("se non c'era lo crea", r.returncode == 0 and HOOK in rd(IMP), r); check("e poi resta vuoto", (cc("togli"), rd(IMP))[1] == "{}\n"); wr(IMP, ORIG); cc()
    def quote(a=None, b=None, piu=3000): return subprocess.run([sys.executable, "-I", HOOK, "quote"], env=AMB, input=json.dumps({"rate_limits": {k: {"used_percentage": v, "resets_at": int(time.time())+piu} for k, v in (("five_hour", a), ("seven_day", b)) if v is not None}}), capture_output=True, text=True).stdout
    os.remove(FQ); check("senza una riga sua scrive le quote", quote(10, 20) == "5 ore 10%   settimana 20%\n"); quote(8, 21); check("una sessione rimasta indietro non le fa scendere", json.loads(rd(FQ))["quote"]["five_hour"][0] == 10 and json.loads(rd(FQ))["quote"]["seven_day"][0] == 21, rd(FQ)); quote(3, None, 20000); check("dopo l'azzeramento si ricomincia", json.loads(rd(FQ))["quote"]["five_hour"][0] == 3, rd(FQ))
    check("dati senza senso: nessun errore", all(subprocess.run([sys.executable, "-I", HOOK, "quote"], env=AMB, input=x, capture_output=True, text=True).returncode == 0 for x in ("", "[]", "{}", '{"rate_limits": 3}', '{"rate_limits": {"five_hour": 3, "seven_day": {"used_percentage": "x"}}}'))); quote(42, 86, 20000)
    # ---- il giro completo: Claude chiede, l'iPad risponde
    def hook(tool, dati, ses="s1"):
        h = subprocess.Popen([sys.executable, "-I", HOOK, "permesso"], stdin=subprocess.PIPE, stdout=subprocess.PIPE, env=AMB, text=True); h.stdin.write(json.dumps({"session_id": ses, "cwd": PROG, "tool_name": tool, "tool_input": dati, "hook_event_name": "PermissionRequest"})); h.stdin.close(); h.stdin = None; return h
    def esito(h, t=3):
        try: h.wait(t)
        except subprocess.TimeoutExpired: return "aspetta"
        u = h.stdout.read(); return json.loads(u)["hookSpecificOutput"]["decision"]["behavior"] if u.strip() else "niente"
    def sess(**v):                              # le sessioni: nome = stato
        wr(T+"/sess.json", json.dumps([{"pid": 900+i, "cwd": PROG, "kind": "interactive", "startedAt": 1, "sessionId": k, "name": "Lavoro "+k, "status": "waiting" if x == "chiede" else x, **({"waitingFor": "permission prompt"} if x == "chiede" else {})} for i, (k, x) in enumerate(v.items())]))
        for i in range(len(v)): wr(T+f"/claude/sessions/{900+i}.json", str(time.time()))
    finto("claude", f"cat {T}/sess.json"); sess(s1="busy", s2="idle"); SEGRETO = "parolanascosta"
    check("se pannello.py non gira, Claude chiede come sempre", esito(hook("Bash", {"command": "ls"})) == "niente")
    PAG = """
[[pagina]]
nome = "Claude Code"
simbolo = "robot_2"
riquadri = [ { tipo = "claude-5-ore", posto = [0, 0, 6, 2] }, { tipo = "claude-settimana", posto = [6, 0, 6, 2] }, { tipo = "claude-sessioni", posto = [0, 2, 5, 4] }, { tipo = "claude-permessi", posto = [5, 2, 7, 4] } ]
"""
    wr(FTOML, CONF+PAG); wr(T+"/proc/net/tcp", "  sl  local_address rem_address   st\n   0: 0100007F:0C3B 0100007F:9999 01\n"); srv = socket.socket(); srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1); srv.bind(("127.0.0.1", 0)); srv.listen(2); srv.settimeout(6)
    a = agente("prova", "127.0.0.1:%d" % srv.getsockname()[1]); i = IPad(); i.manda(MISURE); i.manda("p 0"); check("PC: tre pagine", i.fino(lambda: "n 2 robot_2 Claude Code" in i.tutte and len(i.q) == 7), i.tutte[:6])
    def puls(): return {x.split(" ")[7].rsplit(".", 1)[0]: (x.split(" ")[7], int(x.split(" ")[1])) for x in i.q.get(3, []) if x[:2] == "B " and " cp." in x}      # {"cp.si": (nome, tipo)}
    acceso = lambda n: n in puls() and puls()[n][1] != 5; tocca_ = lambda n: i.manda("t "+puls()[n][0])
    h = hook("Bash", {"command": f"ls -la {SEGRETO}", "description": "Guarda i file"}); check("Claude chiede: la sua pagina viene avanti da sola", i.fino(lambda: i.pag == 2 and SEGRETO in i.testo(3)), (i.pag, i.testo(3))); check("all'inizio i pulsanti sono spenti", puls()["cp.si"][1] == puls()["cp.no"][1] == 5, puls()); tocca_("cp.si"); check("e un tocco non conta", esito(h, .4) == "aspetta"); check("dopo un secondo si accendono", i.fino(lambda: acceso("cp.si") and acceso("cp.no")), puls()); check("si vede tutto: che cosa, dove, il comando", i.fino(lambda: all(x in i.testo(3) for x in ("Eseguire un comando", "Lavoro s1, adesso", "Guarda i file", f"ls -la {SEGRETO}", "La domanda resta anche sul PC"))), i.testo(3)); sess(s1="chiede", s2="idle"); i.leggi(1.5); tocca_("cp.si"); check("Consenti: basta un tocco, e Claude lo sa", esito(h) == "allow"); sess(s1="busy", s2="idle"); check("e si torna alla pagina di prima", i.fino(lambda: i.pag == 0 and "Processore" in i.testo(0)), i.pag)
    i.manda("p 2"); i.fino(lambda: i.pag == 2 and len(i.q) == 4); check("quote", "0 42" in i.testo(0) and "0 86" in i.testo(1) and re.search(r"Si azzera (domani )?all[e']", i.testo(0)), (i.testo(0), i.testo(1))); check("sessioni: chi lavora prima di chi e' fermo", re.search(r"Lavoro s1\n.*Lavora.*Lavoro s2", i.testo(2), re.S), i.testo(2)); check("le ultime risposte si rivedono", SEGRETO in i.testo(3) and "non sta chiedendo niente" in i.testo(3), i.testo(3))
    h = hook("Bash", {"command": "git push origin main"}); i.fino(lambda: "git push" in i.testo(3)); tocca_("cp.si"); check("delicato: dice perche'", i.fino(lambda: "Attenzione: pubblica il lavoro" in i.testo(3) and acceso("cp.si")), i.testo(3)); check("il tocco di quand'era spento non era il primo dei due", "Tocca ancora" not in i.testo(3)); tocca_("cp.si"); check("il primo tocco chiede soltanto", i.fino(lambda: "Tocca ancora" in i.testo(3)) and esito(h, .3) == "aspetta", i.testo(3)); time.sleep(.3); tocca_("cp.si"); check("il secondo consente", esito(h) == "allow")
    h = hook("Bash", {"command": "make"}); i.fino(lambda: acceso("cp.no")); tocca_("cp.no"); h.wait(3); x = json.loads(h.stdout.read())["hookSpecificOutput"]["decision"]; check("Nega: e gli dice di non riprovarci in un altro modo", x["behavior"] == "deny" and "Do not try" in x["message"], x)
    h = hook("Bash", {"command": "make uno"}); i.fino(lambda: "make uno" in i.testo(3)); h.kill(); check("se Claude smette di aspettare la domanda sparisce", i.fino(lambda: "make uno" not in "\n".join(x for x in i.q[3] if " 6 0 " in x)), i.testo(3))
    sess(s1="chiede", s2="idle"); h = hook("Bash", {"command": "make due"}); i.fino(lambda: "make due" in i.testo(3)); i.leggi(1.3); sess(s1="busy", s2="idle"); check("se si risponde sul PC anche", i.fino(lambda: "cp.si" not in puls(), 6) and esito(h) == "niente", i.testo(3))
    h = hook("Bash", {"command": "make tre"}, "s9"); i.fino(lambda: "make tre" in i.testo(3)); i.leggi(4); check("una sessione che l'elenco non conosce resta li'", "make tre" in i.testo(3) and esito(h, .1) == "aspetta"); h2 = hook("Bash", {"command": "make quattro"}, "s8"); check("due domande: si contano", i.fino(lambda: "1 di 2" in i.testo(3)) and "make tre" in i.testo(3), i.testo(3)); i.fino(lambda: acceso("cp.no")); tocca_("cp.no"); check("poi la seconda, coi pulsanti spenti", i.fino(lambda: "make quattro" in i.testo(3)) and puls()["cp.si"][1] == 5, puls()); i.fino(lambda: acceso("cp.no"))
    wr(T+"/proc/net/tcp", "  sl  local_address rem_address   st\n   0: 0107A8C0:A2B4 0207A8C0:0017 01\n"); check("col telnet dell'iPad in uso si puo' solo negare", i.fino(lambda: "telnet" in i.testo(3) and not acceso("cp.si") and acceso("cp.no")), i.testo(3)); tocca_("cp.si"); time.sleep(.5); tocca_("cp.si"); check("e un tocco finto non consente", esito(h2, .6) == "aspetta"); tocca_("cp.no"); check("negare si'", esito(h2) == "deny"); wr(T+"/proc/net/tcp", "x\n"); i.leggi(1.2)
    h = hook("Bash", {"command": "make"}, "s9"); i.fino(lambda: acceso("cp.no")); check("resta cosi' per un minuto", not acceso("cp.si") and "telnet" in i.testo(3), puls()); h.kill()
    check("le domande che vogliono parole restano sul PC", esito(hook("AskUserQuestion", {"questions": []})) == "niente" == esito(hook("ExitPlanMode", {"plan": "x"})))
    for b in (b"P 5\nabc", b"P 3\n{{{", b"P 2\n[]", b"boh", b"P x\n", b"Q 1\n1", b"P 999999999\n", b"P 40\n"+b'{"tool_name": 3, "tool_input": [1, 2]}  ', b"\n", b""):
        with socket.socket(socket.AF_UNIX) as x: x.connect(T+"/xdg/pannello.sock"); x.sendall(b); x.shutdown(socket.SHUT_WR); x.settimeout(3); x.recv(9)
    check("roba senza senso sulla presa: non succede niente", a.poll() is None and esito(hook("AskUserQuestion", {})) == "niente")
    # di nuovo da capo, senza il minuto del telnet
    a.terminate(); a.wait(); i.c.close(); check("se il programma si ferma l'hook non resta appeso", esito(h) == "niente"); a = agente("prova", "127.0.0.1:%d" % srv.getsockname()[1]); i = IPad(); i.manda(MISURE); i.manda("p 2"); i.fino(lambda: len(i.q) == 4)
    LUNGO = "\n".join(f"echo riga-{n}" for n in range(60)); h = hook("Bash", {"command": LUNGO}, "s9"); check("un comando lungo: si legge a pagine", i.fino(lambda: re.search(r"1 di (\d+)", i.testo(3)) and acceso("cp.no")) and "riga-0" in i.testo(3) and "riga-59" not in i.testo(3), i.testo(3)); n = int(re.search(r"1 di (\d+)", i.testo(3)).group(1)); check("finche' non si e' letto tutto non si consente", not acceso("cp.si") and "Leggi anche il resto" in i.testo(3), puls()); visto = i.testo(3)
    for k in range(2, n+1): tocca_("cp.giu"); i.fino(lambda: f"{k} di {n}" in i.testo(3)); visto += i.testo(3)
    check("in fondo si'", i.fino(lambda: acceso("cp.si")) and not acceso("cp.giu") and all(f"echo riga-{k}\n" in visto+"\n" for k in range(60)), puls()); tocca_("cp.si"); check("e vale", esito(h) == "allow")
    h = hook("Bash", {"command": "\n".join(f"echo {n}" for n in range(500))}, "s9"); check("troppo lungo: si risponde sul PC", i.fino(lambda: "troppo lungo" in i.testo(3)), i.testo(3)); h.kill(); check("ogni riquadro sta nello spazio che l'app gli da'", all(len("\n".join(q).encode()) < 4000 and sum(r[0] in "BTLH" for r in q) <= NPUL for q in i.q.values()))
    i.manda("p 1"); i.fino(lambda: i.pag == 1); h = hook("Bash", {"command": "make"}, "s9"); check("se si sta toccando altro, solo un avviso", i.fino(lambda: "M Claude chiede il permesso" in i.tutte) and i.pag == 1); check("poi la pagina viene avanti", i.fino(lambda: i.pag == 2, 10)); i.manda("p 0"); i.leggi(1.5); check("se la si lascia non torna per la stessa domanda", i.pag == 0); h.kill()
    wr(FTOML, CONF+PAG.replace('"claude-permessi",', '"claude-permessi", consenti = false, si_apre = false,')); i.leggi(3); i.manda("p 2"); h = hook("Bash", {"command": "make"}, "s9"); check("consenti = false: si puo' solo negare", i.fino(lambda: "solo negare" in i.testo(3) and acceso("cp.no")) and not acceso("cp.si"), i.testo(3)); tocca_("cp.si"); tocca_("cp.no"); check("davvero", esito(h) == "deny")
    sess(s1="chiede", s2="idle", s3="busy"); finto("claude", f"cat {T}/sess.json"); check("sessioni: prima quella che aspetta te", i.fino(lambda: re.search(r"Lavoro s1\n.*Aspetta il tuo permesso.*Lavoro s3.*Lavoro s2", i.testo(2), re.S), 4), i.testo(2)); proc(900, "claude", 0, 10); f_("/proc/900/stat", "900 (cla ude) S 5000 1 1 0 -1"); wr(T+"/finestre", json.dumps([{**FINESTRE[0], "pid": 5000}, {**FINESTRE[1], "pid": 1}])); n = len(reg()); i.manda("t cs.900"); check("toccandola viene avanti la sua finestra", i.fino(lambda: any("focus-window --id 5" in x for x in reg()[n:])), reg()[n:]); i.manda("t cs.901"); check("se non si trova lo dice", i.fino(lambda: "M Non trovo la sua finestra" in i.tutte))
    finto("claude", "exit 1"); wr(T+"/claude/sessions/900.json", "x"); check("se Claude Code non risponde lo dice", i.fino(lambda: "non risponde" in i.testo(2), 5), i.testo(2)); os.remove(FQ); check("senza quote spiega", i.fino(lambda: "prossima risposta" in i.testo(0), 5), i.testo(0)); LOG.flush(); check("quello che chiede Claude non finisce nel log", SEGRETO not in rd(T+"/log") and "riga-" not in rd(T+"/log"), rd(T+"/log"))
    a.terminate(); a.wait(); i.c.close(); srv.close(); finto("claude", f"cat {T}/sess.json"); sess(s1="busy"); quote(42, 86, 20000); wr(T+"/log", "")

    # ------------------------------------------------ tutt'e due insieme
    wr(FTOML, CONF); a = agente("prova", "127.0.0.1:3131"); time.sleep(2); check("con l'app chiusa il programma aspetta", a.poll() is None); apri(); check("aperta, si collega da solo", wait(lambda: len([b for b in pulsanti() if b[0] >= B_PAG]) >= 2, 6), pulsanti()); time.sleep(2.5); shot("p10-stato")
    tap(*bt("Comandi")); check("la pagina dei comandi", wait(lambda: len([b for b in pulsanti() if b[0] >= B_RIQ]) >= 11, 5), pulsanti()); time.sleep(1); shot("p11-comandi")
    def tocca(k, j): b = next((b for b in pulsanti() if b[0] == B_RIQ+k*NPUL+j), None); b and tap(b[2]+b[4]//2, b[3]+b[5]//2); return b
    n = len(reg()); tocca(5, 0); check("un tocco sull'iPad comanda il PC", wait(lambda: any("loginctl lock-session" in x for x in reg()[n:])), reg()[n:]); n = len(reg()); tocca(2, 2); check("spazio di lavoro", wait(lambda: any("focus-workspace 3" in x for x in reg()[n:])), reg()[n:])
    piccoli = [b for b in pulsanti() if b[0] >= B_RIQ and min(b[4], b[5]) < 48]; check("tutto si tocca bene: almeno 48 pixel", not piccoli, piccoli)
    a.kill(); a.wait(); check("se il programma cade l'app lo dice", wait(lambda: not [b for b in pulsanti() if b[0] >= B_PAG], 8)); time.sleep(.3); shot("p12-caduto"); a = agente("prova", "127.0.0.1:3131"); check("ripartito, si ricollega da solo", wait(lambda: len([b for b in pulsanti() if b[0] >= B_RIQ]) >= 1 or len([b for b in pulsanti() if b[0] >= B_PAG]) >= 2, 8)); time.sleep(1.5)
    gira(0, 16000); time.sleep(2.5); vshot("p13-verticale"); check("in verticale", alive() and len([b for b in pulsanti() if b[0] >= B_PAG]) >= 2, pulsanti()); gira(-16000, 0); time.sleep(1)
    # ---- Claude Code, col tocco vero sull'app
    a.terminate(); a.wait(); wr(FTOML, CONF+PAG); a = agente("prova", "127.0.0.1:3131"); wait(lambda: len(pag(2)) == 1, 8); tap(*bt("Claude Code")); time.sleep(1.5); shot("p14-claude"); h = hook("Bash", {"command": "git push origin main", "description": "Pubblicare le modifiche"}); sotto = lambda: sorted(b for b in pulsanti() if b[0] >= B_RIQ+3*NPUL and b[5] == 56); check("la domanda compare sull'iPad", wait(lambda: len(sotto()) == 2 and all(b[1] != 0 for b in sotto()), 5)); time.sleep(1.4); shot("p15-permesso")
    b = sotto()[-1]; tap(b[2]+40, b[3]+28); time.sleep(.7); shot("p16-ancora"); check("un tocco non basta", h.poll() is None); tap(b[2]+40, b[3]+28); check("due tocchi: Claude puo'", esito(h) == "allow"); h = hook("Edit", {"file_path": PROG+"/src/a.c", "old_string": "int a = 1;\nint b;", "new_string": "int a = 2;\nint b;"}); time.sleep(1.8); shot("p17-modifica"); gira(0, 16000); time.sleep(2.5); vshot("p18-permesso-verticale"); b = [x for x in pulsanti() if x[0] >= B_RIQ+3*NPUL and x[5] == 56]; check("in verticale ci sono tutt'e due", len(b) == 2, pulsanti()); vtap(b[0][2]+40, b[0][3]+28); check("Nega in verticale", esito(h) == "deny"); gira(-16000, 0); time.sleep(1)
    wr(RUN+"/ui.conf", rd(RUN+"/ui.conf") or ""); tap(*HOME); check("chiusa l'app il programma si ferma", wait(lambda: not figli(), 5), figli()); check("nessun errore nel programma", not [x for x in (LOG.flush(), rd(T+"/log"))[1].split("\n") if ("Error" in x or "Traceback" in x) and not x.startswith("Processore: IndexError")], rd(T+"/log"))
    check("viva fino alla fine", alive())
finally:
    if a and a.poll() is None: a.terminate(); a.wait()
    p.kill(); p.wait()
print("ERRORI:", bad); sys.exit(bad != 0)
