#!/usr/bin/env python3
"""test_sendeight_rete.py PROGRAMMA [GRUPPO] - il programma di SendEight (sendeight/build.sh pc FILE) in una rete finta: "wlan0" e un vicino di casa. Senza root.
Gruppi, tutti insieme se non se ne dice uno: ricevi, manda, trova, vero (il localsend-cli ufficiale, se LOCALSEND_CLI dice dov'e')."""
import hashlib, http.server, json, os, pty, re, shutil, socket, ssl, subprocess, sys, tempfile, threading, time
G = ["ricevi", "manda", "trova", "vero"]; PROG = os.path.abspath(sys.argv[1]); IO, LUI = "10.9.0.1", "10.9.0.2"; API = "/api/localsend/v2/"; bad = 0
if len(sys.argv) < 3:
    p = [(g, subprocess.Popen([sys.executable, "-I", os.path.abspath(__file__), PROG, g], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)) for g in G]; r = 0
    for g, x in p: o = x.communicate()[0]; print(f"-- {g}\n{o}", end=""); r |= x.returncode
    sys.exit(r != 0)
if "DENTRO" not in os.environ: os.execvpe("unshare", ["unshare", "-r", "-n", "-m", "-p", "-f", "--mount-proc", "--kill-child", sys.executable, "-I", *sys.argv], {**os.environ, "DENTRO": "1"})
def check(n, ok, extra=""):
    global bad; bad += not ok; print("OK  " if ok else "ERR ", n, "" if ok else extra, flush=True)
W = tempfile.mkdtemp(); DOC, ARC = W+"/documenti", W+"/archivio"; [os.makedirs(x) for x in (DOC, ARC, W+"/fuori")]
# noi (la prova) siamo il vicino; il programma sta nell'altro spazio, con wlan0
ns = subprocess.Popen(["unshare", "-n", "sleep", "300"]); time.sleep(.3); IN = ["nsenter", "-t", str(ns.pid), "-n"]
subprocess.run(["sh", "-ec", f"ip link set lo up; ip link add vic type veth peer name wlan0; ip link set wlan0 netns {ns.pid}; ip addr add {LUI}/24 dev vic; ip link set vic up; ip route add 224.0.0.0/4 dev vic"], check=True)
subprocess.run([*IN, "sh", "-ec", f"ip link set lo up; ip addr add {IO}/24 dev wlan0; ip link set wlan0 up; ip route add 224.0.0.0/4 dev wlan0"], check=True)
class Se:
    def __init__(s, nome="iPad di prova"):
        s.dir = W+"/in"; shutil.rmtree(s.dir, True); r, w = os.pipe(); s.righe = []; s.err = open(W+"/err", "w+")
        s.p = subprocess.Popen(["sh", "-c", f'exec "$@" 3>&{w}', "sh", *IN, PROG, nome, s.dir, W+"/chiavi", DOC, ARC], stdin=subprocess.PIPE, stderr=s.err, pass_fds=[w], env={**os.environ, "ASAN_OPTIONS": "detect_leaks=1"}); os.close(w)
        def leggi():
            for l in os.fdopen(r, encoding="utf-8", newline="\n"): s.righe.append(l.rstrip("\n").split("\t"))
        threading.Thread(target=leggi, daemon=True).start(); s.aspetta("W")
    def di(s, *r):
        for x in r: s.p.stdin.write((x+"\n").encode()); s.p.stdin.flush()
    def aspetta(s, k, t=8, f=lambda r: 1):       # la prossima riga k; si toglie
        fine = time.time()+t
        while time.time() < fine:
            for i, r in enumerate(s.righe):
                if r[0] == k and f(r): return s.righe.pop(i)
            time.sleep(.02)
        return None
    def accendi(s, m=100_000_000):
        s.di(f"m {m}", "r1")
        for _ in range(100):
            try: socket.create_connection((IO, 53317), 1).close(); return
            except OSError: time.sleep(.05)
    def fine(s):
        s.p.stdin.close()
        try: r = s.p.wait(12)
        except subprocess.TimeoutExpired: s.p.kill(); r = "non finisce"
        s.err.seek(0); e = s.err.read(); check("il programma si chiude, senza errori di memoria", r == 0 and "ERROR" not in e and "Sanitizer" not in e and "runtime error" not in e, f"{r} {e[:3000]}")
