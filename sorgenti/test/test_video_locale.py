#!/usr/bin/env python3
"""Prova il lettore di file .ipv (video.c) e il convertitore di archivio.py sul PC, con un suono finto.
Uso: test_video_locale.py <video.host> <cartella>"""
import array, mmap, os, socket, struct, subprocess, sys, threading, time
os.dup2(os.open(os.devnull, os.O_RDWR), 100); os.dup2(100, 3)      # il descrittore 3 resta prenotato per gli eventi
EXE, D = map(os.path.abspath, sys.argv[1:3]); sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "../.."))
import archivio
SRC, IPV, SHM, SOCK = D+"/film.mkv", D+"/film.ipv", D+"/video.fb", D+"/suono.sock"
# 6 secondi: il rosso dice in che secondo si e' (20, 60, 100...), un tono che sale
subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-f", "lavfi", "-i", "color=s=640x360:r=25:d=6,format=rgb24,geq=r='40*floor(T)+20':g=100:b=200",
                "-f", "lavfi", "-i", "aevalsrc='0.4*sin(2*PI*(300+100*t)*t)|0.3*sin(2*PI*500*t)':s=48000:d=6", "-c:v", "ffv1", "-c:a", "pcm_s16le", SRC], check=True)
archivio.converti(SRC, IPV)
rif = D+"/rif.wav"
subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", SRC, "-map", "0:a", "-af", "aresample=async=1:first_pts=0", "-ac", "2", "-ar", "48000", "-c:a", "adpcm_ima_wav", "-block_size", "1024", rif], check=True)
PCM = subprocess.run(["ffmpeg", "-loglevel", "error", "-i", rif, "-f", "s16le", "-"], check=True, capture_output=True).stdout
bad = 0
def check(name, ok, extra=""):
    global bad; bad += not ok; print("OK  " if ok else "ERR ", name, extra if not ok else "", flush=True)
