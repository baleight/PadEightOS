#!/usr/bin/env python3
"""archivio.py - i file grandi dell'iPad: mette una cartella del PC nella partizione Linux, oltre i primi 256 MB.

    python3 -I archivio.py CARTELLA     l'archivio diventa il contenuto di CARTELLA (quello di prima si perde)
    python3 -I archivio.py --vuota      toglie l'archivio
    python3 -I archivio.py --immagine FILE CARTELLA    prepara solo l'immagine, senza toccare l'iPad

Sul PC si convertono, per l'iPad:
  video (mp4, mkv, webm, mov, avi...) -> .ipv, che si apre da File > Archivio senza PC: 640x360 a 20 fotogrammi al
      secondo (sul filmato di prova 1,3 GB l'ora); con --alta 1024x576, circa il doppio
  audio (flac, m4a, ogg, opus, aac...) -> .mp3, per l'app Musica (mp3 e wav restano come sono)
  foto -> .jpg se l'iPad non le apre (heic, webp, avif, tiff, bmp) o se sono piu' grandi di quello che fa vedere, 6 megapixel (serve ImageMagick)
  epub e txt della cartella Libri -> per l'app Libri
Gli altri file restano uguali. I pdf li disegna l'iPad (indice, testo, collegamenti); con --pagine diventano immagini: serve solo per le
scansioni pesanti, lente da girare. Libri e pdf fuori dalla cartella Libri vengono spostati li'.

La scrittura la fa iOS (l'iPad si riavvia da solo, senza tasti, e torna in Linux): Linux legge e basta, da /archivio.
L'immagine di avvio (i primi 64 MB della partizione) non si tocca; l'archivio comincia a 256 MB."""
import argparse, concurrent.futures, hashlib, html.parser, itertools, json, os, posixpath, re, shutil, struct, subprocess, sys, time, unicodedata, urllib.parse, zipfile
from xml.etree import ElementTree
QUI = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(QUI, "avviatore", "host"))
MIB = 1 << 20
ZONA = 256                      # MiB dall'inizio della partizione: come ZONA in sorgenti/nand/archivio.c


VIDEO = (".mp4", ".mkv", ".webm", ".mov", ".avi", ".m4v", ".mpg", ".mpeg", ".ts", ".wmv", ".flv", ".ogv", ".3gp")
FOTO = (".heic", ".heif", ".avif", ".webp", ".tif", ".tiff", ".bmp")          # l'iPad apre solo jpg e png
AUDIO = (".flac", ".m4a", ".m4b", ".aac", ".ogg", ".oga", ".opus", ".wma", ".aif", ".aiff", ".ape", ".wv", ".mka", ".ac3")
# caratteri che i font dei libri sanno disegnare (desktop/genfont.c); gli altri si avvicinano a questi
CARATTERI = {*range(32, 127), *range(160, 256), 0x2013, 0x2014, 0x2018, 0x2019, 0x201C, 0x201D, 0x2022, 0x2026, 0x2039, 0x203A, 0x20AC, 0x0153, 0x0152, 0x201E}
SIMILI = {"\u2010": "-", "\u2011": "-", "\u2012": "-", "\u2212": "-", "\u2015": "\u2014", "\u201a": ",", "\u201f": "\u201d", "\u2032": "'", "\u2033": '"',
          "\u2044": "/", "\u0141": "L", "\u0142": "l", "\u0110": "D", "\u0111": "d", "\u00ad": "", "\u200b": "", "\u200c": "", "\u200d": "", "\ufeff": ""}
CACHE = os.path.join(os.environ.get("XDG_CACHE_HOME") or os.path.expanduser("~/.cache"), "ipad-archivio")
FPS = 20


def flussi(src):
    """(c'e' un video vero, c'e' l'audio)"""
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "stream=codec_type:stream_disposition=attached_pic", "-of", "json", src], capture_output=True)
    st = json.loads(r.stdout or b"{}").get("streams", [])
    return any(x.get("codec_type") == "video" and not x.get("disposition", {}).get("attached_pic") for x in st), any(x.get("codec_type") == "audio" for x in st)


