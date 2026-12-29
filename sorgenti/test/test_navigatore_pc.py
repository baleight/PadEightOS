#!/usr/bin/env python3
"""test_navigatore_pc.py NV CARTELLA - prova la parte del PC del Navigatore (AppStorEight/navigatore: navigatore.py e schermo.py) con nv vero (NV: nv.c
compilato per il PC) e Chrome vero, in un profilo nuovo e senza audio. L'iPad lo fa questa prova: manda tocchi e testo, e guarda la pagina.
Le pagine stanno su un server suo (127.0.0.2), e Google e' quello finto di google_finto.py: Internet non serve. Senza Chrome o bubblewrap prova solo il resto."""
import collections, http.server, json, mmap, os, re, shutil, signal, struct, subprocess, sys, threading, time, zlib
NV, T = map(os.path.abspath, sys.argv[1:3]); SHOT = sys.argv[3] if len(sys.argv) > 3 else None; QUI = os.path.dirname(os.path.abspath(__file__)); bad = 0
RAD = os.path.dirname(os.path.abspath(os.environ.get("APP") or QUI+"/../app")); sys.path[:0] = [RAD+"/navigatore", QUI]; sys.dont_write_bytecode = True; import navigatore as N, schermo as S, google_finto as G, urllib.error, urllib.request
def check(n, ok, x=""):
    global bad; print("OK  " if ok else "ERR ", n, "" if ok else x, flush=True); bad += not ok
def wait(f, t=5):
    fine = time.monotonic()+t
    while time.monotonic() < fine:
        if f(): return True
        time.sleep(.02)
    return bool(f())
shutil.rmtree(T, True); os.makedirs(T+"/corsa", 0o700)

# ------------------------------------------------ i pezzi: che cosa si manda, e quando
u = N.unisci([(3, 5, 10, 10)], 1024, 676); check("un pezzo si allinea ai quadratini del JPEG", u == [(0, 0, 16, 16)], u); u = N.unisci([(1000, 670, 24, 6)], 1024, 676); check("ma non esce dal foglio", u == [(992, 656, 1024, 676)], u)
u = N.unisci([(0, 0, 16, 16), (16, 0, 16, 16), (900, 600, 16, 16)], 1024, 676); check("i vicini si uniscono, i lontani no", sorted(u) == [(0, 0, 32, 16), (896, 592, 928, 624)] or len(u) == 2, u)
u = N.unisci([(i*37 % 1000, i*53 % 660, 9, 9) for i in range(200)], 1024, 676); check("tantissimi: uno solo, che li prende tutti", len(u) == 1 and u[0][2]-u[0][0] > 950, u)
import random; R = random.Random(3); ok = True
for _ in range(200):
    r = [(R.randint(0, 1000), R.randint(0, 650), R.randint(1, 300), R.randint(1, 300)) for _ in range(R.randint(1, 12))]; r = [(x, y, min(w, 1024-x), min(h, 676-y)) for x, y, w, h in r]; u = N.unisci(r, 1024, 676)
    ok &= len(u) <= 12 and all(any(a <= x and b <= y and x+w <= c and y+h <= d for a, b, c, d in u) for x, y, w, h in r) and all(0 <= a < c <= 1024 and 0 <= b < d <= 676 for a, b, c, d in u)