hdr = struct.unpack("<4sHHIIIIQQ", open(IPV, "rb").read(40))
check("convertito: testata", hdr[0] == b"IPV1" and hdr[1:4] == (640, 360, 20) and 118 <= hdr[4] <= 121 and 283 <= hdr[5] <= 286 and hdr[6] == 1024, hdr)
def da_blocco(dati, primo=0, quanti=8):
    """il blocco (da 1017 campioni) da cui parte l'audio mandato a suono, o None. ffmpeg ricostruisce l'ADPCM con un
    arrotondamento un po' diverso dal nostro (che e' quello del suo compressore): si tollera uno scarto di 64 su 32768"""
    x = array.array("h", bytes(dati[:len(dati)//2*2]))
    for k in range(primo, primo+quanti):
        r = array.array("h", PCM[k*4068:k*4068+len(x)*2])
        if len(r) == len(x) and all(-64 <= a-b <= 64 for a, b in zip(x, r)): return k

flussi = []                                     # un elenco [istante, byte] per ogni collegamento a suono
s = socket.socket(socket.AF_UNIX); s.bind(SOCK); s.listen(8)
def suono():
    while True:
        try: c, _ = s.accept()
        except OSError: return
        f = [time.monotonic(), bytearray()]; flussi.append(f)
        def leggi(c=c, f=f):
            while b := c.recv(65536): f[1] += b
        threading.Thread(target=leggi, daemon=True).start()
threading.Thread(target=suono, daemon=True).start()

class Lettore:
    def __init__(s, *a, file=IPV, server=("-", "0")):
        if os.path.exists(SHM): os.remove(SHM)
        r, w = os.pipe()
        os.dup2(w, 3); os.close(w)
        s.p = subprocess.Popen([EXE, *server, file, *a], stdin=subprocess.PIPE, pass_fds=[3], env={"NSIPAD_SHM": SHM, "SUONO_SOCK": SOCK})
        os.dup2(100, 3); s.ev = []; s.fd = r; s.m = None
        def leggi():
            b = b""
            while d := os.read(r, 4096):
                b += d
                while b"\n" in b:
                    l, b = b.split(b"\n", 1); l = l.decode(); s.ev.append((time.monotonic(), l))
                    if l.startswith("D "):
                        try: s.cmd("N")
                        except OSError: pass
        s.t = threading.Thread(target=leggi, daemon=True); s.t.start()
    def cmd(s, c): s.p.stdin.write((c+"\n").encode()); s.p.stdin.flush()
    def righe(s, t=""): return [l for _, l in s.ev if l.startswith(t)]
    def px(s, x, y):
        if not s.m: s.m = mmap.mmap(os.open(SHM, os.O_RDONLY), 768*932*4, prot=mmap.PROT_READ)
        return struct.unpack_from("<I", s.m, (y*s.W+x)*4)[0]
    def rosso(s, x=None, y=None): return (s.px(s.W//2 if x is None else x, s.cy if y is None else y) >> 16) & 255
    W, cy = 1024, 338
    def aspetta(s, f, t=4):
        e = time.monotonic()+t
        while time.monotonic() < e:
            if f(): return True
            time.sleep(.02)
        return f()
    def pos(s): return int(s.righe("P ")[-1].split()[1]) if s.righe("P ") else -1

def secondo(r): return round((r-20)/40)
t0 = time.monotonic(); v = Lettore("1", "1024", "1024", "676")
check("parte", v.aspetta(lambda: "L 0" in v.righe()), v.righe())
check("ingrandito e centrato: 960x540", "D 32 68 960 540" in v.righe("D "), v.righe("D ")[:3])
check("primo secondo", secondo(v.rosso()) == 0 and abs((v.px(512, 338) & 255)-200) < 12, hex(v.px(512, 338)))
check("bordi neri", v.px(5, 338) & 0xffffff == 0 and v.px(512, 20) & 0xffffff == 0)
time.sleep(2.3); check("al secondo giusto dopo 2,3 s", secondo(v.rosso()) == 2, v.rosso())
tot = sum(len(f[1]) for f in flussi); atteso = (time.monotonic()-t0)*192000
check("audio al passo (con poco anticipo)", len(flussi) == 1 and atteso-60000 < tot < atteso+80000, (len(flussi), tot, int(atteso)))
n = len(flussi[0][1]); check("audio uguale a quello di ffmpeg, dall'inizio", n > 100000 and da_blocco(flussi[0][1]) is not None, (n, da_blocco(flussi[0][1][:4000], 0, 200)))
n = len(v.righe("P ")); v.aspetta(lambda: len(v.righe("P ")) > n); tp, pp = [(t, int(l.split()[1])) for t, l in v.ev if l[:2] == "P "][-1]
time.sleep(.2); t1 = time.monotonic(); v.cmd("P 1"); check("pausa", v.aspetta(lambda: v.righe("S ")[-1:] == ["S 1"])); time.sleep(1.3); a, p, r = sum(len(f[1]) for f in flussi), v.pos(), v.rosso(); time.sleep(1.5)
check("la pausa ferma al punto in cui si e' premuto", abs(p - (pp + (t1 - tp)*1000)) < 150, (p, pp + (t1 - tp)*1000))
check("in pausa fermo e zitto", sum(len(f[1]) for f in flussi) == a and v.pos() == p and v.rosso() == r, (a, p, r))
ne = len(v.righe()); v.cmd("J 2"); q = min(4000, p+2000); check("salto in pausa: posizione e immagine nuove (mai oltre 2 s dalla fine)", v.aspetta(lambda: abs(v.pos()-q) < 100 and secondo(v.rosso()) == q//1000), (p, v.pos(), v.rosso()))
check("salto in pausa: l'attesa finisce", v.aspetta(lambda: "L 0" in v.righe()[ne:]), v.righe()[ne:])
p2 = v.pos(); v.cmd("P 0"); check("riprende", v.aspetta(lambda: v.righe("S ")[-1:] == ["S 0"]))
time.sleep(.8); check("il tempo in pausa non conta", p2+400 <= v.pos() <= p2+1100, (p2, v.pos()))
f = flussi[-1]; k0 = p2*48//1017
check("l'audio riparte dal punto giusto", len(flussi) == 2 and len(f[1]) > 50000 and da_blocco(f[1][:40000], k0, 4) is not None, (len(flussi), k0, da_blocco(f[1][:4000], 0, 400), len(f[1])))
k = len(flussi); v.cmd("A 0"); time.sleep(.4); a = sum(len(x[1]) for x in flussi); time.sleep(.4); check("audio spento", sum(len(x[1]) for x in flussi) == a and len(flussi) == k)
v.cmd("A 1"); check("audio riacceso", v.aspetta(lambda: len(flussi) == k+1 and len(flussi[-1][1]) > 20000))
v.cmd("J -10"); check("indietro fino all'inizio", v.aspetta(lambda: v.pos() < 900 and secondo(v.rosso()) == 0), (v.pos(), v.rosso()))
v.cmd("Z 640"); check("schermo piccolo: 1:1", v.aspetta(lambda: "D 192 158 640 360" in v.righe("D ")) and v.px(100, 338) & 0xffffff == 0, v.righe("D ")[-3:])
v.cmd("Z 1024"); v.cmd("O 768 932"); v.W = 768; v.cy = 200
check("in verticale: largo 720, in alto", v.aspetta(lambda: "W 768 932" in v.righe() and "D 24 0 720 405" in v.righe("D ")[-2:]), v.righe()[-6:])
check("finisce da solo", v.aspetta(lambda: v.p.poll() is not None, 12) and v.p.returncode == 0 and "F" in v.righe(), (v.p.poll(), v.righe()[-4:]))
open(D+"/rotto.ipv", "wb").write(b"IPV1" + bytes(100)); v = Lettore("1", "1024", file=D+"/rotto.ipv")
check("file rovinato: messaggio", v.aspetta(lambda: v.p.poll() is not None) and v.p.returncode == 1 and v.righe("E ") and "F" in v.righe(), (v.p.poll(), v.righe()))
# un video verticale non deve uscire dalla striscia del video in orizzontale
subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-f", "lavfi", "-i", "color=c=red:s=1080x1920:d=1", "-c:v", "ffv1", D+"/alto.mkv"], check=True)
archivio.converti(D+"/alto.mkv", D+"/alto.ipv"); v = Lettore("1", "1024", "1024", "676", file=D+"/alto.ipv")
check("video verticale: 324x576 dentro la striscia", v.aspetta(lambda: "D 350 50 324 576" in v.righe("D ")), v.righe("D ")[:4])
v.p.kill()
# YouTube (rete): lo stesso lettore contro tubo.py, con lo stesso filmato al posto di YouTube
amp = socket.socket(); amp.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1); amp.bind(("127.0.0.1", 3130)); amp.listen(8); rete = [0]
def amplificatore():
    while True:
        try: c, _ = amp.accept()
        except OSError: return
        def leggi(c=c):
            try:
                while b := c.recv(1920): rete[0] += len(b); time.sleep(len(b)/192000)
            except OSError: pass
        threading.Thread(target=leggi, daemon=True).start()
threading.Thread(target=amplificatore, daemon=True).start()
sys.argv = ["tubo.py", "127.0.0.1", "3199", "127.0.0.1"]; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))+"/../servizi")
import tubo
tubo.info = lambda v: {"titolo": "x", "durata": 6000, "da": 0, "f": [(SRC, {}, True, True)]}
srv = tubo.Srv(("127.0.0.1", 3199), tubo.Req); threading.Thread(target=srv.serve_forever, daemon=True).start()
v = Lettore("1", "1024", "1024", "676", file="AAAAAAAAAAA", server=("127.0.0.1", "3199")); v.W = 1024
check("rete: parte", v.aspetta(lambda: "L 0" in v.righe() and rete[0] > 0, 8), v.righe()[-4:]); time.sleep(.3)
v.cmd("P 1"); check("rete: pausa", v.aspetta(lambda: "S 1" in v.righe())); time.sleep(1.2); ne, a = len(v.righe()), rete[0]
v.cmd("J 3"); check("rete: salto in pausa, l'attesa finisce", v.aspetta(lambda: "L 0" in v.righe()[ne:], 8), v.righe()[ne:])
time.sleep(1); check("rete: immagine nuova, ancora in pausa e zitto", secondo(v.rosso(512, 338)) == 3 and "S 0" not in v.righe()[ne:] and rete[0] == a, (v.rosso(512, 338), rete[0]-a, v.righe()[ne:]))
n = len(v.righe("D ")); time.sleep(.6); check("rete: fotogrammi fermi", len(v.righe("D ")) == n, v.righe("D ")[n:])
ne = len(v.righe()); v.cmd("P 0"); check("rete: riprende con l'audio", v.aspetta(lambda: rete[0] > a + 20000 and len(v.righe("D ")) > n + 5, 8), (rete[0]-a, v.righe()[ne:][:8]))
v.p.kill(); srv.shutdown(); amp.close(); s.close()
sys.exit(bad != 0)
