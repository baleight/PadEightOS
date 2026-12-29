#!/usr/bin/env python3
"""test_posta_pc.py NV CARTELLA [IMMAGINI] - prova la parte del PC della Posta (AppStorEight/navigatore/posta.py) con nv vero (nv.c compilato per il PC) e Geary
vero, in una casa nuova, contro la posta finta (posta_finta.py, solo su localhost). L'iPad lo fa questa prova: manda tocchi e testo, e guarda la pagina.
Si crea l'account come lo farebbe chi usa l'iPad. Senza Geary o bubblewrap e' saltata."""
import base64, email, email.policy, mmap, os, re, shutil, signal, struct, subprocess, sys, threading, time, zlib
from email.message import EmailMessage
NV, T = map(os.path.abspath, sys.argv[1:3]); SHOT = sys.argv[3] if len(sys.argv) > 3 else None; QUI = os.path.dirname(os.path.abspath(__file__)); bad = 0
RAD = os.path.dirname(os.path.abspath(os.environ.get("APP") or QUI+"/../app")); sys.path[:0] = [RAD+"/navigatore", QUI]; sys.dont_write_bytecode = True
def check(n, ok, x=""):
    global bad; print("OK  " if ok else "ERR ", n, "" if ok else x, flush=True); bad += not ok
def wait(f, t=5):
    fine = time.monotonic()+t
    while time.monotonic() < fine:
        if f(): return True
        time.sleep(.02)
    return bool(f())
if not (shutil.which("geary") and shutil.which("bwrap")): print("Geary o bubblewrap non ci sono: saltata"); sys.exit(0)
import posta_finta as PF, posta as PO
shutil.rmtree(T, True); os.makedirs(T+"/corsa", 0o700); os.makedirs(T+"/cert"); BASE = 20000+os.getpid() % 11*1000     # Geary non accetta porte oltre 32767
P = PF.Server(T+"/cert"); P.avvia(BASE)
for i in range(30):
    m = EmailMessage(); m["From"] = f"Mittente {i} <m{i}@esempio.it>"; m["To"] = "prova@localhost"; m["Subject"] = f"Messaggio numero {i}"; m["Date"] = f"Mon, 28 Dec 2026 {8+i//6:02}:{i % 6*10:02}:00 +0100"; m["Message-ID"] = f"<{i}@esempio.it>"
    m.set_content("Ciao, città è perché.\n\n"+f"Riga del messaggio {i}\n"*(60 if i == 28 else 4))
    if i == 29: m.add_alternative("<p style='margin:0;font-size:60px'><a href='http://esempio.it/pagina?a=1'>collegamento</a></p><p>Testo</p>", subtype="html")
    P.box[0].add(m.as_bytes(), when=f"28-Dec-2026 {8+i//6:02}:{i % 6*10:02}:00 +0100")
