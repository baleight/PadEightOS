#!/usr/bin/env python3
"""Prova la Radio dentro Musica: lettore vero, "nsfb --radio" finto, /bin/suono finto. Stessi strumenti e argomenti di
test_ipadui.py."""
import os, socket
_s = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "test_ipadui.py"), encoding="utf-8").read()
exec(compile(_s[:_s.index("p = subprocess.Popen([EXE]")], "test_ipadui.py", "exec"))
ARC = RUN+"/arc"; MUS = ARC+"/Musica"
for d in (DOC, MUS): os.makedirs(d, exist_ok=True)
qui = os.path.dirname(os.path.abspath(__file__))
subprocess.run(["gcc", "-O2", "-w", "-o", RUN+"/ns/musica", RAD+"/musica/musica.c"], check=True)
def ff(*a): subprocess.run(["ffmpeg", "-loglevel", "error", "-y", *a], check=True)
ff("-f", "lavfi", "-i", "sine=frequency=330:duration=30", f"{MUS}/Un brano.mp3")
ff("-f", "lavfi", "-i", "sine=frequency=600:sample_rate=48000:duration=4", "-b:a", "128k", RUN+"/onda.mp3")
open(RUN+"/ns/nsfb", "w").write(f"""#!{sys.executable} -I
import os, sys, time
open("{RUN}/radio.arg", "a").write("%d %s\\n" % (os.getpid(), " ".join(["--radio", sys.argv[3], *sys.argv[5:]])))
if sys.argv[1:3] != ["--app", "musica"] or sys.argv[4] != "radio" or sys.argv[5].endswith("morta"): sys.exit(1)
d = open("{RUN}/onda.mp3", "rb").read()
os.write(3, b"R Cantante - Il titolo di adesso\\n")
n = 0
try:
    while True:
        os.write(1, d[n % len(d): n % len(d) + 4000]); n += 4000
        if n > 40000: time.sleep(0.25)
except OSError: pass
""")
os.chmod(RUN+"/ns/nsfb", 0o755)
for f in ("radio.arg", "wifi.ok"):
    if os.path.exists(RUN+"/"+f): os.remove(RUN+"/"+f)
with open(DOC+"/radio.txt", "w") as f: f.write("# riga di commento\nMia radio|http://radio/mia\nSenza indirizzo\nRotta|http://radio/morta\nStrana|file:///etc/passwd\n")
open(RUN+"/ns/suono", "w").write("#!/bin/sh\n"); os.chmod(RUN+"/ns/suono", 0o755)
wr(RUN+"/suono.stato", "ok\n")
ricevuti = [0]
srv = socket.socket(socket.AF_UNIX); srv.bind(RUN+"/suono.sock"); srv.listen(8)
def leggi(c):
    while (d := c.recv(65536)): ricevuti[0] += len(d)
def accetta():
    while True: threading.Thread(target=leggi, args=(srv.accept()[0],), daemon=True).start()
threading.Thread(target=accetta, daemon=True).start()
def suona(t=4):
    def f():
        a = ricevuti[0]; time.sleep(.4); return ricevuti[0] - a > 30000
    return wait(f, t)
def tace():
    time.sleep(.6); a = ricevuti[0]; time.sleep(.6); return ricevuti[0] == a
def avvii(): return (rd(RUN+"/radio.arg") or "").split("\n")[:-1]
def vivo(pid):
    try: return open(f"/proc/{pid}/stat").read().split()[2] != "Z"
    except OSError: return False