cx = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT); cx.check_hostname = False; cx.verify_mode = ssl.CERT_NONE
def grezzo(dati, chiudi=False, t=10):
    s = cx.wrap_socket(socket.create_connection((IO, 53317), 5)); s.settimeout(t); o = b""
    try:
        s.sendall(dati)
        if chiudi: s.close(); return 0, b""
        while (d := s.recv(65536)): o += d
    except OSError: pass
    m = re.match(rb"HTTP/1.1 (\d+)", o); return int(m.group(1)) if m else 0, o.partition(b"\r\n\r\n")[2]
def post(via, corpo=b"", testa="", **k):
    if not isinstance(corpo, bytes): corpo = json.dumps(corpo).encode()
    return grezzo(f"POST {API}{via} HTTP/1.1\r\nHost: x\r\nContent-Length: {len(corpo)}\r\n{testa}\r\n".encode()+corpo, **k)
INFO = {"alias": "Telefono di Anna", "version": "2.0", "deviceModel": "X", "deviceType": "mobile", "fingerprint": "ab"*32, "port": 53317, "protocol": "https"}
def files(*f): return {"info": INFO, "files": {i: {"id": i, "fileName": n, "size": len(d), "fileType": "application/octet-stream", **x} for i, n, d, x in f}}
def chiedi(se, ff, si="s"):                     # prepare-upload, con la risposta sull'iPad
    o = []; t = threading.Thread(target=lambda: o.append(post("prepare-upload", ff, t=30))); t.start(); q = se.aspetta("Q")
    if q and si: se.di(si)
    if si: t.join(30)
    return q, (o[0] if o else t)
def su(ses, i, tok, dati, **k): return post(f"upload?sessionId={ses}&fileId={i}&token={tok}", dati, **k)

