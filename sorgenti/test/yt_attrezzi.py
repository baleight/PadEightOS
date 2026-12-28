"""yt_attrezzi.py - per le prove dell'app YouTube: fa girare "yt guarda" come l'interfaccia (comandi, eventi, schermo condiviso) e un servizio
audio finto, che consuma i campioni col passo di /bin/suono (sorgenti/audio/suono.c) e segna quando si sentirebbe ognuno."""
import array, http.server, json, mmap, os, re, select, socket, subprocess, threading, time
AREA = 768*932*4; LEAD = .128; HZ = 48000


class Suono:
    """Come il servizio vero: da spento ci mette 115 ms ad accendersi e poi suona quasi subito (21 ms); acceso, scrive LEAD avanti all'altoparlante; si
    spegne 2,5 s dopo l'ultimo. forti: istanti in cui si sente cominciare un suono forte; buchi: quando chi suona non ha mandato in tempo."""
    def __init__(s, via):
        s.via = via; s.ferma = False; s.forti = []; s.buchi = []; s.sentito = 0; s.aperto = 0
        if os.path.exists(via): os.remove(via)
        s.l = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM); s.l.bind(via); s.l.listen(4); s.l.setblocking(False); s.t = threading.Thread(target=s.gira, daemon=True); s.t.start()
    def gira(s):
        c = None; on = False; b = b""; va = False; ult = -9; zitto = True; attivo = 0
        while not s.ferma:
            time.sleep(.012); ora = time.monotonic()
            if c is None:
                try: c, _ = s.l.accept(); c.setblocking(False); s.aperto += 1; b = b""; va = False
                except OSError: pass
            if c is not None:
                attivo = ora
                try: d = c.recv(262144) if len(b) < 65536 else b"x"
                except BlockingIOError: d = b"x"
                except OSError: d = b""
                if d == b"": c.close(); c = None; b = b""
                elif d != b"x": b += d
            if c is not None and not on: time.sleep(.115); on = True; t0 = time.monotonic(); wr = 1024
            if on and ora-attivo > 2.5: on = False
            if not on: continue
            ora = time.monotonic(); fino = int((ora-t0+LEAD)*HZ)
            if wr < (ora-t0)*HZ: wr = int((ora-t0)*HZ)+256
            while wr < fino:
                n = min(1024, fino-wr)
                if not va and len(b) >= 12288: va = True
                if va:
                    u = min(n, len(b)//4); a = array.array("h", b[:u*4]); b = b[u*4:]; s.sentito += u
                    if u < n and c is not None: va = False; s.buchi.append((ora, u))
                    for i in range(0, u, 48):                       # un millisecondo alla volta
                        f = max(map(abs, a[i*2:i*2+96])); q = t0+(wr+i)/HZ
                        if f > 8000:
                            if zitto and q-ult > .3: s.forti.append(q)
                            zitto = False; ult = q
                        else: zitto = True
                wr += n


class Lettore:
    def __init__(s, prog, via, *arg, env=None, w=1024, h=676):
        s.via = via; os.makedirs(via, exist_ok=True); s.W, s.H = w, h; s.ev = []; s.quadri = []; s.guarda = None; s.pigro = 0
        a, b = os.pipe(); s.suono = Suono(via+"/suono.sock"); s.fb = via+"/video.fb"
        s.p = subprocess.Popen([prog, *arg], stdin=subprocess.PIPE, stdout=open(via+"/yt.log", "ab"), stderr=subprocess.STDOUT, pass_fds=(), preexec_fn=lambda: os.dup2(b, 3), close_fds=False,
            env={**os.environ, "NSIPAD_SHM": s.fb, "SUONO_SOCK": via+"/suono.sock", **(env or {})})
        os.close(b); s.r = a; s.m = None; s.b = b""; s.t = threading.Thread(target=s.gira, daemon=True); s.t.start()
    def pix(s, x, y):
        if s.m is None: f = os.open(s.fb, os.O_RDONLY); s.m = mmap.mmap(f, AREA, prot=mmap.PROT_READ); os.close(f)
        o = (y*s.W+x)*4; return int.from_bytes(s.m[o:o+4], "little") & 0xffffff
    def gira(s):
        while True:
            try: b = os.read(s.r, 65536)
            except OSError: return
            if not b: s.ev.append((time.monotonic(), "FINITO")); return
            s.b += b
            while b"\n" in s.b:
                l, s.b = s.b.split(b"\n", 1); t = time.monotonic(); l = l.decode(); s.ev.append((t, l))
                if l[0] == "W": s.W, s.H = map(int, l.split()[1:3])
                if l[0] == "D":
                    s.quadri.append((t, l, s.guarda(s) if s.guarda else None))
                    if s.pigro: time.sleep(s.pigro)
                    s.di("N")
    def di(s, c):
        try: s.p.stdin.write((c+"\n").encode()); s.p.stdin.flush()
        except (BrokenPipeError, ValueError): pass
    def visti(s, c): return [(t, l) for t, l in s.ev if l[:len(c)] == c]
    def aspetta(s, f, t=10):
        fine = time.monotonic()+t
        while time.monotonic() < fine:
            if f(): return True
            time.sleep(.01)
        return False
    def chiudi(s):
        s.di("Q")
        try: r = s.p.wait(5)
        except subprocess.TimeoutExpired: s.p.kill(); r = "bloccato"
        try: s.p.stdin.close()
        except OSError: pass
        s.suono.ferma = True; s.t.join(2); os.close(s.r); return r


def lampi(via, secondi=20, w=640, h=360, fps=25, audio=44100, sep=False, gop=50, b=2, grosso=False):
    """un filmato con un lampo bianco e un bip all'inizio di ogni secondo; il resto e' scuro. grosso: con tanta neve, 4 Mbit al secondo"""
    n = f"{via}/lampi-{secondi}-{w}x{h}-{fps}-{audio}-{int(sep)}{'-g' if grosso else ''}"; v, a = n+".v.mp4", n+".a.mp4"; o = n+".mp4"
    if os.path.exists(o) and not sep or os.path.exists(a): return (v, a) if sep else (o,)
    fv = f"color=c=0x202020:s={w}x{h}:r={fps}:d={secondi},drawbox=c=white:t=fill:enable='lt(mod(t,1),{1.5/fps})'"+(",noise=alls=40:allf=t" if grosso else "")
    fa = f"aevalsrc='0.8*sin(2*PI*1000*t)*lt(mod(t,1),0.06)':s={audio}:d={secondi}:c=stereo"
    vc = ["-c:v", "libx264", "-profile:v", "main", "-pix_fmt", "yuv420p", "-g", str(gop), "-bf", str(b), "-b:v", "4000k" if grosso else "400k", *(["-preset", "ultrafast"] if grosso else [])]; ac = ["-c:a", "aac", "-b:a", "96k"]; q = ["ffmpeg", "-nostdin", "-y", "-loglevel", "error"]
    if sep:
        fr = ["-movflags", "+frag_keyframe+delay_moov+default_base_moof+global_sidx"]
        subprocess.run(q+["-f", "lavfi", "-i", fv, *vc, *fr, v], check=True); subprocess.run(q+["-f", "lavfi", "-i", fa, *ac, *fr, "-frag_duration", "5000000", a], check=True); return v, a
    subprocess.run(q+["-f", "lavfi", "-i", fv, "-f", "lavfi", "-i", fa, *vc, *ac, "-movflags", "+faststart", o], check=True); return (o,)


class Tubo:
    """Un YouTube finto: risponde a "player" con gli indirizzi dei file (altezza -> file, "a" -> audio) e li manda a pezzi. chiesti: (quando, che cosa,
    da, a); lento: byte al secondo; male: che cosa risponde 403, e quante volte."""
    def __init__(s, file, etichette=None):
        s.file = file; s.chiesti = []; s.player = 0; s.lento = 0; s.male = {}; s.no = None; io = s

        class R(http.server.BaseHTTPRequestHandler):
            protocol_version = "HTTP/1.1"
            def log_message(s, *a): pass
            def manda(s, k, b, **h):
                s.send_response(k); s.send_header("Content-Length", str(len(b))); [s.send_header(x.replace("_", "-"), v) for x, v in h.items()]; s.end_headers()
                try:
                    for i in range(0, len(b), 16384):
                        s.wfile.write(b[i:i+16384])
                        if io.lento: time.sleep(16384/io.lento)
                except OSError: s.close_connection = True
            def do_POST(s):
                s.rfile.read(int(s.headers["Content-Length"])); io.player += 1; f = []
                if io.no: return s.manda(200, json.dumps({"playabilityStatus": {"status": "ERROR", "reason": io.no}}).encode())
                for k, v in io.file.items():
                    x = {"url": f"http://127.0.0.1:{io.porta}/{k}?g={io.player}", "contentLength": str(os.path.getsize(v))}
                    f.append({**x, "itag": 140, "mimeType": 'audio/mp4; codecs="mp4a.40.2"'} if k == "a" else {**x, "itag": 100+k, "mimeType": 'video/mp4; codecs="avc1.4d401f"', "height": k, "width": k*16//9, "fps": 30, "qualityLabel": f"{(etichette or {}).get(k, k)}p"})
                s.manda(200, json.dumps({"responseContext": {"visitorData": "finto"}, "playabilityStatus": {"status": "OK"}, "streamingData": {"adaptiveFormats": f}}).encode())
            def do_GET(s):
                k = s.path[1:].split("?")[0]; k = int(k) if k.isdigit() else k; m = re.match(r"bytes=(\d+)-(\d+)", s.headers.get("Range", "")); b = open(io.file[k], "rb").read(); a, z = map(int, m.groups()); io.chiesti.append((time.monotonic(), k, a, z))
                if io.male.get(k): io.male[k] -= 1; return s.manda(403, b"no")
                s.manda(206, b[a:z+1], Content_Range=f"bytes {a}-{z}/{len(b)}")
        s.s = http.server.ThreadingHTTPServer(("127.0.0.1", 0), R); s.s.daemon_threads = True; s.s.handle_error = lambda *a: None; s.porta = s.s.server_address[1]; threading.Thread(target=s.s.serve_forever, daemon=True).start()
    env = property(lambda s: {"YT_SERVER": f"http://127.0.0.1:{s.porta}"})
