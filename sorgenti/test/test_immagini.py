#!/usr/bin/env python3
"""Prova che le immagini rovinate non facciano danni al browser: nsfb compilato per il PC (NSFB=..., RES=...) contro un sito finto. Le misure impossibili
si rifiutano, un'immagine non legge i file dell'iPad (applica.py), e quelle buone si vedono ancora."""
import http.server, os, random, shutil, socketserver, struct, subprocess, sys, tempfile, threading
QUI = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, QUI+"/../browser"); import prova
T = os.path.join(QUI, "../../terzi/lavoro/browser"); NSFB = os.environ.get("NSFB", T+"/host/netsurf/nsfb"); RES = os.environ.get("RES", T+"/res"); bad = 0
def check(name, ok, extra=""):
    global bad; bad += not ok; print("OK  " if ok else "ERR ", name, extra if not ok else "", flush=True)
def bmp(w, h, px=(0, 0, 200), righe=None):      # 24 bit; righe = quante ce ne sono davvero
    n = 40; r = (bytes(px)*n+b"\0"*(-3*n % 4))*(h if righe is None else righe); return b"BM"+struct.pack("<IHHI", 54+len(r), 0, 0, 54)+struct.pack("<IiiHHIIiiII", 40, w, h, 1, 24, 0, len(r), 2835, 2835, 0, 0)+r
W = tempfile.mkdtemp(); SEGRETO = W+"/segreto"; os.mkfifo(SEGRETO)       # un tubo senza nessuno dall'altra parte: se il browser lo apre, si ferma li'
SVG = '<?xml version="1.0"?>%s<svg xmlns="http://www.w3.org/2000/svg" width="40" height="40">%s</svg>'
png = subprocess.run(["ffmpeg", "-loglevel", "error", "-f", "lavfi", "-i", "testsrc=s=40x40", "-frames:v", "1", "-f", "image2pipe", "-c:v", "png", "-"], capture_output=True, check=True).stdout
jpg = subprocess.run(["ffmpeg", "-loglevel", "error", "-f", "lavfi", "-i", "testsrc=s=40x40", "-frames:v", "1", "-f", "image2pipe", "-c:v", "mjpeg", "-"], capture_output=True, check=True).stdout
gif = subprocess.run(["ffmpeg", "-loglevel", "error", "-f", "lavfi", "-i", "testsrc=s=40x40", "-frames:v", "1", "-f", "image2pipe", "-c:v", "gif", "-"], capture_output=True, check=True).stdout
F = {"/buona.bmp": ("image/bmp", bmp(40, 40)), "/larga.bmp": ("image/bmp", bmp(0x40000001, 40)), "/larga2.bmp": ("image/bmp", bmp(0x10000, 0x10000, righe=40)), "/negativa.bmp": ("image/bmp", bmp(-40, 40)), "/buona.svg": ("image/svg+xml", (SVG % ("", '<rect width="40" height="40" fill="#00c800"/>')).encode()),
     "/furba.svg": ("image/svg+xml", (SVG % (f'<!DOCTYPE svg [<!ENTITY a SYSTEM "{SEGRETO}">]>', '&a;')).encode())}
class S(http.server.BaseHTTPRequestHandler):
    def log_message(s, *a): pass
    def do_GET(s):
        p = s.path; t, b = F.get(p, ("text/html", b"<title>Prova</title><body style='margin:0;background:#fff'>"+(f"<img src='{p[2:]}' width=40 height=40>".encode() if p.startswith("/!") else b"ciao")))
        s.send_response(200); s.send_header("Content-Type", t); s.send_header("Content-Length", str(len(b))); s.end_headers(); s.wfile.write(b)
class Srv(socketserver.ThreadingTCPServer): allow_reuse_address = daemon_threads = True
srv = Srv(("127.0.0.1", 0), S); threading.Thread(target=srv.serve_forever, daemon=True).start(); U = f"http://127.0.0.1:{srv.server_address[1]}"
b = prova.N(NSFB, RES, U+"/", wrap=os.environ.get("CON", "").split())
def px(): d = b.fb(); o = (20*prova.W+20)*4; return d[o+2], d[o+1], d[o]
b.wait(lambda d: d.get("L") == "0")
for n, c in (("buona.bmp", (200, 0, 0)), ("larga.bmp", None), ("larga2.bmp", None), ("negativa.bmp", None), ("furba.svg", None)):
    b.go(U+"/!"+n); p = px(); check(n+(": si vede" if c else ": non si vede, e il browser resta in piedi"), b.p.poll() is None and (p == c if c else p != (200, 0, 0)), p)
b.go(U+"/!buona.bmp", 10); check("un'immagine non legge i file dell'iPad", px() == (200, 0, 0), px())
# file guasti a caso: il browser deve restare in piedi
random.seed(4)
for i in range(60):
    n, t, d = random.choice((("bmp", "image/bmp", bmp(40, 40)), ("png", "image/png", png), ("jpg", "image/jpeg", jpg), ("gif", "image/gif", gif), ("svg", "image/svg+xml", F["/buona.svg"][1]))); d = bytearray(d)
    for _ in range(random.choice((1, 3, 12))): d[random.randrange(min(len(d), 400))] = random.randrange(256)
    F[f"/g{i}.{n}"] = (t, bytes(d[:random.randrange(20, len(d))] if i % 4 == 0 else d))
for i, n in enumerate([k for k in F if k.startswith("/g")]):
    ok, _ = b.go(U+"/!"+n[1:], 8)
    if b.p.poll() is not None: check("coi file guasti resta in piedi", False, n); break
else: check("coi file guasti resta in piedi", True)
b.p.kill(); shutil.rmtree(W); print("ERRORI:", bad); sys.exit(bad != 0)