def ricevi():
    se = Se(); check("a ricezione spenta la porta e' chiusa", not aperta()); se.accendi()
    c, b = grezzo(f"GET {API}info HTTP/1.1\r\n\r\n".encode()); j = json.loads(b or "{}"); s = cx.wrap_socket(socket.create_connection((IO, 53317))); imp = hashlib.sha256(s.getpeercert(True)).hexdigest().upper(); s.close()
    check("info, e l'impronta e' quella del certificato", c == 200 and j["alias"] == "iPad di prova" and j["fingerprint"] == imp, (c, b))
    c, b = post("register", INFO); d = se.aspetta("D"); check("chi si presenta compare", c == 200 and json.loads(b)["fingerprint"] == imp and d == ["D", "ab"*32, LUI, "53317", "https", "mobile", "Telefono di Anna"], d)
    A, B = os.urandom(3_000_000), "però".encode(); ff = files(("a", "foto.jpg", A, {"sha256": hashlib.sha256(A).hexdigest()}), ("b.c/d", "../../etc/passwd", B, {}), ("v", ".nascosto", b"", {}), ("w", "evil\u202egpj.exe\n\t", b"xy", {}))
    q, (c, b) = chiedi(se, ff); r = json.loads(b or "{}"); check("richiesta accettata", c == 200 and set(r["files"]) == {"a", "b.c/d", "v", "w"} and q[1:3] == ["4", str(len(A)+len(B)+2)], (q, c, b))
    n = [se.aspetta("q")[3] for _ in range(4)]; check("i nomi sono innocui", n == ["foto.jpg", "passwd", "nascosto", "evilgpj.exe"], n)
    S, T = r["sessionId"], r["files"]
    check("un'altra richiesta intanto: occupato", post("prepare-upload", files(("z", "z", b"1", {})))[0] == 409)
    check("gettone sbagliato", su(S, "a", "0"*32, A)[0] == 403); check("gettone di un altro file", su(S, "a", T["w"], A)[0] == 403); check("sessione sbagliata", su("0"*32, "a", T["a"], A)[0] == 403); check("senza gettone", post(f"upload?sessionId={S}&fileId=a", A)[0] == 400)
    check("misura diversa da quella detta", su(S, "w", T["w"], b"xyz")[0] == 400)
    G_ = f"POST {API}upload?sessionId={S}&fileId=w&token={T['w']} HTTP/1.1\r\n"
    check("a pezzi, piu' lungo del detto", grezzo((G_+"Transfer-Encoding: chunked\r\n\r\n5\r\nabcde\r\n0\r\n\r\n").encode())[0] == 400)
    check("lunghezza e pezzi insieme", grezzo((G_+"Content-Length: 2\r\nTransfer-Encoding: chunked\r\n\r\n2\r\nxy\r\n0\r\n\r\n").encode())[0] == 400)
    check("pezzo con misura negativa", grezzo((G_+"Transfer-Encoding: chunked\r\n\r\n-1\r\nxy\r\n0\r\n\r\n").encode())[0] == 400)
    grezzo((G_+"Content-Length: 2\r\n\r\nx").encode(), chiudi=True); time.sleep(.3); check("interrotto: di quel file non resta niente", len(os.listdir(se.dir)) == 0, os.listdir(se.dir))
    guasto = bytes([A[0] ^ 1])+A[1:]; check("rovinato per strada: 422", su(S, "a", T["a"], guasto)[0] == 422); check("riprovato, arriva", su(S, "a", T["a"], A)[0] == 200)
    check("due volte no", su(S, "a", T["a"], A)[0] == 409)
    check("un identificativo strano, coi %", su(S, "b.c%2Fd", T["b.c/d"], B)[0] == 200); check("un file vuoto", su(S, "v", T["v"], b"")[0] == 200)
    check("a pezzi, giusto", grezzo((G_+"Transfer-Encoding: chunked\r\n\r\n1\r\nx\r\n1;a=b\r\ny\r\n0\r\n\r\n").encode())[0] == 200)
    fatti = {r[3]: open(r[2], "rb").read() for r in (se.aspetta("F") for _ in range(4))}; check("i contenuti sono uguali, byte per byte", fatti == {"foto.jpg": A, "passwd": B, "nascosto": b"", "evilgpj.exe": b"xy"}); check("finito", se.aspetta("K") == ["K", "r"])
    check("a cose finite i gettoni non valgono piu'", su(S, "a", T["a"], A)[0] == 403)
    c = chiedi(se, files(("a", "a", b"1", {})), "n")[1][0]; check("rifiutato", c == 403 and se.aspetta("X"), c)
    c = post("prepare-upload", {"info": INFO, "files": {"a": {"id": "a", "fileName": "film", "size": 200_000_000, "fileType": "video/mp4"}}})[0]; check("troppo grande: non si chiede nemmeno", c == 403 and se.aspetta("E") and not se.aspetta("Q", .2), c)
    c = post("prepare-upload", {"info": INFO, "files": {"m": {"id": "m", "fileName": "m.txt", "size": 9, "fileType": "text/plain", "preview": "ciao\nmon\\do\t\u00e8"}}})[0]; t = se.aspetta("T"); check("un messaggio", c == 204 and t == ["T", "Telefono di Anna", "ciao\\nmon\\\\do è"], (c, t))
    c = post("prepare-upload", files(*[(str(i), "x", b"", {}) for i in range(201)]))[0]; check("201 file: no", c == 400, c)
    for n, x in (("JSON rotto", b'{"info":'), ("JSON che non e' un oggetto", b"[1]"), ("misura negativa", b'{"info":{},"files":{"a":{"size":-5,"fileName":"x"}}}'), ("file che non sono oggetti", b'{"files":{"a":1}}'), ("mille parentesi", b"["*5000), ("uno zero in mezzo", b'{"files":\0{}}'), ("due mega", b" "*2_000_000)):
        c = post("prepare-upload", x)[0]; check(n+": 400", c in (400, 0) if n == "due mega" else c == 400, c)
    check("testata enorme", grezzo(b"GET / HTTP/1.1\r\nA: "+b"x"*9000+b"\r\n\r\n")[0] in (400, 0)); check("altra strada", grezzo(b"GET /../../etc/passwd HTTP/1.1\r\n\r\n")[0] == 404); check("non e' TLS", chiaro())
    q, t = chiedi(se, files(("a", "a", b"1"*10, {})), None); c = post("cancel")[0]; t.join(9); check("ritirata prima della risposta", c == 200 and se.aspetta("X"), c)
    q, (c, b) = chiedi(se, files(("a", "a", b"1"*10, {}))); S = json.loads(b)["sessionId"]; check("annullata da un'altra sessione: no", post("cancel?sessionId=x")[0] == 403); check("annullata da chi manda", post("cancel?sessionId="+S)[0] == 200 and se.aspetta("X"))
    q, (c, b) = chiedi(se, files(("a", "a", b"1"*9_000_000, {}))); r = json.loads(b); s = cx.wrap_socket(socket.create_connection((IO, 53317))); s.sendall(f"POST {API}upload?sessionId={r['sessionId']}&fileId=a&token={r['files']['a']} HTTP/1.1\r\nContent-Length: 9000000\r\n\r\n".encode()+b"1"*4_000_000); time.sleep(.5)
    prima = os.listdir(se.dir); se.di("a"); x = se.aspetta("X"); time.sleep(.5); check("annullata dall'iPad a meta': niente resta sul disco", len(prima) == 5 and len(os.listdir(se.dir)) == 4 and x, (prima, os.listdir(se.dir)))
    try: s.close()
    except OSError: pass
    lenti = [socket.create_connection((IO, 53317)) for _ in range(20)]; time.sleep(6); check("venti collegamenti muti: dopo un po' risponde ancora", post("register", INFO)[0] == 200); [x.close() for x in lenti]
    v = os.stat(W+"/chiavi/chiave.pem").st_mode & 0o777; check("la chiave la legge solo root", v == 0o600, oct(v)); se.di("r0"); time.sleep(.4); check("spenta la ricezione la porta si chiude", not aperta()); se.fine()
    se = Se(); se.accendi(); s = cx.wrap_socket(socket.create_connection((IO, 53317))); check("riavviato, l'impronta e' la stessa", hashlib.sha256(s.getpeercert(True)).hexdigest().upper() == imp); s.close(); se.fine()