def converti(src, dst, alta=False):
    """il video SRC nel formato del lettore dell'iPad (.ipv: vedi video/video.c in AppStorEight)"""
    lw, lh = (1024, 576) if alta else (640, 360)
    vf = ("scale='if(gt(sar,0),trunc(iw*sar/2)*2,iw)':ih,setsar=1,"
          f"scale='if(gte(iw,ih),{lw},324)':'if(gte(iw,ih),{lh},576)':force_original_aspect_ratio=decrease:force_divisible_by=2,fps={FPS}:start_time=0")
    audio = dst + ".audio"
    cmd = ["ffmpeg", "-nostdin", "-loglevel", "error", "-y", "-i", src, "-map", "0:v:0", "-vf", vf, "-c:v", "mjpeg", "-q:v", "5", "-pix_fmt", "yuvj420p", "-f", "mjpeg", "pipe:1"]
    if flussi(src)[1]:
        cmd += ["-map", "0:a:0", "-af", "aresample=async=1:first_pts=0", "-ac", "2", "-ar", "48000", "-c:a", "adpcm_ima_wav", "-block_size", "1024", "-f", "data", audio]
    pos = 40; indice = []
    p = subprocess.Popen(cmd, stdout=subprocess.PIPE)
    try:
        with open(dst + "~", "wb") as f:
            f.write(bytes(pos)); resto = b""
            while b := p.stdout.read(1 << 20):
                resto += b; i = 0
                while (e := resto.find(b"\xff\xd9", i)) >= 0:                 # fine di un JPEG
                    f.write(resto[i:e+2]); indice.append(pos); pos += e + 2 - i; i = e + 2
                resto = resto[i:]
            if p.wait() or not indice: sys.exit(f"ffmpeg non ha convertito {src}")
            indice.append(pos); f.write(struct.pack(f"<{len(indice)}Q", *indice)); da_audio = f.tell(); blocchi = 0
            if os.path.exists(audio):
                with open(audio, "rb") as a: shutil.copyfileobj(a, f)
                blocchi = os.path.getsize(audio) // 1024
            f.seek(0); f.write(struct.pack("<4sHHIIIIQQ", b"IPV1", lw, lh, FPS, len(indice) - 1, blocchi, 1024, pos, da_audio))
        os.replace(dst + "~", dst)
    finally:
        if p.poll() is None: p.kill()
        for x in (audio, dst + "~"):
            if os.path.exists(x): os.remove(x)


def pulisci(testo):
    """solo caratteri che il lettore sa disegnare"""
    fuori = []
    for c in unicodedata.normalize("NFC", testo):
        if c == "\n" or (ord(c) in CARATTERI and c not in SIMILI): fuori.append(c); continue
        if c in SIMILI: fuori.append(SIMILI[c]); continue
        if c.isspace(): fuori.append(" "); continue
        d = "".join(x for x in unicodedata.normalize("NFKD", c) if not unicodedata.combining(x))
        fuori.append(d if d and all(ord(x) in CARATTERI for x in d) else "" if unicodedata.category(c)[0] in "CM" else c)
    return "".join(fuori)


class Pagine(html.parser.HTMLParser):
    """da un capitolo XHTML: un capoverso per riga, "# " davanti ai titoli"""
    BLOCCHI = {"p", "div", "li", "br", "tr", "blockquote", "section", "article", "pre", "ul", "ol", "table", "hr", "figure", "figcaption", "dt", "dd", "h1", "h2", "h3", "h4", "h5", "h6", "body"}
    TITOLI = {"h1", "h2", "h3"}
    SALTA = {"script", "style", "head", "title"}

    def __init__(self, righe):
        super().__init__(convert_charrefs=True); self.righe = righe; self.pezzi = []; self.salta = 0; self.titolo = False

    def chiudi(self):
        t = " ".join("".join(self.pezzi).split()); self.pezzi = []
        if not t: return
        if self.titolo and self.righe and self.righe[-1].startswith("# "): self.righe[-1] += " - " + t      # titolo su due righe
        else: self.righe.append(("# " if self.titolo else "") + t)

    def handle_starttag(self, tag, attrs):
        if tag in self.SALTA: self.salta += 1
        elif tag in self.BLOCCHI: self.chiudi(); self.titolo = tag in self.TITOLI

    def handle_endtag(self, tag):
        if tag in self.SALTA: self.salta = max(0, self.salta - 1)
        elif tag in self.BLOCCHI: self.chiudi(); self.titolo = False

    def handle_data(self, d):
        if not self.salta: self.pezzi.append(d)


