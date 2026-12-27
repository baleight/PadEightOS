#!/usr/bin/env python3
"""test_musica.py ESEGUIBILE CARTELLA - il lettore di musica con un finto /bin/suono: durata, posizione, pausa, salto,
brano successivo, frequenza giusta dopo il ricampionamento, file rotti."""
import os, select, socket, struct, subprocess, sys, threading, time, wave
EXE, W = sys.argv[1], sys.argv[2]
ok = ko = 0
def check(n, c):
    global ok, ko
    if c: ok += 1; print("  [OK]", n)
    else: ko += 1; print("  [ERR]", n)
def gen(n, args): subprocess.run(["ffmpeg", "-loglevel", "error", "-y"] + args + [f"{W}/{n}"], check=True)
def tono(hz, rate, ch, sec): return ["-f", "lavfi", "-i", f"sine=frequency={hz}:sample_rate={rate}:duration={sec}", "-ac", str(ch)]
gen("a.mp3", tono(440, 44100, 2, 6)); gen("b.mp3", tono(1000, 22050, 1, 3) + ["-metadata", "title=prova"])
gen("c.wav", tono(600, 8000, 1, 2)); gen("d.mp3", tono(500, 48000, 2, 3) + ["-q:a", "4"])
open(f"{W}/rotto.mp3", "wb").write(os.urandom(5000))

SOCK = f"{W}/suono.sock"; conn = []
srv = socket.socket(socket.AF_UNIX); srv.bind(SOCK); srv.listen(4)
def leggi(c, b):
    while True:
        d = c.recv(65536)
        if not d: break
        b += d
def accetta():
    while True:
        c, _ = srv.accept(); b = bytearray(); conn.append(b); threading.Thread(target=leggi, args=(c, b), daemon=True).start()
threading.Thread(target=accetta, daemon=True).start()

p = subprocess.Popen(["sh", "-c", 'exec "$0" 3>&1 1>/dev/null', EXE], stdin=subprocess.PIPE, stdout=subprocess.PIPE, env={"SUONO_SOCK": SOCK})
buf = b""; eventi = []
def aspetta(t):
    global buf
    fine = time.time() + t
    while True:
        r = select.select([p.stdout], [], [], max(0, fine - time.time()))[0]
        if not r: break
        d = os.read(p.stdout.fileno(), 4096)
        if not d: break
        buf += d
        while b"\n" in buf: l, buf = buf.split(b"\n", 1); eventi.append(l.decode())
def cmd(s): p.stdin.write((s + "\n").encode()); p.stdin.flush()
def stato():
    for e in reversed(eventi):
        if e[:2] == "P ": return [int(x) for x in e.split()[1:]]
    return [-1, -1, -1, -1]
