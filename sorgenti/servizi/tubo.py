#!/usr/bin/env python3
"""tubo.py - YouTube per l'iPad: gira sul PC, cerca con yt-dlp, converte con ffmpeg.

  http://192.168.7.1:3129/            ricerca e risultati (aperti da NetSurf)
  http://192.168.7.1:3129/guarda?v=   riconosciuto da ipadui, che avvia /browser/video
  GET /flusso?v=ID&t=SEC&a=0|1&w=640|1024        fotogrammi JPEG su richiesta

Flusso: ogni byte 'n' dal client chiede il fotogramma del momento; 'p' pausa, 'r'
riprendi, 'a' audio, 'm' muto. Risposta: 12
byte LE (lunghezza, istante ms, durata ms) + JPEG; lunghezza 0 = fine. Chi e'
lento salta fotogrammi, non resta indietro. L'audio va a /bin/suono sull'iPad (porta 3130).
Su disco resta solo la cache di yt-dlp (~/.cache/ipad-youtube). Uso: tubo.py [indirizzo [porta [client]]]"""
import collections, html, http.server, json, os, re, shutil, signal, socket, socketserver, struct, subprocess, sys, threading, time, urllib.parse, urllib.request
ADDR = sys.argv[1] if len(sys.argv) > 1 else "192.168.7.1"
PORT = int(sys.argv[2]) if len(sys.argv) > 2 else 3129
CLIENT = sys.argv[3] if len(sys.argv) > 3 else "192.168.7.2"
YTDLP = os.environ.get("YTDLP") or shutil.which("yt-dlp") or os.path.expanduser("~/.local/share/ipad-linux/yt-dlp")
if os.path.exists(YTDLP): sys.path.insert(0, YTDLP)      # il file di yt-dlp e' un archivio importabile
try: import yt_dlp
except ImportError: sys.exit("manca yt-dlp: installalo, o indica dov'e' con YTDLP=/percorso/yt-dlp")
FPS, RATE = 20, 48000
BPS = RATE*4
ID = re.compile(r"[A-Za-z0-9_-]{11}\Z")
cache, lock = {}, threading.Lock()              # id -> (scadenza, dati)
titles = {}

def ytdlp(url, **o):
    """yt-dlp come libreria: caricarlo a ogni richiesta costerebbe diversi secondi."""
    return yt_dlp.YoutubeDL({"quiet": True, "no_warnings": True, "noplaylist": True, "socket_timeout": 15, "logger": Muto(), "js_runtimes": {"node": {}, "deno": {}},
                             "cachedir": os.path.expanduser("~/.cache/ipad-youtube"), **o}).extract_info(url, download=False)
class Muto:
    def debug(s, *a): pass
    info = warning = error = debug
def info(v):
    """Indirizzi dei flussi; chi arriva mentre un altro li chiede aspetta la stessa risposta."""
    with lock:
        c = cache.get(v)
        if not c or c[0] < time.time(): c = cache[v] = [time.time()+3600, threading.Event(), None]; mine = True
        else: mine = False
    if mine:
        try:
            d = ytdlp("https://www.youtube.com/watch?v="+v, format="bv*[height<=480][vcodec^=avc1]+ba[acodec^=mp4a]/bv*[height<=480]+ba/b[height<=480]/b")
            c[2] = {"titolo": d.get("title", ""), "durata": int((d.get("duration") or 0)*1000), "da": max([f.get("available_at") or 0 for f in d.get("requested_formats") or [d]]),
                    "f": [(f["url"], f.get("http_headers", {}), f.get("vcodec") != "none", f.get("acodec") != "none") for f in d.get("requested_formats") or [d]]}
        except Exception as e:
            c[2] = e
            with lock: cache.pop(v, None)
        c[1].set()
    c[1].wait(150)
    if not isinstance(c[2], dict): raise RuntimeError(str(c[2] or "tempo scaduto"))
    return c[2]

