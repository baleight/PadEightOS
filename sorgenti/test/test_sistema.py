#!/usr/bin/env python3
"""Prova bin/sistema (Linux che si aggiorna da Internet) sul PC, in un iPad finto: una cartella con dentro lo script vero, bin/memo vero, il busybox
dell'iPad e una memoria interna finta. Ogni avvio riparte dalla base, come l'iPad, con quello che c'e' nella memoria interna. Uso: test_sistema.py"""
import gzip, hashlib, io, os, re, shutil, subprocess, sys, tarfile, tempfile, time
QUI = os.path.dirname(os.path.abspath(__file__)); BIN = QUI+"/../rootfs-overlay/bin/"; W = tempfile.mkdtemp(prefix="sistema-"); T = W+"/ipad"; NAND = W+"/nand"; n = bad = 0
BB = os.environ.get("BUSYBOX") or subprocess.run(["sh", QUI+"/busybox.sh"], stdout=subprocess.PIPE, text=True, check=True).stdout.strip(); os.mkdir(NAND)
def ok(c, s, x=""):
    global n, bad
    n += 1; bad += not c
    if not c: print("ERR ", s, repr(x)[:600], flush=True)
def sha(b): return hashlib.md5(b).hexdigest()
BASE = {"bin/ipadui": b"ui 1.6", "bin/touchd": b"touch", "bin/vecchio": b"via", "etc/versione": b"1.6\n", "browser/nsfb": b"#!/bin/sh\nexit 2\n", "etc/avvio": b"#!/bin/sh\n"}
def elenco(v, f, nuc="k1"): return ("versione %s\nnucleo %s\n" % (v, nuc)+"".join("%s %s %s\n" % (sha(d), "644" if k.startswith("etc/") else "755", k) for k, d in sorted(f.items()))).encode()
def metti(p, d, m=0o755):
    os.makedirs(os.path.dirname(p), exist_ok=True); open(p, "wb").write(d); os.chmod(p, m)
def memo():
    s = open(BIN+"memo", encoding="utf-8").read().replace("PATH=/bin:/sbin:/usr/bin:/usr/sbin", "PATH=@@"); s = re.sub(r"(?<![\w.}/$*!])/(tmp|app|documenti|bin)\b", lambda m: f"{T}/{m.group(1)}", s)
    return s.replace("cd / ", f"cd {T} ").replace("-C / ", f"-C {T} ").replace("-e /$x", f"-e {T}/$x").replace("PATH=@@", f"PATH={T}/bin:/usr/bin:/bin").encode()
MEMORIA = f"""#!/bin/sh
a=doc; [ "$1" = -a ] && {{ a=app; shift; }}; echo "$a $1" >>{W}/chiamate
case $1 in capienza) cat {W}/capienza 2>/dev/null || echo 30171136 ;; controlla) [ $a = app ] && echo x >{T}/tmp/memoria.blocchi.app || echo x >{T}/tmp/memoria.blocchi ;;
leggi) [ -s {NAND}/$a ] || exit 3; cp {NAND}/$a "$2" ;; scrivi) [ -e {W}/rotta ] && exit 1; cp "$2" {NAND}/$a ;; esac
""".encode()
def sh(*a, **k): r = subprocess.run([BB, "sh", *a], capture_output=True, text=True, timeout=60, env={"PATH": f"{T}/bin:/usr/bin:/bin", "PATH_PROVA": f"{T}/bin:/usr/bin:/bin", "RADICE": T, "RIAVVIA": f"touch {W}/riavviato", "ATTESA": "1", **k}); return r.returncode, (r.stdout+r.stderr).strip()
def sis(*a, **k): return sh(T+"/bin/sistema", *a, **k)
def avvio(base=None, nuc="k1", ver="1.6", **k):          # spento e riacceso: la RAM si svuota, resta la memoria interna
    shutil.rmtree(T, ignore_errors=True); b = dict(base or BASE)
    for d in ("bin", "tmp", "app", "documenti"): os.makedirs(f"{T}/{d}")
    shutil.copy(BB, T+"/bin/busybox"); metti(T+"/bin/memo", memo()); metti(T+"/bin/memoria", MEMORIA); metti(T+"/bin/sistema", open(BIN+"sistema", "rb").read())
    for f, d in b.items(): metti(T+"/"+f, d, 0o644 if f.startswith("etc/") else 0o755)
    metti(T+"/etc/base", elenco(ver, b, nuc), 0o644); os.path.exists(W+"/riavviato") and os.remove(W+"/riavviato")
    sh(T+"/bin/memo", "carica"); return sis("avvio", **k)