def hz(b, da, a):       # frequenza dai passaggi per lo zero del canale sinistro, fra i secondi da e a
    s = struct.unpack(f"<{(len(b)//4)*2}h", bytes(b[:len(b)//4*4]))[0::2][int(da*48000):int(a*48000)]
    return sum(1 for x, y in zip(s, s[1:]) if x < 0 <= y) / (len(s) / 48000) if s else 0
try:
    cmd("L"); [cmd(f"A {W}/{n}") for n in ("a.mp3", "b.mp3", "c.wav", "rotto.mp3", "d.mp3")]; cmd("G 0"); aspetta(1.6)
    i, pos, dur, pa = stato(); check(f"suona il primo, durata {dur} ms", i == 0 and 5900 < dur < 6200 and not pa)
    check(f"posizione dopo 1,6 s: {pos}", 900 < pos < 1900)
    n = len(conn[0]); check(f"anticipo di circa 200 ms ({n/192000 - 1.6:.2f} s)", 1.5 < n / 192000 < 2.1)
    check(f"44100 -> 48000: tono a {hz(conn[0], .3, 1.3):.0f} Hz", 436 < hz(conn[0], .3, 1.3) < 444)
    cmd("P 1"); aspetta(.4); a = stato(); aspetta(.8); b = stato(); n = len(conn[0]); aspetta(.5)
    check("pausa: posizione ferma e niente altri campioni", a[3] == 1 and a[1] == b[1] and n == len(conn[0]))
    cmd("P 0"); aspetta(1.2); c = stato(); check(f"ripresa dal punto di pausa ({b[1]} -> {c[1]})", not c[3] and b[1] + 600 < c[1] < b[1] + 1500)
    cmd("S 4000"); aspetta(.7); s = stato(); check(f"salto a 4 s: {s[1]}", 3900 < s[1] < 4900)
    aspetta(2.4); s = stato(); check(f"finito il primo passa al secondo (mono 22050), durata {s[2]}", s[0] == 1 and 2900 < s[2] < 3200)
    aspetta(1.0); check(f"22050 -> 48000: tono a {hz(conn[-1], len(conn[-1])/192000 - .8, len(conn[-1])/192000 - .2):.0f} Hz",
                        990 < hz(conn[-1], len(conn[-1]) / 192000 - .8, len(conn[-1]) / 192000 - .2) < 1010)
    cmd("N"); aspetta(.8); s = stato(); check(f"avanti: WAV di 2 s ({s[2]})", s[0] == 2 and s[2] == 2000)
    n = len(conn[-1]); aspetta(.6); check(f"8000 -> 48000: tono a {hz(conn[-1], len(conn[-1])/192000 - .5, len(conn[-1])/192000 - .1):.0f} Hz",
                        590 < hz(conn[-1], len(conn[-1]) / 192000 - .5, len(conn[-1]) / 192000 - .1) < 610)
    cmd("N"); aspetta(.8); s = stato(); check("il file rotto si salta con un messaggio", s[0] == 4 and any(e.startswith("E ") and "rotto" in e for e in eventi))
    cmd("B"); aspetta(.5); s = stato(); check("indietro all'inizio di un brano: quello prima (rotto escluso)", s[0] == 2)
    cmd("G 0"); aspetta(3.6); cmd("B"); aspetta(.5); s = stato(); check(f"indietro dopo 3 s: ricomincia il brano ({s[1]})", s[0] == 0 and s[1] < 800)
    cmd("G 4"); aspetta(4.2); s = stato(); check("fine della lista: F e pausa", "F" in eventi and s[3] == 1)
    cmd("P 0"); aspetta(.5); s = stato(); check("Riproduci dopo la fine: riparte", s[3] == 0 and s[1] < 900)
    eventi.clear(); cmd("C 1"); cmd("N"); aspetta(.4); x = stato()[0]; cmd("N"); aspetta(.4); y = stato()[0]
    check(f"casuale: brani diversi ({x}, {y})", x != y and x >= 0 and y >= 0)
    cmd("L"); aspetta(.3); check("lista svuotata: processo vivo", p.poll() is None)
    p.stdin.close(); p.wait(3); check("si chiude quando l'interfaccia chiude il comando", p.returncode == 0)
    # ---- web radio, con un finto "nsfb --radio": manda l'MP3 a tempo reale dopo un anticipo, e il titolo sul descrittore 3
    gen("r1.mp3", tono(700, 48000, 2, 4) + ["-b:a", "128k"]); gen("r2.mp3", tono(1500, 48000, 2, 4) + ["-b:a", "128k"])
    finto = f"{W}/radio"
    open(finto, "w").write(f"""#!{sys.executable} -I
import os, sys, time
open("{W}/radio.arg", "a").write("%d %s\\n" % (os.getpid(), " ".join(["--radio", sys.argv[3], *sys.argv[5:]])))
u = sys.argv[5]
if u.endswith("morta"): sys.exit(1)
d = open("{W}/" + u.rsplit("/", 1)[1] + ".mp3", "rb").read()
os.write(3, ("R Canzone " + u.rsplit("/", 1)[1] + "\\n").encode())
n = 0
try:
    while True:
        os.write(1, d[n % len(d): n % len(d) + 4000]); n += 4000
        if n > 40000: time.sleep(0.25)
except OSError: pass
"""); os.chmod(finto, 0o755)
    def avvii(): return open(f"{W}/radio.arg").read().split("\n")[:-1] if os.path.exists(f"{W}/radio.arg") else []
    def vivo(pid): return os.path.exists(f"/proc/{pid}") and open(f"/proc/{pid}/stat").read().split()[2] != "Z"
    eventi.clear(); buf = b""
    p = subprocess.Popen(["sh", "-c", 'exec "$0" 3>&1 1>/dev/null', EXE], stdin=subprocess.PIPE, stdout=subprocess.PIPE, env={"SUONO_SOCK": SOCK, "RADIOBIN": finto})
    k = len(conn); cmd("X http://192.168.7.1:3128"); cmd("A http://radio/r1"); cmd("A http://radio/r2"); cmd("A http://radio/morta"); cmd("G 0"); aspetta(2)
    check("radio: il programma riceve proxy e indirizzo", avvii() and avvii()[0].endswith("--radio http://192.168.7.1:3128 http://radio/r1"))
    check("radio: il titolo arriva", "R Canzone r1" in eventi)
    check("radio: finita l'attesa suona", "B 0" in eventi and len(conn) > k and len(conn[-1]) / 192000 > 1.2)
    check(f"radio: tono a {hz(conn[-1], .3, 1.2):.0f} Hz", 690 < hz(conn[-1], .3, 1.2) < 710)
    s = stato(); check(f"radio: nessuna durata, tempo di ascolto {s[1]}", s[0] == 0 and s[2] == 0 and 1000 < s[1] < 2600 and not s[3])
    pid = int(avvii()[-1].split()[0]); cmd("P 1"); aspetta(.5); n = len(conn[-1]); aspetta(.5)
    check("radio in pausa: collegamento chiuso", stato()[3] == 1 and not vivo(pid) and n == len(conn[-1]))
    cmd("P 0"); aspetta(1.2); check("radio ripresa: si ricollega", len(avvii()) == 2 and stato()[3] == 0 and len(conn[-1]) > 100000)
    cmd("N"); aspetta(1.2); check("radio: avanti passa alla seguente", stato()[0] == 1 and "R Canzone r2" in eventi and 1490 < hz(conn[-1], len(conn[-1])/192000 - .6, len(conn[-1])/192000 - .1) < 1510)
    cmd("B"); aspetta(1.0); check("radio: indietro torna a quella prima anche dopo un po'", stato()[0] == 0)
    cmd("B"); aspetta(.4); check("radio: indietro dalla prima va all'ultima", stato()[0] == 2)
    aspetta(10); check("radio che non risponde: qualche tentativo, poi si avvisa e si ferma",
                       any(e == "E Questa radio non risponde" for e in eventi) and stato()[3] == 1 and sum(a.endswith("/morta") for a in avvii()) == 4)
    cmd("L"); aspetta(.3); check("lista svuotata dopo la radio: processo vivo", p.poll() is None)
    cmd("A http://radio/r1"); cmd("G 0"); aspetta(.8); pid = int(avvii()[-1].split()[0]); p.stdin.close(); p.wait(3)
    aspetta(.3); time.sleep(.3); check("chiudendo, si chiude anche il collegamento", p.returncode == 0 and not vivo(pid))
    # ---- podcast, con un finto "nsfb --radio PROXY URL DA": la riga con la lunghezza, poi il file dal byte DA; un'etichetta ID3 grande in testa
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-f", "lavfi", "-i", "sine=frequency=600:sample_rate=44100:duration=20", "-f", "lavfi", "-i", "sine=frequency=1200:sample_rate=44100:duration=20",
                    "-filter_complex", "[0][1]concat=n=2:v=0:a=1", "-ac", "2", "-b:a", "128k", "-write_xing", "0", "-id3v2_version", "0", f"{W}/pod0.mp3"], check=True)       # 20 s a 600 Hz, poi 20 s a 1200 Hz
    d = open(f"{W}/pod0.mp3", "rb").read(); tag = 300000; id3 = b"ID3\x03\0\0" + bytes([tag >> 21 & 127, tag >> 14 & 127, tag >> 7 & 127, tag & 127])
    open(f"{W}/pod.mp3", "wb").write(id3 + b"\xff\xfb\x90\x64" * (tag // 4) + d)
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", f"{W}/pod0.mp3", "-q:a", "5", f"{W}/vbr.mp3"], check=True)
    finto = f"{W}/podcast"; os.path.exists(f"{W}/radio.arg") and os.remove(f"{W}/radio.arg")
    open(finto, "w").write(f"""#!{sys.executable} -I
import os, sys, time
open("{W}/radio.arg", "a").write("%d %s\\n" % (os.getpid(), " ".join(["--radio", sys.argv[3], *sys.argv[5:]])))
u = sys.argv[5].split("?")[0]; da = int(sys.argv[6])
if u.endswith("morta"): sys.exit(1)
d = open("{W}/" + u.rsplit("/", 1)[1] + ".mp3", "rb").read()
os.write(1, b"%015d\\n" % (0 if "ignota" in sys.argv[5] else len(d))); time.sleep(.2); f = os.fdopen(1, "wb", 0); n = da; cade = "cade" in sys.argv[5] and da < 490000
try:
    while n < len(d):
        n += f.write(d[n:n + 8000])
        if cade and n > 500000: sys.exit(1)
        if n > da + 400000: time.sleep(.1)
except OSError: pass
"""); os.chmod(finto, 0o755)
    eventi.clear(); buf = b""
    p = subprocess.Popen(["sh", "-c", 'exec "$0" 3>&1 1>/dev/null', EXE], stdin=subprocess.PIPE, stdout=subprocess.PIPE, env={"SUONO_SOCK": SOCK, "RADIOBIN": finto})
    def hzfin(s=.6): b = conn[-1]; return hz(b, len(b)/192000 - s - .05, len(b)/192000 - .05)
    cmd("X -"); cmd("L"); cmd("A =39 http://pod/pod"); cmd("G 0"); aspetta(2); s = stato()
    check(f"podcast: durata dalla lunghezza ({s[2]} ms), etichetta saltata, posizione {s[1]}", avvii()[0].endswith("--radio - http://pod/pod 0") and 39500 < s[2] < 40600 and 700 < s[1] < 2100 and 590 < hzfin() < 610)
    cmd("S 25000"); aspetta(1.5); s = stato(); check(f"podcast: salto a 25 s ({s[1]}): riparte dal byte giusto", 25300 < s[1] < 26700 and 1190 < hzfin() < 1210 and abs(int(avvii()[-1].split()[-1]) - tag - 400000) < 6000)
    cmd("P 1"); aspetta(.4); s = stato(); k = len(avvii()); pid = int(avvii()[-1].split()[0]); aspetta(.4); check("podcast in pausa: collegamento chiuso", s[3] == 1 and not vivo(pid))
    cmd("S 15000"); aspetta(.4); check("podcast: salto in pausa, senza collegarsi", stato()[1] == 15000 and stato()[3] == 1 and len(avvii()) == k)
    cmd("P 0"); aspetta(1.5); s = stato(); check(f"podcast: riprende da li' ({s[1]})", 15300 < s[1] < 16700 and 590 < hzfin() < 610 and len(avvii()) == k + 1)
    cmd("P 1"); aspetta(.3); a = stato()[1]; cmd("P 0"); aspetta(1.2); b = stato()[1]; check(f"podcast: pausa e ripresa senza perdere il punto ({a} -> {b})", a + 300 < b < a + 1500)
    eventi.clear(); cmd("S 38500"); aspetta(3); check("podcast: alla fine si ferma, senza passare ad altro", "F" in eventi and stato()[3] == 1 and not any(e[0] == "E" for e in eventi))
    cmd("P 0"); aspetta(1.2); check("podcast: Riproduci dopo la fine ricomincia", stato()[3] == 0 and stato()[1] < 1500)
    cmd("L"); cmd("A =0 http://pod/pod"); cmd("G 0"); cmd("S 30000"); aspetta(2.2); s = stato(); check(f"podcast: aperto da meta' ({s[1]} di {s[2]}), anche senza durata dichiarata", 30300 < s[1] < 32300 and 39500 < s[2] < 40600 and 1190 < hzfin() < 1210)
    cmd("L"); cmd("A =40 http://pod/vbr"); cmd("G 0"); aspetta(1.2); s = stato(); cmd("S 30000"); aspetta(1.3); check(f"podcast a flusso variabile: durata vera {s[2]}, salto {stato()[1]}", 39800 < s[2] < 40300 and 30000 < stato()[1] < 31600 and 1190 < hzfin() < 1210)
    cmd("L"); k = len(avvii()); cmd("A =40 http://pod/pod?cade"); cmd("G 0"); aspetta(1); cmd("S 9000"); aspetta(6); s = stato(); x = [int(a.split()[-1]) for a in avvii()[k:]]
    check(f"podcast: caduto il collegamento, si continua da dove era arrivato ({x}, {s[1]})", len(x) == 3 and 440000 < x[1] < 450000 and 490000 < x[2] < 509000 and not s[3] and 12000 < s[1] < 15500 and not any(e[0] == "E" for e in eventi))
    cmd("L"); cmd("A =40 http://pod/pod?ignota"); cmd("G 0"); aspetta(1.3); s = stato(); check(f"podcast senza lunghezza: vale la durata dichiarata ({s[2]})", s[2] == 40000 and s[1] > 300)
    eventi.clear(); cmd("L"); cmd("A =40 http://pod/morta"); cmd("G 0"); aspetta(9.5); check("podcast che non si scarica: avviso e pausa", any(e.startswith("E La puntata") for e in eventi) and stato()[3] == 1)
    p.stdin.close(); p.wait(3)
finally:
    if p.poll() is None: p.kill()
print(f"{ok} OK, {ko} ERR"); sys.exit(1 if ko else 0)
