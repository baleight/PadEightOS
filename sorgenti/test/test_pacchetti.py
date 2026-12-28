#!/usr/bin/env python3
"""Prova bin/app (installare e togliere le app) e la parte delle app di bin/memo, sul PC: gli stessi script con le cartelle spostate, il
busybox dell'iPad (busybox.sh) e una memoria interna finta. Uso: test_pacchetti.py"""
import io, os, re, resource, shutil, subprocess, sys, tarfile, tempfile, time
QUI = os.path.dirname(os.path.abspath(__file__)); BIN = QUI+"/../rootfs-overlay/bin/"; T = tempfile.mkdtemp(prefix="pacchetti-"); n = bad = 0
BB = os.environ.get("BUSYBOX") or subprocess.run(["sh", QUI+"/busybox.sh"], stdout=subprocess.PIPE, text=True, check=True).stdout.strip()
def ok(c, s, x=""):
    global n, bad
    n += 1
    if not c: bad += 1; print("ERR ", s, repr(x)[:500], flush=True)
for d in ("bin", "tmp", "app", "documenti", "nand"): os.makedirs(f"{T}/{d}")
os.symlink(BB, T+"/bin/busybox")
for f in ("app", "memo"):
    s = open(BIN+f, encoding="utf-8").read(); s = s.replace("PATH=/bin:/sbin:/usr/bin:/usr/sbin", "PATH=@@"); s = re.sub(r"(?<![\w.}/$*!])/(tmp|app|documenti|bin)\b", lambda m: f"{T}/{m.group(1)}", s)
    s = s.replace("cd / ", f"cd {T} ").replace("-C / ", f"-C {T} ").replace("-e /$x", f"-e {T}/$x").replace("renice 19 $$", "true").replace("busybox nice -n -14 ", "").replace("PATH=@@", f"PATH={T}/bin:/usr/bin:/bin"); open(f"{T}/bin/{f}", "w", encoding="utf-8").write(s); os.chmod(f"{T}/bin/{f}", 0o755)
open(T+"/bin/memoria", "w").write(f"""#!/bin/sh
a=doc; [ "$1" = -a ] && {{ a=app; shift; }}; echo "$a $1" >>{T}/chiamate
case $1 in capienza) [ -e {T}/ignota ] && exit 4; [ -e {T}/rotta ] && exit 1; cat {T}/capienza 2>/dev/null || echo 30171136 ;; controlla) [ $a = app ] && echo x >{T}/tmp/memoria.blocchi.app || echo x >{T}/tmp/memoria.blocchi ;;
leggi) [ -e {T}/rotta ] && exit 1; [ -s {T}/nand/$a ] || exit 3; cp {T}/nand/$a "$2" ;; scrivi) cp "$2" {T}/nand/$a ;; esac
"""); os.chmod(T+"/bin/memoria", 0o755)
def sh(*a): r = subprocess.run([BB, "sh", *a], capture_output=True, text=True, env={"API": "1", "APPDIR": T+"/app", "RUNDIR": T+"/tmp"}, timeout=90); return r.returncode, (r.stdout+r.stderr).strip()
def app(*a): return sh(T+"/bin/app", *a)
def memo(*a): return sh(T+"/bin/memo", *a)
def pacchetto(i, ver="1.0", api=1, altro=(), senza=(), strano=None):
    p = f"{T}/{i}-{ver}.app"; t = tarfile.open(p, "w:gz")
    f = {"app.txt": f"app {i}\nnome {i.capitalize()} è qui\nversione {ver}\napi {api}\n".encode(), i+".mod": b"modulo "+ver.encode(), **dict(altro)}
    for k, b in f.items():
        if k in senza: continue
        e = tarfile.TarInfo(k); e.size = len(b); e.mode = 0o600; t.addfile(e, io.BytesIO(b))
    if strano: t.addfile(*strano)
    t.close(); return p
