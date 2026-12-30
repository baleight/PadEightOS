"""spe_testa.py - quello che test_spotifeight.py e test_ascolto.py hanno in comune: l'interfaccia col programma yt finto (yt_finto.py e spe_finto.py)."""
import os
_s = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "test_ipadui.py"), encoding="utf-8").read()
exec(compile(_s[:_s.index("p = subprocess.Popen([EXE]")], "test_ipadui.py", "exec"))
qui = os.path.dirname(os.path.abspath(__file__)); SPD = DOC+"/SpotifEight"; CMD, MODO = RUN+"/ns/yt.cmd", RUN+"/ns/yt.modo"
_f = open(qui+"/yt_finto.py", encoding="utf-8").read(); open(RUN+"/ns/yt", "w").write(f"#!{sys.executable} -IS\n"+_f[:_f.index("# ---- yt servizio")]+open(qui+"/spe_finto.py", encoding="utf-8").read()); os.chmod(RUN+"/ns/yt", 0o755)
wr(RUN+"/wifi.ok", "1"); wr(MODO, ""); S_SP, S_SA = 200, 201
_n = re.search(r"enum \{ B_SPOT.*?\};", open(qui+"/../app/spotifeight/spotifeight.c", encoding="utf-8").read(), re.S).group().replace("B_APP", "2000"); X = {}          # i numeri dei pulsanti, dai sorgenti
for _v in re.findall(r"(B_\w+)(?: = ([^,}]+))?", _n): X[_v[0][2:]] = eval(re.sub(r"B_(\w+)", r"X['\1']", _v[1])) if _v[1] else max(X.values())+1
def S(): r = (rd(RUN+"/pulsanti") or "").split("\n"); return int(r[-2][5:]) if len(r) > 1 and r[-2].startswith("fine|") else -1
def righe_(): return (rd(CMD) or "").split("\n")[:-1]
def quanti(): return len(righe_())
def ord_(chi, da=0): return [l.split(" ", 1)[1] for l in righe_()[da:] if l.startswith(chi)]        # b = brani, a = ascolta ("ID comando"), avvio
def arriva(testo, chi="b", da=0, t=4): return wait(lambda: any(testo in l for l in ord_(chi, da)), t)
def ce_n(n): return any(b[0] == n for b in pulsanti())
def quale(n): return next((b for b in pulsanti() if b[0] == n), None)
def serie(n, k=200): return sorted((b for b in pulsanti() if n <= b[0] < n+k), key=lambda b: b[0])
def file_(n): return [r.split("\t") for r in (rd(SPD+"/"+n) or "").split("\n") if r]
def modo(s=""): wr(MODO, s)
def tasto(m): wr(RUN+"/tasti", str(m)); time.sleep(.2); wr(RUN+"/tasti", "0"); time.sleep(.4)       # 1 Home, 2 Power
def gira(x, y): wr(RUN+"/sensori", f"300 {x} {y}"); time.sleep(1)
def vivi(che): return [l for l in subprocess.run(["ps", "ax", "-o", "pid=,args="], capture_output=True, text=True).stdout.split("\n") if RUN+"/ns/yt "+che in l]
def suona(): return [l.split()[-2] for l in vivi("ascolta")]
def avviati(da=0): return [l.split()[1] for l in ord_("avvio ascolta", da)] if 0 else [l.split()[2] for l in righe_()[da:] if l.startswith("avvio ascolta")]
def ident(k): return f"brano{k:06d}"
p = subprocess.Popen([EXE], stdout=subprocess.DEVNULL, env={})
def alive(): return p.poll() is None
def titolo(): return [b[6] for b in pulsanti()]
def togli_avviso(t=2.6): time.sleep(t)
def riavvia():
    global p
    os.kill(p.pid, signal.SIGTERM); p.wait(5); p = subprocess.Popen([EXE], stdout=subprocess.DEVNULL, env={}); time.sleep(1.2); sblocca() if not ce("SpotifEight") else 0
def fine():
    if p.poll() is None: p.kill()
    os.system("pkill -f 'ns/yt bran[i]'; pkill -f 'ns/yt ascolt[a]'")
    print("ERRORI:", bad); sys.exit(bad > 0)
