"""wall_testa.py - quello che le prove di Wallpaper hanno in comune: i suoi due programmi veri (wall.c e motore.c, coi controlli di gcc) e un sito finto (sfondi_finti.py)."""
import os
_q = os.path.dirname(os.path.abspath(__file__)); _s = open(_q+"/test_ipadui.py", encoding="utf-8").read()
exec(compile(_s[:_s.index("p = subprocess.Popen([EXE]")], "test_ipadui.py", "exec"))
shutil.rmtree(DOC, ignore_errors=True); os.makedirs(DOC); NS = RUN+"/ns"; OUT, CONF = DOC+"/.wallpaper.img", DOC+"/.wallpaper"; SF = RUN+"/sfondi"; ENV = {"ASAN_OPTIONS": "detect_leaks=0"}
r = subprocess.run(["gcc", "-g", "-O1", "-w", "-fsanitize=address,undefined", "-o", NS+"/wall", RAD+"/wallpaper/wall.c", "-ljpeg", "-lpng", "-lm"], capture_output=True, text=True); check("wall si compila", r.returncode == 0, r.stderr[-400:])
open(RUN+"/nsfb.c", "w").write('#include "motore.c"\nint main(int c, char **v) { setenv("WALL_BASE", "http://127.0.0.1:18091/gallery", 1); return c > 3 && !strcmp(v[1], "--app") && !strcmp(v[2], "wallpaper") ? motore(c - 3, v + 3) : 9; }\n')      # al posto del browser: solo il motore, con la curl del PC
r = subprocess.run(["gcc", "-g", "-O1", "-w", "-fsanitize=address,undefined", "-I"+RAD+"/app/wallpaper", "-I"+_q+"/../browser", "-o", NS+"/nsfb", RUN+"/nsfb.c", "-lcurl"], capture_output=True, text=True); check("motore si compila", r.returncode == 0, r.stderr[-400:])
subprocess.run(["gcc", "-O2", "-w", "-o", NS+"/foto", FOTO, "-ljpeg", "-lpng"], check=True)
FILM = [(a, b, int(c)) for a, b, c in re.findall(r'\{"(\w+)", "([^"]+)", (\d+)\}', open(RAD+"/app/wallpaper/elenco.h", encoding="utf-8").read())]
sito = subprocess.Popen([sys.executable, "-I", _q+"/sfondi_finti.py", RUN, "18091"]); wait(lambda: os.path.exists(RUN+"/sfondi.pronto"), 15); wr(RUN+"/wifi.ok", "1")
def modo(s): wr(RUN+"/sfondi.modo", s)
def chieste(da=0): return [l.split("|")[0] for l in (rd(RUN+"/sfondi.chieste") or "").split("\n")[:-1]][da:]
S_WP = 220; B_WP = 3400; TUTTE, MIE, SU, GIU, OK_, VIA, SF_, CEL = [B_WP+i for i in (1, 2, 3, 4, 5, 6, 7, 11)]
def S(): r = (rd(RUN+"/pulsanti") or "").split("\n"); return int(r[-2][5:]) if len(r) > 1 and r[-2].startswith("fine|") else -1
def pix(x, y): d = fb(); o = (y*W+x)*4; return int.from_bytes(d[o:o+4], "little") & 0xffffff
def st(n): return next(("norm acc red key mod on tile row sw off out txt ico find chip chon fab dis".split()[b[1]] for b in pulsanti() if b[0] == n), None)
def vivi(che="wall"): return subprocess.run(["pgrep", "-f", NS+"/"+che], capture_output=True).returncode == 0
def conf_(): return (rd(CONF) or "").split("\n")
def avvia(): global p; p = subprocess.Popen([EXE], stdout=subprocess.DEVNULL, env=ENV); time.sleep(.8)
def alive(): return p.poll() is None
def pronta(): return wait(lambda: st(OK_) == "acc", 10)
def celle(): return len([b for b in pulsanti() if b[0] >= CEL])
def riq(): return region(fb(), 200, 60, 600, 480)
def sfondo_(): return open(RUN+"/sfondo.raw", "rb").read() if os.path.exists(RUN+"/sfondo.raw") else b""
def messo(prima): return wait(lambda: os.path.exists(OUT) and len(sfondo_()) == W*H*4 and sfondo_() != prima, 10)
def fai(q, colore, w, h): subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-f", "lavfi", "-i", f"{colore}:s={w}x{h}", "-frames:v", "1", "-q:v", "2", q], check=True)
def piene(n=12, v=None): v = ruolo("BOX_HIGH"); return all(pix(16+i % 4*250+60, 50+i//4*220+60) != v for i in range(n))
def scaricate(e): return sorted(f for f in (os.listdir(SF) if os.path.isdir(SF) else []) if f.endswith(e))
def film(k): tap(*bi(CEL+k)); return wait(lambda: len(scaricate(".png")) > 1)
