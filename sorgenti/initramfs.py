#!/usr/bin/env python3
"""initramfs.py - l'initramfs dell'iPad: un archivio cpio (newc) con init.sh, rootfs-overlay e i collegamenti di busybox.

    initramfs.py fai USCITA.cpio.xz        lo crea; si ferma se manca un programma o se dentro c'e' un file di Apple
    initramfs.py pacchetto INITRAMFS.cpio.xz USCITA   il pacchetto con cui un iPad si aggiorna da Internet a quel Linux (bin/sistema)
    initramfs.py prendi INITRAMFS.cpio.xz  mette in rootfs-overlay i programmi che mancano, da un Linux gia' pronto
    initramfs.py elenco                    i file di rootfs-overlay che si compilano o si scaricano, e che git non tiene"""
import gzip, hashlib, io, lzma, os, re, sys, tarfile
QUI = os.path.dirname(os.path.abspath(__file__)); SOPRA = os.environ.get("SOPRA") or os.path.join(QUI, "rootfs-overlay")
COMPILATI = ["bin/" + n for n in "archivio busybox fbdesk fbshot ipadui memoria mtprobe suono touchd wpa_cli wpa_supplicant".split()] + \
    ["lib/wifi/%s.ko" % n for n in ("brcmfmac", "brcmfmac-wcc", "brcmutil")] + ["browser/nsfb"] + \
    ["browser/res/" + n + ".ttf" for n in "monospace monospace_bold sans_serif sans_serif_bold sans_serif_italic sans_serif_italic_bold serif serif_bold".split()] + \
    ["gleam/" + n for n in "sfondo icone.raw logo.raw aurora.jpg chiaro.jpg patagonia.jpg scuro.jpg".split()] + \
    ["browser/res/ca-bundle", "lib/firmware/regulatory.db", "lib/firmware/regulatory.db.p7s"]
APPLE = ("zephyr2.bin", "brcmfmac4329", "duo.bin", "duo.txt", "mtprops", "iBSS", "iBEC", "iBoot", "LLB")    # quelli li mette l'installatore
CARTELLE = "bin dev etc mnt proc root sbin sys tmp".split()
APPLET = "cat cp dmesg echo free ifconfig insmod ip less ls lsmod mdev mkdir mount mv ping poweroff ps reboot rm sh top udhcpc umount uname vi".split()
NODI = [("console", 5, 1, 0o600), ("null", 1, 3, 0o666), ("zero", 1, 5, 0o666), ("tty", 5, 0, 0o666), ("tty0", 4, 0, 0o666)]
# il filtro ARM e 16 MB di dizionario: quello che accetta il kernel, e il payload sta negli 8 MB che iBEC sa caricare
XZ = [{"id": lzma.FILTER_ARM}, {"id": lzma.FILTER_LZMA2, "preset": 9 | lzma.PRESET_EXTREME, "dict_size": 16 << 20, "lc": 2, "lp": 2}]


def leggi(dati):
    """[(nome, modo, contenuto)] di un archivio newc"""
    fuori, p = [], 0
    while True:
        if dati[p:p + 6] != b"070701": sys.exit("non e' un archivio cpio newc")
        n, lungo, nome = [int(dati[p + a:p + a + 8], 16) for a in (14, 54, 94)]
        chi = dati[p + 110:p + 110 + nome - 1].decode(); q = (p + 110 + nome + 3) & ~3
        if chi == "TRAILER!!!": return fuori
        fuori.append((chi, n, dati[q:q + lungo])); p = (q + lungo + 3) & ~3


