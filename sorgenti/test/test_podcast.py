#!/usr/bin/env python3
"""Prova i Podcast dentro Musica: lettore vero, "nsfb --testo" e "nsfb --radio" finti, /bin/suono finto. Catalogo, ricerca, puntate,
ascolto, salti, punto ricordato, podcast seguiti, errori, verticale. Stessi strumenti e argomenti di test_ipadui.py."""
import os, socket
_s = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "test_ipadui.py"), encoding="utf-8").read()
exec(compile(_s[:_s.index("p = subprocess.Popen([EXE]")], "test_ipadui.py", "exec"))
os.makedirs(DOC, exist_ok=True); qui = os.path.dirname(os.path.abspath(__file__))
subprocess.run(["gcc", "-O2", "-w", "-o", RUN+"/ns/musica", RAD+"/musica/musica.c"], check=True)
subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-f", "lavfi", "-i", "sine=frequency=600:sample_rate=44100:duration=120", "-ac", "2", "-b:a", "128k", RUN+"/puntata.mp3"], check=True)
open(RUN+"/ns/nsfb", "w").write(f"""#!{sys.executable} -I
import os, sys, time
a = sys.argv[1:]; a = (["--radio", a[2]]+a[4:] if a[3:4] == ["radio"] else ["--testo"]+a[2:]) if a[:1] == ["--app"] else ["--testo", a[1], "art"]+a[2:] if a[:1] == ["--testo"] else a; open("{RUN}/pod.arg", "a").write("%d %s\\n" % (os.getpid(), "|".join(a[:4])))
if a[0] == "--testo":
    proxy, mode, arg, out = a[1:5]; time.sleep(.3); r = "ERR Non riesco a collegarmi\\n"
    c = [("Storia in breve", "Autore Uno • Storia", "http://feed/storia?x=1&y=2"), ("Scienza | tutti i giorni", "Radio Prova • Scienza", "http://feed/scienza"), ("Solo AAC", "Nessuno • Musica", "http://feed/rotto"), ("Vuoto", "", "http://feed/vuoto")] + [("Podcast numero %d" % i, "Autore", "http://feed/%d" % i) for i in range(30)]
    if mode == "pc": r = "OK\\n" + "".join("%s\\t%s\\t%s\\n" % x for x in c if arg.lower() in x[0].lower())
    if mode == "pf": r = "ERR Questo podcast non è in MP3\\n" if arg.endswith("rotto") else "OK\\n" if arg.endswith("vuoto") else "OK\\n" + "".join("Puntata %d di %s, con un titolo piuttosto lungo che deve essere accorciato\\thttp://mp3/%s/%d.mp3?k=%d\\t%02d/12/2026\\t%d\\tDi che cosa si parla in questa puntata, in poche parole.\\n" % (i, arg.split("?")[0][12:], arg.split("?")[0][12:], i, os.getpid(), 24-i, 120 if i < 3 else 0 if i == 3 else 3000+i) for i in range(20))
    open(out + "~", "w").write(r); os.rename(out + "~", out); sys.exit(0)
if a[0] != "--radio" or len(a) != 4: sys.exit(1)
d = open("{RUN}/puntata.mp3", "rb").read(); da = int(a[3]); f = os.fdopen(1, "wb", 0)
try:
    f.write(b"%015d\\n" % len(d)); n = da
    while n < len(d): n += f.write(d[n:n + 4000]); time.sleep(.02 if n > da + 60000 else 0)
except OSError: pass
""")
os.chmod(RUN+"/ns/nsfb", 0o755)
for f in ("pod.arg", "wifi.ok"):
    if os.path.exists(RUN+"/"+f): os.remove(RUN+"/"+f)
for f in ("podcast.txt", ".podcast"):
    if os.path.exists(DOC+"/"+f): os.remove(DOC+"/"+f)
os.path.exists(RUN+"/suoni") and os.remove(RUN+"/suoni"); open(RUN+"/ns/suono", "w").write(f"#!/bin/sh\necho $1 >>{RUN}/suoni\n"); os.chmod(RUN+"/ns/suono", 0o755)
wr(RUN+"/suono.stato", "ok\n")
ricevuti = [0]
srv = socket.socket(socket.AF_UNIX); srv.bind(RUN+"/suono.sock"); srv.listen(8)
def leggi(c):
    while (d := c.recv(65536)): ricevuti[0] += len(d)
def accetta():
    while True: threading.Thread(target=leggi, args=(srv.accept()[0],), daemon=True).start()
threading.Thread(target=accetta, daemon=True).start()
def suona(t=5):
    def f():
        a = ricevuti[0]; time.sleep(.4); return ricevuti[0] - a > 30000
    return wait(f, t)
def tace():
    time.sleep(.6); a = ricevuti[0]; time.sleep(.6); return ricevuti[0] == a
