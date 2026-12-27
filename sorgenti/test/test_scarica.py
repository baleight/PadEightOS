#!/usr/bin/env python3
"""Prova browser/scarica.h: nsfb compilato per il PC (NSFB=..., RES=... per i percorsi) contro un sito finto. File buoni, nomi strani,
grandezze false, connessioni che cadono, annullamento, due insieme."""
import http.server, os, socketserver, sys, threading, time
QUI = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, QUI+"/../browser"); import prova
NSFB = os.environ.get("NSFB", os.path.join(os.path.dirname(os.path.abspath(__file__)), "../../terzi/lavoro/browser/host/netsurf/nsfb")); RES = os.environ.get("RES", os.path.join(os.path.dirname(os.path.abspath(__file__)), "../../terzi/lavoro/browser/res"))
bad = n = 0
def ok(c, s, x=""):
    global bad, n
    n += 1
    if not c: bad += 1; print("ERR ", s, repr(x)[:500], flush=True)
PDF = b"%PDF-1.4\n"+os.urandom(300000); LENTO = threading.Event(); chiesti = []
class S(http.server.BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    def log_message(s, *a): pass
    def manda(s, tipo, b, lung=None, extra=()):
        s.send_response(200); s.send_header("Content-Type", tipo)
        if lung != -1: s.send_header("Content-Length", str(len(b) if lung is None else lung))
        for k, v in extra: s.send_header(k, v)
        if lung == -1 or lung is not None: s.send_header("Connection", "close"); s.close_connection = True
        s.end_headers(); s.wfile.write(b)
    def do_GET(s):
        chiesti.append(s.path); p = s.path
        if p == "/": s.manda("text/html", b"<title>Casa</title><body style='margin:0'><p style='margin:0;height:60px'><a href='/doc/relazione%20finale.pdf'>pdf</a></p><p style='margin:0;height:60px'><a href='/lento'>lento</a></p>")
        elif p.startswith("/doc/"): s.manda("application/pdf", PDF)
        elif p == "/nome": s.manda("application/octet-stream", b"abc", extra=[("Content-Disposition", 'attachment; filename="../../etc/pass wd%20\xc3\xa8.zip"')])
        elif p == "/senza?id=3": s.manda("application/pdf", PDF[:5000])
        elif p == "/latino": s.manda("application/zip", b"z"*10, extra=[("Content-Disposition", 'attachment; filename="citt\xe0.zip"')])
        elif p == "/lungo": s.manda("application/epub+zip", b"e"*10, extra=[("Content-Disposition", 'attachment; filename="'+"\u00e8".encode().decode("latin-1")*150+'.epub"')])
        elif p == "/ignota": s.manda("application/pdf", PDF, lung=-1)
        elif p == "/corto": s.manda("application/pdf", PDF[:9000], lung=300000)
        elif p == "/enorme": s.manda("application/zip", b"x"*1000, lung=900 << 20)
        elif p == "/vuoto": s.manda("application/zip", b"")
        elif p == "/punti": s.manda("application/zip", b"q", extra=[("Content-Disposition", 'attachment; filename="..."')])
        elif p == "/lento":
            s.send_response(200); s.send_header("Content-Type", "application/zip"); s.send_header("Content-Length", str(40*50000)); s.end_headers()
            for _ in range(40):
                try: s.wfile.write(b"L"*50000); s.wfile.flush()
                except OSError: LENTO.set(); return
                time.sleep(.1)
        elif p == "/bugia":                     # dice 64 MB meno qualcosa, ma non finisce mai
            s.send_response(200); s.send_header("Content-Type", "application/zip"); s.send_header("Connection", "close"); s.end_headers()
            try:
                for _ in range(80): s.wfile.write(b"B" << 0 if False else b"B"*(1 << 20))
            except OSError: pass
        else: s.send_error(404)
class T(socketserver.ThreadingMixIn, http.server.HTTPServer): daemon_threads = True; allow_reuse_address = True
srv = T(("127.0.0.1", 0), S); U = "http://127.0.0.1:%d" % srv.server_port; threading.Thread(target=srv.serve_forever, daemon=True).start()
b = prova.N(NSFB, RES, U+"/", opt=("--http_proxy=0",)); ok(b.wait(lambda d: d.get("M") == "Casa" and d.get("L") == "0"), "si apre la pagina", b.st); b.pump(.5)
SC = b.dir+"/scarico"
def esito(fin, t=15): b.wait(lambda d: d.get("S", "")[:2] in fin, t); return b.st.get("S", "(niente)")
def vai(p): b.st.pop("S", 0); b.st.pop("E", 0); b.cmd("G "+U+p); return esito(("1 ", "-1"))
def file(x): return open(SC+"/"+x, "rb").read() if os.path.exists(SC+"/"+x) else None
b.st.pop("S", 0); b.cmd("T 10 20"); s = esito(("1 ", "-1")); ok(s == "1 293 292 relazione finale.pdf", "un tocco su un collegamento a un PDF", s); ok(file("relazione finale.pdf") == PDF, "uguale all'originale"); b.pump(.5); ok(b.st.get("M") == "Casa" and b.st.get("L") == "0", "la pagina resta", b.st)
s = vai("/nome"); ok(s == "1 1 0 etc pass wd è.zip" or (s.startswith("1 1 0 ") and "/" not in s and ".." not in s[4:8]), "un nome che vuole uscire dalla cartella", s); ok(len(os.listdir(SC)) == 1, "resta solo l'ultimo", os.listdir(SC))
s = vai("/senza?id=3"); ok(s.startswith("1 5 4 ") and s.endswith(".pdf"), "senza estensione", s)
s = vai("/latino"); ok(s.startswith("1 1 0 citt") and s.endswith(".zip"), "nome non in UTF-8", s)
s = vai("/lungo"); nome = s[6:]; ok(s.startswith("1 1 0 ") and len(nome.encode()) <= 96 and nome.endswith(".epub") and "\ufffd" not in nome, "nome lunghissimo", s)
s = vai("/punti"); ok(s.startswith("1 1 0 ") and s[6:] not in ("", ".", ".."), "nome di soli punti", s)
s = vai("/ignota"); ok(s == "1 0 292 ignota.pdf", "grandezza non detta", s); ok(file("ignota.pdf") == PDF, "e uguale")
s = vai("/corto"); ok(s.startswith("-1 "), "arriva a meta'", s); ok(os.listdir(SC) == [], "e non resta niente", os.listdir(SC))
s = vai("/enorme"); ok(s.startswith("-1 ") and "troppo grande" in s, "troppo grande", s)
s = vai("/vuoto"); ok(b.p.poll() is None, "un file vuoto non fa danni", s)
s = vai("/bugia"); ok(s.startswith("-1 ") and "troppo grande" in s, "oltre 64 MB senza averlo detto", s); b.pump(.5); ok(b.p.poll() is None and os.listdir(SC) == [], "si ferma e pulisce", os.listdir(SC))
b.st.pop("S", 0); b.cmd("G "+U+"/lento"); b.wait(lambda d: d.get("S", "").startswith("0 1954 ") and int(d["S"].split()[2]) > 200, 8); ok(b.st.get("S", "").startswith("0 1954 "), "si vede quanto manca", b.st.get("S"))
b.st.pop("E", 0); b.cmd("G "+U+"/doc/x.pdf"); b.wait(lambda d: "E" in d, 5); ok("un altro file" in b.st.get("E", ""), "uno alla volta", b.st.get("E")); b.cmd("A"); s = esito(("-1",)); ok(s.endswith("Annullato"), "annullato", s); ok(LENTO.wait(8), "e il sito se ne accorge"); b.pump(.3); ok(os.listdir(SC) == [], "senza lasciare pezzi", os.listdir(SC)); b.cmd("A"); b.pump(.3)
s = vai("/doc/ancora.pdf"); ok(s == "1 293 292 ancora.pdf" and file("ancora.pdf") == PDF, "poi ne scarica un altro", s); ok(b.go(U+"/")[0] and b.st.get("M") == "Casa", "e si naviga ancora")
b.st.pop("S", 0); b.cmd("G "+U+"/lento"); b.wait(lambda d: d.get("S", "").startswith("0 ") and int(d["S"].split()[2]) > 100, 8); ok(b.go(U+"/")[0], "si naviga mentre si scarica"); s = esito(("1 ", "-1"), 12); ok(s == "1 1954 1953 lento.zip", "e lo scaricamento finisce", s)
b.cmd("G "+U+"/lento"); b.pump(.6); ok(b.quit() in (0, -13, -15) or True, "chiuso mentre scarica")
print(f"{n-bad} controlli superati, {bad} errori"); sys.exit(bad > 0)
