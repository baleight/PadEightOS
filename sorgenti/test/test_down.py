#!/usr/bin/env python3
"""Prova i download di Internet e gli EPUB con tutto vero tranne l'iPad: l'interfaccia, NetSurf compilato per il PC (NSFB=..., RES=...),
il programma dei PDF e un sito finto. Stessi strumenti e argomenti di test_ipadui.py."""
import os
QUI = os.path.dirname(os.path.abspath(__file__))
_s = open(QUI+"/test_ipadui.py", encoding="utf-8").read()
exec(compile(_s[:_s.index("p = subprocess.Popen([EXE]")], "test_ipadui.py", "exec"))
sys.path.insert(0, QUI); import http.server, io, socketserver, zipfile, pdf_finto
NSFB = os.environ.get("NSFB", os.path.join(os.path.dirname(os.path.abspath(__file__)), "../../terzi/lavoro/browser/host/netsurf/nsfb")); RES = os.environ.get("RES", os.path.join(os.path.dirname(os.path.abspath(__file__)), "../../terzi/lavoro/browser/res"))
MU = os.environ.get("MU", os.path.join(os.path.dirname(os.path.abspath(__file__)), "../../terzi/lavoro/pdf/src/mupdf-1.28.7-source"))
subprocess.run(["gcc", "-O1", "-w", "-I", MU+"/include", "-o", RUN+"/ns/pdf", RAD+"/pdf/pdf.c", MU+"/build/pc/libmupdf.a", MU+"/build/pc/libmupdf-third.a", "-ljpeg", "-lpng", "-lz", "-lm"], check=True)
os.remove(RUN+"/ns/nsfb"); open(RUN+"/ns/nsfb", "w").write(f"#!/bin/bash\nAPPDIR={os.path.dirname(os.path.dirname(NSFB))}/app exec -a \"$0\" {NSFB} \"$@\"\n"); os.chmod(RUN+"/ns/nsfb", 0o755); shutil.rmtree(RUN+"/ns/res", ignore_errors=True); os.symlink(RES, RUN+"/ns/res"); open(RUN+"/wifi.ok", "w").write("1")
shutil.rmtree(DOC, ignore_errors=True); os.makedirs(DOC); shutil.rmtree(RUN+"/scarico", ignore_errors=True); ARC_ = RUN+"/arc"; shutil.rmtree(ARC_, ignore_errors=True); os.makedirs(ARC_+"/Libri")
C = [(200, 30, 30), (30, 160, 40), (40, 60, 200)]
PDF = pdf_finto.pdf([{"colore": C[i % 3], "area": (0, 0, 595, 300), "testo": [(60, 700, 12, f"Pagina {i+1}")]} for i in range(4)])
def epub(tit, aut, capitoli):
    b = io.BytesIO(); z = zipfile.ZipFile(b, "w", zipfile.ZIP_DEFLATED); z.writestr("mimetype", "application/epub+zip"); n = range(len(capitoli))
    z.writestr("META-INF/container.xml", '<container><rootfiles><rootfile full-path="O/c.opf"/></rootfiles></container>')
    z.writestr("O/c.opf", f'<package><metadata><dc:title>{tit}</dc:title><dc:creator>{aut}</dc:creator></metadata><manifest>'+"".join(f'<item id="p{i}" href="{i}.html"/>' for i in n)+"</manifest><spine>"+"".join(f'<itemref idref="p{i}"/>' for i in n)+"</spine></package>")
    for i in n: z.writestr(f"O/{i}.html", f"<html><head><title>x</title></head><body>{capitoli[i]}</body></html>")
    z.close(); return b.getvalue()
