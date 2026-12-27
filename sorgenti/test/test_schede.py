#!/usr/bin/env python3
"""Prova le schede di Internet con tutto vero tranne l'iPad: l'interfaccia e NetSurf compilato per il PC (NSFB=..., RES=...), un sito
finto e un finto PC per YouTube. Nuove, dietro e davanti, immagini, chiusure, Indietro, altre app. Stessi argomenti di test_ipadui.py."""
import os
QUI = os.path.dirname(os.path.abspath(__file__))
_s = open(QUI+"/test_ipadui.py", encoding="utf-8").read()
exec(compile(_s[:_s.index("p = subprocess.Popen([EXE]")], "test_ipadui.py", "exec"))
import http.server, socketserver
NSFB = os.environ.get("NSFB", os.path.join(os.path.dirname(os.path.abspath(__file__)), "../../terzi/lavoro/browser/host/netsurf/nsfb")); RES = os.environ.get("RES", os.path.join(os.path.dirname(os.path.abspath(__file__)), "../../terzi/lavoro/browser/res"))
os.rename(RUN+"/ns/nsfb", RUN+"/ns/finto"); shutil.rmtree(RUN+"/ns/res", ignore_errors=True); os.symlink(RES, RUN+"/ns/res"); open(RUN+"/wifi.ok", "w").write("1"); os.symlink(NSFB, RUN+"/ns/nsfb")
shutil.rmtree(DOC, ignore_errors=True); os.makedirs(DOC)
COL = {"rosso": (200, 30, 30), "verde": (30, 160, 40), "blu": (40, 60, 200), "giallo": (220, 200, 40), "viola": (140, 40, 160)}; VISTE = []; ANCORA = threading.Event(); DOPO = threading.Event()
LUNGO = "a"*900
_a = sys.argv; sys.argv = ["tubo.py", "127.0.0.1", "3199", "127.0.0.1"]; sys.path.insert(0, QUI+"/../servizi"); sys.dont_write_bytecode = True; import tubo; sys.argv = _a        # le pagine vere che il PC prepara per YouTube
class S(http.server.BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    def log_message(s, *a): pass
    def do_GET(s):
        VISTE.append(s.path); n = s.path.strip("/").split("?")[0]; tipo = "text/html"
        if n.startswith("dopo") and not DOPO.is_set(): s.connection.shutdown(2); return        # il PC non risponde ancora
        if n == "file.zip": b = b"PK"+bytes(3000); tipo = "application/zip"
        elif n == "tubo": b = tubo.page("<table><tr><td class=m><td><b>Un video</b><br><br><small>canale</small></table>", "gatti")
        elif n.startswith("cerca") or n == "":  # la pagina di YouTube sul PC
            b = b"<title>YouTube</title><body style='margin:0;background:#a0a0a0'><a href='/cerca?q=gatti' style='display:block;height:120px;background:#606060'>gatti</a>" + (b"<p>risultati" if n else b"")
        else:
            if n.startswith("lenta"): ANCORA.wait(6)
            c = COL.get(n.split("-")[-1], (250, 250, 250))
            b = (f"<title>Pagina {n}</title><body style='margin:0;background:rgb{c}'>"+"".join(f"<p style='margin:0;height:60px'><a href='/{h}' style='display:block;height:60px'>{h}</a></p>" for h in ("verde", "blu", "lenta-giallo", "file.zip", "viola#fondo"))
                 + "<p style='margin:0;height:60px'>parola</p><div style='height:3000px'></div><p id=fondo style='margin:0;height:1000px'>fondo</p>").encode()
        try: s.send_response(200); s.send_header("Content-Type", tipo); s.send_header("Content-Length", str(len(b))); s.end_headers(); s.wfile.write(b)
        except OSError: pass
class T(socketserver.ThreadingMixIn, http.server.HTTPServer):
    daemon_threads = True; allow_reuse_address = True
    def handle_error(s, *a): pass
srv = T(("127.0.0.1", 0), S); U = "127.0.0.1:%d" % srv.server_port; threading.Thread(target=srv.serve_forever, daemon=True).start()
try: yt = T(("127.0.0.1", 3129), S); threading.Thread(target=yt.serve_forever, daemon=True).start()
except OSError: yt = None; print("(porta 3129 occupata: niente YouTube)")
def colori(d, x, y, w, h): r = region(d, x, y, w, h); return {v & 0xffffff for v in struct.unpack("<%dI" % (len(r)//4), r)}
def pix(x, y): return struct.unpack_from("<I", fb(), (y*W+x)*4)[0] & 0xffffff
def vic(v, c, t=8): return all(abs((v >> s & 255)-k) < t for s, k in zip((16, 8, 0), c))
def pagina(n, y=640): return lambda: vic(pix(900, y), COL[n])
voce = lambda i: (300, 36+60*i+30)
def tieni(x, y): global cnt; cnt += 1; [(put(x, y, 1, x, y), time.sleep(.1)) for _ in range(9)]; put(x, y, 0, x, y); time.sleep(.3)
def menu(nome): return next((( int(a), int(b)) for l in (rd(RUN+"/menu") or "").splitlines() for v, a, b in [l.split("|")] if v == nome), None)
SCHEDE, NUOVA_N, IND = (684, 740), (377, 740), (602, 740)
CW, CH = 272, 213
def cart(k, n):                                 # il centro del cartellino k con n schede aperte
    r = min(n, 8)//3+1; gx, gy = (W-3*CW)//4, (676-3*CH)//4; y0 = 36+(676-r*CH-(r-1)*gy)//2
    return gx+k%3*(CW+gx)+CW//2, y0+k//3*(CH+gy)+CH//2
def croce(k, n): x, y = cart(k, n); return x+CW//2-26, y-CH//2+22
def bordo(k, n): x, y = cart(k, n); return pix(x-CW//2-2, y) == ruolo("PRIMARY")
def vai(u): tap(*IND); time.sleep(.25); scrivi(u+"\n")
def recenti(da=740, a=480, x=512):
    global cnt; cnt += 1
    for i in range(9): put(x, da+(a-da)*i//8, 1, x, da); time.sleep(.02)
    time.sleep(.6); put(x, a, 0, x, da); time.sleep(.35)
p = subprocess.Popen([EXE], stdout=subprocess.DEVNULL, env={})
def alive(): return p.poll() is None
def ns(): return [int(x) for x in subprocess.run(["pgrep", "-f", RUN+"/ns/nsfb"], capture_output=True, text=True).stdout.split()]
try:
    time.sleep(.8); tap(*WEB); check("si apre il browser vero", wait(lambda: rd(RUN+"/web.log") is not None and pix(500, 400) != ruolo("SURFACE_DIM"), 8)); time.sleep(.8); shot("s01-inizio")
    vai(U+"/rosso"); check("la prima pagina", wait(pagina("rosso"), 8), hex(pix(900, 640))); time.sleep(.4); shot("s02-barra")
    # ---- dito fermo su un collegamento: Nuova scheda, dietro
    tieni(*voce(0)); check("nel menu c'e' Nuova scheda", menu("Nuova scheda") is not None, rd(RUN+"/menu")); shot("s03-menu"); n = len(VISTE); tap(*menu("Nuova scheda")); check("la carica", wait(lambda: "/verde" in VISTE[n:], 5), VISTE); time.sleep(.6); check("ma resta quella di prima", pagina("rosso")(), hex(pix(900, 640))); shot("s04-aperta-dietro")
    tap(*SCHEDE); time.sleep(.4); shot("s05-schede"); check("due cartellini: davanti il primo", bordo(0, 2) and not bordo(1, 2)); x, y = cart(0, 2); check("con l'immagine della pagina", vic(pix(x+60, y+60), COL["rosso"]), hex(pix(x+60, y+60)))
    tap(*cart(1, 2)); check("un tocco: la seconda", wait(pagina("verde"), 5), hex(pix(900, 640))); time.sleep(.3); shot("s06-seconda"); tap(*BACK); check("Indietro: la chiude e torna alla prima", wait(pagina("rosso"), 5), hex(pix(900, 640))); time.sleep(.3); tap(*SCHEDE); time.sleep(.4); check("ne resta una", bordo(0, 1) and not bordo(1, 1), hex(pix(*cart(1, 1)))); shot("s07-una"); tap(*BACK); check("Indietro dalle schede: la pagina", wait(pagina("rosso"), 3))
    # ---- ogni scheda ha la sua posizione e la sua storia
    drag((500, 600), (500, 300), 12, .03, .05); time.sleep(2.2); a = region(fb(), 0, 40, 1000, 600); tap(*SCHEDE); time.sleep(.3); tap(*NUOVA_N); check("Nuova scheda: la pagina iniziale", wait(lambda: pix(20, 600) == ruolo("SURFACE"), 6), hex(pix(20, 600))); time.sleep(.5); shot("s08-nuova"); vai(U+"/blu"); check("e ci si va dove si vuole", wait(pagina("blu"), 6)); time.sleep(.3)
    tap(*voce(0)); check("un collegamento, nella stessa scheda", wait(pagina("verde"), 5)); time.sleep(.4); tap(*SCHEDE); time.sleep(.3); shot("s09-due"); tap(*cart(0, 2)); check("la prima e' dov'era", wait(lambda: region(fb(), 0, 40, 1000, 600) == a, 5)); time.sleep(.2); shot("s10-prima")
    tap(*SCHEDE); time.sleep(.3); tap(*cart(1, 2)); wait(pagina("verde"), 5); time.sleep(.3); tap(*BACK); check("Indietro nella sua storia", wait(pagina("blu"), 5)); time.sleep(.5); tap(317, 740); check("Avanti pure", wait(pagina("verde"), 5)); time.sleep(.3)
    # ---- una che carica ancora
    tieni(*voce(2)); tap(*(menu("Nuova scheda") or (1, 1))); time.sleep(.5); tap(*SCHEDE); time.sleep(.4); shot("s11-carica"); tap(*cart(2, 3)); time.sleep(.6); shot("s12-bianca"); check("una scheda che carica: bianca", vic(pix(900, 640), (255, 255, 255)), hex(pix(900, 640))); ANCORA.set(); check("poi arriva", wait(pagina("giallo"), 6)); time.sleep(.3)
    # ---- le crocette
    tap(*SCHEDE); time.sleep(.4); shot("s13-tre"); tap(*croce(0, 3)); time.sleep(.4); shot("s14-chiusa-una"); check("la crocetta chiude, e si resta qui", bordo(1, 2) and not bordo(0, 2)); tap(*croce(1, 2)); time.sleep(.5); shot("s15-chiusa-davanti"); check("chiusa quella davanti: un'altra", bordo(0, 1)); tap(*cart(0, 1)); check("che si apre", wait(pagina("verde"), 5), hex(pix(900, 640)))
    tap(*SCHEDE); time.sleep(.3); tap(*croce(0, 1)); check("chiusa l'ultima: la pagina iniziale", wait(lambda: pix(20, 600) == ruolo("SURFACE"), 6), hex(pix(20, 600))); time.sleep(.4); shot("s16-ultima"); check("fra le pagine viste ci sono", "Pagina verde" in (rd(RUN+"/inizio.html") or ""), (rd(RUN+"/inizio.html") or "")[-600:])
    # ---- file, punto della pagina, tante schede
    vai(U+"/rosso"); wait(pagina("rosso"), 6); time.sleep(.3); tieni(*voce(3)); tap(*(menu("Nuova scheda") or (1, 1))); check("un file: si scarica", wait(lambda: pix(8, 660) == ruolo("BOX_LOW"), 5)); time.sleep(.6); tap(954, 674); time.sleep(.3); tap(*SCHEDE); time.sleep(.4); shot("s17-file"); check("e non lascia una scheda bianca", bordo(0, 1)); tap(*BACK); wait(pagina("rosso"), 3)
    tap(*voce(4)); check("pagina#punto: si arriva al punto", wait(lambda: vic(pix(900, 300), COL["viola"]), 5) and wait(lambda: pix(1019, 60) == pix(900, 60), 3)); time.sleep(.6); shot("s18-punto"); tap(*BACK); wait(pagina("rosso"), 5); time.sleep(.5); check("Indietro: di nuovo in cima", pix(1019, 60) != pix(900, 60)); shot("s18b-torna")
    for i in range(9): tieni(*voce(i % 2)); q = menu("Nuova scheda"); tap(*(q or (1, 1))); time.sleep(.35); (i == 7) and shot("s19-troppe")
    tap(*SCHEDE); time.sleep(.5); shot("s20-otto"); check("al massimo otto", bordo(0, 8)); a = fb(); tap(*NUOVA_N); time.sleep(.3); check("Nuova scheda e' spento", region(fb(), 0, 40, W, 660) == region(a, 0, 40, W, 660)); tap(*cart(7, 8)); check("l'ottava", wait(lambda: pagina("blu")() or pagina("verde")(), 5)); time.sleep(.3)
    # ---- in verticale
    # ---- YouTube ha la sua
    if yt:
        tap(*SCHEDE); time.sleep(.3)
        for i in range(7, 1, -1): tap(*croce(i, i+1)); time.sleep(.25)
        time.sleep(.3); shot("s21-due"); tap(*cart(0, 2)); wait(pagina("rosso"), 5); time.sleep(.3)
        tap(*HOME); tap(*TUBE); check("YouTube", wait(lambda: vic(pix(900, 100), (0x60, 0x60, 0x60)), 6), hex(pix(900, 100))); time.sleep(.3); tap(300, 90); check("i risultati", wait(lambda: any(v.startswith("/cerca") for v in VISTE), 5)); time.sleep(.5); n = len(VISTE); shot("s22-youtube")
        tap(*HOME); tap(*WEB); check("Internet: la pagina di prima", wait(pagina("rosso"), 5), hex(pix(900, 640))); time.sleep(.3); tap(*HOME); tap(*TUBE); check("YouTube: ancora i risultati, senza ricaricare", wait(lambda: vic(pix(900, 100), (0x60, 0x60, 0x60)), 5) and not [v for v in VISTE[n:] if v.startswith("/cerca") or v == "/"], VISTE[n:]); time.sleep(.3)
        recenti(); time.sleep(.4); shot("s23-recenti"); tap(52+261, 150+24); time.sleep(.6); shot("s24-tolto-youtube"); tap(1005, 400); time.sleep(.3); check("chiuso YouTube, Internet resta", len(ns()) == 1); tap(*HOME); tap(*WEB); check("con le sue pagine", wait(pagina("rosso"), 5)); time.sleep(.3); tap(*SCHEDE); time.sleep(.4); shot("s25-senza-youtube"); check("due schede", bordo(0, 2)); tap(*BACK); time.sleep(.3)
        recenti(); time.sleep(.3); tap(52+261, 150+24); check("chiuso anche Internet: il browser se ne va", wait(lambda: not ns(), 5)); tap(1005, 400); time.sleep(.3)
    # ---- da un'altra app: Cerca
    tap(*HOME); tap(*WEB); time.sleep(1.2); vai(U+"/rosso"); wait(pagina("rosso"), 8); time.sleep(.4); tap(*HOME); time.sleep(.3); tap(*bi("B_FIND")); time.sleep(.4); scrivi(U+"/blu"); shot("s26-cerca"); tap(*bi("B_FDGO")); check("da Cerca: la pagina, in una scheda sua", wait(pagina("blu"), 8), hex(pix(900, 640))); time.sleep(.4); shot("s27-cerca")
    tap(*BACK); time.sleep(.4); check("Indietro torna a Cerca", schermo() == "FIND", schermo()); tap(*HOME); tap(*WEB); check("e la scheda di prima c'e' ancora", wait(pagina("rosso"), 5), hex(pix(900, 640))); time.sleep(.3)
    check("ancora viva", alive())
    # ---- il PC non risponde (in questa rete finta non c'e'): la pagina d'errore dice che cosa fare, e presto
    tap(*HOME); tap(*WEB); time.sleep(.8); t0 = time.time(); vai("192.168.7.1:3129"); check("il PC non risponde: lo dice in pochi secondi", wait(lambda: pix(20, 600) == ruolo("SURFACE") and pix(840, 125) == ruolo("CARD"), 20) and time.time()-t0 < 14, (round(time.time()-t0, 1), hex(pix(20, 600)), hex(pix(840, 125)))); time.sleep(.4); shot("s29-pc")
    tap(512, 15); time.sleep(.3); tap(*bi("B_CCDARK")); time.sleep(.3); tap(30, 640); time.sleep(.3); tap(*bi("B_WREL")); check("tema scuro: anche la pagina d'errore", wait(lambda: pix(20, 600) == ruolo("SURFACE", 1) and pix(840, 125) == ruolo("CARD", 1), 20), (hex(pix(20, 600)), hex(pix(840, 125)))); time.sleep(.4); shot("s30-pc-scuro")
    def tubo_c(sc): f = colori(fb(), 0, 40, W, 660); return pix(20, 600) == ruolo("SURFACE", sc) and pix(980, 200) == ruolo("CARD", sc) and all(ruolo(r, sc) in f for r in ("PRIMARY", "BOX_HIGHEST", "ACCENT", "ON_SURFACE_VAR"))
    vai(U+"/tubo"); check("e le pagine del PC per YouTube", wait(lambda: tubo_c(1), 8), hex(pix(980, 200))); time.sleep(.4); shot("s31-tubo-scuro"); vai(U+"/rosso"); check("i siti restano coi loro colori", wait(pagina("rosso"), 6), hex(pix(900, 640))); time.sleep(.3)
    tap(512, 15); time.sleep(.3); tap(*bi("B_CCDARK")); time.sleep(.2); tap(*bi("B_CCDARK")); time.sleep(.3); tap(30, 640); time.sleep(.3); vai(U+"/tubo"); check("di nuovo chiaro", wait(lambda: tubo_c(0), 8), hex(pix(980, 200))); time.sleep(.3); shot("s32-tubo-chiaro"); vai(U+"/rosso")
    vai(U+"/dopo-viola"); check("un sito che non risponde", wait(lambda: pix(840, 125) == ruolo("CARD"), 15), hex(pix(840, 125))); time.sleep(.5); DOPO.set(); tap(*bi("B_WREL")); check("adesso risponde: la freccia per ricaricare lo riprova", wait(pagina("viola"), 8), hex(pix(900, 640))); time.sleep(.4); tap(*BACK); check("e Indietro torna alla pagina di prima", wait(pagina("rosso"), 6), hex(pix(900, 640)))
    # ---- il browser cade con le schede aperte
    tap(*HOME); tap(*WEB); wait(pagina("rosso"), 5); time.sleep(.3); tieni(*voce(0)); tap(*(menu("Nuova scheda") or (1, 1))); time.sleep(.6); tap(*SCHEDE); time.sleep(.3); [os.kill(x, 9) for x in ns()]; time.sleep(1); shot("s28-caduto"); check("caduto: l'interfaccia resta", alive())
finally:
    p.kill(); p.wait(); subprocess.run(["pkill", "-f", RUN+"/"])
print("ERRORI:", bad); sys.exit(bad != 0)