def aperta():
    try: socket.create_connection((IO, 53317), 1).close(); return True
    except OSError: return False
def chiaro():
    s = socket.create_connection((IO, 53317), 3); s.settimeout(8); s.sendall(b"GET / HTTP/1.1\r\n\r\n")
    try: return b"200" not in s.recv(100)
    except OSError: return True

class Finto:                                    # un altro dispositivo
    def __init__(s, modo="si"):
        s.modo, s.presi, s.info, s.cert, s.reg, s.ann = modo, {}, None, None, [], []; me = s
        if not os.path.exists(W+"/f.pem"): subprocess.run(["openssl", "req", "-x509", "-newkey", "ec", "-pkeyopt", "ec_paramgen_curve:P-256", "-nodes", "-keyout", W+"/f.key", "-out", W+"/f.pem", "-subj", "/CN=x", "-days", "9"], check=True, capture_output=True)
        s.imp = hashlib.sha256(ssl.PEM_cert_to_DER_cert(open(W+"/f.pem").read())).hexdigest().upper()
        class H(http.server.BaseHTTPRequestHandler):
            protocol_version = "HTTP/1.1"
            def log_message(h, *a): pass
            def ris(h, c, b=b""): h.send_response(c); h.send_header("Content-Length", str(len(b))); h.end_headers(); h.wfile.write(b)
            def do_POST(h):
                n = int(h.headers["Content-Length"]); v = h.path[len(API):]
                if v.startswith("upload"):
                    if me.modo == "lento": time.sleep(1.5); return h.close_connection
                    d = h.rfile.read(n); q = dict(x.split("=") for x in v.split("?")[1].split("&")); ok = q["sessionId"] == "S%201" and q["token"] == "t%2F"+q["fileId"]; me.presi[q["fileId"]] = d; return h.ris(200 if ok else 403)
                b = h.rfile.read(n)
                if v == "register": me.reg.append(json.loads(b)); return h.ris(200, json.dumps({**INFO, "alias": "Finto", "fingerprint": me.imp}).encode())
                if v == "prepare-upload":
                    me.info = json.loads(b)
                    if me.modo.isdigit(): return h.ris(int(me.modo))
                    if me.modo == "aspetta": time.sleep(5)
                    if me.modo == "strano": return h.ris(200, b'{"sessionId":"S 1","files":{"f99":"t","f-1":"t","x":"y","f0":5,"f00":"t"}}')
                    return h.ris(200, json.dumps({"sessionId": "S 1", "files": {k: "t/"+k for k in me.info["files"]}}).encode())
                if v.startswith("cancel"): me.ann.append(v); return h.ris(200)
                h.ris(404)
        class SV(http.server.ThreadingHTTPServer):
            daemon_threads = True
            def handle_error(*a): pass
        s.h = SV((LUI, 53317), H); c = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER); c.load_cert_chain(W+"/f.pem", W+"/f.key"); s.h.socket = c.wrap_socket(s.h.socket, server_side=True, do_handshake_on_connect=False); threading.Thread(target=s.h.serve_forever, daemon=True).start()
    def via(s): s.h.shutdown(); s.h.server_close()