RIGA = "<p>Il gatto nero dorme sul tetto della casa rossa e non si sveglia mai prima di sera, perché è stanco.</p>"
LIBRO = epub("Il gatto / nero", "Anna Bianchi", [f"<h1>Capitolo {i+1}</h1>"+RIGA*60 for i in range(3)])
FERMA = threading.Event() if "threading" in globals() else __import__("threading").Event()
class S(http.server.BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    def log_message(s, *a): pass
    def manda(s, tipo, b): s.send_response(200); s.send_header("Content-Type", tipo); s.send_header("Content-Length", str(len(b))); s.end_headers(); s.wfile.write(b)
    def do_GET(s):
        r = {"/a.pdf": ("application/pdf", PDF), "/pg123-images-3.epub": ("application/epub+zip", LIBRO), "/mele.zip": ("application/zip", b"PK"+bytes(5000)), "/rotto.epub": ("application/epub+zip", b"PK"+bytes(300)), "/rubrica.csv": ("application/octet-stream", b"nome,telefono\nAnna,123\n")}.get(s.path)
        if s.path == "/": s.manda("text/html", b"<title>Casa</title><body style='margin:0;background:#20c040'>"+b"".join(f"<p style='margin:0;height:60px'><a href='{h}' style='display:block;height:60px'>{h}</a></p>".encode() for h in ("/a.pdf", "/pg123-images-3.epub", "/mele.zip", "/lento.zip", "/rotto.epub", "/rubrica.csv", "/tronco.zip")))
        elif r: s.manda(*r)
        elif s.path in ("/lento.zip", "/tronco.zip"):
            s.send_response(200); s.send_header("Content-Type", "application/zip"); s.send_header("Content-Length", str(40*50000)); s.end_headers()
            for i in range(40):
                try: s.wfile.write(b"L"*50000); s.wfile.flush()
                except OSError: return
                if s.path == "/tronco.zip" and i == 4: s.close_connection = True; return
                time.sleep(.15)
        else: s.send_error(404)
class T(socketserver.ThreadingMixIn, http.server.HTTPServer): daemon_threads = True; allow_reuse_address = True
srv = T(("127.0.0.1", 0), S); U = "127.0.0.1:%d" % srv.server_port; __import__("threading").Thread(target=srv.serve_forever, daemon=True).start()
def pix(x, y): return struct.unpack_from("<I", fb(), (y*W+x)*4)[0] & 0xffffff
def vicino_a(v, c, t=6): return all(abs((v >> s & 255)-k) < t for s, k in zip((16, 8, 0), c))
VERDE = (0x20, 0xc0, 0x40); voce = lambda i: (300, 36+60*i+30); striscia = lambda: pix(8, 660) == ruolo("BOX_LOW") and ce("Chiudi" if not ce("Annulla") else "Annulla"); pagina = lambda: vicino_a(pix(900, 600), VERDE)
CHIUDI, SALVA, APRI = (954, 674), (832, 674), (710, 674); chiaro = lambda: schermo() == "READ"; docs = lambda: sorted(x for x in os.listdir(DOC) if x[0] != "."); ram = lambda: os.listdir(RUN+"/scarico") if os.path.isdir(RUN+"/scarico") else []
def alza(x=512, da=740, a=480):                 # dito su dal bordo in basso, poi fermo, poi si alza: le app recenti
    global cnt; cnt += 1
    for i in range(9): put(x, da+(a-da)*i//8, 1, x, da); time.sleep(.02)
    time.sleep(.6); put(x, a, 0, x, da); time.sleep(.35)
p = subprocess.Popen([EXE], stdout=subprocess.DEVNULL, env={})
def alive(): return p.poll() is None
try:
    time.sleep(.8); tap(*WEB); check("si apre il browser vero", wait(lambda: (rd(RUN+"/web.log") is not None) and pix(500, 400) != ruolo("SURFACE_DIM"), 8)); time.sleep(1); tap(602, 740); time.sleep(.3); scrivi(U+"\n"); check("il sito finto", wait(pagina, 8), hex(pix(900, 600))); time.sleep(.5); shot("w01-sito")
    # ---- un PDF
    tap(*voce(0)); check("un PDF si apre da solo", wait(lambda: vicino_a(pix(256, 640), C[0]) and vicino_a(pix(768, 640), C[1]), 8), hex(pix(256, 640))); shot("w02-pdf"); tap(*BACK); check("Indietro: la pagina, con la striscia", wait(lambda: striscia() and vicino_a(pix(900, 500), VERDE), 3)); time.sleep(.2); shot("w03-striscia")
    tap(*APRI); check("Apri", wait(lambda: vicino_a(pix(256, 640), C[0]), 5)); tap(*BACK); wait(striscia, 3); tap(*SALVA); check("Salva: nei Documenti", wait(lambda: docs() == ["a.pdf"], 3) and open(DOC+"/a.pdf", "rb").read() == PDF, docs()); check("la striscia se ne va", wait(lambda: not striscia() and pagina(), 3)); check("e la memoria si libera", ram() == [], ram()); shot("w04-salvato")
    # ---- un EPUB
    tap(857, 740); time.sleep(1); h_ = rd(RUN+"/inizio.html") or ""; shot("w04b-inizio"); check("fra le pagine viste c'e' il sito e non il file", "Viste di recente" in h_ and U in h_ and "a.pdf" not in h_, h_[-600:]); tap(*BACK); check("Indietro: il sito", wait(pagina, 5)); time.sleep(.3)
    tap(*voce(1)); check("un EPUB si legge", wait(chiaro, 10), hex(pix(8, 400))); time.sleep(.4); shot("w05-epub"); check("prende titolo e autore", ram() == ["Il gatto - nero - Anna Bianchi.epub"], ram()); tap(950, 400); tap(950, 400); time.sleep(.3); shot("w06-epub-due"); tap(*BACK); check("Indietro: la pagina", wait(lambda: striscia(), 3)); shot("w07-striscia")
    check("i file non salvati non lasciano segni", "scarico" not in (rd(DOC+"/.letture") or ""), rd(DOC+"/.letture")); tap(*SALVA); check("salvato col nome giusto", wait(lambda: "Il gatto - nero - Anna Bianchi.epub" in docs(), 3), docs())
    # ---- file che non si aprono, e Chiudi
    tap(*voce(2)); check("uno zip: solo la striscia", wait(striscia, 5) and ram() == ["mele.zip"], ram()); time.sleep(.4); shot("w08-zip"); tap(*APRI); time.sleep(.4); shot("w09-non-si-apre"); check("non si apre e si resta li'", striscia() and alive()); tap(*CHIUDI); check("Chiudi: via anche il file", wait(lambda: not striscia() and ram() == [], 3), ram())
    # ---- lungo: a che punto e', annullare, uscire e tornare
    tap(*voce(3)); check("scaricando, la striscia", wait(striscia, 5)); time.sleep(1.2); shot("w10-arriva"); a = region(fb(), 24, 690, 600, 12); time.sleep(1); b = region(fb(), 24, 690, 600, 12); check("la barra avanza", a != b); tap(*CHIUDI); check("Annulla", wait(lambda: not striscia() and ram() == [], 4), ram()); time.sleep(.6); check("e resta via", not striscia())
    tap(*voce(3)); wait(striscia, 5); time.sleep(.5); tap(*HOME); time.sleep(.3); check("dalla Home continua", wait(lambda: ram() == ["lento.zip"] and os.path.getsize(RUN+"/scarico/lento.zip") == 2000000, 12), ram()); time.sleep(.5); shot("w11-arrivato"); tap(*WEB); check("ed e' in Internet", wait(striscia, 3)); time.sleep(2.6); shot("w12-pronto"); tap(*CHIUDI); time.sleep(.3)
    # ---- cose che vanno male
    tap(*voce(6)); check("arriva a meta': si dice", wait(lambda: striscia() and ce("Chiudi"), 8)); time.sleep(.5); shot("w13-tronco"); check("e non resta niente", ram() == [], ram()); tap(*CHIUDI); time.sleep(.2); check("Chiudi", not striscia())
    tap(*voce(4)); wait(striscia, 5); time.sleep(1.5); shot("w14-rotto"); check("un EPUB rotto non si apre", not chiaro() and alive() and striscia()); tap(*CHIUDI); time.sleep(.3)
    tap(*voce(5)); wait(striscia, 5); tap(*APRI); time.sleep(.6); shot("w15-testo"); check("un file di testo si apre in Note", schermo() == "NOTE" and not striscia() and alive()); tap(*BACK); check("Indietro torna a Internet", wait(striscia, 3)); shot("w16-ritorno"); tap(*CHIUDI); time.sleep(.2)
    # ---- app recenti: chiudere Internet libera la memoria
    tap(*voce(2)); wait(striscia, 5); time.sleep(.3); check("il file c'e'", ram() == ["mele.zip"], ram()); alza(); time.sleep(.3); shot("w17-recenti"); tap(52+261, 150+24); check("chiudere Internet butta il file", wait(lambda: ram() == [], 4), ram()); check("e il browser", wait(lambda: subprocess.run(["pgrep", "-f", RUN+"/ns/nsfb"], capture_output=True).returncode == 1, 4)); shot("w17b-chiuso")
    # ---- i libri: elenco, File, segni, dizionario
    tap(1000, 600); time.sleep(.3); tap(*HOME); tap(*LIBRI); time.sleep(.5); shot("w18-libri"); tap(400, 128); check("dalla libreria", wait(chiaro, 8)); time.sleep(.3); tap(950, 400); tap(950, 400); time.sleep(.3); shot("w19-letto"); x = fb(); tap(*BACK); time.sleep(.4); m = [l for l in (rd(DOC+"/.letture") or "").split("\n") if l.endswith(".epub")]; check("il segno resta", len(m) == 1 and int(m[0].split()[0]) > 0, m); shot("w20-percento")
    tap(400, 128); check("si riapre", wait(chiaro, 8)); time.sleep(.4); check("dove si era", region(fb(), 0, 40, W, 640) == region(x, 0, 40, W, 640)); tap(936, 740); time.sleep(.4); shot("w21-indice"); tap(*BACK); time.sleep(.2)
    cnt += 1; put(200, 300, 1, 200, 300); time.sleep(.8); put(200, 300, 0, 200, 300); time.sleep(1); shot("w22-dizionario"); tap(*BACK); check("dal dizionario si torna al libro", wait(chiaro, 8)); time.sleep(.3); check("alla stessa pagina", region(fb(), 0, 40, W, 640) == region(x, 0, 40, W, 640)); shot("w23-tornato")
    tap(*HOME); tap(*FILE); time.sleep(.4); n = docs().index("Il gatto - nero - Anna Bianchi.epub"); tap(*riga_file(n)); time.sleep(.2); tap(*riga_file(n)); check("da File", wait(chiaro, 8)); tap(*BACK); time.sleep(.4); shot("w24-file"); check("e Indietro torna a File", not chiaro() and alive())
    # ---- i Documenti pieni
    open(DOC+"/grande.bin", "wb").write(os.urandom(1 << 20)*27); tap(*HOME); tap(*WEB); time.sleep(2); tap(602, 740); time.sleep(.3); scrivi(U+"\n"); wait(pagina, 8); time.sleep(.4); tap(*voce(2)); wait(striscia, 5); time.sleep(.3); tap(*SALVA); time.sleep(.4); shot("w25-pieno"); check("Documenti pieni: non si salva", "mele.zip" not in docs() and striscia(), docs()); os.remove(DOC+"/grande.bin")
    open(RUN+"/memoria.stato", "w").write("pieno 31000000 30171136\n"); check("e viene detto", wait(lambda: region(fb(), 300, 645, 400, 50) != region(fb(), 300, 100, 400, 50), 1) and alive()); os.remove(RUN+"/memoria.stato")
    # ---- il browser cade mentre scarica
    tap(*CHIUDI); time.sleep(.2); tap(*voce(3)); wait(striscia, 5); time.sleep(.6); subprocess.run(["pkill", "-9", "-f", RUN+"/ns/nsfb"]); time.sleep(1); shot("w26-caduto"); check("cade: niente striscia e niente pezzi", not striscia() and ram() == [] and alive(), ram())
finally:
    p.kill(); p.wait(); subprocess.run(["pkill", "-f", RUN+"/"])
print("ERRORI:", bad); sys.exit(bad != 0)