def rd(p): return open(T+"/"+p, "rb").read() if os.path.exists(T+"/"+p) else None
FOTO = os.urandom(200000)
r = app("installa", pacchetto("foto", altro={"foto": FOTO}.items())); ok(r == (0, "Foto è qui"), "si installa e dice il nome", r)
ok(rd("app/foto/foto.mod") == b"modulo 1.0" and rd("app/foto/foto") == FOTO and os.access(T+"/app/foto/foto", os.X_OK), "i file ci sono e si eseguono"); ok(os.listdir(T+"/app") == ["foto"], "niente avanzi", os.listdir(T+"/app"))
app("installa", pacchetto("video", altro={"foto": FOTO, "video": b"v"*999}.items())); ok(os.stat(T+"/app/foto/foto").st_ino == os.stat(T+"/app/video/foto").st_ino, "un programma uguale si tiene una volta sola")
open(T+"/tmp/app.guaste", "w").write("foto 11 0x12\nvideo 11 0x1\nfoto 11 0x12\n")
r = app("installa", pacchetto("foto", "1.1", altro={"foto": FOTO+b"2"}.items())); ok(r[0] == 0 and rd("app/foto/foto.mod") == b"modulo 1.1" and rd("app/video/foto") == FOTO, "si aggiorna, e l'altra app resta com'era", r); ok(rd("tmp/app.guaste") == b"video 11 0x1\n", "la versione nuova riparte pulita", rd("tmp/app.guaste"))
ok(app("elenco")[1] == "foto 1.1 Foto è qui\nvideo 1.0 Video è qui", "elenco", app("elenco"))
prima = sorted(os.listdir(T+"/app"))
for p, m in ((pacchetto("nota", "1.2", api=2), "È fatta per un'altra versione del sistema"), (pacchetto("nota", "1.3", senza=("app.txt",)), "Il pacchetto è rovinato"), (pacchetto("nota", "1.4", senza=("nota.mod",)), "Il pacchetto è rovinato"), (pacchetto("../nota"), "Il pacchetto è rovinato"),
             (T+"/manca.app", "Il pacchetto non c'è"), (BIN+"app", "Il pacchetto è rovinato")): r = app("installa", p); ok(r == (1, m) and sorted(os.listdir(T+"/app")) == prima, "rifiutato: "+m, r)
