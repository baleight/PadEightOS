#!/usr/bin/env python3
"""Prova le funzioni da tablet di ipadui: centro di controllo, gesti, Musica (lettore vero, /bin/suono finto), Libri
(testo e PDF), Agenda con promemoria, batteria, logo d'avvio. Stessi strumenti e argomenti di test_ipadui.py."""
import os, socket
_s = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "test_ipadui.py"), encoding="utf-8").read()
exec(compile(_s[:_s.index("p = subprocess.Popen([EXE]")], "test_ipadui.py", "exec"))
ARC = RUN+"/arc"; MUS = ARC+"/Musica/Album"; LIB = ARC+"/Libri"
for d in (DOC, MUS, LIB+"/Manuale.pagine"): os.makedirs(d, exist_ok=True)
qui = os.path.dirname(os.path.abspath(__file__))
subprocess.run(["gcc", "-O2", "-w", "-o", RUN+"/ns/musica", RAD+"/musica/musica.c"], check=True)
def ff(*a): subprocess.run(["ffmpeg", "-loglevel", "error", "-y", *a], check=True)
for i, n in enumerate(("01 Primo brano", "02 Secondo brano", "03 Terzo")): ff("-f", "lavfi", "-i", f"sine=frequency={440+i*200}:duration=30", f"{MUS}/{n}.mp3")
ff("-f", "lavfi", "-i", "sine=duration=20", DOC+"/canzone.wav")
for i, c in enumerate(("red", "green", "blue", "yellow", "white")): ff("-f", "lavfi", "-i", f"color={c}:s=700x990", "-frames:v", "1", f"{LIB}/Manuale.pagine/{i+1:04}.jpg")
import random
random.seed(1)
parole = "il la un una casa mare sole vento strada città perché così andò però già lungo piccolo “detto” l’uomo — allora".split()
with open(LIB+"/Romanzo.txt", "w") as f:
    for c in range(1, 9):
        f.write(f"# Capitolo {c}\n\n")
        for k in range(30): f.write(" ".join(random.choice(parole) for _ in range(random.randint(8, 60))).capitalize()+".\n")
open(DOC+"/film.ipv", "wb").write(b"IPV1")
for n, t in (("suono", f'#!/bin/sh\necho "$1" >>{RUN}/suono.sveglia\n'), ("memo", f'#!/bin/sh\necho "$1" >>{RUN}/memo.cmd\n')):
    open(f"{RUN}/ns/{n}", "w").write(t); os.chmod(f"{RUN}/ns/{n}", 0o755)
wr(RUN+"/suono.stato", "ok\n")
ricevuti = [0]
srv = socket.socket(socket.AF_UNIX); srv.bind(RUN+"/suono.sock"); srv.listen(8)
def leggi(c):
    while (d := c.recv(65536)): ricevuti[0] += len(d)
def accetta():
    while True: threading.Thread(target=leggi, args=(srv.accept()[0],), daemon=True).start()
threading.Thread(target=accetta, daemon=True).start()
def suona():
    a = ricevuti[0]; time.sleep(.6); return ricevuti[0] - a > 40000
def tace():
    time.sleep(.5); a = ricevuti[0]; time.sleep(.6); return ricevuti[0] == a
BL = SYS_+"/backlight/backlight/brightness"; bri = lambda: (rd(BL) or "0").split()[0]
def conf(i): return (rd(RUN+"/ui.conf") or "").split()[i] if len((rd(RUN+"/ui.conf") or "").split()) > i else None
def pix(x, y): return struct.unpack_from("<I", fb(), (y*W+x)*4)[0] & 0xffffff
def vicino_c(a, b): return all(abs((a >> s & 255) - (b >> s & 255)) < 30 for s in (0, 8, 16))
def mappa(): return region(fb(), 0, 100, 1024, 540)      # sotto compaiono i messaggi brevi
def tasto(m): wr(RUN+"/tasti", str(m)); time.sleep(.15); wr(RUN+"/tasti", "0"); time.sleep(.45)
def avvia():
    return subprocess.Popen([EXE], stdout=subprocess.DEVNULL, env={})
