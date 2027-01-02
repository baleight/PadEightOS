#!/usr/bin/env python3
"""Prova AppStorEight: un negozio vero (../app/negozio.py, con una chiave sua) servito da questo PC, la parte del browser che scarica e
controlla (../browser/negozio.h), /bin/app, e l'interfaccia che carica e toglie le app mentre gira. Poi le app che si rompono apposta.
Stessi strumenti e argomenti di test_ipadui.py; in <cartella>/app ci sono le app compilate per il PC, in app.prova quella che si rompe."""
import http.server, os
_s = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "test_ipadui.py"), encoding="utf-8").read()
exec(compile(_s[:_s.index("p = subprocess.Popen([EXE]")], "test_ipadui.py", "exec"))
QUI = os.path.dirname(os.path.abspath(__file__)); S = os.path.normpath(QUI+"/.."); AP = RAD+"/app"; APP = D+"/app"; NEG = D+"/negozio"; os.makedirs(DOC, exist_ok=True)
BB = os.environ.get("BUSYBOX") or subprocess.run(["sh", QUI+"/busybox.sh"], stdout=subprocess.PIPE, text=True, check=True).stdout.strip(); IDS = sorted(os.listdir(APP))
# ---- il negozio
for d in ("tutte", "icone", "negozio", "h"): shutil.rmtree(D+"/"+d, True)
os.makedirs(D+"/icone"); os.makedirs(D+"/h"); r = subprocess.run([EXE, "icone", D+"/icone"], capture_output=True, text=True, env={}); check("le icone le disegna il codice delle app", r.returncode == 0 and len(os.listdir(D+"/icone")) == len(IDS), r.stdout)
os.rename(APP, D+"/tutte"); os.makedirs(APP)
for i in IDS:
    if os.path.exists(f"{AP}/{i}/motore.c"): open(f"{D}/tutte/{i}/motore.mod", "wb").write(b"m"*999)
    for p in re.findall(r"^programmi (.*)", open(f"{AP}/{i}/scheda.txt").read(), re.M): [open(f"{D}/tutte/{i}/{x}", "wb").write(os.urandom(300000 if x == "pdf" else 2000)) for x in p.split()]
for i in IDS:                                   # i file che un'app si porta dietro, come fa compila.sh
    for c in re.findall(r"^dati (.*)", open(f"{AP}/{i}/scheda.txt").read(), re.M): [shutil.copy(f"{AP}/{i}/{c}/{x}", f"{D}/tutte/{i}/{x}") for x in os.listdir(f"{AP}/{i}/{c}")]
SCH = D+"/schede"; shutil.rmtree(SCH, True); shutil.copytree(AP, SCH, ignore=shutil.ignore_patterns("*.c", "*.h", "__pycache__"))
for i in IDS:                                   # qui cominciano tutte dalla 1.0, senza novita': i numeri veri cambiano, la prova no
    p = f"{SCH}/{i}/scheda.txt"; t = open(p, encoding="utf-8").read(); open(p, "w", encoding="utf-8").write(re.sub(r"^(versione) .*", r"\1 1.0", re.sub(r"^novita .*\n", "", t, flags=re.M), flags=re.M))
for i in IDS:
    if os.path.exists(f"{AP}/{i}/motore.c"): open(f"{SCH}/{i}/motore.c", "w").close()