def conf(i): return (rd(RUN+"/ui.conf") or "").split()[i] if len((rd(RUN+"/ui.conf") or "").split()) > i else None
RADIO, BRANI, PREC, PLAY, SUCC = (945, 740), (796, 740), (357, 740), (505, 740), (653, 740)
riga = lambda i: (300, 247+i*46)
def carta(): return region(fb(), 24, 46, 980, 168)
p = subprocess.Popen([EXE], stdout=subprocess.DEVNULL, env={})
try:
    time.sleep(.8); check("avvio", p.poll() is None)
    tap(*MUSICA); time.sleep(.3); brani = fb(); shot("r01-brani")
    tap(*RADIO); time.sleep(.3); elenco = fb(); shot("r02-radio"); check("Radio: si vedono le stazioni", region(elenco, 0, 224, 1024, 400) != region(brani, 0, 224, 1024, 400))
    tap(*riga(0)); check("la stazione dell'utente e' la prima: suona", suona(), avvii())
    check("il lettore chiede il collegamento passando dal PC", avvii() and avvii()[-1].split(" ", 1)[1] == "--radio http://127.0.0.1:3128 http://radio/mia", avvii())
    time.sleep(.6); con_titolo = carta(); shot("r03-suona"); check("il riquadro cambia: stazione e titolo", con_titolo != region(elenco, 24, 46, 980, 168))
    check("l'ultima stazione resta nelle impostazioni", conf(18) == "1", rd(RUN+"/ui.conf"))
    pid = int(avvii()[-1].split()[0]); tap(*PLAY); check("Pausa: silenzio e collegamento chiuso", tace() and wait(lambda: not vivo(pid))); shot("r04-pausa")
    tap(*PLAY); check("Riproduci: si ricollega", suona() and len(avvii()) == 2, avvii())
    tap(*HOME); check("continua anche fuori dall'app", suona()); shot("r05-home")
    tap(500, 15); shot("r06-centro"); tap(*bt("pause_f")); check("pausa dal centro di controllo", tace()); tap(*bt("play_arrow_f")); check("riprende", suona()); tap(200, 600)
    open(RUN+"/wifi.ok", "w").close()
    tap(*MUSICA); time.sleep(.3); check("rientrando in Musica si ritrova la Radio", region(fb(), 0, 224, 1024, 300) != region(brani, 0, 224, 1024, 300))
    tap(*SUCC); check("avanti: la stazione seguente (la rotta), senza proxy col Wi-Fi", wait(lambda: any(a.endswith("--radio - http://radio/morta") for a in avvii())), avvii())
    check("se non risponde si avvisa e ci si ferma", wait(lambda: sum(a.endswith("morta") for a in avvii()) == 4, 14) and tace(), len(avvii())); shot("r07-rotta")
    os.remove(RUN+"/wifi.ok")
    n = len(avvii()); tap(*riga(2)); check("la terza e' la prima di fabbrica (le righe sbagliate si saltano)", wait(lambda: len(avvii()) > n and avvii()[-1].endswith("https://icestreaming.rai.it/1.mp3")), avvii()[-1:]); check("e suona", suona()); shot("r08-rai")
    check("salvata la terza", wait(lambda: conf(18) == "3"), conf(18))
    pid = int(avvii()[-1].split()[0]); tap(*BRANI); time.sleep(.3); check("tornando ai Brani la radio continua", suona() and vivo(pid)); shot("r09-brani-con-radio")
    tap(*riga(0)); check("un brano ferma la radio e suona", wait(lambda: not vivo(pid)) and suona()); shot("r10-brano")
    n = len(avvii()); tap(*RADIO); time.sleep(.3); tap(*riga(2)); check("e dalla radio si torna alla stazione", wait(lambda: len(avvii()) > n) and suona())
    tap(*HOME); tap(500, 15); tap(938, 102); check("a schermo spento la radio continua", suona())
finally:
    pid = int(avvii()[-1].split()[0]) if avvii() else 0
    p.kill(); p.wait(); time.sleep(.8)          # anche uccisa di colpo: il lettore vede chiudersi il comando
    check("chiusa l'interfaccia non resta niente di acceso", subprocess.run(["pgrep", "-f", RUN+"/ns/musica"], capture_output=True).returncode != 0 and not (pid and vivo(pid)))
    subprocess.run(["pkill", "-f", RUN+"/ns/musica"])
print("ERRORI:", bad); sys.exit(bad != 0)
