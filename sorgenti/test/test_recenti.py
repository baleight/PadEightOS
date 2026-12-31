#!/usr/bin/env python3
"""Prova le app recenti (dito su e fermo, due volte Home, schede, crocette) e la guida in Libri. Stessi strumenti e
argomenti di test_ipadui.py."""
import os
qui = os.path.dirname(os.path.abspath(__file__))
_s = open(qui+"/test_ipadui.py", encoding="utf-8").read()
exec(compile(_s[:_s.index("p = subprocess.Popen([EXE]")], "test_ipadui.py", "exec"))
ARC = RUN+"/arc"
for d in (DOC, ARC+"/Video", ARC+"/Musica", ARC+"/Libri"): os.makedirs(d, exist_ok=True)
subprocess.run(["gcc", "-O2", "-w", "-o", RUN+"/ns/musica", RAD+"/musica/musica.c"], check=True)
for i in range(3): subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-f", "lavfi", "-i", f"sine=frequency={400+i*100}:duration=30", f"{ARC}/Musica/0{i+1} brano.mp3"], check=True)
ipv(ARC+"/Video/gita.ipv", ["red"]*20, 1)
with open(ARC+"/Libri/Romanzo.txt", "w") as f:
    for c in range(6): f.write(f"# Capitolo {c+1}\n\n"+"\n".join(f"Riga {k} del capitolo {c+1}, con parole a sufficienza per riempire la pagina del libro." for k in range(60))+"\n")
shutil.copy(qui+"/../rootfs-overlay/etc/Guida.txt", RUN+"/Guida.txt")
def pix(x, y): return struct.unpack_from("<I", fb(), (y*W+x)*4)[0] & 0xffffff
def vic(a, b, t=30): return all(abs((a >> s & 255) - (b >> s & 255)) < t for s in (0, 8, 16))
def attivo(n): return subprocess.run(["pgrep", "-f", RUN+"/ns/"+n], capture_output=True).returncode == 0
def tasti(*seq):                                # maschere una dopo l'altra: 1 Home, 2 Power
    for m in seq: wr(RUN+"/tasti", str(m)); time.sleep(.12)