def manda():
    A = os.urandom(5_000_000); open(DOC+"/à \"b\".jpg", "wb").write(A); open(DOC+"/vuoto.txt", "w"); open(ARC+"/c.mp3", "wb").write(b"mp3"); open(W+"/fuori/s", "w").write("segreto"); os.symlink(W+"/fuori/s", DOC+"/link"); os.makedirs(DOC+"/.sendeight"); open(DOC+"/.sendeight/chiave.pem", "w").write("k")
    se = Se(); f = Finto(); V = f"v {LUI} 53317 https "
    se.di("z", f"f {DOC}/à \"b\".jpg", f"f {DOC}/vuoto.txt", f"f {ARC}/c.mp3", V+f.imp); k = se.aspetta("K", 15); check("tre file mandati, uguali", k == ["K", "s"] and f.presi == {"f0": A, "f1": b"", "f2": b"mp3"}, (k, {a: len(b) for a, b in f.presi.items()}, se.righe))
    x = f.info["files"]; check("coi nomi, i pesi e i tipi", [(y["fileName"], y["size"], y["fileType"]) for y in x.values()] == [('à "b".jpg', 5000000, "image/jpeg"), ("vuoto.txt", 0, "text/plain"), ("c.mp3", 3, "audio/mpeg")] and f.info["info"]["alias"] == "iPad di prova", x)
    se.di("z", f"f {DOC}/link", f"f {DOC}/.sendeight/chiave.pem", f"f {W}/fuori/s", f"f {DOC}/../fuori/s", "f /etc/passwd", f"f {DOC}", f"f {DOC}/manca"); r = [se.aspetta("E", 2) for _ in range(7)]; f.info = None; se.di(V+f.imp); time.sleep(.5); check("collegamenti, file nascosti e altre cartelle non partono", all(r) and f.info is None, r)
    se.di("z", "t ciao\\nmondo \\\\ \"è\"", V+f.imp); k = se.aspetta("K"); t = f.info["files"]["f0"]; check("un testo", k and t["preview"] == 'ciao\nmondo \\ "è"' and f.presi["f0"].decode() == t["preview"] and t["fileType"] == "text/plain", (k, t))
    f.presi.clear(); f.info = None; se.di(V+"cd"*32); y = se.aspetta("Y"); check("impronta diversa: non parte niente", y and "annunciato" in y[1] and f.info is None, y)
    for m, w in (("403", "Rifiutato"), ("401", "PIN"), ("409", "occupato"), ("500", "riuscito")): f.modo = m; se.di(V+f.imp); y = se.aspetta("Y"); check(f"risposta {m}", y and w in y[1], y)
    f.modo = "204"; se.di(V+f.imp); check("204: messaggio gia' letto", se.aspetta("K")); f.modo = "strano"; f.presi.clear(); se.di(V+f.imp); time.sleep(1); check("gettoni per file che non ci sono", not f.presi and se.p.poll() is None); se.righe.clear()
    f.modo = "aspetta"; se.di(V+f.imp); time.sleep(.7); a = time.time(); se.di("a"); y = se.aspetta("Y"); check("annullato mentre l'altro ci pensa: subito", y == ["Y", "Annullato"] and time.time()-a < 1, y)
    f.modo = "lento"; se.di("z", f"f {DOC}/à \"b\".jpg", V+f.imp); y = se.aspetta("Y", 15); time.sleep(.3); check("collegamento caduto a meta': si dice, e si annulla di la'", y and f.ann == ["cancel?sessionId=S%201"], (y, f.ann)); f.via()
    se.di(V+f.imp); y = se.aspetta("Y"); check("nessuno risponde", y and "non risponde" in y[1], y); se.di("v 8.8.8.8 53317 https x"); y = se.aspetta("Y"); check("fuori dalla rete di casa no", y and "rete" in y[1], y); se.di("v 10.9.0.1 53317 https x"); check("e a se stesso no", se.aspetta("Y")); se.fine()