def epub_testo(src):
    righe = []
    with zipfile.ZipFile(src) as z:
        opf = ElementTree.fromstring(z.read("META-INF/container.xml")).find(".//{*}rootfile").get("full-path")
        radice = ElementTree.fromstring(z.read(opf)); dove = posixpath.dirname(opf)
        voci = {i.get("id"): i.get("href") for i in radice.iter() if i.tag.split("}")[-1] == "item"}
        for r in radice.iter():
            if r.tag.split("}")[-1] != "itemref" or r.get("idref") not in voci: continue
            nome = posixpath.normpath(posixpath.join(dove, urllib.parse.unquote(voci[r.get("idref")].split("#")[0])))
            p = Pagine(righe); p.feed(z.read(nome).decode("utf-8", "replace")); p.close(); p.chiudi()
    if not righe: raise ValueError("nessun testo (forse e' protetto da DRM)")
    return "\n".join(righe) + "\n"


def txt_testo(src):
    with open(src, "rb") as f: b = f.read()
    for enc in ("utf-8-sig", "cp1252", "latin-1"):
        try: t = b.decode(enc); break
        except UnicodeDecodeError: pass
    t = t.replace("\r\n", "\n").replace("\r", "\n"); righe = t.split("\n")
    piene = sorted(len(r.strip()) for r in righe if r.strip())
    a_capo = bool(piene) and piene[len(piene) * 9 // 10] <= 100 and (len(righe) - len(piene)) * 20 >= len(righe)     # righe spezzate: si riuniscono
    capi = [" ".join(x.split()) for x in (re.split(r"\n\s*\n", t) if a_capo else righe)]
    capi = ["# " + c if re.match(r"(?i)(capitolo|chapter|parte)\b.{0,60}$", c) else c for c in capi]
    return ("\n\n" if a_capo else "\n").join(capi) + "\n"


def pdf_pagine(src, dst):
    """una cartella di immagini, 0001.jpg 0002.jpg ..."""
    shutil.rmtree(dst + "~", True); os.makedirs(dst + "~")
    subprocess.run(["pdftoppm", "-jpeg", "-jpegopt", "quality=85", "-scale-to", "1800", src, os.path.join(dst + "~", "p")], check=True)
    pagine = sorted(os.listdir(dst + "~"), key=lambda n: int(re.sub(r"\D", "", n)))
    if not pagine: raise ValueError("nessuna pagina")
    for i, n in enumerate(pagine): os.rename(os.path.join(dst + "~", n), os.path.join(dst + "~", f"{i + 1:04}.jpg"))
    os.rename(dst + "~", dst)


def mp3(src, dst):
    subprocess.run(["ffmpeg", "-nostdin", "-loglevel", "error", "-y", "-i", src, "-vn", "-map", "0:a:0", "-c:a", "libmp3lame", "-q:a", "2", "-f", "mp3", dst + "~"], check=True)
    os.replace(dst + "~", dst)


def misura(p):
    """larghezza e altezza di un jpg o di un png, lette dall'inizio del file; (0, 0) = non si capisce"""
    with open(p, "rb") as f:
        b = f.read(24)
        if b[:4] == b"\x89PNG" and len(b) == 24: return struct.unpack(">II", b[16:24])
        if b[:2] != b"\xff\xd8": return 0, 0
        f.seek(2)
        while True:
            b = f.read(4)
            if len(b) < 4 or b[0] != 0xff: return 0, 0
            if 0xc0 <= b[1] <= 0xcf and b[1] not in (0xc4, 0xc8, 0xcc):
                b = f.read(5); return (struct.unpack(">HH", b[1:5])[::-1] if len(b) == 5 else (0, 0))
            f.seek(struct.unpack(">H", b[2:4])[0] - 2, 1)


def foto(src, dst):
    """un jpg diritto, al massimo 2560 pixel per lato: di piu' l'iPad non ne fa vedere"""
    m = shutil.which("magick") or shutil.which("convert")
    if not m: raise ValueError("serve ImageMagick")
    piatta = [] if src.lower().endswith((".jpg", ".jpeg")) else ["-background", "white", "-flatten"]
    subprocess.run([m, "-limit", "thread", "1", src + "[0]", "-auto-orient", *piatta, "-filter", "Triangle", "-resize", "2560x2560>", "-quality", "86", "jpg:" + dst + "~"], check=True, capture_output=True)
    os.replace(dst + "~", dst)


def scrivi_testo(testo, dst):
    with open(dst + "~", "w", encoding="utf-8") as f: f.write(pulisci(testo))
    os.replace(dst + "~", dst)


def tipo(p, rel, pagine):
    """come va convertito il file p (rel: la sua cartella nell'archivio): estensione del risultato, o None"""
    e = os.path.splitext(p)[1].lower()
    if e in VIDEO or e in AUDIO:
        video, audio = flussi(p)
        return ".ipv" if video and e in VIDEO else ".mp3" if audio else None
    if e in FOTO: return ".jpg"
    if e in (".jpg", ".jpeg", ".png"): w, h = misura(p); return ".jpg" if w * h > 6000000 else None
    if e == ".epub": return ".txt"
    if e == ".pdf": return ".pagine" if pagine else ".pdf"
    if e == ".txt" and "libri" in rel.lower().split(os.sep): return ".txt"
    return None


def nome_fatto(p, t, alta):
    """come si chiama fra le conversioni gia' fatte: cambia se cambia il file"""
    st = os.stat(p)
    return hashlib.sha1(f"{os.path.abspath(p)} {st.st_size} {st.st_mtime_ns} {alta if t == '.ipv' else ''} {FPS} {t}".encode()).hexdigest()[:16] + t


def tante_foto(cartella, conv):
    """le foto si convertono prima, tutte insieme: sono tante e piccole. Quelle che non vengono le segnala poi prepara()"""
    da_fare = []
    for radice, _, files in os.walk(cartella):
        for n in files:
            p = os.path.join(radice, n)
            if os.path.islink(p) or tipo(p, "", False) != ".jpg": continue
            f = os.path.join(conv, nome_fatto(p, ".jpg", False))
            if not os.path.exists(f): da_fare.append((p, f))
    if len(da_fare) < 3: return
    def una(x):
        try: foto(*x)
        except (OSError, ValueError, subprocess.CalledProcessError): pass
    print(f"  converto {len(da_fare)} foto...", flush=True)
    with concurrent.futures.ThreadPoolExecutor(os.cpu_count() or 4) as pool:
        for i, _ in enumerate(pool.map(una, da_fare), 1):
            if i % 200 == 0: print(f"    {i} di {len(da_fare)}", flush=True)


def collega(da, a):
    try: os.link(da, a, follow_symlinks=False)
    except OSError: shutil.copy2(da, a, follow_symlinks=False)


def prepara(cartella, alta, pagine=False):
    """CARTELLA, oppure una sua copia (a collegamenti) in cui video, musica, foto e libri sono convertiti"""
    da_fare = VIDEO + AUDIO + FOTO + (".epub", ".pdf", ".txt", ".jpg", ".jpeg", ".png")
    if not any(n.lower().endswith(da_fare) for _, _, files in os.walk(cartella) for n in files): return cartella
    albero = os.path.join(CACHE, "albero"); conv = os.path.join(CACHE, "video")
    shutil.rmtree(albero, True); os.makedirs(albero); os.makedirs(conv, exist_ok=True)
    usati = set(); tante_foto(cartella, conv)
    for radice, cartelle, files in os.walk(cartella):
        rel = os.path.normpath(os.path.relpath(radice, cartella))
        d = os.path.normpath(os.path.join(albero, rel)); os.makedirs(d, exist_ok=True)
        for n in cartelle:
            p = os.path.join(radice, n)
            if os.path.islink(p): os.symlink(os.readlink(p), os.path.join(d, n))
        for n in sorted(files):
            p = os.path.join(radice, n)
            t = None if os.path.islink(p) else tipo(p, rel, pagine)
            if not t:
                collega(p, os.path.join(d, n)); continue
            chiave = nome_fatto(p, t, alta)
            fatto = p if t == ".pdf" else os.path.join(conv, chiave)
            if not os.path.exists(fatto):
                print(f"  converto {os.path.relpath(p, cartella)} ({max(1, os.path.getsize(p) // MIB)} MB)...", flush=True)
                try:
                    if t == ".ipv": converti(p, fatto, alta)
                    elif t == ".mp3": mp3(p, fatto)
                    elif t == ".jpg": foto(p, fatto)
                    elif t == ".pagine": pdf_pagine(p, fatto)
                    else: scrivi_testo(epub_testo(p) if n.lower().endswith(".epub") else txt_testo(p), fatto)
                except (OSError, ValueError, KeyError, AttributeError, subprocess.CalledProcessError, zipfile.BadZipFile, ElementTree.ParseError) as err:
                    print(f"  attenzione: {n}: non convertito ({err}); lo copio com'e'")
                    collega(p, os.path.join(d, n)); continue
            usati.add(chiave)
            dove = d
            if t in (".pagine", ".pdf", ".txt") and "libri" not in rel.lower().split(os.sep):        # i libri stanno in Libri
                dove = os.path.join(albero, "Libri"); os.makedirs(dove, exist_ok=True)
            nome = os.path.join(dove, os.path.splitext(n)[0] + t)
            if os.path.exists(nome) or (nome != os.path.join(dove, n) and os.path.exists(os.path.join(radice, os.path.basename(nome)))): nome = os.path.join(dove, n + t)
            if t == ".pagine":
                os.makedirs(nome)
                for x in os.listdir(fatto): collega(os.path.join(fatto, x), os.path.join(nome, x))
            else: collega(fatto, nome)
    for n in os.listdir(conv):
        if n not in usati:                                       # conversioni di file che non ci sono piu'
            x = os.path.join(conv, n)
            shutil.rmtree(x) if os.path.isdir(x) else os.remove(x)
    return albero


def crea(cartella, img):
    """CARTELLA in un'immagine ext4 grande quanto serve, a MiB interi; -> MiB"""
    byte = nfile = ncart = 0; strani = []
    for radice, cartelle, files in os.walk(cartella):
        ncart += len(cartelle)
        for n in files + cartelle:
            p = os.path.join(radice, n)
            if os.path.islink(p) or len(n.encode()) >= 100: strani.append(p)
        for n in files:
            byte += (os.lstat(os.path.join(radice, n)).st_size + 4095) // 4096 * 4096; nfile += 1
    if not nfile: sys.exit("la cartella e' vuota (per togliere l'archivio: --vuota)")
    for p in strani[:10]:
        print(f"  attenzione: {p}: " + ("collegamento simbolico, sull'iPad non porta a niente" if os.path.islink(p) else "nome troppo lungo, non si vedra' in File"))
    inodi = nfile + ncart + 500
    mib = (byte + inodi * 512 + ncart * 4096) * 103 // 100 // MIB + 48
    if shutil.disk_usage(os.path.dirname(os.path.abspath(img))).free < mib * MIB: sys.exit(f"sul PC servono {mib} MB liberi accanto a {img}")
    if os.path.exists(img): os.remove(img)
    subprocess.run(["mke2fs", "-q", "-F", "-t", "ext4", "-b", "4096", "-m", "0", "-N", str(inodi), "-O", "^has_journal",
                    "-L", "archivio", "-E", "root_owner=0:0", "-d", cartella, img, f"{mib}M"], check=True)
    subprocess.run(["resize2fs", "-M", img], check=True, capture_output=True)       # si trasferisce solo quello che serve
    with open(img, "r+b") as f:
        f.truncate((os.path.getsize(img) + MIB - 1) // MIB * MIB)
    subprocess.run(["e2fsck", "-fn", img], check=True, capture_output=True)
    return os.path.getsize(img) // MIB


def pezzi(img, da=0):
    with open(img, "rb") as f:
        f.seek(da)
        yield from iter(lambda: f.read(MIB), b"")


def manda(ctx, dev, blocchi, totale):
    """BLOCCHI (multipli di MiB) sulla partizione DEV, a partire dalla ZONA"""
    comando = f"dd ibs=65536 obs={MIB} seek={ZONA} of={dev} 2>&1"
    p = subprocess.Popen(ctx.s._ssh() + [comando], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, env=ctx.s.env)
    inviati = 0; t0 = ultimo = time.monotonic()
    try:
        for b in blocchi:
            p.stdin.write(b); inviati += len(b)
            if sys.stdout.isatty() and time.monotonic() - ultimo > 1:
                ultimo = time.monotonic(); print(f"\r        {inviati // MIB} di {totale} MB, {inviati / MIB / (ultimo - t0):.1f} MB/s ", end="", flush=True)
    except BrokenPipeError: pass
    out, err = p.communicate()
    if sys.stdout.isatty(): print("\r", end="")
    if p.returncode: sys.exit("scrittura non riuscita: " + (out + err).decode(errors="replace").strip())
    return inviati / MIB / max(time.monotonic() - t0, .001)


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("cartella", nargs="?"); a.add_argument("--vuota", action="store_true"); a.add_argument("--immagine", metavar="FILE"); a.add_argument("--alta", action="store_true"); a.add_argument("--pagine", action="store_true")
    a = a.parse_args()
    if bool(a.cartella) == a.vuota: sys.exit("serve una cartella, oppure --vuota")
    img = a.immagine
    if a.cartella:
        if not os.path.isdir(a.cartella): sys.exit(a.cartella + " non e' una cartella")
        if not img:
            os.makedirs(CACHE, exist_ok=True); img = os.path.join(CACHE, "archivio.ext4")
        mib = crea(prepara(a.cartella, a.alta, a.pagine), img)
        print(f"  immagine pronta: {mib} MB ({img})", flush=True)
        if a.immagine: return
    from ipadkit import parts, switch, ui
    ctx = switch.to_ios()
    try:
        p = parts.status(ctx, parts.tool(ctx)).named("Linux")
        if not p or p.n <= 2 or p.fs != "ext": ui.stop("non c'e' la partizione Linux con l'immagine di avvio")
        if a.vuota:
            manda(ctx, p.device, [bytes(MIB)], 1); ui.ok("archivio tolto")
        else:
            if ZONA + mib > p.mib: ui.stop(f"troppo grande: {mib} MB, ce ne stanno {p.mib - ZONA}")
            # prima tutto, col primo MiB (il superblocco) a zero, poi quello: se si interrompe non resta un archivio a meta'
            v = manda(ctx, p.device, itertools.chain([bytes(MIB)], pezzi(img, MIB)), mib)
            with open(img, "rb") as f: manda(ctx, p.device, [f.read(MIB)], 1)
            ui.ok(f"{mib} MB scritti a {v:.1f} MB/s; li rileggo")
            h = hashlib.sha256()
            for b in pezzi(img): h.update(b)
            letto = ctx.s.run(f"dd if={p.device} bs={MIB} skip={ZONA} count={mib} 2>/dev/null | openssl dgst -sha256", timeout=3600).stdout.decode().split()[-1]
            if letto != h.hexdigest(): ui.stop("quello che si rilegge non e' l'immagine: rilancia")
            ui.ok("riletto e uguale (SHA-256 %s...)" % letto[:16])
            os.remove(img)
        switch.to_linux(ctx)
    finally: ctx.s.close()


if __name__ == "__main__":
    main()