def archivio():
    voci, viste = bytearray(), {}
    def voce(nome, modo, dati=b"", link=1, dev=(0, 0)):
        if nome in viste: sys.exit("initramfs: %s c'e' due volte" % nome)
        viste[nome] = 1; n = nome.encode() + b"\0"
        voci.extend(b"070701" + b"".join(b"%08X" % x for x in (len(viste), modo, 0, 0, link, 0, len(dati), 0, 0, *dev, len(n), 0)) + n)
        voci.extend(bytes(-len(voci) % 4)); voci.extend(dati); voci.extend(bytes(-len(voci) % 4))
    def cartella(nome):
        if nome and nome not in viste: cartella(os.path.dirname(nome)); voce(nome, 0o40755, link=2)      # il kernel non crea da solo quelle che mancano
    voce(".", 0o40755, link=2)
    for c in CARTELLE: cartella(c)
    voce("init", 0o100755, open(os.path.join(QUI, "init.sh"), "rb").read()); base = []
    for n, a, b, m in NODI: voce("dev/" + n, 0o20000 | m, dev=(a, b))
    file = sorted(os.path.relpath(os.path.join(r, f), SOPRA) for r, _, ff in os.walk(SOPRA) for f in ff)
    for f in file:
        if any(a.lower() in f.lower() for a in APPLE): sys.exit("ERRORE: rootfs-overlay/%s e' di Apple: qui non ci va, lo aggiunge ./installa" % f)
        if f in ("etc/base", "etc/nucleo"): continue
        vero = os.path.join(SOPRA, f); cartella(os.path.dirname(f)); m = 0o755 if os.stat(vero).st_mode & 0o111 else 0o644
        d = open(vero, "rb").read(); voce(f, 0o100000 | m, d); base.append("%s %o %s\n" % (hashlib.md5(d).hexdigest(), m, f))
        if not re.fullmatch(r"[A-Za-z0-9_][A-Za-z0-9._/-]*", f): sys.exit("ERRORE: bin/sistema non accetta il nome " + f)
    voce("etc/base", 0o100644, ("versione %s\nnucleo %s\n" % (testo("etc/versione"), testo("etc/nucleo")) + "".join(base)).encode())      # che cosa c'e' in questo Linux: bin/sistema
    for a in APPLET: voce("bin/" + a, 0o120777, b"busybox")
    voce("sbin/init", 0o120777, b"../bin/busybox")
    n = b"TRAILER!!!\0"; voci.extend(b"070701" + b"".join(b"%08X" % x for x in (0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, len(n), 0)) + n); voci.extend(bytes(-len(voci) % 4))
    return bytes(voci), len(viste)


def testo(f):
    try: return open(os.path.join(SOPRA, f)).read().strip() or "-"
    except OSError: return "-"


def pacchetto(dove):
    """(versione, nucleo, byte): "elenco", che e' il suo /etc/base, e i file in f/. Lo stesso Linux da' sempre gli stessi byte."""
    v = {n: (m, d) for n, m, d in leggi(lzma.open(dove).read())}
    if "etc/base" not in v: sys.exit("%s: e' di prima degli aggiornamenti da Internet" % dove)
    elenco = v["etc/base"][1]; r = elenco.decode().splitlines(); testa = dict(x.split(" ", 1) for x in r[:2]); b = io.BytesIO()
    with gzip.GzipFile("", "wb", 9, b, mtime=0) as z, tarfile.open(fileobj=z, mode="w", format=tarfile.USTAR_FORMAT) as t:
        for n, d, m in [("elenco", elenco, 0o644)] + [("f/" + f, v[f][1], int(m, 8)) for _, m, f in (x.split(" ") for x in r[2:])]:
            if any(a.lower() in n.lower() for a in APPLE): sys.exit("ERRORE: %s e' di Apple" % n)
            e = tarfile.TarInfo(n); e.size = len(d); e.mode = m; t.addfile(e, io.BytesIO(d))
    return testa["versione"], testa["nucleo"], b.getvalue()


def mancano(): return [f for f in COMPILATI if not os.path.isfile(os.path.join(SOPRA, f))]


if __name__ == "__main__":
    cosa, dove = (sys.argv[1:] + ["", ""])[:2]
    if cosa == "elenco": print("\n".join(COMPILATI))
    elif cosa == "prendi" and dove:
        serve = mancano(); dati = {n: (m, d) for n, m, d in leggi(lzma.open(dove).read())} if serve else {}
        for f in serve:
            if f not in dati: sys.exit("ERRORE: rootfs-overlay/%s manca, e non c'e' nemmeno in %s" % (f, dove))
            v = os.path.join(SOPRA, f); os.makedirs(os.path.dirname(v), exist_ok=True)
            with open(v, "wb") as o: o.write(dati[f][1])
            os.chmod(v, dati[f][0] & 0o777); t = os.stat(dove).st_mtime + 60; os.utime(v, (t, t))     # vecchi come il loro Linux: vedi `fresco`
        if serve: print("presi da %s: %s" % (dove, " ".join(serve)))
    elif cosa == "fai" and dove:
        if mancano(): sys.exit("ERRORE: in rootfs-overlay mancano " + " ".join(mancano()))
        cpio, n = archivio(); xz = lzma.compress(cpio, format=lzma.FORMAT_XZ, check=lzma.CHECK_CRC32, filters=XZ)
        with open(dove, "wb") as o: o.write(xz)
        print("initramfs: %d voci, %d byte, compressi %d" % (n, len(cpio), len(xz)))
    elif cosa == "pacchetto" and len(sys.argv) == 4:
        v, n, b = pacchetto(dove); open(sys.argv[3], "wb").write(b); print("Linux %s, nucleo %s: %d byte" % (v, n, len(b)))
    else: sys.exit(__doc__)