def trova():
    u = socket.socket(socket.AF_INET, socket.SOCK_DGRAM); u.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1); u.bind(("", 53317)); u.setsockopt(0, socket.IP_ADD_MEMBERSHIP, socket.inet_aton("224.0.0.167")+socket.inet_aton(LUI)); u.settimeout(5); g = ("224.0.0.167", 53317)
    se = Se(); b, a = u.recvfrom(4096); j = json.loads(b); check("si annuncia", a[0] == IO and j["announce"] is True and j["port"] == 53317 and j["protocol"] == "https", j)
    f = Finto(); u.sendto(json.dumps({**INFO, "fingerprint": f.imp, "alias": "Finto", "announce": True}).encode(), g); d = se.aspetta("D"); time.sleep(.7); check("chi si annuncia compare, e noi ci presentiamo a lui", d and d[6] == "Finto" and f.reg and f.reg[0]["alias"] == "iPad di prova", (d, f.reg))
    n = len(f.reg); u.sendto(json.dumps({**INFO, "announce": False}).encode(), g); time.sleep(.5); check("a chi non chiede non si risponde", len(f.reg) == n); se.righe.clear()
    for x in (b"", b"{", b"\xff"*900, b"[1]", b'{"port":-1,"announce":true}', b'{"port":99999999999,"fingerprint":"x"}', b"["*3000): u.sendto(x, g)
    time.sleep(.3); check("messaggi rotti: niente", not [r for r in se.righe if r[0] == "D"] and se.p.poll() is None, se.righe)
    se.di("g"); d = se.aspetta("D", 20); c = se.aspetta("C", 20); check("il giro degli indirizzi trova chi c'e'", d and d[2] == LUI and d[1] == f.imp and c, (d, c)); se.di("i "+LUI); check("l'indirizzo a mano", (se.aspetta("D") or [0]*7)[6] == "Finto"); f.via(); se.di("i 10.9.0.77"); check("a mano, ma non c'e' nessuno", se.aspetta("E", 12))
    u.settimeout(.2)
    try:
        while 1: u.recv(4096)
    except OSError: pass
    u.settimeout(4); u.sendto(json.dumps({**INFO, "announce": True}).encode(), g); b = json.loads(u.recv(4096)); check("se non ci si puo' presentare, si risponde a tutti", b["announce"] is False or b["announce"] is True and not json.loads(u.recv(4096))["announce"], b)
    subprocess.run([*IN, "ip", "addr", "flush", "dev", "wlan0"]); check("Wi-Fi perso", se.aspetta("W", 5) == ["W", "0"]); subprocess.run([*IN, "ip", "addr", "add", "10.9.0.5/24", "dev", "wlan0"]); check("Wi-Fi tornato, con un altro indirizzo", se.aspetta("W", 5) == ["W", "10.9.0.5"]); se.fine()