check("quello che e' cambiato c'e' sempre tutto", ok)
class Finto_:                                   # uno schermo senza Chrome
    W, H = 1024, 676
    def __init__(s): import ctypes; s.px = bytearray(os.urandom(4096)*(s.W*s.H//1024)); s.m = (ctypes.c_char*len(s.px)).from_buffer(s.px); s.base = ctypes.addressof(s.m); s.sporco = []
    def prendi(s): r, s.sporco = s.sporco, []; return r
def pezzi(b):
    o = []
    while b: n, t = struct.unpack_from("<IB", b); v = struct.unpack_from("<HHHHBHH", b, 5); o.append((*v, n)); assert t == 70; b = b[5+n:]
    return o
F = Finto_(); D = N.Disegno(F); F.sporco = [(0, 0, 1024, 676)]; p = pezzi(D.subito(10.)); check("tutto lo schermo: un pezzo, discreto", len(p) == 1 and p[0][:5] == (0, 0, 1024, 676, 1), p); check("subito dopo non si rifa' niente", D.nitido(10.1) == b"" and abs(D.quando()-10.2) < 1e-6)
q = []; t = 10.3
while (b := D.nitido(t)): q += pezzi(b)
check("poi si rifa' nitido, a strisce, una volta sola", sum(w*h for x, y, w, h, *_ in q) == 1024*676 and max(h for x, y, w, h, *_ in q) <= 128 and D.quando() is None, q)
F.sporco = [(0, 0, 100, 100), (500, 500, 40, 40)]; p = pezzi(D.subito(11.)); check("i pezzi piccoli partono gia' nitidi", D.quando() is None and [x[4] for x in p] == [0]*(len(p)-1)+[1], p)

# ------------------------------------------------ quello che arriva dall'iPad: righe storte non fanno danni
n = N.Navigatore(); mandati = []; n.manda = lambda t, d=b"": mandati.append((t, d)); n.ipad = None
class SF:                                       # uno schermo che scrive quello che gli si chiede
    W, H, top, titolo, campo, fk = 1024, 676, [], "", None, None
    def __init__(s): s.fatto = []
    def __getattr__(s, k): return lambda *a: s.fatto.append((k, *a))
n.S = SF()
for r in ("", "t", "t g", "t g x y z", "t g 0 -50 99999", "t z 0 1 1", "s 0 0", "s 9999 9999", "s a b", "V", "V 2 1 1 1 x", "x", "x \x00\x01ciao\x7f", "k rm -rf", "o file:///etc/passwd", "o javascript:alert(1)", "o http://a b", "o chrome://settings", "z 1", "\x00"*50, "q"):
    try: n.riga(r)
    except (ValueError, IndexError): pass
f = n.S.fatto; check("i tocchi restano dentro la pagina", ("tocco", "g", 0, 0, 675) in f and not any(x[0] == "tocco" and x[1] == "z" for x in f), f); check("il testo perde i caratteri di controllo", ("scrivi", "ciao\x7f") in f or ("scrivi", "ciao") in f, f)
check("le misure restano ragionevoli", ("ridimensiona", 320, 320) in f and ("ridimensiona", 1024, 1024) in f, f); check("si aprono solo indirizzi http", n.copione is None); check("un tasto che non c'e' non fa niente", S.Schermo.comando(SF(), "rm -rf") is False)

# ------------------------------------------------ il client di Google: lo si scarica dal proprio progetto
os.environ["XDG_CONFIG_HOME"] = T+"/conf"; CL = T+"/conf/navigatore/google.json"
def google(*a): return subprocess.run([sys.executable, "-B", RAD+"/navigatore/navigatore.py", "google", *a], capture_output=True, text=True)
r = google(); check("senza client dice che cosa serve", r.returncode == 0 and "GOOGLE.md" in r.stdout, r.stdout+r.stderr); json.dump({"web": {"client_id": G.CLIENTE, "client_secret": G.SEGRETO}}, open(T+"/web.json", "w")); r = google(T+"/web.json"); check("uno per siti web non va, e si dice quale serve", r.returncode and "App desktop" in r.stderr and not os.path.exists(CL), r.stderr)
for n, d in (("vuoto", ""), ("lista", "[]"), ("storto", '{"installed": {"client_id": "x y", "client_secret": "z"}}'), ("numeri", '{"installed": {"client_id": 3, "client_secret": 4}}')): open(T+"/no.json", "w").write(d); r = google(T+"/no.json"); check(f"un file {n} si rifiuta, senza guai", r.returncode == 1 and "Traceback" not in r.stderr and not os.path.exists(CL), r.stderr)
json.dump({"installed": {"client_id": G.CLIENTE, "client_secret": G.SEGRETO, "project_id": "prova", "redirect_uris": ["http://localhost"]}}, open(T+"/si.json", "w")); r = google(T+"/si.json"); check("quello giusto si', e lo legge solo chi usa il PC", r.returncode == 0 and os.stat(CL).st_mode & 0o777 == 0o600 and G.SEGRETO not in r.stdout+r.stderr and "Tolto" not in r.stdout, r.stdout+r.stderr); check("togli", google("togli").returncode == 0 and not os.path.exists(CL))

# ------------------------------------------------ Chrome vero
if not (N.browser() and shutil.which("bwrap")): print("Chrome o bubblewrap non ci sono: il resto e' saltato"); print("ERRORI:", bad); sys.exit(bad != 0)
os.makedirs(T+"/sito"); visti = []
PAG = {"/": """<!doctype html><html lang=it><meta charset=utf-8><title>Prima</title><style>body{margin:0;height:4000px;background:#fff;font:20px sans-serif}#q{position:absolute;left:100px;top:100px;width:200px;height:100px;background:#d02020}input,a,button{position:absolute;font-size:20px}</style>
<div id=q></div><input id=t style="left:400px;top:100px;width:300px;height:40px"><a href=/due style="left:100px;top:300px">seconda</a><a href=/file.pdf download style="left:300px;top:300px">scarica</a><button id=c style="left:500px;top:300px">copia</button><button id=f style="left:700px;top:300px">finestra</button>
<button id=i style="left:100px;top:400px">intera</button><script>q.addEventListener('click',e=>{q.style.background='#20a040';document.title='toccato '+Math.round(e.clientX)+' '+Math.round(e.clientY)});t.oninput=()=>document.title='scritto '+t.value;c.onclick=()=>navigator.clipboard.writeText('dal PC è');
f.onclick=()=>open('/tre','_blank','width=300,height=200');i.onclick=()=>document.documentElement.requestFullscreen();let g=0;addEventListener('scroll',()=>{if(Date.now()-g>1500)document.title='scorso '+Math.round(scrollY)});addEventListener('resize',()=>{g=Date.now();document.title='largo '+innerWidth})</script>""",
       "/due": "<!doctype html><title>Seconda</title><p>due", "/tre": "<!doctype html><title>Finestrella</title><p>tre", "/avviso": "<!doctype html><title>Avvisa</title><script>setTimeout(()=>{alert('ehi');document.title='avviso chiuso'},400)</script>", "/dentro": """<!doctype html><title>?</title><script>Promise.all(['http://127.0.0.1:%d/','http://192.168.7.2:3132/'].map(u=>fetch(u,{mode:'no-cors',signal:AbortSignal.timeout(4000)}).then(()=>'si',()=>'no'))).then(r=>document.title='raggiunti '+r+' '+navigator.webdriver)</script>"""}
class Sito(http.server.BaseHTTPRequestHandler):
    def do_GET(s):
        visti.append((s.client_address[0], s.path)); b = PAG.get(s.path); t = "text/html; charset=utf-8"
        if s.path == "/file.pdf": b, t = "%PDF-1.4 prova", "application/pdf"
        s.send_response(200 if b else 404); s.send_header("Content-Type", t); b = (b or "").encode(); s.send_header("Content-Length", str(len(b))); s.end_headers(); s.wfile.write(b)
    def log_message(s, *a): pass
srv = http.server.ThreadingHTTPServer(("127.0.0.2", 0), Sito); PO = srv.server_address[1]; threading.Thread(target=srv.serve_forever, daemon=True).start(); PAG["/dentro"] = PAG["/dentro"] % PO; BASE = f"http://127.0.0.2:{PO}"
g = G.Google(T); os.environ["NAVIGATORE_GOOGLE"] = f"{g.ip}:{g.porta}:{g.ca}"          # per Chrome sta in Internet, non su questo PC: le regole per chi ci arriva da fuori valgono
g.pagine["/ladro"] = "<!doctype html><title>?</title><script>Promise.all([31325,31326,31327].map(p=>fetch('http://127.0.0.1:'+p+'/?state=x&code=rubato',{mode:'no-cors'}).then(()=>'si',()=>'no'))).then(r=>document.title='ladro '+r)</script>"
OPZ = f"--mute-audio '--host-resolver-rules=MAP *.google.com {g.ip}:{g.porta}' --ignore-certificate-errors-spki-list={g.spki} --ip-address-space-overrides={g.ip}:{g.porta}=public"
class Finto:                                    # l'iPad: nv, e al posto dell'interfaccia questa prova
    def __init__(s, w=1024, h=676):
        s.W, s.H, s.righe, s.tit, s.campo, s.fot = w, h, [], "", "0", 0; r, w3 = os.pipe(); s.r3 = r; s.porta = 3900+os.getpid() % 900
        s.nv = subprocess.Popen(["bash", "-c", f'exec "$0" 3>&{w3}', NV], pass_fds=[w3], stdin=subprocess.PIPE, env={**os.environ, "NV_PORTA": str(s.porta), "NSIPAD_SHM": T+"/navi.fb", "SUONO_SOCK": T+"/suono"}); os.close(w3)
        s.di(f"V 1 {w} {h} 0 e4ecee"); s.di("v 1"); threading.Thread(target=s.leggi, daemon=True).start(); wait(lambda: os.path.exists(T+"/navi.fb") and os.path.getsize(T+"/navi.fb")); s.m = mmap.mmap(os.open(T+"/navi.fb", os.O_RDONLY), 768*932*4, prot=mmap.PROT_READ)
    def pc(s):
        s.log = open(T+"/navigatore.log", "a"); s.p = subprocess.Popen([sys.executable, "-B", RAD+"/navigatore/navigatore.py", "--dove", f"127.0.0.1:{s.porta}"], stderr=s.log, stdout=s.log,
            env={**os.environ, "XDG_DATA_HOME": T+"/dati", "XDG_RUNTIME_DIR": T+"/corsa", "NAVIGATORE_MUTO": "1", "NAVIGATORE_SCARICATI": T+"/scaricati", "NAVIGATORE_OPZIONI": OPZ})
    def di(s, x): s.nv.stdin.write((x+"\n").encode()); s.nv.stdin.flush()
    def leggi(s):
        b = b""
        while (d := os.read(s.r3, 65536)):
            *rr, b = (b+d).split(b"\n")
            for r in rr:
                r = r.decode()
                if r[0] == "D": s.fot += r[-1] == "1"; r[-1] == "1" and s.di("N")
                elif r[0] == "K": s.campo = r[2:]
                elif r[0] == "T": s.tit = r[2:]
                else: s.righe.append(r)
    def px(s, x, y): return struct.unpack_from("<I", s.m, (y*s.W+x)*4)[0] & 0xffffff
    def tocca(s, x, y): s.di(f"t g 0 {x} {y}"); time.sleep(.06); s.di(f"t s 0 {x} {y}")
    def titolo(s, t, q=5): return wait(lambda: s.tit == t if isinstance(t, str) else t(s.tit), q)
    def dopo(s, n, r, t=4): return wait(lambda: r in s.righe[n:], t)
    def foto(s, nome):
        if not SHOT: return
        z = s.m[:s.W*s.H*4]; r = b"".join(b"\0"+bytes(c for i in range(0, s.W*4, 4) for c in (z[y*s.W*4+i+2], z[y*s.W*4+i+1], z[y*s.W*4+i])) for y in range(s.H)); f = lambda t, d: struct.pack(">I", len(d))+t+d+struct.pack(">I", zlib.crc32(t+d))
        open(f"{SHOT}/{nome}.png", "wb").write(b"\x89PNG\r\n\x1a\n"+f(b"IHDR", struct.pack(">IIBBBBB", s.W, s.H, 8, 2, 0, 0, 0))+f(b"IDAT", zlib.compress(r, 1))+f(b"IEND", b""))
simile = lambda a, b, d=10: all(abs((a >> k & 255)-(b >> k & 255)) <= d for k in (0, 8, 16))
def figli(): return [r for r in subprocess.run(["ps", "ax", "-o", "pid=,args="], capture_output=True, text=True).stdout.split("\n") if T+"/dati" in r or T+"/corsa" in r]
f = Finto(); f.pc(); CIMA = 97                  # dove comincia la pagina, sotto le barre di Chrome
try:
    t = time.monotonic(); check("Chrome si apre", f.titolo("Nuova scheda", 25), (f.tit, f.righe)); print(f"     in {time.monotonic()-t:.1f} s"); check("non si puo' ancora tornare indietro", "B 1" not in f.righe, f.righe)
    f.di(f"o {BASE}/"); check("un indirizzo si apre", f.titolo("Prima"), f.tit); time.sleep(.5); check("in una scheda sua: Indietro riporta all'app da cui si viene", "B 1" not in f.righe, f.righe); check("e si vede, coi colori giusti", wait(lambda: simile(f.px(200, CIMA+150), 0xd02020)), hex(f.px(200, CIMA+150))); f.foto("c01")
    f.tocca(200, CIMA+150); check("un tocco arriva dove deve", f.titolo("toccato 200 150"), f.tit); check("e la pagina cambia", wait(lambda: simile(f.px(200, CIMA+150), 0x20a040)), hex(f.px(200, CIMA+150)))
    f.tocca(500, CIMA+120); check("un campo di testo: si sa, e dov'e'", wait(lambda: f.campo.startswith("1 normale")) and abs(int(f.campo.split()[3])-(CIMA+110)) < 12, f.campo); f.di("x perché €no"); check("il testo, accenti compresi", f.titolo("scritto perché €no"), f.tit); f.di("k cancella"); f.di("k cancella"); check("i tasti", f.titolo("scritto perché €"), f.tit)
    n = len(f.righe); f.tocca(530, CIMA+313); check("copiare: arriva all'iPad", f.dopo(n, "C dal PC è"), f.righe[n:]); f.di("c dall'iPad\x1fdue righe"); time.sleep(.2); f.tocca(500, CIMA+120); time.sleep(.3); f.di("k tutto"); f.di("k incolla"); check("e incollare dall'iPad", f.titolo(lambda t: t.startswith("scritto dall'iPad")), f.tit)
    n = len(f.righe); f.tocca(330, CIMA+313); check("un file si scarica, e lo si dice", wait(lambda: any(r.startswith("M Scaricato") and "file.pdf" in r for r in f.righe[n:]), 8) and os.path.exists(T+"/scaricati/file.pdf"), f.righe[n:])
    f.tocca(730, CIMA+313); check("una finestrella", f.titolo("Finestrella"), f.tit); time.sleep(.3); f.di("k indietro"); check("Indietro la chiude", f.titolo(lambda t: t != "Finestrella"), f.tit)
    p0 = f.px(840, 400); q = f.tit; f.tocca(998, 68); check("il menu di Chrome si apre", wait(lambda: f.px(840, 400) != p0, 3)); time.sleep(.4); f.foto("c05-menu"); f.di("k indietro"); check("e Indietro chiude lui, non la pagina", wait(lambda: f.px(840, 400) == p0, 3) and f.tit == q, (hex(f.px(840, 400)), f.tit)); time.sleep(.3)
    f.di(f"o {BASE}/avviso"); check("un avviso del sito", f.titolo("Avvisa"), f.tit); time.sleep(1.2); f.foto("c06-avviso"); f.di("k indietro"); check("Indietro chiude l'avviso, e la pagina resta", f.titolo("avviso chiuso", 3), f.tit); time.sleep(.3); f.di("k chiudi"); time.sleep(.5)
    n = len(f.righe); f.tocca(130, CIMA+413); check("il sito va a tutto schermo", f.dopo(n, "G 1"), f.righe[n:]); time.sleep(.5); f.di("k intero"); check("e se ne esce", f.dopo(n, "G 0"), f.righe[n:]); n = len(f.righe); time.sleep(.3); f.di("k intero"); check("pagina intera", f.dopo(n, "G 1")); time.sleep(.3); f.di("k intero"); check("e di nuovo le barre", f.dopo(n, "G 0")); time.sleep(1.7)
    f.di("t g 0 500 500"); [(f.di(f"t m 0 500 {500-12*k}"), time.sleep(.016)) for k in range(1, 21)]; time.sleep(.1); f.di("t s 0 500 260"); check("trascinando la pagina scorre", f.titolo(lambda t: re.fullmatch(r"scorso \d+", t) and 150 < int(t.split()[1]) < 400), f.tit)
    a = f.fot; t = time.monotonic(); y = 0
    while time.monotonic()-t < 2: f.di("t g 0 500 600"); [(f.di(f"t m 0 500 {600-14*k}"), time.sleep(.016)) for k in range(1, 25)]; f.di("t s 0 500 264"); time.sleep(.02)
    v = (f.fot-a)/(time.monotonic()-t); print(f"     scorrendo: {v:.0f} fotogrammi al secondo"); check("e in modo fluido", v > 20, v)
    f.W, f.H = 768, 932; f.di("s 768 932"); check("girando l'iPad la pagina si ridispone", f.titolo("largo 768"), f.tit); f.W, f.H = 1024, 676; f.di("s 1024 676"); check("e torna", f.titolo("largo 1024"), f.tit); time.sleep(.3)
    # ---- quello che serve a Internet: la pagina di apertura, l'indirizzo per la stella, il motore
    f.di(f"o {BASE}/"); f.titolo("Prima"); f.di("c quello di prima"); time.sleep(.4); n = len(f.righe); f.di("u"); check("che pagina e'", f.dopo(n, f"O pagina {BASE}/", 6), f.righe[n:]); time.sleep(.4); check("copiandolo non si toccano gli appunti", not [r for r in f.righe[n:] if r[0] == "C"], f.righe[n:]); check("la tastiera non compare", f.campo[0] == "0" or f.campo.startswith("1 url"), f.campo)
    f.tocca(500, CIMA+120); time.sleep(.4); f.di("k tutto"); f.di("k incolla"); check("e si incolla quello di prima", f.titolo("scritto quello di prima"), f.tit); q = f.tit; f.di("p "+BASE+"/dentro"); time.sleep(1.2); check("con una pagina aperta, quella di apertura non serve", f.tit == q, f.tit)
    P = T+"/dati/navigatore/criteri/ipad.json"; check("motore: Google", json.load(open(P))["DefaultSearchProviderName"] == "Google"); f.di("k scheda"); check("una scheda vuota", f.titolo("Nuova scheda"), f.tit); n = len(f.righe); time.sleep(.5); f.di("u"); check("che non ha un indirizzo", f.dopo(n, "O pagina -", 6), f.righe[n:]); f.di(f"p {BASE}/"); check("li' si apre quella di apertura", f.titolo("Prima", 6), f.tit)
    f.di("m 3"); check("cambiando motore le regole cambiano", wait(lambda: "wikipedia" in json.load(open(P))["DefaultSearchProviderSearchURL"])); time.sleep(5); f.di("k scheda"); f.titolo("Nuova scheda"); time.sleep(.5); f.di("x zzgatto"); time.sleep(.3); f.di("k invio"); check("e la barra di Chrome cerca li'", f.titolo(lambda t: "wikipedia" in t.lower(), 8), f.tit); f.foto("c09-motore"); f.di("k chiudi"); time.sleep(.5); f.di("k chiudi"); time.sleep(.5); f.di("k chiudi"); time.sleep(.5); f.di("m 9"); f.di("m x")
    # ---- il recinto e le regole
    f.di(f"o {BASE}/dentro"); check("un sito non arriva ne' al PC ne' all'iPad, e per lui e' un Chrome normale", f.titolo("raggiunti no,no false", 8), f.tit); check("al server e' arrivato solo dal suo indirizzo", all(p != "/" or a == "127.0.0.1" or a == "127.0.0.2" for a, p in visti), visti[-5:]); f.di("k chiudi"); f.titolo(lambda t: not t.startswith("raggiunti"))
    # ---- il permesso per le altre app: si da' nella pagina di Google, e torna su 127.0.0.1
    n = len(f.righe); f.di("g ?"); check("senza il client si dice", f.dopo(n, "O manca"), f.righe[n:]); google(T+"/si.json"); n = len(f.righe); f.di("g ?"); check("col client e' pronto", f.dopo(n, "O pronto"), f.righe[n:]); prima = f.tit; O = lambda n: [r for r in f.righe[n:] if r[0] == "O"]
    n = len(f.righe); f.di("g posta,agenda,niente"); check("si apre la pagina di Google", f.titolo("Accedi - Account Google", 10), f.tit); q = g.viste[-1][3] if "scope" in g.viste[-1][3] else next(v[3] for v in reversed(g.viste) if "scope" in v[3]); check("chiede solo quello che serve", q["scope"].split() == ["openid", "email", G.GMA, G.CAL] and q["access_type"] == "offline" and q["redirect_uri"] == "http://127.0.0.1:31325/", q)
    def bussa(via, **h):
        try: r = urllib.request.urlopen(urllib.request.Request("http://127.0.0.1:31325"+via, headers=h), timeout=5); return r.status, r.read().decode()
        except urllib.error.HTTPError as e: return e.code, ""
    r = bussa("/?state=sbagliato&code=rubato"); check("una risposta che non e' la sua non vale", "Non collegato" in r[1] and "rubato" not in r[1] and not O(n), (r, O(n))); check("ne' con un altro nome, ne' altre pagine", bussa("/", Host="altrove.example")[0] == 404 and bussa("/altro")[0] == 404 and not O(n)); f.di("o https://accounts.google.com/ladro"); check("un sito non arriva alla porta", f.titolo("ladro no,no,no", 8), f.tit); f.di("k chiudi"); check("e la pagina di Google e' ancora li'", f.titolo("Accedi - Account Google"), f.tit)
    f.foto("c07-consenso"); time.sleep(.4); f.tocca(650, CIMA+440); check("Annulla: niente permesso", f.dopo(n, "O no Permesso non dato", 6), f.righe[n:]); check("e lo dice anche la pagina", f.titolo("Non collegato - iPad"), f.tit); f.di("k chiudi"); time.sleep(.5)
    n = len(f.righe); f.di("g posta,agenda"); f.titolo("Accedi - Account Google", 10); time.sleep(.5); f.tocca(200, CIMA+440); check("Consenti", f.titolo("Fatto - iPad", 8), f.tit); time.sleep(.3); f.foto("c08-fatto"); check("all'iPad arriva il permesso, una volta", wait(lambda: len(O(n)) == 1) and re.fullmatch(rf"O si {G.CLIENTE} {G.SEGRETO} (\S+) posta,agenda {g.chi}", O(n)[0]) and O(n)[0].split()[4] in g.rinnovi, O(n)); check("poi la pagina si chiude da sola", f.titolo(lambda t: t not in ("Fatto - iPad", "Accedi - Account Google"), 6), f.tit)
    gett = O(n)[0].split()[4] if O(n) else "?"; check("e sul PC non ne resta traccia", gett not in open(T+"/navigatore.log").read() and not subprocess.run(["grep", "-rlF", gett, T+"/conf", T+"/dati", T+"/corsa"], capture_output=True, text=True).stdout); g.togli = {G.GMA, G.CAL}; n = len(f.righe); f.di("g posta,agenda"); f.titolo("Accedi - Account Google", 10); time.sleep(.5); f.tocca(200, CIMA+440); check("niente di spuntato: lo spiega, e non toglie il permesso di prima", wait(lambda: O(n) and "spuntato" in O(n)[0], 6) and gett in g.rinnovi and not any(v[2] == "/revoke" for v in g.viste), O(n)); g.togli = set(); time.sleep(.3); f.di("k chiudi"); time.sleep(.5)
    c = N.Chrome(None); c.p = subprocess.Popen(["true"]); c.p.pid = int(subprocess.run(["pgrep", "-P", str(f.p.pid), "bwrap"], capture_output=True, text=True).stdout.split()[0]); capo = c.capo(); check("Chrome gira nel recinto", capo is not None)
    d = f"/proc/{capo}/root"; check("dove i file del PC non ci sono", not os.path.exists(d+"/home") and not os.path.exists(d+"/root") and sorted(os.listdir(d+"/scaricati")) == ["file.pdf"] and not os.path.exists(d+"/etc/passwd"), os.listdir(d)); st = open(f"/proc/{capo}/status").read(); check("e non ha poteri", "CapEff:\t0000000000000000" in st and "NoNewPrivs:\t1" in st, st)
    # ---- l'iPad va via, e torna; poi si chiude
    f.di("v 0"); time.sleep(.5); a = f.fot; f.di("t g 0 500 300"); f.di("t m 0 500 200"); f.di("t s 0 500 200"); time.sleep(.8); check("quando non si guarda non arriva niente", f.fot == a, f.fot-a); f.di("v 1"); check("e al ritorno si rivede tutto", wait(lambda: f.fot > a))
    f.p.send_signal(signal.SIGTERM); check("si ferma da solo, chiudendo Chrome", f.p.wait(12) == 0 and wait(lambda: not figli(), 3), figli()); pr = json.load(open(T+"/dati/navigatore/chrome/Default/Preferences")); check("che ha finito bene", pr["profile"].get("exit_type") in ("Normal", "SessionEnded"), pr["profile"].get("exit_type"))
    f.pc(); check("e la volta dopo ritrova le schede", f.titolo(lambda t: t.startswith(("Prima", "largo", "scorso")), 15), f.tit); os.kill(int(subprocess.run(["pgrep", "-P", str(f.p.pid), "bwrap"], capture_output=True, text=True).stdout.split()[0]), signal.SIGKILL); n = len(f.righe); check("se Chrome cade, l'iPad lo sa", wait(lambda: any(r[0] in "XE" for r in f.righe[n-1:]), 5), f.righe[n-1:]); f.di("v 1"); check("e lo si riapre", f.titolo(lambda t: t.startswith(("Prima", "largo", "scorso")), 15), f.tit)
    f.di("q"); check("chiudendo l'app si chiude Chrome", wait(lambda: not figli() or not any("chrome" in x for x in figli()), 12), figli()); f.p.terminate(); check("e poi il programma", f.p.wait(12) == 0)
    r = subprocess.run([sys.executable, "-B", RAD+"/navigatore/navigatore.py", "dimentica"], env={**os.environ, "XDG_DATA_HOME": T+"/dati"}, capture_output=True, text=True); check("dimentica: cancella il profilo, non gli scaricati", r.returncode == 0 and not os.path.exists(T+"/dati/navigatore/chrome") and os.path.exists(T+"/scaricati/file.pdf"), r.stdout+r.stderr)
    check("e nv e' rimasto in piedi", f.nv.poll() is None); f.nv.stdin.close(); check("nv si chiude con l'app", f.nv.wait(3) == 0, f.nv.returncode)
finally:
    for x in (getattr(f, "p", None), f.nv):
        if x and x.poll() is None: x.terminate()
    time.sleep(.3); srv.shutdown(); g.shutdown()
    if bad: print(open(T+"/navigatore.log").read()[-2000:])
print("ERRORI:", bad); sys.exit(bad != 0)