class Player:
    """ffmpeg legge i flussi; video in una coda, audio in un tampone. Un solo orologio (now), che parte col primo
    fotogramma e si ferma in pausa: l'audio lo segue, il video pure. In pausa ffmpeg resta aperto: si riprende subito."""
    ipad = False
    AVANTI, DIETRO, LAT = 0.6, 3, 90            # secondi d'audio mandati in anticipo e tenuti indietro; ms prima di sentirsi
    def __init__(s, d, start, audio, W=1024):
        H = W*9//16
        s.q = collections.deque(); s.cv = threading.Condition(); s.end = s.stop = False; s.t0 = s.tp = None; s.start = start; s.d = d; s.audio = audio
        s.pcm = bytearray(); s.base = 0; s.aend = False         # tampone audio: s.base = byte gia' scartati
        cmd = ["ffmpeg", "-nostdin", "-loglevel", "error"]; vi = ai = None
        for i, (u, hd, v, a) in enumerate(d["f"]):
            cmd += (["-reconnect", "1", "-reconnect_streamed", "1", "-reconnect_delay_max", "5", "-headers", "".join(f"{k}: {x}\r\n" for k, x in hd.items())] if u.startswith("http") else []) + (["-ss", f"{start/1000:.3f}"] if start else []) + ["-i", u]
            if v and vi is None: vi = i
            if a and ai is None: ai = i
        cmd += ["-map", f"{vi}:v:0", "-vf", f"fps={FPS},scale={W}:{H}:force_original_aspect_ratio=decrease:flags=bilinear,pad={W}:{H}:-1:-1", "-c:v", "mjpeg", "-q:v", "6", "-pix_fmt", "yuvj420p", "-f", "mjpeg", "pipe:1"]
        s.ar = None; fds = ()
        if ai is not None:
            s.ar, w = os.pipe(); fds = (w,); cmd += ["-map", f"{ai}:a:0", "-ac", "2", "-ar", str(RATE), "-f", "s16le", f"pipe:{w}"]
        s.p = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, pass_fds=fds)
        if fds:
            os.close(fds[0])
            for f in s.read_audio, s.sound: threading.Thread(target=f, daemon=True).start()
        threading.Thread(target=s.read, daemon=True).start()
    def read(s):
        buf = bytearray(); n = 0
        while not s.stop and (b := s.p.stdout.read1(262144)):
            buf += b
            while (e := buf.find(b"\xff\xd9")) >= 0:            # fine del JPEG
                j = bytes(buf[:e+2]); del buf[:e+2]
                with s.cv:
                    while len(s.q) >= FPS*3 and not s.stop: s.trim(); s.cv.wait(.05)
                    s.q.append((s.start+n*1000//FPS, j)); n += 1; s.cv.notify_all()
        with s.cv: s.end = True; s.cv.notify_all()
    def now(s): return s.start+int(((s.tp or time.monotonic())-s.t0)*1000) if s.t0 else s.start
    def trim(s):
        while len(s.q) > 1 and s.q[1][0] <= s.now(): s.q.popleft()
    def pause(s, on):
        with s.cv:
            if on and s.tp is None: s.tp = time.monotonic()
            elif not on and s.tp is not None:
                if s.t0: s.t0 += time.monotonic()-s.tp
                s.tp = None
            s.cv.notify_all()
    def frame(s):
        """Il fotogramma del momento, o None alla fine. In pausa non ritorna."""
        with s.cv:
            while (not s.q and not s.end or s.tp and s.t0 is None) and not s.stop: s.cv.wait(.5)
            if s.t0 is None and s.q: s.t0 = time.monotonic(); s.cv.notify_all()
            while not s.stop:
                if s.tp: s.cv.wait(1); continue
                s.trim()
                if s.q:
                    d = s.q[0][0]-s.now()
                    if d <= 0: return s.q.popleft()
                    s.cv.wait(min(d, 200)/1000)
                elif s.end: return None
                else:                           # rete lenta: l'orologio aspetta il video
                    t = time.monotonic(); s.cv.wait(.1)
                    if not s.tp: s.t0 += time.monotonic()-t if not s.q else max(0, time.monotonic()-t-.05)
    def read_audio(s):
        try:
            while not s.stop and (b := os.read(s.ar, 16384)):
                with s.cv:
                    while not s.stop and len(s.pcm) > BPS*(s.DIETRO+8): s.cv.wait(.2)
                    s.pcm += b
        except OSError: pass
        with s.cv: s.aend = True
        os.close(s.ar)
    def sound(s):
        """Manda l'audio all'iPad (/bin/suono, porta 3130) poco per volta, seguendo l'orologio; se l'iPad non risponde, alle
        casse del PC. In pausa, o se audio e video si allontanano, taglia il collegamento e riparte dal punto giusto."""
        out = None; c0 = p0 = pos = 0
        def cut():
            nonlocal out
            if isinstance(out, socket.socket):
                out.setsockopt(socket.SOL_SOCKET, socket.SO_LINGER, struct.pack("ii", 1, 0)); out.close()     # butta anche il suono in coda
            elif out: out.kill(); out.wait()
            out = None
        try:
            while not s.stop:
                with s.cv:
                    want = (s.now()-s.start+s.LAT)*RATE//1000*4; run = s.t0 is not None and s.tp is None and s.audio
                    k = min(want-s.DIETRO*BPS, s.base+len(s.pcm))-s.base
                    if k > BPS: del s.pcm[:k//4*4]; s.base += k//4*4; s.cv.notify_all()
                if not run: cut(); time.sleep(.01); continue
                if out and abs((time.monotonic()-c0)*BPS+p0-want) > BPS*.2: cut()
                if not out:
                    if s.base+len(s.pcm) < want+BPS//5 and not s.aend: time.sleep(.02); continue
                    try: out = socket.create_connection((CLIENT, 3130), 2); out.settimeout(3); Player.ipad = True
                    except OSError:
                        if Player.ipad: time.sleep(.5); continue        # l'iPad ha l'audio: si riprova, mai sulle casse del PC
                        if not shutil.which("pacat"): return
                        out = subprocess.Popen(["pacat", "--raw", "--format=s16le", f"--rate={RATE}", "--channels=2", "--latency-msec=120", "--client-name=iPad 1", "--stream-name=YouTube"], stdin=subprocess.PIPE, stderr=subprocess.DEVNULL)
                    c0 = time.monotonic(); p0 = pos = max(s.base, (s.now()-s.start+s.LAT)*RATE//1000*4)
                with s.cv: b = bytes(s.pcm[pos-s.base:max(pos-s.base, want+int(s.AVANTI*BPS)-s.base)])
                if b:
                    try:
                        if isinstance(out, socket.socket): out.sendall(b)
                        else: out.stdin.write(b); out.stdin.flush()
                        pos += len(b)
                    except OSError: cut(); time.sleep(.2)
                elif s.aend and pos >= s.base+len(s.pcm):
                    if isinstance(out, socket.socket): out.close(); out = None      # fine: la coda si finisce di sentire
                    return
                time.sleep(.02)
        finally: cut()
    def close(s):
        s.stop = True
        with s.cv: s.cv.notify_all()
        s.p.kill(); s.p.wait()

CSS = """body{font-family:sans-serif;margin:24px 40px;background:#f5f8fa;color:#191e20}h1{font-size:30px;margin:0 0 18px;color:#006276}
input{font-size:21px;padding:10px;background:#d8e3e7;color:#191e20;border:2px solid #d8e3e7}input.v{background:#1fa5c3;color:#061e25;border-color:#1fa5c3}
a{color:#191e20;text-decoration:none}table{width:100%;background:#fffdfd;margin:0 0 12px}td{padding:10px;vertical-align:top}td.m{width:246px}b{font-size:20px}small{font-size:16px;color:#454f53}"""        # il tema chiaro (desktop/tinte.py). Gli altri li mette l'iPad, a chi ha la classe ipad8 (w_css, in desktop/web.h)
def dur(s): s = int(s or 0); return f"{s//3600}:{s//60%60:02}:{s%60:02}" if s >= 3600 else f"{s//60}:{s%60:02}"
def page(body, q="", title="YouTube"):
    return f"""<!doctype html><html lang=it><meta charset=utf-8><title>{html.escape(title)}</title><style>{CSS}</style><body class=ipad8><h1>YouTube</h1>
<form action="/cerca" method=get><input type=text name=q size=38 value="{html.escape(q, True)}"> <input class=v type=submit value="Cerca"></form><br>{body}""".encode()
def results(q):
    k = "?"+q; c = cache.get(k)
    if not c or c[0] < time.time(): c = cache[k] = (time.time()+900, ytdlp("ytsearch15:"+q, extract_flat=True))
    o = []
    for e in c[1].get("entries") or []:
        if not ID.match(e.get("id") or ""): continue
        titles[e["id"]] = e.get("title") or "YouTube"
        a = f'<a href="/guarda?v={e["id"]}">'; n = e.get("view_count"); live = e.get("live_status") == "is_live"
        o.append(f'<table><tr><td class=m>{a}<img src="/mini?v={e["id"]}" width=240 height=135></a><td>{a}<b>{html.escape(e.get("title") or "")}</b></a><br><br><small>{html.escape(e.get("channel") or "")}<br>'
                 f'{"in diretta" if live else dur(e.get("duration"))}{f" - {n:,} visualizzazioni".replace(",", ".") if n else ""}</small></table>')
    return "\n".join(o) or "<p>Nessun video trovato."

giro = [0]
def prepara(q):
    """Chiede in anticipo gli indirizzi dei primi risultati: YouTube li accetta solo dopo diversi secondi, cosi' al tocco sono gia' buoni."""
    giro[0] += 1; g = giro[0]
    for v in [e["id"] for e in cache["?"+q][1].get("entries") or [] if ID.match(e.get("id") or "") and e.get("live_status") != "is_live"][:4]:
        if giro[0] != g: return
        try: info(v)
        except Exception: pass

class Req(http.server.BaseHTTPRequestHandler):
    def log_message(s, *a): pass
    def out(s, b, ct="text/html; charset=utf-8", code=200, cc="no-store"):
        s.send_response(code); s.send_header("Content-Type", ct); s.send_header("Content-Length", str(len(b))); s.send_header("Cache-Control", cc); s.end_headers(); s.wfile.write(b)
    def do_GET(s):
        if s.client_address[0] != CLIENT: s.close_connection = True; return
        u = urllib.parse.urlsplit(s.path); a = {k: v[0] for k, v in urllib.parse.parse_qs(u.query).items()}; v = a.get("v", "")
        try:
            if u.path == "/": return s.out(page("<p>Scrivi cosa vuoi guardare. L'audio esce dall'iPad."))
            if u.path == "/cerca":
                q = a.get("q", "").strip()[:200]; s.out(page(results(q) if q else "", q))
                if q: threading.Thread(target=s.quiet, args=(prepara, q), daemon=True).start()
                return
            if not ID.match(v): return s.out(b"non trovato", code=404)
            if u.path == "/mini":
                with urllib.request.urlopen(f"https://i.ytimg.com/vi/{v}/mqdefault.jpg", timeout=10) as r: return s.out(r.read(1 << 20), "image/jpeg", cc="max-age=3600")
            if u.path == "/guarda":             # la pagina serve solo a ipadui per accorgersi del video
                threading.Thread(target=lambda: s.quiet(info, v), daemon=True).start(); return s.out(page("<p>Apro il video...", title=titles.get(v, "YouTube")))
            if u.path == "/flusso": return s.stream(v, max(0, int(a.get("t", 0)))*1000, a.get("a") == "1", 640 if a.get("w") == "640" else 1024)
            s.out(b"non trovato", code=404)
        except (BrokenPipeError, ConnectionError): pass
        except Exception as e:
            try: s.out(page(f"<p>Non riuscito: {html.escape(str(e))}"), code=502)
            except OSError: pass
    @staticmethod
    def quiet(f, *a):
        try: f(*a)
        except Exception: pass
    def stream(s, v, start, audio, w):
        """YouTube rifiuta (403) gli indirizzi appena creati per qualche secondo: si riprova, poi se ne chiedono altri."""
        s.close_connection = True; pl = None
        for k in range(8):
            d = info(v); wait = d["da"]-time.time()
            if 0 < wait < 30: time.sleep(wait)
            pl = Player(d, start, audio, w); first = pl.frame()
            if first: break
            pl.close(); err = pl.p.stderr.read().decode("utf-8", "replace")
            if not err.strip(): break           # finito davvero: salto oltre l'ultimo fotogramma
            if k == 7: raise RuntimeError("YouTube rifiuta il video")
            if k == 4:
                with lock: cache.pop(v, None)
            time.sleep(1.5)
        try:
            s.send_response(200); s.send_header("Content-Type", "application/octet-stream"); s.end_headers(); s.wfile.flush()
            ask = threading.Semaphore(0); gone = []
            def leggi():                        # i comandi valgono subito, anche mentre si aspetta un fotogramma
                try:
                    while c := s.rfile.read(1):
                        if c == b"n": ask.release()
                        elif c in b"pr": pl.pause(c == b"p")
                        elif c in b"am": pl.audio = c == b"a"
                except (OSError, ValueError): pass
                gone.append(1); pl.stop = True; ask.release()
                with pl.cv: pl.cv.notify_all()
            threading.Thread(target=leggi, daemon=True).start()
            while ask.acquire() and not gone:
                f, first = first or pl.frame(), None
                if gone or not f and pl.now() < d["durata"]-5000: break      # interrotto a meta': il lettore si ricollega
                s.wfile.write(struct.pack("<III", len(f[1]), f[0], d["durata"])+f[1] if f else struct.pack("<III", 0, pl.now(), d["durata"])); s.wfile.flush()
                if not f: break
        finally: pl.close()
class Srv(socketserver.ThreadingMixIn, http.server.HTTPServer): daemon_threads = True; allow_reuse_address = True

if __name__ == "__main__":
    signal.signal(signal.SIGTERM, lambda *a: os._exit(0))
    print(f"YouTube per l'iPad su http://{ADDR}:{PORT}", flush=True); Srv((ADDR, PORT), Req).serve_forever()