def testo(m): return [l.split(" ", 1)[1].split("|", 3)[1:] for l in (rd(RUN+"/pod.arg") or "").split("\n")[:-1] if "--testo|" in l and l.split("|")[2] == m]
def flussi(): return [l.split(" ", 1)[1].split("|")[1:] for l in (rd(RUN+"/pod.arg") or "").split("\n")[:-1] if "--radio|" in l]
def segni(): return {int(l.split()[0]): int(l.split()[1]) for l in (rd(DOC+"/.podcast") or "").split("\n")[:-1]}
def ident(u):
    h = 5381
    for c in u.split("?")[0].encode(): h = (h*33 + c) & 0xffffffff
    return h & 0x7fffffff | 1
MIO = ident("http://mp3/storia/0.mp3"); BYTE = 16000
RADIO, MENO, PLAY, PIU, SEGUI, BRANI, CERCA, TOP, MIEI, INDIETRO = (945, 740), (357, 740), (505, 740), (653, 740), (796, 740), (945, 740), (367, 740), (550, 740), (758, 740), (210, 740)
voce = lambda i: (400, 139+i*66); punt = lambda i: (400, 257+i*66)
def corpo(): return region(fb(), 12, 100, 1000, 600)
p = subprocess.Popen([EXE], stdout=subprocess.DEVNULL, env={})
try:
    time.sleep(.8); tap(*MUSICA); time.sleep(.2); tap(*RADIO); time.sleep(.2); tap(945, 740); check("Podcast: chi non ne segue nessuno vede i piu' ascoltati, passando dal PC", wait(lambda: testo("pc") == [["http://127.0.0.1:3128", "pc", ""]]), testo("pc"))
    time.sleep(.6); top = corpo(); shot("p01-catalogo"); tap(400, 68); time.sleep(.2); scrivi("scie"); shot("p02-cerca"); tap(*IT["\n"]) if "\n" in IT else tap(936, 563); check("la ricerca", wait(lambda: testo("pc")[-1][2] == "Scie" or testo("pc")[-1][2] == "scie"), testo("pc")); time.sleep(.6); shot("p02-trovati")
    tap(*CERCA); time.sleep(.2); tap(*TOP); time.sleep(.7); check("I piu' ascoltati: di nuovo l'elenco", corpo() == top)
    tap(*voce(2)); check("un podcast senza MP3: si avvisa e si resta nel catalogo", wait(lambda: len(testo("pf")) == 1)); time.sleep(.6); shot("p03-rotto"); time.sleep(3.2); check("il catalogo c'e' ancora", corpo() == top)
    tap(*voce(0)); check("si chiedono le puntate, con l'indirizzo intero", wait(lambda: len(testo("pf")) == 2 and testo("pf")[-1][2] == "http://feed/storia?x=1&y=2"), testo("pf")); time.sleep(.7); shot("p04-puntate"); el = corpo(); check("si vedono le puntate", el != top)
    tap(*SEGUI); time.sleep(.3); check("Segui: scritto nei Documenti", rd(DOC+"/podcast.txt") == "Storia in breve|http://feed/storia?x=1&y=2\n", rd(DOC+"/podcast.txt"))
    tap(*punt(0)); check("la puntata si scarica e suona", suona() and flussi()[0][:1] + flussi()[0][2:] == ["http://127.0.0.1:3128", "0"] and flussi()[0][1].startswith("http://mp3/storia/0.mp3?k="), flussi()); time.sleep(1); shot("p05-suona")
    n = len(flussi()); tap(*PIU); check("+30 s: riparte da li'", wait(lambda: len(flussi()) == n+1) and 480000 < int(flussi()[-1][2]) < 620000 and suona(), flussi()[-1:])
    n = len(flussi()); tap(*MENO); check("-15 s", wait(lambda: len(flussi()) == n+1) and 230000 < int(flussi()[-1][2]) < 400000 and suona(), flussi()[-1:])
    n = len(flussi()); tap(600, 162); check("la barra del tempo salta a meta'", wait(lambda: len(flussi()) == n+1) and 900000 < int(flussi()[-1][2]) < 1050000 and suona(), flussi()[-1:]); shot("p06-meta")
    tap(*PLAY); check("Pausa: silenzio", tace()); check("e il punto e' scritto", MIO in segni() and 58 <= segni()[MIO] <= 68, segni()); time.sleep(.3); shot("p07-pausa"); s0 = segni()[MIO]
    n = len(flussi()); tap(*PLAY); check("Riproduci: continua da li'", suona() and len(flussi()) == n+1 and abs(int(flussi()[-1][2]) - s0*BYTE) < 40000, (flussi()[-1:], s0))
    tap(*HOME); check("continua fuori dall'app", suona()); shot("p08-home"); tap(500, 15); shot("p09-centro"); n = len(flussi()); tap(*bi("B_CCNEXT")); check("›› nel centro di controllo: +30 s", wait(lambda: len(flussi()) == n+1) and int(flussi()[-1][2]) > (s0+28)*BYTE, flussi()[-1:]); tap(*bi("B_CCPLAY")); check("pausa dal centro", tace()); tap(200, 600)
    check("a meno di 20 secondi dalla fine vale come ascoltata" if segni()[MIO] == -1 else "il punto si aggiorna", segni()[MIO] == -1 or segni()[MIO] > s0 + 25, segni())
    # ---- interfaccia riaperta: il punto e i podcast seguiti restano
    p.kill(); p.wait(); time.sleep(.6); wr(DOC+"/.podcast", f"{MIO} 70\n12345 33\n"); p = subprocess.Popen([EXE], stdout=subprocess.DEVNULL, env={}); time.sleep(.8)
    k = len(testo("pc")); tap(*MUSICA); tap(*RADIO); tap(945, 740); time.sleep(.5); shot("p10-i-tuoi"); check("Podcast: ora si vedono quelli seguiti, senza chiedere il catalogo", len(testo("pc")) == k)
    tap(*voce(0)); check("si aprono le puntate", wait(lambda: len(testo("pf")) == 3)); time.sleep(.7); shot("p11-restano"); n = len(flussi()); tap(*punt(0))
    check("la puntata lasciata a meta' riprende tre secondi prima", wait(lambda: len(flussi()) == n+2, 6) and flussi()[n][2] == "0" and abs(int(flussi()[-1][2]) - 67*BYTE) < 5000 and suona(), flussi()[n:])
    tap(*punt(1)); check("un'altra puntata", wait(lambda: flussi()[-1][1].startswith("http://mp3/storia/1.mp3")) and suona()); check("quella di prima e' segnata", 66 <= segni()[MIO] <= 75, segni()); tap(*punt(1)); check("toccando quella che suona: pausa", tace()); tap(*punt(1)); check("e di nuovo", suona())
    tap(*HOME); tap(*OROL); tap(742, 740); time.sleep(.2); tap(512, 636); time.sleep(.2); shot("p20-timer"); [tap(309, 452) for _ in range(4)]; tap(367, 556); t0 = time.time(); time.sleep(.3); shot("p21-silenzio")      # quattro volte -1 min: ne resta uno
    tap(*HOME); check("col timer avviato si ascolta ancora", suona()); check("allo scadere si ferma, senza suonare", wait(tace, 66) and 55 < time.time()-t0 < 66 and not os.path.exists(RUN+"/suoni"), (time.time()-t0, rd(RUN+"/suoni"))); shot("p22-finito")
    tap(*MUSICA); time.sleep(.3); tap(*PLAY); check("poi riprende", suona())
    n = len(flussi()); tap(970, 162); check("verso la fine", wait(lambda: len(flussi()) > n)); check("finita: si ferma e resta segnata", wait(lambda: segni().get(ident("http://mp3/storia/1.mp3")) == -1, 14) and tace(), segni()); time.sleep(.4); shot("p12-ascoltata")
    tap(*SEGUI); time.sleep(.3); check("Seguito: si toglie", rd(DOC+"/podcast.txt") == "", rd(DOC+"/podcast.txt")); tap(*SEGUI); time.sleep(.3)
    tap(*INDIETRO); time.sleep(.4); shot("p13-indietro"); tap(*TOP); time.sleep(.7); shot("p14-seguito"); tap(*voce(1)); time.sleep(1); tap(*SEGUI); time.sleep(.3); check("un nome con | non rompe il file", (rd(DOC+"/podcast.txt") or "").endswith("Scienza / tutti i giorni|http://feed/scienza\n"), rd(DOC+"/podcast.txt"))
    tap(*INDIETRO); time.sleep(.4); tap(*MIEI); time.sleep(.4); shot("p15-due"); tap(*INDIETRO); time.sleep(.3); shot("p16-radio"); tap(796, 740); time.sleep(.3); shot("p17-brani"); tap(*RADIO); tap(945, 740); time.sleep(.4)
    tap(*TOP); time.sleep(.6); tap(*voce(3)); time.sleep(.8); shot("p18-vuoto"); check("nessuna puntata: niente crisi", p.poll() is None); tap(505, 740); tap(*punt(0)); time.sleep(.3); check("e i tocchi non fanno danni", p.poll() is None)
    wr(RUN+"/sensori", "300 0 16000"); time.sleep(1.6); shot("p19-verticale"); check("in verticale", p.poll() is None); wr(RUN+"/sensori", "300 -16000 0"); time.sleep(1.2)
finally:
    p.kill(); p.wait(); time.sleep(.8)
    check("chiusa l'interfaccia non resta niente di acceso", subprocess.run(["pgrep", "-f", RUN+"/ns/musica"], capture_output=True).returncode != 0)
    subprocess.run(["pkill", "-f", RUN+"/ns/musica"])
print("ERRORI:", bad); sys.exit(bad != 0)
