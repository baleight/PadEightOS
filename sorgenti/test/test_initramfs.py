#!/usr/bin/env python3
"""test_initramfs.py - l'initramfs si rilegge uguale, i programmi mancanti tornano da un Linux gia' pronto, i file di Apple non ci entrano."""
import hashlib, lzma, os, shutil, subprocess, sys, tarfile, tempfile
QUI = os.path.dirname(os.path.abspath(__file__)); S = os.path.dirname(QUI); sys.path.insert(0, S)
import initramfs
W = tempfile.mkdtemp(); SOPRA = os.path.join(W, "sopra"); male = 0
def check(t, ok, extra=""):
    global male; print(("PASS" if ok else "FAIL"), t, "" if ok else extra); male += not ok
def lancia(*a): return subprocess.run([sys.executable, "-I", os.path.join(S, "initramfs.py"), *a], env=dict(os.environ, SOPRA=SOPRA), capture_output=True, text=True)
try:
    for i, f in enumerate(initramfs.COMPILATI + ["etc/prova.txt", "bin/wifi"]):
        v = os.path.join(SOPRA, f); os.makedirs(os.path.dirname(v), exist_ok=True); open(v, "wb").write(f.encode() * (i % 5)); os.chmod(v, 0o755 if f.startswith("bin/") else 0o644)
    x = os.path.join(W, "x.cpio.xz"); p = lancia("fai", x); check("si crea", p.returncode == 0, p.stderr)
    v = {n: (m, d) for n, m, d in initramfs.leggi(lzma.open(x).read())}
    check("init, nodi e collegamenti", v["init"][1] == open(os.path.join(S, "init.sh"), "rb").read() and v["dev/console"][0] == 0o20600 and v["bin/sh"] == (0o120777, b"busybox"))
    check("contenuti e permessi", v["bin/wifi"] == (0o100755, b"bin/wifi" * ((len(initramfs.COMPILATI) + 1) % 5)) and v["etc/prova.txt"][0] == 0o100644)
    nomi = list(v); check("ogni cartella prima di cio' che contiene", all(os.path.dirname(n) in ("", ".") or nomi.index(os.path.dirname(n)) < i for i, n in enumerate(nomi)))
    with subprocess.Popen(["cpio", "-it", "--quiet"], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=False) as c: fuori = c.communicate(lzma.open(x).read())[0].decode().split("\n")
    check("cpio lo legge", fuori[:-1] == nomi, fuori[:5])
    b = v["etc/base"][1].decode().splitlines(); check("etc/base: versione, nucleo e ogni file", b[0].startswith("versione ") and b[1].startswith("nucleo ") and len(b) == len(initramfs.COMPILATI) + 4 and "%s 755 bin/wifi" % hashlib.md5(v["bin/wifi"][1]).hexdigest() in b, b[:4])
    g = [os.path.join(W, n) for n in "ab"]; r = [lancia("pacchetto", x, y) for y in g]; check("il pacchetto e' sempre uguale", not r[0].returncode and open(g[0], "rb").read() == open(g[1], "rb").read(), r[0].stderr)
    t = tarfile.open(g[0]); check("elenco e file, senza /init", t.getnames()[0] == "elenco" and t.extractfile("elenco").read() == v["etc/base"][1] and t.extractfile("f/bin/wifi").read() == v["bin/wifi"][1] and len(t.getnames()) == len(b) - 1 and "f/init" not in t.getnames())
    os.remove(os.path.join(SOPRA, "bin/ipadui")); os.remove(os.path.join(SOPRA, "lib/wifi/brcmutil.ko"))
    p = lancia("fai", x + "2"); check("si ferma se manca un programma", p.returncode and "bin/ipadui" in p.stderr, p.stderr)
    p = lancia("prendi", x); e = os.stat(os.path.join(SOPRA, "bin/ipadui"))
    check("i programmi mancanti tornano", p.returncode == 0 and e.st_mode & 0o777 == 0o755 and open(os.path.join(SOPRA, "bin/ipadui"), "rb").read() == v["bin/ipadui"][1], p.stderr)
    check("e sono vecchi come il loro Linux", abs(e.st_mtime - os.stat(x).st_mtime - 60) < 2)
    open(os.path.join(SOPRA, "zephyr2.bin"), "w").write("x"); p = lancia("fai", x + "3"); check("niente file di Apple", p.returncode and "Apple" in p.stderr, p.stderr)
finally: shutil.rmtree(W)
print("tutto a posto" if not male else "%d ERRORI" % male); sys.exit(bool(male))
