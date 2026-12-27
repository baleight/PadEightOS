#!/usr/bin/env python3
"""Prova nand/archivio.c sul PC (compilato con -DARCHIVIO_TEST): un file al posto della partizione Linux, il socket
del protocollo NBD in mano al test. Uso: test_archivio.py <archivio.host> <cartella>"""
import errno, os, random, socket, struct, subprocess, sys, time
EXE, D = map(os.path.abspath, sys.argv[1:3]); ZONA = 256 << 20; STATO = "/tmp/archivio.stato"
os.makedirs(D+"/dentro/film", exist_ok=True)
open(D+"/dentro/leggimi.txt", "w").write("prova\n"); open(D+"/dentro/film/dati.bin", "wb").write(os.urandom(300000))
IMG = D+"/img.ext4"; PART = D+"/partizione"
subprocess.run(["mke2fs", "-q", "-F", "-t", "ext4", "-b", "4096", "-O", "^has_journal", "-d", D+"/dentro", IMG, "4M"], check=True)
img = open(IMG, "rb").read()
bad = 0
def check(name, ok, extra=""):
    global bad; bad += not ok; print("OK  " if ok else "ERR ", name, extra if not ok else "", flush=True)
def partizione(contenuto, lunga=ZONA + (8 << 20)):
    with open(PART, "wb") as f: f.seek(ZONA); f.write(contenuto); f.truncate(lunga)
def avvia():
    if os.path.exists(STATO): os.remove(STATO)
    a, b = socket.socketpair(); b.settimeout(10)
    p = subprocess.Popen([EXE, str(a.fileno())], pass_fds=[a.fileno()], env={"ARCHIVIO_FILE": PART}); a.close()
    return p, b
def esito():
    e = time.time()+5
    while time.time() < e:
        if os.path.exists(STATO): return open(STATO).read().strip()
        time.sleep(.02)
def ricevi(s, n):
    b = b""
    while len(b) < n:
        d = s.recv(n-len(b))
        if not d: break
        b += d
    return b
def chiedi(s, tipo, da=0, n=0, dati=b""):
    h = os.urandom(8); s.sendall(struct.pack(">II8sQI", 0x25609513, tipo, h, da, n)+dati)
    magia, err, h2 = struct.unpack(">II8s", ricevi(s, 16))
    assert magia == 0x67446698 and h2 == h, (hex(magia), h, h2)
    return err, ricevi(s, n) if tipo == 0 and not err else b""

partizione(img); p, s = avvia()
check("trova l'immagine e ne dice la misura", esito() == f"ok {len(img)}", esito())
check("legge l'inizio", chiedi(s, 0, 0, 4096) == (0, img[:4096]))
check("legge in mezzo, non allineato", chiedi(s, 0, 12345, 70000) == (0, img[12345:82345]))
check("legge tutto in una volta", chiedi(s, 0, 0, len(img)) == (0, img))
check("legge l'ultimo blocco", chiedi(s, 0, len(img)-4096, 4096) == (0, img[-4096:]))
check("oltre la fine: errore", chiedi(s, 0, len(img)-4096, 8192)[0] == errno.EIO)
check("molto oltre: errore", chiedi(s, 0, 1 << 62, 4096)[0] == errno.EIO)
check("scrittura rifiutata (e i dati consumati)", chiedi(s, 1, 0, 8192, b"x"*8192)[0] == errno.EPERM)
check("poi risponde ancora", chiedi(s, 0, 1024, 100) == (0, img[1024:1124]))
check("flush accettato", chiedi(s, 3)[0] == 0)
s.sendall(struct.pack(">II8sQI", 0x25609513, 2, b"12345678", 0, 0)); p.wait(5); check("disconnessione: esce", p.returncode == 0, p.returncode)
# senza immagine, o con un'immagine a meta'
for nome, c, lunga in (("zona vuota", b"", ZONA + (8 << 20)), ("superblocco non ancora scritto", bytes(1 << 20)+img[1 << 20:], ZONA + (8 << 20)),
                       ("immagine piu' grande della partizione", img, ZONA + (1 << 20))):
    partizione(c, lunga); p, s = avvia(); r = esito(); p.wait(5); check(f"{nome}: niente archivio", r == "no" and p.returncode == 0, (r, p.returncode)); s.close()
partizione(img); p, s = avvia(); random.seed(1); ok = True
for _ in range(800): da = random.randrange(len(img)-1); n = random.randrange(1, min(len(img)-da, 600000)+1); ok &= chiedi(s, 0, da, n) == (0, img[da:da+n])
check("800 letture a caso", ok); p.terminate(); p.wait(5); check("si ferma", p.returncode == -15, p.returncode)
sys.exit(bad != 0)