class Finto:                                    # l'iPad: nv, e al posto dell'interfaccia questa prova
    def __init__(s, w=1024, h=676):
        s.W, s.H, s.righe, s.tit, s.campo, s.fot = w, h, [], "", "0", 0; r, w3 = os.pipe(); s.r3 = r; s.porta = 4900+os.getpid() % 900
        s.nv = subprocess.Popen(["bash", "-c", f'exec "$0" 3>&{w3}', NV], pass_fds=[w3], stdin=subprocess.PIPE, env={**os.environ, "NV_PORTA": str(s.porta), "NSIPAD_SHM": T+"/navi.fb"}); os.close(w3)
        s.di(f"V 1 {w} {h} 0 0"); s.di("v 1"); threading.Thread(target=s.leggi, daemon=True).start(); wait(lambda: os.path.exists(T+"/navi.fb") and os.path.getsize(T+"/navi.fb")); s.m = mmap.mmap(os.open(T+"/navi.fb", os.O_RDWR), 0)
    def pc(s):
        s.log = open(T+"/posta.log", "a"); s.p = subprocess.Popen([sys.executable, "-B", RAD+"/navigatore/posta.py", "--dove", f"127.0.0.1:{s.porta}"], stderr=s.log, stdout=s.log,
            env={**os.environ, "XDG_DATA_HOME": T+"/dati", "XDG_RUNTIME_DIR": T+"/corsa", "NAVIGATORE_SCARICATI": T+"/scaricati", "POSTA_CA": T+"/cert/cert.pem", "LANG": "it_IT.UTF-8"})
    def di(s, x): s.nv.stdin.write((x+"\n").encode()); s.nv.stdin.flush()
    def leggi(s):
        b = b""
        while (d := os.read(s.r3, 65536)):
            *rr, b = (b+d).split(b"\n")
            for r in rr:
                r = r.decode()
                if not r: continue
                if r[0] == "D": s.fot += r[-1] == "1"; r[-1] == "1" and s.di("N")
                elif r[0] == "K": s.campo = r[2:]
                elif r[0] == "T": s.tit = r[2:]
                else: s.righe.append(r)
    def px(s, x, y): return struct.unpack_from("<I", s.m, (y*s.W+x)*4)[0] & 0xffffff
    def zona(s, x, y, w, h): return b"".join(s.m[((y+j)*s.W+x)*4:((y+j)*s.W+x+w)*4] for j in range(h))
    def tocca(s, x, y, dopo=.6): s.di(f"t g 0 {x} {y}"); time.sleep(.06); s.di(f"t s 0 {x} {y}"); time.sleep(dopo)
    def striscia(s, x, y, z, dopo=.6):
        s.di(f"t g 0 {x} {y}")
        for k in range(1, 13): time.sleep(.016); s.di(f"t m 0 {x} {y+(z-y)*k//12}")
        s.di(f"t s 0 {x} {z}"); time.sleep(dopo)
    def scrive(s, t):
        for c in t: s.di("k invio" if c == "\n" else "x "+c); time.sleep(.012)
        time.sleep(.2)
    def metti(s, x, y, t): s.tocca(x, y, .4); s.di("k tutto"); time.sleep(.1); s.di("x "+t); time.sleep(.3)        # tutto insieme: Geary cerca il server a ogni lettera, e "localhos" lo fa aspettare
    def titolo(s, f, q=5): return wait(lambda: f(s.tit), q)
    def torna_(s): return next((r[-1] == "1" for r in reversed(s.righe) if r[0] == "B"), False)
    def ferma_(s, q=3):                         # la pagina non cambia piu'
        a = None; fine = time.monotonic()+q
        while time.monotonic() < fine:
            b = bytes(s.m[:s.W*s.H*4]); time.sleep(.25)
            if b == a: return
            a = b
    def foto(s, nome):
        if not SHOT: return
        z = s.m[:s.W*s.H*4]; b = bytearray(s.W*s.H*3); b[0::3], b[1::3], b[2::3] = z[2::4], z[1::4], z[0::4]; r = b"".join(b"\0"+b[y*s.W*3:(y+1)*s.W*3] for y in range(s.H)); f = lambda t, d: struct.pack(">I", len(d))+t+d+struct.pack(">I", zlib.crc32(t+d))
        os.makedirs(SHOT, exist_ok=True); open(f"{SHOT}/{nome}.png", "wb").write(b"\x89PNG\r\n\x1a\n"+f(b"IHDR", struct.pack(">IIBBBBB", s.W, s.H, 8, 2, 0, 0, 0))+f(b"IDAT", zlib.compress(r, 1))+f(b"IEND", b""))