E = {**os.environ, "NEGOZIO_CHIAVE": D+"/chiave.pem", "APP_H": S+"/desktop/app.h"}
def neg(*a): return subprocess.run([sys.executable, "-I", SCH+"/negozio.py", *a], capture_output=True, text=True, env=E)
def pubblica(*a): r = neg("pubblica", D+"/tutte", D+"/icone", NEG, *a); return r.returncode == 0, r.stdout+r.stderr
def scheda(i, a, b): p = f"{SCH}/{i}/scheda.txt"; t = open(p, encoding="utf-8").read(); open(p, "w", encoding="utf-8").write(t.replace(a, b))
r = neg("chiave", D+"/h/chiave.h"); check("chiave nuova", r.returncode == 0 and os.stat(D+"/chiave.pem").st_mode & 0o77 == 0, r.stderr); r = pubblica(); check("negozio pubblicato", r[0], r); check("pubblicando di nuovo non cambia niente", "Niente di nuovo" in pubblica()[1])
for f in ("rete.h", "testo.h", "negozio.h"): shutil.copy(f"{S}/browser/{f}", D+"/h/")
open(D+"/h/m.c", "w").write('#include "testo.h"\n#include "negozio.h"\nint main(int c, char **v) { return c > 3 ? negozio_main(c - 2, v + 2) : 2; }\n')
subprocess.run(["gcc", "-O1", "-w", "-D_GNU_SOURCE", "-o", RUN+"/ns/negozio", D+"/h/m.c", "-lcurl", "-lcrypto", "-lpng"], check=True)
os.rename(RUN+"/ns/nsfb", RUN+"/ns/nsfb.finto"); open(RUN+"/ns/nsfb", "w").write(f'#!/bin/sh\ncase $1 in --negozio) exec {RUN}/ns/negozio "$@" ;; *) exec {RUN}/ns/nsfb.finto "$@" ;; esac\n'); os.chmod(RUN+"/ns/nsfb", 0o755)
s = open(S+"/rootfs-overlay/bin/app", encoding="utf-8").read(); os.makedirs(D+"/bbin", exist_ok=True); os.path.lexists(D+"/bbin/busybox") or os.symlink(BB, D+"/bbin/busybox")
s = re.sub(r"^#!.*", f"#!{BB} sh", s); s = s.replace("export PATH=/bin:/sbin:/usr/bin:/usr/sbin", f"export PATH={D}/bbin:/usr/bin:/bin").replace("${APPDIR:-/app}", APP).replace("${RUNDIR:-/tmp}", RUN).replace("${API:-", f"${{API:-{API}").replace("/etc/app.api", "/dev/null")
open(RUN+"/ns/app", "w", encoding="utf-8").write(f"#!/bin/sh\nexec {BB} sh {RUN}/ns/app.sh \"$@\"\n"); open(RUN+"/ns/app.sh", "w", encoding="utf-8").write(s); os.chmod(RUN+"/ns/app", 0o755)
# ---- il sito
chiesti = []; lento = set(); guasto = {}
class Sito(http.server.BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def do_GET(self):
        chiesti.append(self.path); n = self.path.lstrip("/").removeprefix("neg/"); b = guasto.get(n) if n in guasto else open(NEG+"/"+n, "rb").read() if os.path.isfile(NEG+"/"+n) else None
        self.send_response(200 if b is not None else 404); self.send_header("Content-Length", str(len(b or b""))); self.end_headers()
        try:
            for i in range(0, len(b or b""), 8192):
                self.wfile.write(b[i:i+8192])
                if any(x in n for x in lento): self.wfile.flush(); time.sleep(.12)
        except OSError: pass
sito = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Sito); threading.Thread(target=sito.serve_forever, daemon=True).start()
open(RUN+"/negozio.conf", "w").write(f"http://127.0.0.1:{sito.server_port}/neg\n"); open(RUN+"/wifi.ok", "w").write("10.0.0.7\n"); open(RUN+"/app.stato", "w").write("ok 1000 30171136\n")
# ---- dove stanno le cose
SIST = ["web", "note", "orol", "file", "net", "sys", "store"]; ORD = {"web": 10, "note": 110, "orol": 160, "file": 190, "net": 200, "sys": 210, "store": 900, "rotta": 300}
for i in IDS: ORD[i] = int(re.search(r"\.ord = (\d+)", open(f"{AP}/{i}/{i}.c", encoding="utf-8").read()).group(1))
def ci(): return sorted(x for x in os.listdir(APP) if x[0] != ".")
def casa(n, ferme=()): L = sorted((x for x in SIST+ci() if x not in ferme), key=lambda k: ORD[k]); return cella(L.index(n), len(L))
def slot(k): return (12+k % 2*(494+12)+200, 98+k//2*96+48-6), (12+k % 2*(494+12)+494-75, 98+k//2*96+48)     # il riquadro (testo) e il suo bottone
NOMI = {i: re.search(r"^nome (.*)", open(f"{AP}/{i}/scheda.txt", encoding="utf-8").read(), re.M).group(1) for i in IDS}
def elenco(): return sorted(IDS, key=lambda i: NOMI[i].lower())
def corpo(): return region(fb(), 0, 90, 1024, 620)
def vers(i): t = rd(f"{APP}/{i}/app.txt") or ""; return (re.findall(r"^versione (.*)", t, re.M) or [None])[0]
def avvia(*a):                                  # come fa ui-run
    if os.path.exists(RUN+"/app.caduta"): os.replace(RUN+"/app.caduta", RUN+"/app.dire")
    return subprocess.Popen([EXE, *a], stdout=open(RUN+"/ui.log", "ab"), env={})
VAI, TOGLI, SI, NO, RIC, TUTTE = (908, 88), (908, 144), (642, 470), (382, 470), (357, 740), (530, 740)
p = avvia()
try:
    time.sleep(.8); check("avvio con le sole app del sistema", p.poll() is None); home = fb(); shot("s00-home")
    tap(*casa("store")); check("AppStorEight chiede l'elenco", wait(lambda: "/neg/catalogo" in chiesti), chiesti); check("e le icone", wait(lambda: any("icone-" in c for c in chiesti)), chiesti); time.sleep(.6); shot("s01-elenco"); e0 = corpo()
    check("il numero dell'elenco si ricorda", rd(RUN+"/negozio.serie") == "1", rd(RUN+"/negozio.serie")); L = elenco()
    tap(*slot(L.index("agenda"))[1]); check("Installa: arriva il pacchetto", wait(lambda: any("agenda-1.0" in c for c in chiesti)), chiesti); check("e l'app", wait(lambda: vers("agenda") == "1.0", 8), ci()); time.sleep(1.2); shot("s02-agenda"); check("senza avanzi", not os.path.exists(RUN+"/pacchetto.app"), os.listdir(RUN))
    tap(*slot(L.index("agenda"))[1]); time.sleep(.5); shot("s03-aperta"); check("Apri la apre: e' caricata senza riavviare", p.poll() is None and corpo() != e0); tap(*HOME); shot("s04-home"); check("ed e' nella Home", fb() != home)
    # una sola
    tap(*casa("store")); time.sleep(.3); tap(*slot(L.index("meteo"))[0]); time.sleep(.3); shot("s05-scheda"); tap(*VAI); check("si installa anche dalla sua pagina", wait(lambda: vers("meteo") == "1.0", 8), ci()); time.sleep(1.2); shot("s06-scheda-installata")
    tap(*BACK); time.sleep(.3)
    # annullare, e la coda
    lento.add("libri"); tap(*slot(L.index("libri"))[1]); check("un file grande", wait(lambda: any("libri-1.0" in c for c in chiesti))); tap(*slot(L.index("calc"))[1]); time.sleep(.5); shot("s07-in-coda"); check("la seconda aspetta la prima", not any("calc-1.0" in c for c in chiesti), chiesti)
    tap(*slot(L.index("libri"))[1]); check("annullata la prima, parte la seconda", wait(lambda: vers("calc") == "1.0", 8), ci()); time.sleep(1); check("quella annullata non c'e'", "libri" not in ci() and not os.path.exists(RUN+"/pacchetto.app"), ci()); lento.clear()
    # pacchetti e cataloghi falsi
    b = bytearray(open(NEG+"/pacchetti/disegno-1.0.app", "rb").read()); b[len(b)//2] ^= 1; guasto["pacchetti/disegno-1.0.app"] = bytes(b); tap(*slot(L.index("disegno"))[1]); time.sleep(1.5); shot("s08-falso"); check("un pacchetto cambiato si rifiuta", "disegno" not in ci()); tap(512, 470); guasto.clear()
    t = open(NEG+"/catalogo", "rb").read(); guasto["catalogo"] = t.replace(b"nome Agenda", b"nome Agenxa"); time.sleep(3.5); q = corpo(); tap(*RIC); time.sleep(1); shot("s09-firma"); check("un elenco cambiato si rifiuta, e resta quello di prima", b"Agenxa" not in open(RUN+"/negozio/catalogo", "rb").read()); guasto.clear(); time.sleep(2.3); check("l'elenco a schermo e' ancora lo stesso", corpo() == q)
    # aggiornare
    scheda("meteo", "versione 1.0", "versione 1.1\nnovita Le nuvole sono più belle."); r = pubblica(); check("versione nuova nel negozio", r[0] and "numero 2" in r[1], r)
    tap(*RIC); check("il numero sale", wait(lambda: rd(RUN+"/negozio.serie") == "2"), rd(RUN+"/negozio.serie")); time.sleep(.5); shot("s10-aggiornamento"); tap(*slot(L.index("meteo"))[0]); time.sleep(.3); shot("s11-novita"); tap(*VAI); check("Aggiorna", wait(lambda: vers("meteo") == "1.1", 8), vers("meteo")); time.sleep(1.2); tap(*BACK); time.sleep(.2)
    guasto["catalogo"] = t; tap(*RIC); time.sleep(1); check("un elenco vecchio, anche se firmato, si rifiuta", b"serie 2" in open(RUN+"/negozio/catalogo", "rb").read()); shot("s12-vecchio"); guasto.clear()
    open(D+"/tutte/meteo/meteo.mod", "ab").write(b"x"); r = pubblica(); check("un contenuto nuovo con la versione vecchia non si pubblica", not r[0] and "Alza" in r[1], r); os.truncate(D+"/tutte/meteo/meteo.mod", os.path.getsize(D+"/tutte/meteo/meteo.mod")-1)
    # un'app che vuole un sistema piu' nuovo di questo (la riga "sistema" della scheda)
    wr(RUN+"/versione", "1.0\n"); scheda("monitor", "versione 1.0", "versione 1.0\nsistema 1.1"); r = pubblica(); check("un'app per un sistema piu' nuovo", r[0] and "sistema 1.1" in open(NEG+"/catalogo", encoding="utf-8").read(), r)
    tap(*RIC); wait(lambda: rd(RUN+"/negozio.serie") == "3"); time.sleep(.5); shot("s12-sistema"); n = len(chiesti); x, y = slot(L.index("monitor"))[1]
    def installa(): return any("Installa" in (b[6] or "") and b[2] <= x < b[2]+b[4] and b[3] <= y < b[3]+b[5] for b in pulsanti())
    check("si vede, ma senza Installa", y < 660 and not installa(), (y, pulsanti())); tap(x, y); time.sleep(.6); check("non si installa", not any("monitor" in c for c in chiesti[n:]), chiesti[n:]); shot("s12-sistema-scheda")
    if ce("Indietro"): tap(*BACK)
    wr(RUN+"/versione", "1.1\n"); time.sleep(.2); tap(*RIC); time.sleep(1); shot("s12-sistema-nuovo"); check("su un sistema aggiornato si'", wait(installa, 5))
    # togliere, anche mentre e' fra le recenti
    tap(*HOME); tap(*casa("calc")); time.sleep(.3); tap(*HOME); tap(*casa("store")); time.sleep(.3); tap(*slot(L.index("calc"))[0]); tap(*TOGLI); time.sleep(.3); shot("s13-togliere"); tap(*NO); time.sleep(.2); check("Annulla la lascia", "calc" in ci()); tap(*TOGLI); tap(*SI); check("Togli la toglie", wait(lambda: "calc" not in ci(), 6), ci()); time.sleep(1.2); shot("s14-tolta"); check("e l'interfaccia va avanti", p.poll() is None)
    tap(*HOME); drag((512, 760), (512, 560), after=0); time.sleep(.6); shot("s15-recenti"); tap(20, 100); tap(*HOME); time.sleep(.2)
    # dal cavo, senza lo store aperto: mentre e' a schermo l'app sparisce
    tap(*casa("agenda")); time.sleep(.3); subprocess.run([RUN+"/ns/app", "togli", "agenda"], check=True); time.sleep(1.8); shot("s16-sparita"); check("tolta dal cavo mentre e' a schermo: si torna alla Home", p.poll() is None and "agenda" not in ci())
    # chi ha bisogno di un'app che non c'e'
    open(DOC+"/libro.pdf", "wb").write(b"%PDF-1.4\n"); tap(*casa("file")); time.sleep(.4); tap(300, 36+60+23); tap(951, 740); time.sleep(.4); shot("s17-serve"); tap(*SI); time.sleep(.6); shot("s18-serve-scheda"); n = len(chiesti); tap(*VAI); check("un PDF senza Libri: si va ad AppStorEight, che la installa", wait(lambda: vers("libri") == "1.0", 10), (chiesti[n:], ci())); time.sleep(1); tap(*HOME)
    # posto finito
    open(RUN+"/app.stato", "w").write("ok 30171000 30171136\n"); tap(*casa("store")); time.sleep(.3); n = len(chiesti); tap(*slot(L.index("musica"))[1]); time.sleep(.6); shot("s19-pieno"); check("senza posto non si scarica", not any("musica" in c for c in chiesti[n:]), chiesti[n:]); open(RUN+"/app.stato", "w").write("ok 1000 30171136\n")
    # tutte
    wr(RUN+"/versione", "1.8\n"); time.sleep(.2); tap(*RIC); time.sleep(1); tap(*TUTTE); time.sleep(.3); shot("s20-tutte"); tap(*SI); check("Installa tutte", wait(lambda: len(ci()) == len(IDS), 120), ci()); time.sleep(1.5); shot("s21-tutte-fatte"); tap(*HOME); time.sleep(.3); shot("s22-home-piena"); check("ancora viva", p.poll() is None)
    # senza rete
    os.remove(RUN+"/negozio/catalogo"); open(RUN+"/negozio.conf", "w").write("http://127.0.0.1:9/neg\n"); tap(*casa("store")); time.sleep(1); shot("s23-senza-rete"); check("senza rete si vedono quelle installate", p.poll() is None)
    tap(200, 66); time.sleep(.2); tap(*HOME)
    # in verticale: girando a mano le coordinate (vedi test_verticale.py)
    open(RUN+"/negozio.conf", "w").write(f"http://127.0.0.1:{sito.server_port}/neg\n"); wr(RUN+"/sensori", "300 0 16000"); time.sleep(1.5); vt = lambda x, y: tap(y, 767-x)
    vt(*cella(len(IDS)+6, len(IDS)+7, 1)); time.sleep(1); shot("s24-verticale"); vt(200, 146); time.sleep(.4); shot("s25-verticale-scheda"); check("in verticale", p.poll() is None); wr(RUN+"/sensori", "300 -16000 0"); time.sleep(1.2)
finally: p.kill(); p.wait()
# ---- app che si rompono (senza elenco: nello store si vedono solo quelle installate)
os.path.exists(RUN+"/negozio/catalogo") and os.remove(RUN+"/negozio/catalogo"); open(RUN+"/negozio.conf", "w").write("http://127.0.0.1:9/neg\n")
shutil.copytree(D+"/app.prova/rotta", APP+"/rotta"); open(APP+"/rotta/app.txt", "w").write("app rotta\nnome Rotta\nversione 0.9\napi "+str(API)+"\nbreve Si rompe apposta\n")
for i in ci():
    if i not in ("rotta", "meteo"): shutil.rmtree(APP+"/"+i)
def giro(*a, t=25): q = avvia(*a); time.sleep(.9); return q
def guaste(): return (rd(RUN+"/app.guaste") or "").split("\n")[:-1]
for how, sig in (("1", 11), ("2", 11), ("3", 14)):
    for f in ("app.guaste", "app.caduta", "app.dire"): os.path.exists(RUN+"/"+f) and os.remove(RUN+"/"+f)
    open(RUN+"/rotta", "w").write(how)
    for volta in (1, 2):
        p = giro(); tap(*casa("rotta"))
        try: rc = p.wait(30)
        except subprocess.TimeoutExpired: p.kill(); rc = None
        check(f"rottura {how}, volta {volta}: si chiude e si sa di chi e' la colpa", rc == 128+sig and len(guaste()) == volta and guaste()[-1].startswith(f"rotta {sig} "), (rc, guaste()))
        if how == "1" and volta == 1: p = giro(); shot("s30-caduta"); p.kill(); p.wait()
    p = giro(); check(f"rottura {how}: dopo due volte resta ferma", p.poll() is None and "rotta: si è chiusa male" in rd(RUN+"/ui.log").split("\n")[-2], rd(RUN+"/ui.log")[-300:])
    if how != "1": p.kill(); p.wait(); continue
    try:
        shot("s31-ferma"); d = region(fb(), 260, 260, 760, 500); tap(512, 470); time.sleep(.3); check("dopo la seconda volta lo dice, e Va bene chiude", d != region(fb(), 260, 260, 760, 500)); tap(*casa("store", ["rotta"])); time.sleep(.8); shot("s32-store-ferma"); os.remove(RUN+"/rotta"); tap(*slot(1)[1]); time.sleep(.8); check("Riprova la rimette in moto", not guaste() and p.poll() is None, guaste()); shot("s33-riprovata"); tap(*HOME); tap(*casa("rotta")); time.sleep(.4); shot("s34-bene"); check("e adesso va", p.poll() is None)
    finally: p.kill(); p.wait()
open(RUN+"/rotta", "w").write("4"); os.remove(RUN+"/app.guaste"); rcs = []
for volta in (1, 2): p = avvia(); rcs.append(p.wait(10))
check("rotta appena caricata: due volte", rcs == [139, 139], rcs); p = giro(); check("poi si parte senza", p.poll() is None); p.kill(); p.wait()
os.remove(RUN+"/app.guaste"); p = giro("sicura")
try: shot("s40-sicura"); check("senza le app si parte comunque", p.poll() is None); tap(512, 470); L = sorted(SIST, key=lambda k: ORD[k]); tap(*cella(L.index("store"), len(L))); time.sleep(.6); shot("s41-sicura-store"); os.remove(RUN+"/rotta"); tap(550, 740); check("Riavvia con le app", p.wait(5) == 0)
finally: p.poll() is None and p.kill(); p.wait()
# ---- il sistema e' cambiato e un'app e' ancora quella di prima
def di_prima(f):                                # la stessa app, compilata per l'APP_API di prima
    t = subprocess.run(["readelf", "-sSW", f], capture_output=True, text=True, check=True).stdout; v, n = re.search(r"^\s*\d+: ([0-9a-f]+)\s+\d+ OBJECT\s+\S+\s+\S+\s+(\d+) app$", t, re.M).groups()
    q = [int(x, 16) for x in re.search(rf"^\s*\[\s*{n}\] \S+\s+\S+\s+([0-9a-f]+) ([0-9a-f]+)", t, re.M).groups()]; k = int(v, 16)-q[0]+q[1]; b = bytearray(open(f, "rb").read()); assert b[k:k+4] == struct.pack("<i", API); b[k:k+4] = struct.pack("<i", API-1); open(f, "wb").write(b)
shutil.rmtree(APP+"/rotta"); di_prima(APP+"/meteo/meteo.mod"); t = rd(APP+"/meteo/app.txt"); open(APP+"/meteo/app.txt", "w", encoding="utf-8").write(t.replace(f"api {API}", f"api {API-1}")); os.path.exists(RUN+"/negozio/catalogo") and os.remove(RUN+"/negozio/catalogo"); p = giro()
try:
    shot("s50-di-prima"); check("un'app del sistema di prima: si dice", ce("Vedi quale")); tap(*bt("Vedi quale")); time.sleep(1); check("senza rete si vede lo stesso quale", schermo() == "STORE" and ce("Riprova") and ce("Da aggiornare (1)")); shot("s51-senza-rete")
    open(RUN+"/negozio.conf", "w").write(f"http://127.0.0.1:{sito.server_port}/neg\n"); tap(*bt("Riprova")); check("Riprova va a cercare quella nuova", wait(lambda: ce("Aggiorna"), 5)); shot("s51-da-aggiornare")
    tap(*bt("Aggiorna")); check("aggiornata", wait(lambda: f"api {API}" in (rd(APP+"/meteo/app.txt") or ""), 8), rd(APP+"/meteo/app.txt")); time.sleep(1.2); shot("s52-aggiornata"); tap(*HOME); tap(*casa("meteo")); check("e si apre", wait(lambda: schermo() == "METEO", 4) and p.poll() is None, schermo())
finally: p.kill(); p.wait()
p = giro(); check("poi non si dice piu'", not ce("Vedi quale")); p.kill(); p.wait()
r = neg("verifica", NEG); check("il negozio e' a posto", r.returncode == 0, r.stderr); f = NEG+"/pacchetti/posta-1.0.app"; b = open(f, "rb").read(); open(f, "wb").write(b[:-1]+bytes([b[-1] ^ 1])); check("verifica si accorge di un pacchetto cambiato", neg("verifica", NEG).returncode != 0)
print("fatto,", bad, "errori"); sys.exit(bad > 0)