e = tarfile.TarInfo("x"); e.type = tarfile.SYMTYPE; e.linkname = "/bin/sh"; r = app("installa", pacchetto("nota", strano=(e,))); ok(r[0] == 1 and sorted(os.listdir(T+"/app")) == prima, "niente collegamenti", r)
e = tarfile.TarInfo("d"); e.type = tarfile.DIRTYPE; r = app("installa", pacchetto("nota", strano=(e,))); ok(r[0] == 1, "niente cartelle", r)
e = tarfile.TarInfo("../../fuori"); e.size = 3; r = app("installa", pacchetto("nota", strano=(e, io.BytesIO(b"abc")))); ok(not os.path.exists(T+"/fuori") and not os.path.exists(T+"/../fuori"), "non si esce dalla cartella", r); app("togli", "nota")
mezzo = open(pacchetto("foto", "2.0", altro={"foto": FOTO}.items()), "rb").read(); open(T+"/mezzo.app", "wb").write(mezzo[:len(mezzo)//2]); r = app("installa", T+"/mezzo.app"); ok(r[0] == 1 and rd("app/foto/foto.mod") == b"modulo 1.1", "un pacchetto a meta' lascia quello di prima", r)
ok(app("togli", "nessuna")[0] == 1 and app("togli", "../foto")[0] == 1 and os.path.exists(T+"/app/foto"), "togliere quello che non c'e'")
# ---- memoria interna
r = memo("carica"); ok(r[0] == 0 and rd("tmp/app.stato").startswith(b"ok 0 ") and os.path.exists(T+"/tmp/memoria.fatto"), "primo avvio: archivio delle app vuoto", (r, rd("tmp/app.stato")))
app("installa", pacchetto("posta", altro={"motore.mod": b"m"*5000}.items())); open(T+"/chiamate", "w").close(); r = memo("salva"); c = rd("chiamate").decode().split("\n"); ok("app scrivi" in c and "app controlla" in c and "doc scrivi" not in c, "si salvano le app, non i documenti", c)
ok(rd("tmp/app.stato").split()[0] == b"ok" and int(rd("tmp/app.stato").split()[1]) > 1000, "stato", rd("tmp/app.stato"))
open(T+"/chiamate", "w").close(); memo("salva"); ok("scrivi" not in rd("chiamate").decode(), "niente di nuovo: non si scrive", rd("chiamate"))
def riavvio(): shutil.rmtree(T+"/tmp"); shutil.rmtree(T+"/app"); os.makedirs(T+"/tmp"); return memo("carica")
r = riavvio(); ok(sorted(x for x in os.listdir(T+"/app") if x[0] != ".") == ["foto", "posta", "video"] and rd("app/posta/motore.mod") == b"m"*5000 and rd("app/video/foto") == FOTO and os.access(T+"/app/video/video", os.X_OK), "dopo il riavvio ci sono ancora", (r, os.listdir(T+"/app")))
open(T+"/chiamate", "w").close(); memo("salva"); ok("scrivi" not in rd("chiamate").decode(), "e non c'e' niente da salvare", rd("chiamate"))
open(T+"/documenti/a.txt", "w").write("ciao"); open(T+"/chiamate", "w").close(); memo("salva"); c = rd("chiamate").decode(); ok("doc scrivi" in c and "app scrivi" not in c, "un documento nuovo non riscrive le app", c)
app("togli", "video"); memo("salva"); riavvio(); ok(sorted(x for x in os.listdir(T+"/app") if x[0] != ".") == ["foto", "posta"] and rd("documenti/a.txt") == b"ciao", "un'app tolta non torna, i documenti restano", os.listdir(T+"/app"))
for i in ("foto", "posta"): app("togli", i)
r = memo("salva"); riavvio(); ok([x for x in os.listdir(T+"/app") if x[0] != "."] == [], "tolte tutte", (r, os.listdir(T+"/app"))); app("installa", pacchetto("meteo")); memo("salva")
open(T+"/rotta", "w").close(); riavvio(); os.unlink(T+"/rotta"); vecchio = rd("nand/app"); ok(rd("tmp/app.stato").startswith(b"errore"), "memoria illeggibile: si dice", rd("tmp/app.stato")); r = memo("salva"); ok(rd("nand/app") == vecchio, "e non si copre quello che c'era", r)
# la RAM e' piena mentre si salva: l'archivio viene a meta', e non si scrive (e' successo: al riavvio mancavano meta' delle app)
riavvio(); app("installa", pacchetto("radio", altro={"radio": os.urandom(400000)}.items())); vecchio = rd("nand/app"); open(T+"/chiamate", "w").close()
subprocess.run([BB, "sh", T+"/bin/memo", "salva"], capture_output=True, env={}, preexec_fn=lambda: resource.setrlimit(resource.RLIMIT_FSIZE, (150000, 150000)), timeout=90)
ok(rd("nand/app") == vecchio and "app scrivi" not in rd("chiamate").decode() and rd("tmp/app.stato").startswith(b"errore"), "un archivio a meta' non si scrive", (rd("tmp/app.stato"), rd("chiamate")))
memo("salva"); ok(rd("nand/app") != vecchio and rd("tmp/app.stato").startswith(b"ok"), "e quando c'e' posto si salva", rd("tmp/app.stato"))
# un archivio guasto gia' nella memoria: si tiene quello che c'e' dentro, e le app che si rimettono restano
b = rd("nand/app"); open(T+"/nand/app", "wb").write(b[:len(b)//2]); riavvio(); ok(rd("tmp/app.stato").startswith(b"errore"), "archivio guasto: si dice", rd("tmp/app.stato"))
app("installa", pacchetto("radio")); memo("salva"); riavvio(); ok("radio 1.0" in app("elenco")[1] and rd("tmp/app.stato").startswith(b"ok"), "e poi si torna a salvare", (app("elenco"), rd("tmp/app.stato"))); app("togli", "radio"); memo("salva")
# su un altro chip ci sta meno: lo dice memoria, e oltre non si salva
open(T+"/capienza", "w").write("FMI0: IF_CTRL 0x11112\n8 CEs\n9289728\n"); riavvio(); ok(rd("tmp/app.stato").split()[2] == b"9289728" and rd("tmp/memoria.stato").split()[2] == b"9289728", "la misura e' quella del chip", rd("tmp/app.stato"))
open(T+"/documenti/grosso", "wb").write(os.urandom(9400000)); vecchio = rd("nand/doc"); memo("salva"); ok(rd("tmp/memoria.stato").startswith(b"pieno 94") and rd("nand/doc") == vecchio, "troppi documenti: si dice, e resta il salvataggio di prima", rd("tmp/memoria.stato"))
os.unlink(T+"/capienza"); os.unlink(T+"/documenti/grosso")
# un chip mai provato: niente stato, quindi l'interfaccia dice che resta tutto in RAM; e non si scrive mai
open(T+"/ignota", "w").close(); r = riavvio(); ok(r[0] == 1 and rd("tmp/memoria.stato") is None and rd("tmp/app.stato") is None and os.path.exists(T+"/tmp/memoria.fatto") and rd("tmp/memoria.max") is None, "chip sconosciuto: solo RAM", (r, os.listdir(T+"/tmp")))
open(T+"/chiamate", "w").close(); app("installa", pacchetto("meteo")); memo("salva"); r = memo("guardia"); ok(r[0] == 1 and "scrivi" not in rd("chiamate").decode() and "controlla" not in rd("chiamate").decode(), "e non si scrive niente", (r, rd("chiamate"))); os.unlink(T+"/ignota")
# due insieme: si aspettano
riavvio(); p = [subprocess.Popen([BB, "sh", T+"/bin/app", "installa", pacchetto(f"app{i}", altro={"d": os.urandom(300000)}.items())], env={"API": "1", "APPDIR": T+"/app", "RUNDIR": T+"/tmp"}, stdout=subprocess.PIPE) for i in range(3)]; r = [x.wait(60) for x in p]; ok(r == [0]*3 and len(app("elenco")[1].split("\n")) == 4, "tre insieme", (r, app("elenco")))
# la guardia
g = subprocess.Popen([BB, "sh", T+"/bin/memo", "guardia"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, env={}, start_new_session=True)
try:
    fine = time.time()+60; v = rd("nand/app")
    while rd("nand/app") == v and time.time() < fine: time.sleep(1)
    ok(rd("nand/app") != v, "la guardia salva le app nuove da sola")
finally: os.killpg(g.pid, 9)
shutil.rmtree(T); print(f"{n} controlli, {bad} errori"); sys.exit(bad > 0)