def vero():
    cli = os.environ.get("LOCALSEND_CLI")
    if not cli: print("senza LOCALSEND_CLI: saltato"); return
    se = Se(); se.accendi(); A = os.urandom(4_000_000); os.makedirs(W+"/pc"); open(W+"/pc/uno.bin", "wb").write(A); open(W+"/pc/due è.txt", "w").write("due"); env = {**os.environ, "HOME": W, "XDG_CONFIG_HOME": W+"/cfg", "TERM": "xterm"}
    # il testo per primo: al primo avvio localsend-cli prepara la sua chiave, e ci mette da 1 a 20 secondi
    p = subprocess.run([cli, "send", "--to", IO, "--text", "ciao dal PC"], stdin=subprocess.DEVNULL, capture_output=True, env=env, timeout=60); t = se.aspetta("T", 2); check("localsend-cli manda un testo", t and t[2] == "ciao dal PC" and p.returncode == 0, (t, p))
    for n, a in (("col nome, trovato da solo", ["--to", "iPad di prova"]), ("con l'indirizzo", ["--to", IO])):
        p = subprocess.Popen([cli, "send", *a, W+"/pc/uno.bin", W+"/pc/due è.txt"], stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, env=env); q = se.aspetta("Q", 15); se.di("s")
        try: o = p.communicate(timeout=20)[0]
        except subprocess.TimeoutExpired: p.kill(); o = p.communicate()[0]
        r = {x[3]: open(x[2], "rb").read() for x in (se.aspetta("F", 3) for _ in range(2)) if x}; check("localsend-cli manda all'iPad, "+n, r == {"uno.bin": A, "due è.txt": b"due"} and p.returncode == 0 and se.aspetta("K"), (q, p.returncode, o[-600:]))
    os.makedirs(W+"/giu"); m, s = pty.openpty(); p = subprocess.Popen([cli, "--alias", "PC vero", "--destination", W+"/giu"], stdin=s, stdout=s, stderr=s, env=env, start_new_session=True); os.close(s); vis = bytearray()
    def leggi():
        try:
            while 1: vis.extend(os.read(m, 4096))
        except OSError: pass
    threading.Thread(target=leggi, daemon=True).start(); d = se.aspetta("D", 12, lambda r: r[6] == "PC vero")
    if not d: se.di("c"); d = se.aspetta("D", 8, lambda r: r[6] == "PC vero")
    check("il LocalSend vero si trova da solo", d, bytes(vis)[-500:])
    if d:
        open(DOC+"/dall'iPad.bin", "wb").write(A); se.di("z", f"f {DOC}/dall'iPad.bin", f"v {d[2]} {d[3]} {d[4]} {d[1]}"); time.sleep(1.5); os.write(m, b"y"); k = se.aspetta("K", 15, lambda r: r[1] == "s"); time.sleep(.5); g = [os.path.join(a, x) for a, _, c in os.walk(W+"/giu") for x in c]
        check("e riceve dall'iPad, uguale", k and len(g) == 1 and open(g[0], "rb").read() == A, (k, g, se.righe[-4:], bytes(vis)[-600:]))
    p.kill(); se.fine()
try: globals()[sys.argv[2]]()
except Exception: import traceback; traceback.print_exc(); bad += 1
finally: ns.kill(); shutil.rmtree(W, True)
print("ERRORI:", bad); sys.exit(bad != 0)