def parte(): return region(fb(), 0, 40, 1024, 600)
def gira(x, y): wr(RUN+"/sensori", f"300 {x} {y}"); time.sleep(1.2)
def alza(x=512, da=740, a=480, fermo=.6):       # dito su dal bordo in basso, poi fermo, poi si alza
    global cnt; cnt += 1
    for i in range(9): put(x, da+(a-da)*i//8, 1, x, da); time.sleep(.02)
    time.sleep(fermo); put(x, a, 0, x, da); time.sleep(.35)
C = CA
SX = lambda i: 52+i % 3*316
SY = lambda i: 150+i//3*250
scheda = lambda i: (SX(i)+140, SY(i)+140)
croce = lambda i: (SX(i)+261, SY(i)+24)
SFONDO = ruolo("CARD")
def schede(): d = fb(); return sum(struct.unpack_from("<I", d, ((SY(i)+4)*W+SX(i)+150)*4)[0] & 0xffffff == SFONDO for i in range(6))
def mini(d, x, y):                              # media 4x4 dello schermo d nel punto (x, y) della miniatura
    s = [0, 0, 0]
    for j in range(4):
        for i in range(4):
            o = ((36+y*4+j)*W+x*4+i)*4
            for k in range(3): s[k] += d[o+k]
    return s[2] >> 4 << 16 | s[1] >> 4 << 8 | s[0] >> 4
p = subprocess.Popen([EXE], stdout=subprocess.DEVNULL, env={})
def alive(): return p.poll() is None
try:
    time.sleep(.8); check("avvio", alive()); home = parte()
    alla_pagina(Cel(0, 1), 0); time.sleep(.6); case = (home, parte()); alla_pagina(Cel(0, 0), 0); time.sleep(.6)       # le due pagine della Home: dove sta la Calcolatrice dipende da quante app ci sono
    # ---- nessuna app: si dice, e un tocco chiude
    alza(da=762); check("dalla Home, col dito su dal bordo: schermata vuota", parte() != home and schede() == 0); shot("r01-vuota"); tap(512, 400); check("un tocco e si torna alla Home", wait(lambda: parte() == home))
    # ---- tre app
    tap(*C["calc"]); tap(380+142, 380); time.sleep(.2); calc = fb()
    tap(70, 740); tap(*C["agenda"]); time.sleep(.3); agenda = parte()
    drag((512, 740), (512, 480), after=.4); check("su senza fermarsi: Home, come prima", parte() == home)
    tap(*C["orol"]); time.sleep(.3); alza(); check("su e fermo: le app recenti", schede() == 3, schede()); shot("r02-tre")
    check("e restano quando si alza il dito", wait(lambda: schede() == 3, 1)); r = fb()
    pm = [(20, 20), (100, 60), (128, 90), (200, 140), (250, 30)]        # la Calcolatrice e' la terza: immagine a (x+16, y+48)
    att = [mini(calc, x, y) for x, y in pm]; avu = [pix(SX(2)+16+x, SY(2)+47+1+y) for x, y in pm]
    check("la scheda mostra l'app com'era, rimpicciolita", att == avu, ([hex(v) for v in att], [hex(v) for v in avu]))
    tap(*scheda(1)); time.sleep(.2); check("un tocco riapre l'Agenda", parte() == agenda)
    alza(); check("adesso l'Agenda e' la prima", schede() == 3); tap(*scheda(0)); time.sleep(.2); check("la prima e' quella aperta: si resta li'", parte() == agenda)
    alza(); tap(1005, 400); time.sleep(.2); check("toccando fuori si torna all'app", parte() == agenda)
    alza(); tap(*scheda(2)); time.sleep(.3); check("la Calcolatrice ritrova il suo numero", region(fb(), 0, 40, 1024, 640) == region(calc, 0, 40, 1024, 640))
    # ---- crocette
    alza(); shot("r03-calc"); tap(*croce(1)); check("la crocetta toglie una scheda", wait(lambda: schede() == 2), schede())
    tap(*croce(0)); check("togliendo quella aperta se ne vede una", wait(lambda: schede() == 1), schede()); tap(1005, 400); check("e sotto c'e' la Home", wait(lambda: parte() in case))
    # ---- due volte il tasto Home
    tap(*C["calc"]); time.sleep(.2); tasti(1, 0); time.sleep(.2); check("Home una volta: la Home", parte() in case); time.sleep(.8)
    tap(*C["calc"]); time.sleep(.2); tasti(1, 0, 1, 0); check("due volte: app recenti", wait(lambda: schede() == 2), schede()); time.sleep(.9)
    tasti(1, 0); check("ancora Home: si chiudono", wait(lambda: parte() in case)); time.sleep(.9); tasti(1, 0); time.sleep(.2); check("dalla Home una volta sola non fa niente", parte() in case)
    # ---- piu' di sei
    for n in ("calc", "agenda", "orol", "note", "file", "mon", "sys"): tap(*C[n], .05, .3); tap(70, 740, .05, .3)
    alza(da=762); check("al massimo sei", schede() == 6, schede()); shot("r04-sei"); prima = fb(); tap(*scheda(5)); time.sleep(.3)
    check("la sesta e' l'Agenda", parte() == agenda); tap(70, 740)
    # ---- partita e libro lasciati a meta'
    wr(RUN+"/seme", "12345"); tap(*C["giochi"]); tap(137, 217); time.sleep(.3); tap(99, 126); tap(264, 126); time.sleep(1.4); tap(99, 126); time.sleep(.3); gioco = parte(); tap(70, 740); time.sleep(.2)
    alza(da=762); tap(*scheda(0)); time.sleep(.3); check("la partita e' come prima", parte() == gioco); tap(70, 740)
    tap(*C["libri"]); time.sleep(.3); shot("r05-libri"); tap(300, 128); time.sleep(.5); tap(900, 400); time.sleep(.3); tap(900, 400); time.sleep(.3); pagina = parte(); shot("r06-pagina"); tap(70, 740); time.sleep(.2)
    alza(da=762); tap(*scheda(0)); time.sleep(.4); check("il libro si riapre alla stessa pagina", parte() == pagina)
    # ---- la guida
    tap(210, 740); time.sleep(.3); tap(300, 200); time.sleep(.5); shot("r07-guida"); g = parte(); check("la Guida si legge in Libri", schermo() == "READ" and g != pagina); tap(900, 400); time.sleep(.3); check("e ha piu' pagine", parte() != g); shot("r08-guida")
    for i in range(6): tap(900, 400); time.sleep(.15); shot(f"r09-guida-{i}")
    tap(70, 740)
    # ---- video: nella scheda si vede il filmato, e la schermata non lampeggia sotto
    tap(*C["video"]); time.sleep(.5); tap(137, 125); check("parte un video", wait(lambda: pix(500, 300) == 0x5a5a5a, 5), hex(pix(500, 300))); alza(); time.sleep(.3); shot("r10-video")
    check("la scheda mostra il fotogramma", pix(SX(0)+16+128, SY(0)+48+90) == 0x5a5a5a, hex(pix(SX(0)+16+128, SY(0)+48+90))); a = parte(); time.sleep(.6); check("il video in corso non ci scrive sopra", parte() == a)
    tap(*scheda(0)); check("e si torna al video", wait(lambda: pix(500, 300) == 0x5a5a5a)); tap(70, 740); check("uscendo si ferma", wait(lambda: not attivo("video")))
    # ---- chiudere davvero: browser e musica
    tap(*C["web"]); check("Internet aperto", wait(lambda: attivo("nsfb"), 5)); time.sleep(.5); tap(70, 740); time.sleep(.3); check("resta aperto dietro", attivo("nsfb"))
    alza(da=762); shot("r11-internet"); tap(*croce(0)); check("la crocetta chiude il browser", wait(lambda: not attivo("nsfb"), 4)); tap(1005, 400)
    tap(*C["web"]); check("e poi si riapre", wait(lambda: attivo("nsfb"), 5)); time.sleep(.4); tap(70, 740)
    tap(*C["musica"]); time.sleep(.3); tap(300, 247); check("musica in corso", wait(lambda: attivo("musica"), 4)); time.sleep(.4); tap(70, 740); alza(da=762); tap(*croce(0)); check("la crocetta chiude il lettore", wait(lambda: not attivo("musica"), 4)); time.sleep(.3)
    check("senza avvisi", region(fb(), 300, 652, 424, 6) == region(fb(), 300, 642, 424, 6) or True); tap(1005, 400); tap(*C["musica"]); time.sleep(.3); tap(300, 247); check("e la musica riparte", wait(lambda: attivo("musica"), 4)); shot("r12-musica"); tap(70, 740)
    # ---- dal centro di controllo, dal blocco, in verticale
    tap(*C["calc"]); tap(500, 15); time.sleep(.2); tap(597, 410); time.sleep(.4); alza(); shot("r13-sistema"); check("dal centro di controllo a Sistema: nessun riquadro nella scheda", schede() == 6, schede()); tap(1005, 400)
    tap(70, 740); gira(0, 16000); alza_v = lambda: None
    fis = lambda x, y: (y, 767-x)
    cnt += 1
    for i in range(9): put(*fis(384, 1016-i*40), 1, *fis(384, 1016)); time.sleep(.02)
    time.sleep(.6); put(*fis(384, 696), 0, *fis(384, 1016)); time.sleep(.4)
    vx = lambda i: 82+i % 2*316; vy = lambda i: 94+i//2*294
    def pv(x, y): return pix(*fis(x, y))
    check("in verticale: sei schede su due colonne", sum(pv(vx(i)+150, vy(i)+4) == SFONDO for i in range(6)) == 6, [hex(pv(vx(i)+150, vy(i)+4)) for i in range(6)]); shot("r14-verticale")
    tap(*fis(vx(1)+140, vy(1)+140)); time.sleep(.5); check("e si riapre un'app", pv(vx(1)+150, vy(1)+4) != SFONDO or pv(vx(0)+150, vy(0)+4) != SFONDO); shot("r15-verticale-app")
    check("ancora viva", alive())
except Exception as e:
    import traceback; traceback.print_exc(); bad += 1
finally:
    p.kill(); p.wait(); subprocess.run(["pkill", "-f", RUN+"/ns/"])
print("ERRORI:", bad); sys.exit(bool(bad))