def rd(p): return open(T+"/"+p, "rb").read() if os.path.isfile(T+"/"+p) else None
def ver(): return rd("bin/ipadui").decode()
def stato(): return (rd("tmp/sistema.stato") or b"").decode().strip()
def pacchetto(v, f, nuc="k1", strano=None, el=None):
    p = f"{W}/s-{v.replace('/', '_')}.tgz"; b = io.BytesIO()
    with gzip.GzipFile("", "wb", 9, b, mtime=0) as z, tarfile.open(fileobj=z, mode="w") as t:
        for k, d in [("elenco", el or elenco(v, f, nuc))]+[("f/"+k, d) for k, d in f.items()]: e = tarfile.TarInfo(k); e.size = len(d); e.mode = 0o600; t.addfile(e, io.BytesIO(d))
        if strano: t.addfile(strano)
    open(p, "wb").write(b.getvalue()); return p
GROSSO = os.urandom(300000); V17 = {**BASE, "bin/ipadui": b"ui 1.7", "etc/versione": b"1.7\n", "lib/nuovo/grosso": GROSSO}; del V17["bin/vecchio"]; V18 = {**V17, "bin/ipadui": b"ui 1.8", "etc/versione": b"1.8\n"}
def aspetta(f, s=4):
    t = time.time()+s
    while time.time() < t and not f(): time.sleep(.05)
    return f()
