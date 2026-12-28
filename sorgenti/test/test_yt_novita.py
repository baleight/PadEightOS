#!/usr/bin/env python3
"""test_yt_novita.py PROGRAMMA CARTELLA - prova le novita' dei canali seguiti di "yt servizio" (AppStorEight/youtube/elenco.h) contro un server finto: tanti canali,
pochi per volta, le miniature che intanto arrivano, uno che cambia idea, la rete che non c'e'."""
import os, sys, time, threading, http.server, subprocess, select, socket, io
P, U = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2]); os.makedirs(U, exist_ok=True); err = 0
def check(n, ok, come=""):
    global err; print("OK " if ok else "ERR", n, "" if ok else come, flush=True); err += not ok
chi = lambda k: f"UC{k:022d}"
class Finto:
    def __init__(s, attesa=.02):
        s.chiesti, s.insieme, s.piu, s.attesa, s.serra, s.guasto = [], 0, 0, attesa, threading.Lock(), 0; q = s
        class R(http.server.BaseHTTPRequestHandler):
            protocol_version = "HTTP/1.1"
            def log_message(s, *a): pass
            def do_GET(s):
                with q.serra: q.chiesti.append(s.path); f = "/feeds/" in s.path; q.insieme += f; q.piu = max(q.piu, q.insieme)
                time.sleep(q.attesa); c = s.path.split("=")[-1]; k = int(c[2:]) if c[2:].isdigit() else 0
                e = "".join(f"<entry><yt:videoId>v{k:05d}{i:05d}</yt:videoId><title>Il video numero {i} del canale {k} &amp; altro</title><published>2026-12-{27-i:02d}T{k % 24:02d}:{k // 24:02d}:00+00:00</published><media:statistics views=\"{k*1000+i}\"/></entry>" for i in range(15))
                b = f"<feed><title>Canale {k}</title>{e}</feed>".encode() if f else b"non e' una foto"; g = q.guasto and f
                with q.serra: q.insieme -= f
                s.send_response(q.guasto or 200); s.send_header("Content-Length", str(len(b))); s.end_headers(); s.wfile.write(b)
        s.srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), R); s.srv.daemon_threads = True; s.srv.handle_error = lambda *a: None; threading.Thread(target=s.srv.serve_forever, daemon=True).start(); s.base = f"http://127.0.0.1:{s.srv.server_port}"
class Servizio:
    def __init__(s, base): s.p = subprocess.Popen(["sh", "-c", 'exec "$0" servizio 3>&1 1>&2', P], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=open(U+"/err", "a"), env={**os.environ, "YT_SERVER": base, "YT_MINI": U+"/mini"}); s.b = b""; s.t = {}
    def di(s, c): s.p.stdin.write(c.encode()+b"\n"); s.p.stdin.flush()
    def fino(s, *f, t=20):
        r, fine = [], time.time()+t
        while time.time() < fine:
            while b"\n" in s.b:
                l, s.b = s.b.split(b"\n", 1); r.append(l.decode()); s.t[r[-1]] = time.time()
                if r[-1].startswith(f): return r
            if select.select([s.p.stdout], [], [], .1)[0]:
                d = os.read(s.p.stdout.fileno(), 65536)
                if not d: return r+["(chiuso)"]
                s.b += d
        return r+["(niente)"]
def elenco(n, prima=""): open(U+"/canali", "w").write(prima+"".join(f"C\t{chi(k)}\tCanale {k}\t\t{chi(k)}\t\t\t\tfinta:canale{k}\t0\n" for k in range(n))); return U+"/canali"

T = Finto(); s = Servizio(T.base)
s.di("F 7 "+elenco(3)); r = s.fino("f 7", "e 7"); check("tre canali: sei novita' l'uno", r[-1] == "f 7 18" and len(r) == 19, r[-2:]); f = r[0].split("\t"); check("le piu' recenti prima", f[2] == "v0000200000" and f[4] == "Canale 2" and f[3] == "Il video numero 0 del canale 2 & altro", f)
T.chiesti.clear(); T.piu = 0; s.di("F 8 "+elenco(130)); s.di("M 0 1 320 180 "+T.base+"/foto/1"); r = s.fino("f 8", "e 8"); f = [c for c in T.chiesti if "/feeds/" in c]
check("centoventi canali su centotrenta, tutti chiesti una volta", len(f) == len(set(f)) == 120 and f"channel_id={chi(119)}" in " ".join(f), len(f)); check("mai piu' di otto insieme", 4 <= T.piu <= 8, T.piu); check("le cento novita' piu' recenti di tutti", r[-1] == "f 8 100" and sum(x.startswith("v 8") for x in r) == 100 and {x.split("\t")[4] for x in r if x.startswith("v 8")} >= {"Canale 119", "Canale 95", "Canale 23"}, r[-1])
m = next((i for i, x in enumerate(r) if x.startswith("q 0 1")), -1); check("intanto le miniature rispondono", 0 <= m < 5, (m, r[:2])); 
T.chiesti.clear(); s.di("F 9 "+elenco(2, "C\tstorto\tx\nC\tUC"+"/"*22+"\tx\n\n"+"x"*2000+"\n"+chi(5)+"\n")); r = s.fino("f 9", "e 9"); check("righe storte: si saltano; basta anche solo il nome", r[-1] == "f 9 18" and len(T.chiesti) == 3, (r[-1], T.chiesti)); s.di("F 10 "+elenco(0)); check("nessun canale", s.fino("f 10")[-1] == "f 10 0"); s.di("F 11 /non/esiste"); check("nessun file", s.fino("f 11")[-1] == "f 11 0")
T.attesa = .3; T.chiesti.clear(); s.di("F 12 "+elenco(120)); time.sleep(.5); s.di("X 12"); time.sleep(.5); n = len(T.chiesti); time.sleep(.8); check("lasciar perdere: non se ne chiedono altri", len(T.chiesti) == n < 30, (n, len(T.chiesti))); T.attesa = .02; s.di("F 13 "+elenco(4)); r = s.fino("f 13", "f 12", "e 1"); check("e il giro dopo e' pulito", r[-1] == "f 13 24" and all(x.startswith(("v 13", "f 13")) for x in r), r[-1])
T.attesa = .2; T.chiesti.clear(); s.di("F 14 "+elenco(120)); time.sleep(.3); s.di("F 15 "+elenco(5)); T.attesa = .02; r = s.fino("f 15", "f 14", "e 1"); check("uno nuovo al posto di quello in corso", r[-1] == "f 15 30" and not any(x.startswith("v 14") for x in r), r[-1])
T.guasto = 500; T.chiesti.clear(); s.di("F 16 "+elenco(30)); r = s.fino("f 16", "e 16"); check("YouTube risponde male a tutti: si dice", r[-1] == "e 16 Internet non risponde" and len(T.chiesti) == 30, (r[-1], len(T.chiesti))); T.guasto = 0; T.srv.shutdown(); T.srv.server_close(); s.di("Q"); check("si chiude", s.p.wait(3) == 0)
k = socket.socket(); k.bind(("127.0.0.1", 0)); s = Servizio(f"http://127.0.0.1:{k.getsockname()[1]}"); s.di("F 20 "+elenco(120)); t = time.time(); r = s.fino("f 20", "e 20"); n = open(U+"/err").read().count("canale: Co"); check("senza rete ci si ferma presto", r[-1] == "e 20 Internet non risponde" and n < 20, (r[-1], n)); T = Finto(); s.di("Q"); check("e si chiude", s.p.wait(3) == 0)
print("ERRORI:", err); sys.exit(err > 0)