def figli(): return [r for r in subprocess.run(["ps", "ax", "-o", "pid=,args="], capture_output=True, text=True).stdout.split("\n") if T+"/dati" in r or T+"/corsa" in r]
f = Finto(); f.pc()
try:
    t = time.monotonic(); check("Geary si apre", f.titolo(bool, 20), (f.tit, f.righe)); print(f"     in {time.monotonic()-t:.1f} s:", f.tit); time.sleep(.8); f.foto("p01-inizio")
    # ---- l'account, come lo fa chi usa l'iPad
    D = lambda x, y, *a: f.tocca(212+x, 164+y, *a); M = lambda x, y, t: f.metti(212+x, 164+y, t)          # la finestrella dell'account sta al centro
    D(54, 23, 1); check("Aggiungi", f.titolo(lambda x: x == "Aggiungi un account"), f.tit); f.foto("p02-aggiungi"); M(240, 105, "Mario Prova"); M(240, 175, "prova@localhost"); f.foto("p02-chi"); D(537, 22, 2); f.foto("p03-server")
    M(200, 161, f"localhost:{BASE+993}"); M(210, 299, P.pw); f.foto("p04-imap"); f.striscia(512, 480, 220, 1.5); M(200, 250, f"localhost:{BASE+465}"); f.foto("p05-smtp"); D(560, 22, 4); f.foto("p06-fatto"); f.titolo(lambda x: x != "Aggiungi un account", 5); f.foto("p06-conti"); f.di("k indietro"); time.sleep(1.5)
    if " • " not in f.tit: print("     tocco In arrivo"); f.tocca(90, 112, 1)
    check("l'account si crea, e arrivano i messaggi", f.titolo(lambda x: " • " in x, 10), (f.tit, P.log[-8:]))
    f.foto("p07-prima")
    if bad: raise SystemExit(1)
    time.sleep(2.5); f.foto("p07-elenco")
    check("la password non e' scritta in chiaro", not subprocess.run(["grep", "-rlF", P.pw, T+"/dati/posta-ipad/casa"], capture_output=True, text=True).stdout and oct(os.stat(T+"/dati/posta-ipad").st_mode)[-2:] == "00")
    # ---- leggere
    check("nella prima pagina non c'e' da dove tornare", not f.torna_(), f.righe); a = f.zona(400, 60, 600, 600); f.tocca(690, 187, 1.2); check("un tocco apre un messaggio", f.zona(400, 60, 600, 600) != a and wait(f.torna_), f.righe[-3:]); f.ferma_(); f.foto("p10-letto")
    a = f.zona(300, 60, 600, 600); f.striscia(600, 550, 200, 1); check("scorre", f.zona(300, 60, 600, 600) != a); f.foto("p11-scorso"); check("letto davvero", any("FETCH" in x or "BODY" in x for x in P.log)); f.di("k indietro"); check("Indietro torna all'elenco", wait(lambda: not f.torna_())); time.sleep(.5)
    a = f.zona(400, 60, 600, 600); f.striscia(690, 600, 200, 1); check("l'elenco scorre, e Geary non cade", f.zona(400, 60, 600, 600) != a and bool(figli())); f.foto("p12-elenco"); f.striscia(690, 200, 640, 1); f.striscia(690, 200, 640, 1.2)
    f.tocca(690, 107, 1.5); f.ferma_(); f.foto("p13-html"); n = len(f.righe)
    for y in range(180, 420, 40):
        f.tocca(330, y, .5)
        if any("link" in r for r in f.righe[n:]): break
    check("un collegamento va in Internet, sull'iPad", "O link http://esempio.it/pagina?a=1" in f.righe[n:], (y, f.righe[n:])); f.di("k indietro"); wait(lambda: not f.torna_()); time.sleep(.4)
    # ---- scrivere
    f.tocca(385, 22, 1.5); check("un messaggio nuovo: si puo' scrivere subito", f.campo[0] == "1", f.campo); f.scrive("anna@esempio.it"); f.foto("p20-nuovo"); f.di("k indietro"); time.sleep(1); f.foto("p21-annullato"); f.di("k indietro"); time.sleep(.8)
    f.di("w Rossi, Luca <luca@esempio.it>"); check("da Contatti: il destinatario c'e' gia'", wait(f.torna_, 4)); time.sleep(1); f.foto("p22-a-luca")
    f.tocca(500, 107, .5); f.scrive("Saluti, è ora"); f.tocca(400, 350, 1.2); check("toccando il testo si scrive", f.campo[0] == "1", f.campo); f.scrive("Ciao Luca, perché no?\nMario"); f.foto("p23-scritto")
    INVIA = (889, 22); f.tocca(*INVIA, 1.5); f.foto("p24-invia"); check("parte", wait(lambda: P.spediti, 6), P.log[-5:])
    if P.spediti: m = email.message_from_bytes(P.spediti[-1][2], policy=email.policy.default); check("a chi e che cosa", "luca@esempio.it" in str(P.spediti[-1][1]) and m["Subject"] == "Saluti, è ora" and "Ciao Luca, perché no?" in m.get_body(("plain",)).get_content(), m.as_string()[:600])
    # ---- un allegato dall'iPad
    dati = os.urandom(200000); n = len(f.righe); k = len(P.spediti); f.di(f"f {len(dati)} foto è una.bin")
    for i in range(0, len(dati), 3000): f.di("f+ "+base64.b64encode(dati[i:i+3000]).decode())
    check("il PC ha preso il file", wait(lambda: "O preso" in f.righe[n:], 5), f.righe[n:]); check("e apre un messaggio", wait(f.torna_, 4)); time.sleep(1.2); f.foto("p30-allegato"); f.scrive("anna@esempio.it"); f.tocca(400, 350, 1.2); f.scrive("eccola"); f.tocca(*INVIA, 1.5); f.foto("p31-invia"); f.tocca(604, 371); check("parte con l'allegato", wait(lambda: len(P.spediti) > k, 6))
    if len(P.spediti) > k: m = email.message_from_bytes(P.spediti[-1][2], policy=email.policy.default); v = [(p.get_filename(), p.get_content() == dati) for p in m.iter_attachments()]; check("intero, col suo nome", v == [("foto è una.bin", True)], v)
    # ---- arriva un messaggio, si gira l'iPad, si chiude e si riapre
    m = EmailMessage(); m["From"] = "Nuovo <n@esempio.it>"; m["To"] = "prova@localhost"; m["Subject"] = "Appena arrivato"; m["Date"] = "Mon, 28 Dec 2026 20:00:00 +0100"; m.set_content("ciao")
    time.sleep(1); f.foto("p40-dopo"); f.W, f.H = 768, 932; f.di("s 768 932"); time.sleep(1.5); f.foto("p41-verticale"); check("in verticale riempie tutto", f.px(380, 900) != 0 and f.px(760, 10) != 0); f.W, f.H = 1024, 676; f.di("s 1024 676"); time.sleep(1)
    f.di("v 0"); time.sleep(.6); a = f.fot; f.tocca(690, 187, .8); check("quando non si guarda non arriva niente", f.fot == a, f.fot-a); f.di("v 1"); time.sleep(.5)
    d = f"/proc/{next(int(r.split()[0]) for r in figli() if 'bwrap' in r)}"; c = PO.Geary(); c.p = subprocess.Popen(["true"]); c.p.pid = int(d[6:]); capo = c.capo(); d = f"/proc/{capo}/root"; check("dal recinto i file del PC non si vedono", capo and not os.path.exists(d+"/home") and not os.path.exists(d+"/root") and not os.path.exists(d+"/run/user"), capo)
    f.di("q"); check("chiudendo l'app si chiude Geary", wait(lambda: not figli(), 12), figli()); t = time.monotonic()
    f.nv.stdin.close(); check("nv si chiude", f.nv.wait(4) == 0); f2 = f; f = Finto(); check("riaprendo, l'account c'e' ancora", f.titolo(lambda x: " • " in x, 12), f.tit); time.sleep(1.5); f.foto("p50-riaperta"); f.p = f2.p
    f.p.send_signal(signal.SIGTERM); check("il programma si ferma, e Geary con lui", f.p.wait(12) == 0 and wait(lambda: not figli(), 3), figli())
    r = subprocess.run([sys.executable, "-B", RAD+"/navigatore/posta.py", "dimentica"], env={**os.environ, "XDG_DATA_HOME": T+"/dati"}, capture_output=True, text=True); check("dimentica: non resta niente", r.returncode == 0 and not os.path.exists(T+"/dati/posta-ipad/casa"), r)
finally:
    for x in (getattr(f, "p", None), f.nv):
        if x and x.poll() is None: x.terminate()
    time.sleep(.5)
    if bad: print(open(T+"/posta.log").read()[-2000:]); print(open(T+"/dati/posta-ipad/geary.log", errors="replace").read()[-1500:])
print("ERRORI:", bad); sys.exit(bad != 0)