p = avvia()
def alive(): return p.poll() is None
try:
    time.sleep(.8); check("avvio", alive()); home = fb(); shot("t01-home")
    # ---- centro di controllo
    tap(500, 15); cc = fb(); shot("t02-centro"); check("toccando la barra in alto si apre il centro di controllo", region(cc, 500, 60, 480, 360) != region(home, 500, 60, 480, 360))
    tap(746, 308); check("cursore della luminosita'", wait(lambda: bri() == str(63*10//20)), bri())
    drag((600, 308), (1000, 308)); check("trascinato fino in fondo", wait(lambda: bri() == "63"), bri())
    tap(930, 364); check("cursore del volume", wait(lambda: (rd(RUN+"/suono.vol") or "").split()[0] == "16"), rd(RUN+"/suono.vol")); tap(746, 364); check("volume a meta'", wait(lambda: rd(RUN+"/suono.vol").split()[0] == "8"), rd(RUN+"/suono.vol"))
    tap(*bi("B_CCROT")); check("blocco della rotazione", wait(lambda: conf(8) == "1")); tap(*bi("B_CCROT")); check("e sblocco", wait(lambda: conf(8) == "0"))
    tap(200, 600); time.sleep(.3); check("toccando fuori si chiude", mappa() == region(home, 0, 100, 1024, 540))
    drag((900, 12), (900, 220)); check("si apre trascinando giu' dalla barra", mappa() != region(home, 0, 100, 1024, 540)); drag((700, 470), (700, 200)); check("e si chiude trascinando su", mappa() == region(home, 0, 100, 1024, 540))
    nota_nuova(); nota = fb(); drag((512, 740), (512, 480)); time.sleep(.3); check("trascinando su dalla barra in basso si va alla Home", mappa() == region(home, 0, 100, 1024, 540) and not os.path.exists(DOC+"/nota-1.txt"))
    tap(500, 15); tap(*bi("B_CCLOCK")); time.sleep(.3); blocco = fb(); shot("t03-blocco"); check("Blocca dal centro di controllo", region(blocco, 0, 100, 1024, 580) != region(home, 0, 100, 1024, 540)); sblocca(); check("e si sblocca", mappa() == region(home, 0, 100, 1024, 540))
    # ---- luce calda: solo sullo schermo vero, con meno blu e un po' meno verde
    def calda(d): return b"".join(struct.pack("<I", (v & 0xffff0000) | ((v & 0xff00)*205 >> 8 & 0xff00) | (v & 255)*141 >> 8) for v in struct.unpack("<%dI" % (len(d)//4), d))
    ZW = (30, 200, 400, 300); freddo = region(fb(), *ZW)
    tap(500, 15); shot("t03b-centro"); tap(*bi("B_CCWARM")); check("Luce calda di sera: salvata", wait(lambda: conf(20) == "2"), rd(RUN+"/ui.conf")); shot("t03c-calda-sera")
    tap(*bi("B_CCWARM")); check("Luce calda sempre", wait(lambda: conf(20) == "3")); tap(200, 600); time.sleep(.3); check("colori piu' caldi", region(fb(), *ZW) == calda(freddo)); shot("t03d-calda")
    tap(500, 15); tap(*bi("B_CCWARM")); check("Luce calda: no", wait(lambda: conf(20) == "1")); tap(200, 600); time.sleep(.3); check("colori di prima", region(fb(), *ZW) == freddo)
    # ---- musica
    tap(*MUSICA); time.sleep(.3); shot("t04-musica-elenco"); tap(*riga_n(0)); check("toccando un brano suona", wait(suona), ricevuti[0]); time.sleep(1); shot("t05-musica")
    check("il lettore e' un processo a parte", subprocess.run(["pgrep", "-f", RUN+"/ns/musica"], capture_output=True).returncode == 0)
    tap(540, 740); check("Pausa", tace()); tap(540, 740); check("Riproduci", suona())
    a = region(fb(), 180, 46, 830, 168); tap(796, 740); check("casuale ricordato", wait(lambda: conf(13) == "2")); tap(796, 740)
    tap(713, 740); time.sleep(.8); check("brano successivo", region(fb(), 180, 46, 700, 90) != region(a, 0, 0, 0, 0) and suona()); tap(367, 740); time.sleep(.3)
    b = region(fb(), 188, 150, 800, 14); tap(588, 160); time.sleep(.8); check("la barra del tempo salta", region(fb(), 188, 150, 800, 14) != b and suona()); shot("t06-musica-salto")
    tap(*HOME); check("continua anche fuori dall'app", suona()); shot("t07-home-musica")
    tap(500, 15); shot("t08-centro-musica"); tap(*bi("B_CCPLAY")); check("pausa dal centro di controllo", tace()); tap(*bi("B_CCPLAY")); check("riprende", suona()); tap(*bi("B_CCNEXT")); check("successivo dal centro", suona()); tap(200, 600)
    tap(500, 15); tap(*bi("B_CCSLEEP")); check("Sospendi dal centro", wait(lambda: bri() == "0")); check("a schermo spento la musica continua", suona())
    v0 = rd(RUN+"/suono.vol").split()[0]; tasto(4); check("il volume si regola anche al buio, senza accendere", rd(RUN+"/suono.vol").split()[0] != v0 and bri() == "0", rd(RUN+"/suono.vol")); tasto(1); check("Home risveglia", wait(lambda: bri() != "0")); time.sleep(.3); shot("t08b-blocco-musica"); check("nel blocco c'e' il brano", region(fb(), 0, 412, 1024, 26) != region(blocco, 0, 412, 1024, 26)); sblocca()
    tap(*FILE); time.sleep(.3); tap(*riga_file(1)); tap(*riga_file(1)); time.sleep(.8); check("un video ferma la musica", tace()); tap(*HOME)
    tap(*FILE); time.sleep(.3); tap(*riga_file(0)); tap(*riga_file(0)); check("un brano aperto da File suona in Musica", wait(suona)); shot("t09-da-file"); tap(540, 740); check("di nuovo in pausa", tace()); tap(*HOME)
    # ---- libri
    tap(*LIBRI); time.sleep(.4); shot("t10-libri"); tap(300, 200); time.sleep(.8); p1 = fb(); shot("t11-pagina")
    check("si apre il testo, coi colori del sistema", pix(8, 400) == ruolo("SURFACE"), hex(pix(8, 400)))
    tap(900, 400); time.sleep(.4); p2 = fb(); check("toccando a destra si va avanti", region(p2, 0, 40, 1024, 640) != region(p1, 0, 40, 1024, 640)); tap(100, 400); time.sleep(.4); check("a sinistra si torna", region(fb(), 0, 40, 1024, 640) == region(p1, 0, 40, 1024, 640))
    drag((700, 400), (300, 400)); time.sleep(.3); check("trascinando si gira pagina", region(fb(), 0, 40, 1024, 640) == region(p2, 0, 40, 1024, 640))
    tap(663, 740); time.sleep(.5); check("A+: caratteri piu' grandi", region(fb(), 0, 40, 1024, 640) != region(p2, 0, 40, 1024, 640) and conf(14) == "3"); shot("t12-grande")
    tap(775, 740); time.sleep(.4); check("tema seppia", vicino_c(pix(8, 400), 0xf1e5c8), hex(pix(8, 400))); tap(775, 740); time.sleep(.4); check("tema opposto a quello del sistema: scuro", pix(8, 400) == ruolo("SURFACE", 1), hex(pix(8, 400))); shot("t13-notte")
    p3 = region(fb(), 0, 40, 1024, 640); tap(210, 740); time.sleep(.5); seg = rd(DOC+"/.letture") or ""; check("Indietro torna ai libri e salva il segno", "Romanzo.txt" in seg and int(seg.split()[0]) > 0, seg); shot("t14-libri-segno")
    tap(300, 200); time.sleep(.6); check("riaprendo, stessa pagina", region(fb(), 0, 40, 1024, 640) == p3); tap(*HOME); tap(*LIBRI); time.sleep(.4)
    giorno = lambda: vicino_c(pix(256, 374), 0xff0000) and vicino_c(pix(768, 374), 0x008000); tap(300, 128); check("il PDF resta di giorno anche col testo scuro, due pagine", wait(giorno, 6), (hex(pix(256, 374)), hex(pix(768, 374))))
    tap(775, 740); check("Notte: colori rovesciati, ricordata", wait(lambda: vicino_c(pix(256, 374), 0x00ffff) and vicino_c(pix(768, 374), 0xff7fff), 6) and wait(lambda: conf(26) == "2"), (hex(pix(256, 374)), hex(pix(768, 374)), conf(26)))
    tap(775, 740); check("PDF di giorno", wait(giorno, 6), (hex(pix(256, 374)), hex(pix(768, 374)))); shot("t15-pdf")
    tap(900, 400); check("pagine successive", wait(lambda: vicino_c(pix(256, 374), 0x0000ff) and vicino_c(pix(768, 374), 0xffff00), 6), (hex(pix(256, 374)), hex(pix(768, 374))))
    tap(210, 740); time.sleep(.5); check("segno del PDF", any(l.startswith("2 5 ") and "Manuale" in l for l in (rd(DOC+"/.letture") or "").split("\n")), rd(DOC+"/.letture"))
    check("uscendo si chiude il lettore delle pagine", wait(lambda: not os.path.exists(RUN+"/libro.fb"))); tap(*HOME)
    # ---- agenda
    tap(*CALEND); time.sleep(.3); shot("t16-agenda"); tap(785, 740); time.sleep(.3); shot("t17-agenda-scrivi"); scrivi("23:59 Cena a casa\n")
    oggi = time.strftime("%Y-%m-%d", time.gmtime()); check("impegno scritto in agenda.txt", wait(lambda: f"{oggi} 23:59 Cena a casa" in (rd(DOC+"/agenda.txt") or "").lower() or f"{oggi} 23:59 Cena a casa".lower() in (rd(DOC+"/agenda.txt") or "").lower()), rd(DOC+"/agenda.txt"))
    time.sleep(.3); shot("t18-agenda-impegno"); tap(830, 124); tap(952, 740); tap(642, 470); check("Elimina toglie l'impegno", wait(lambda: "23:59" not in (rd(DOC+"/agenda.txt") or "")), rd(DOC+"/agenda.txt"))
    quando = time.gmtime(time.time()+80); tap(785, 740); time.sleep(.3); scrivi(time.strftime("%H:%M", quando)+" promemoria\n"); tap(*HOME); time.sleep(.3); shot("t19-home-impegno")
    tap(*MUSICA); time.sleep(.3); tap(540, 740); check("musica in ascolto", suona())
    check("il promemoria suona all'ora giusta", wait(lambda: "tono" in (rd(RUN+"/suono.sveglia") or ""), 90), rd(RUN+"/suono.sveglia")); shot("t20-promemoria"); check("e ferma la musica", tace()); tap(512, 470); time.sleep(.3); tap(*HOME)
    # ---- batteria
    wr(SYS_+"/power_supply/battery/capacity", "4\n"); wr(SYS_+"/power_supply/battery/status", "Discharging\n")
    check("batteria al 4%: si salva subito", wait(lambda: rd(RUN+"/memo.cmd") == "salva\n", 20), rd(RUN+"/memo.cmd")); time.sleep(.3); shot("t21-batteria"); tap(512, 470); time.sleep(16); check("l'avviso non si ripete", rd(RUN+"/memo.cmd") == "salva\n")
    p.kill(); p.wait()
    # ---- logo d'avvio
    open(FB, "r+b").write(bytes(W*H*4)); r = subprocess.run([EXE, "logo"], timeout=20); check("logo d'avvio disegnato", r.returncode == 0 and pix(512, 250) != 0 and pix(10, 10) != 0); shot("t22-logo")
finally:
    p.poll() is None and p.kill()
    subprocess.run(["pkill", "-f", RUN+"/ns/musica"])
print("ERRORI:", bad); sys.exit(bad != 0)