RIAV = lambda: os.path.exists(W+"/riavviato")
r = avvio(); ok(r[0] == 0 and ver() == "ui 1.6" and not os.path.exists(T+"/app/.sistema"), "senza aggiornamenti l'avvio non cambia niente", r)
# installa, prova, conferma
r = sis("installa", pacchetto("1.7", V17)); ok(r == (0, "1.7"), "si installa", r); ok(ver() == "ui 1.6" and stato() == "- 1.7 nuovo" and rd("tmp/sistema.riavvia") is not None, "e vale dal prossimo avvio", stato())
f = sorted(os.path.relpath(os.path.join(a, x), T+"/app/.sistema/1.7") for a, _, xx in os.walk(T+"/app/.sistema/1.7") for x in xx); ok(f == ["base", "f/bin/ipadui", "f/etc/versione", "f/lib/nuovo/grosso", "togli"], "si tiene solo quello che cambia", f); ok(os.listdir(T+"/app/.sistema") == ["1.7"] and not {".sis", ".uso"} & set(os.listdir(T+"/app")), "senza avanzi", os.listdir(T+"/app"))
r = avvio(ATTESA="3"); ok(ver() == "ui 1.7" and rd("etc/versione") == b"1.7\n" and rd("lib/nuovo/grosso") == GROSSO and rd("bin/vecchio") is None, "al riavvio c'e' la nuova: file cambiati, aggiunti e tolti", (r, ver())); ok(stato() == "- 1.7 prova", "in prova", stato())
ok(os.stat(T+"/bin/ipadui").st_ino == os.stat(T+"/app/.sistema/1.7/f/bin/ipadui").st_ino and os.access(T+"/bin/ipadui", os.X_OK) and os.stat(T+"/etc/versione").st_mode & 0o777 == 0o644, "in RAM non pesa due volte, coi permessi giusti")
ok(os.path.exists(T+"/.base/busybox"), "un busybox della base da parte"); r = sis("conferma"); ok(r[0] == 0 and stato() == "1.7 - ok", "confermata", (r, stato())); time.sleep(3.2); ok(not RIAV(), "niente riavvio")
avvio(); ok(ver() == "ui 1.7" and stato() == "1.7 - ok", "e resta", (ver(), stato())); time.sleep(1.3); ok(not RIAV(), "senza altre prove"); ok(sis("installa", pacchetto("1.7", V17)) == (1, "C'è già"), "la stessa non si rimette")
# una versione che non parte: torna quella di prima
r = sis("installa", pacchetto("1.8", V18)); ok(r[0] == 0 and sorted(os.listdir(T+"/app/.sistema")) == ["1.7", "1.8"], "quella di prima resta", r); ok(os.stat(T+"/app/.sistema/1.7/f/lib/nuovo/grosso").st_ino == os.stat(T+"/app/.sistema/1.8/f/lib/nuovo/grosso").st_ino, "i file uguali si tengono una volta sola")
avvio(); ok(ver() == "ui 1.8", "la 1.8 in prova", ver()); ok(aspetta(RIAV), "senza conferma si riavvia da solo"); avvio(); ok(ver() == "ui 1.7" and stato() == "1.7 1.8 guasto" and rd("tmp/sistema.guasta") == b"1.8\n", "e torna la 1.7", (ver(), stato())); time.sleep(1.3); ok(not RIAV(), "che non e' in prova"); sh(T+"/bin/memo", "salva")
avvio(); ok(ver() == "ui 1.7" and rd("tmp/sistema.guasta") is None, "si dice una volta sola", (ver(), stato())); r = sis("installa", pacchetto("1.8", V18)); ok(r[0] == 0 and stato() == "1.7 1.8 nuovo", "si puo' riprovare", (r, stato()))
avvio(ATTESA="9"); avvio(ATTESA="9"); ok(ver() == "ui 1.7", "bloccata e riavviata a mano: torna la 1.7", ver())
sis("installa", pacchetto("1.8", {**V18, "browser/nsfb": b"\x7fELF rotto"})); avvio(ATTESA="2"); r = sis("conferma"); ok(r[0] == 1 and stato() == "1.7 1.8 prova", "senza Internet che parte non si conferma", (r, stato())); ok(aspetta(RIAV), "e si torna indietro"); avvio(); ok(ver() == "ui 1.7", "alla 1.7", ver())
sis("installa", pacchetto("1.8", V18)); avvio(ATTESA="9"); sis("conferma"); avvio(); ok(ver() == "ui 1.8" and os.listdir(T+"/app/.sistema") == ["1.8"], "confermata la 1.8, la 1.7 si toglie", (ver(), stato()))
# togliere
r = sis("togli"); ok(r[0] == 0 and ver() == "ui 1.8" and rd("tmp/sistema.riavvia") is not None, "togli: vale dal prossimo avvio", r); avvio(); ok(ver() == "ui 1.6" and rd("bin/vecchio") == b"via" and stato() == "- - ok", "si torna alla base", (ver(), stato()))
sis("installa", pacchetto("1.7", V17)); sis("togli"); ok(rd("tmp/sistema.riavvia") is None, "tolta prima di riavviare: non serve piu'"); avvio(); ok(ver() == "ui 1.6", "e resta la base")
# pacchetti che non vanno bene
def rifiuta(p, m, t): r = sis("installa", p); ok(r == (1, m) and not os.path.exists(T+"/app/.sistema") and not {".sis", ".uso"} & set(os.listdir(T+"/app")) and rd("tmp/sistema.riavvia") is None, t, (r, os.listdir(T+"/app")))
R = "Il pacchetto è rovinato"; rifiuta(pacchetto("1.9", V17, nuc="k2"), "Questa versione cambia anche il kernel: si installa dal PC", "un altro kernel"); rifiuta(W+"/manca", "Il pacchetto non c'è", "manca"); rifiuta(BIN+"sistema", R, "non e' un pacchetto")
rifiuta(pacchetto("1.9", V17, el=elenco("1.9", {**V17, "bin/ipadui": b"altro"})), R, "un file diverso dall'elenco"); rifiuta(pacchetto("1.9", {k: v for k, v in V17.items() if k != "bin/ipadui"}, el=elenco("1.9", V17)), R, "un file che manca"); rifiuta(pacchetto("1.9", {**V17, "etc/di-piu": b"x"}, el=elenco("1.9", V17)), R, "un file in piu'")
rifiuta(pacchetto("1.9", {**V17, "../../fuori": b"x"}), R, "si esce dalla cartella"); ok(not os.path.exists(T+"/fuori") and not os.path.exists(T+"/app/fuori"), "niente fuori"); e = tarfile.TarInfo("f/x"); e.type = tarfile.SYMTYPE; e.linkname = "/bin/sh"; rifiuta(pacchetto("1.9", V17, strano=e), R, "niente collegamenti")
mezzo = open(pacchetto("1.9", V17), "rb").read(); open(W+"/mezzo", "wb").write(mezzo[:len(mezzo)//2]); rifiuta(W+"/mezzo", R, "a meta'"); rifiuta(pacchetto("../1", V17), R, "una versione strana")
# posto finito
sis("installa", pacchetto("1.7", V17)); avvio(ATTESA="9"); sis("conferma"); D18 = {**V18, "lib/nuovo/grosso": GROSSO[::-1]}
open(W+"/capienza", "w").write("450000"); avvio(); r = sis("installa", pacchetto("1.8", D18)); ok(r == (0, "1.8") and os.listdir(T+"/app/.sistema") == ["1.8"] and stato() == "- 1.8 nuovo", "due non ci stanno: resta la nuova", (r, stato())); avvio(); aspetta(RIAV); avvio(); ok(ver() == "ui 1.6", "se non va si torna alla base", ver())
open(W+"/capienza", "w").write("30171136"); sis("installa", pacchetto("1.7", V17)); avvio(ATTESA="9"); sis("conferma"); open(W+"/capienza", "w").write("450000"); avvio(); r = sis("installa", pacchetto("1.8", {**D18, "bin/altro": os.urandom(300000)})); ok(r[0] == 1 and "non c'è posto" in r[1] and stato() == "1.7 - ok" and os.listdir(T+"/app/.sistema") == ["1.7"], "nemmeno da sola: non si installa e resta la 1.7", (r, stato(), os.listdir(T+"/app/.sistema"))); avvio(); ok(ver() == "ui 1.7", "anche dopo un riavvio", ver()); os.remove(W+"/capienza")
# la memoria interna non si scrive: niente prova
sis("installa", pacchetto("1.8", V18)); open(W+"/rotta", "w").close(); avvio(); ok(ver() == "ui 1.7" and stato() == "1.7 1.8 nuovo", "se non si puo' scrivere che e' una prova, non si prova", (ver(), stato())); os.remove(W+"/rotta"); avvio(ATTESA="9"); ok(ver() == "ui 1.8", "la volta dopo si'"); sis("conferma")
# le scelte perse, la base cambiata dal PC, /init che non aspetta piu'
os.remove(NAND+"/doc"); avvio(ATTESA="9"); ok(ver() == "ui 1.8" and stato() == "- 1.8 prova", "perse le scelte si riprova", (ver(), stato())); sis("conferma")
avvio(base={**BASE, "bin/ipadui": b"ui 2.0", "etc/versione": b"2.0\n"}, ver="2.0"); ok(ver() == "ui 2.0" and os.listdir(T+"/app/.sistema") == [], "una base nuova dal PC vince", (ver(), stato())); sh(T+"/bin/memo", "salva"); avvio(); ok(ver() == "ui 1.6", "e la vecchia non torna", ver())
sis("installa", pacchetto("1.7", V17)); os.makedirs(T+"/tmp/sistema.turno", exist_ok=True); r = sis("avvio"); ok(r[0] == 1 and ver() == "ui 1.6", "troppo tardi: non tocca niente", r)
i = open(QUI+"/../init.sh").read(); a = open(QUI+"/../rootfs-overlay/etc/avvio").read(); ok(i.index("memo carica") < i.index("sistema avvio") < i.index("sh /etc/avvio") and "ui-run" not in i and "/bin/ui-run" in a and "memo guardia" in a, "init: prima i documenti, poi l'aggiornamento, poi il resto")
for f in ("init.sh", "rootfs-overlay/etc/avvio", "rootfs-overlay/bin/sistema"): r = subprocess.run([BB, "sh", "-n", QUI+"/../"+f], capture_output=True, text=True); ok(r.returncode == 0, f, r.stderr)
time.sleep(1); shutil.rmtree(W, ignore_errors=True); print(f"sistema: {n} prove, {bad} errori"); sys.exit(bad > 0)
