# spe_finto.py - i mestieri "brani" e "ascolta" del programma yt, finti, per test_spotifeight.py: va in coda alla prima parte di yt_finto.py (i disegni,
# modo(), nota(), ev()). In yt.cmd: b = brani, a = ascolta (col numero del processo). Parole in piu' in yt.modo: senzatesto, salti, corto (30 s).
NOMI = ["Le Correnti", "Marta Soldi", "Quartetto Nebbia", "Aria di Stelle", "I Fanali", "Orchestra del Porto", "Nina Verdi", "Trio Lanterna", "Basso Continuo", "Sale e Pepe"]
CANTI = ["Sotto la pioggia", "Notturno per due", "Il treno delle sei", "Una stanza sul mare", "Ballata d'inverno", "Mille lire", "La strada di casa e altre storie che non finiscono mai", "Controluce", "Vento di settembre", "Lettere mai spedite", "Alba", "Il giro del mondo"]
def B(k, img=True, art=True): return "\t".join(["B", f"brano{k:06d}", CANTI[k % 12]+(f" {k//12+1}" if k >= 12 else ""), NOMI[k*3 % 10] if art else "", f"UCart{k*3 % 10}" if art else "", f"Album {k % 7}", f"MPREb_{k % 7}", f"{2+k % 4}:{k*7 % 60:02d}", "", f"https://finta/{k}" if img else "", ""])
def A(k): return "\t".join(["A", f"MPREb_{k}", f"Album {k}", NOMI[k % 10], f"UCart{k % 10}", "", "", "", str(2015+k % 10), f"https://finta/{k+20}", ""])
def R(k): return "\t".join(["R", f"UCart{k}", NOMI[k % 10], "", "", "", "", "", f"{k+2} Mln di ascoltatori al mese", f"https://finta/canale{k}", ""])
def L(k): return "\t".join(["P", f"VLPLspe{k:03d}", ["Per studiare", "Domenica mattina", "Correre", "Anni Settanta", "Piano e pioggia"][k % 5], "YouTube Music", "", "", "", "", "", f"https://finta/{k+7}", ""])
def G(k): return "\t".join(["G", "FEmusic_moods_and_genres_category", ["Allegria", "Relax", "Allenamento", "Concentrazione", "Festa", "Sonno", "Rock", "Jazz", "Classica", "Pop italiano", "Hip hop", "Elettronica", "Folk", "Metal"][k % 14], "", "", "", "", "", "", "", f"ggMP{k}"])
def brani():
    import mmap
    MQ, MG, N = 176, 448, 48; f = os.open(os.environ["YT_MINI"], os.O_RDWR); m = mmap.mmap(f, (N*MQ*MQ+MG*MG)*4); buf = b""; attesa = []
    def fine(n, S, segno=None):
        t = 0
        for tit, voci, *x in S:
            if tit is not None: ev(f"h {n}\t{tit}\t{x[0] if x else ''}\t{x[1] if len(x) > 1 else ''}")
            for v in voci: ev(f"v {n}\t{v}"); t += 1
        if segno: ev(f"k {n} {segno}")
        ev(f"f {n} {t}")
    def fai(l):
        c, n, a = l[0], int(l[2:].split(" ")[0] or 0), (l[2:].split(" ", 1)+[""])[1]; M = modo()
        if "muto" in M: return
        if c in "HKGNBCRA":
            if "errore" in M: ev(f"e {n} Internet non risponde"); return
            if "vuoto" in M: ev(f"f {n} 0"); return
            if "matto" in M:
                for q in ("", "v", "v x", f"v {n}", f"v {n}\t", f"v {n}\tB", f"v {n}\tB\t", f"v {n}\tB\tcorto\ttitolo", f"v {n}\tB\t/../../../x\ttitolo", f"v {n}\tA\t{'x'*900}\t{'y'*3000}", f"v {n}\tA\tid\t\t", "h", f"h {n}", f"h {n}\t", f"h {n}\t{'t'*900}\t{'i'*900}\t{'p'*900}", f"k {n}", f"k {n} b", "m 99 1", "m -1 3", "q", "u", f"c {n}", "e", "f", "s", "t", f"s {n} x y", f"v {n}\tA\t%s%n\t%s%s%n%d"): ev(q)
                [ev(f"h {n}\tScaffale {k}") for k in range(40)]
        if c == "H": fine(n, [("Scelte rapide", [B(k) for k in range(20)]), ("Album per te", [A(k) for k in range(9)], "FEmusic_x", "par"), ("Artisti simili", [R(k) for k in range(8)]), ("Playlist del giorno", [L(k) for k in range(5)])], "b SEGNO-1")
        elif c == "A": z = a.split("-")[-1]; fine(n, [(f"Ancora {z}", [A(k) for k in range(8)])] if "BRANI" not in a else [(None, [B(100+k) for k in range(20)])], f"b SEGNO-{int(z)+1}" if z.isdigit() and int(z) < 3 and "BRANI" not in a else None)
        elif c == "K": fine(n, [("Brani in classifica", [B(k+30) for k in range(40)], "VLPLspe001"), ("Artisti in classifica", [R(k) for k in range(10)])])
        elif c == "N": fine(n, [("Album e singoli", [A(k) for k in range(12)])])
        elif c == "G": fine(n, [("Stati d'animo", [G(k) for k in range(6)]), ("Generi", [G(k) for k in range(6, 14)])])
        elif c == "C":
            q = a[0]
            if "niente" in a: fine(n, [])
            elif q == "t": fine(n, [("Il migliore", [R(1)]), ("Brani", [B(k) for k in range(4)]), ("Album", [A(1), A(2)]), ("Playlist", [L(1)])])
            else: fine(n, [(None, {"b": [B(k) for k in range(20)], "v": [B(k+40) for k in range(20)], "a": [A(k) for k in range(12)], "r": [R(k) for k in range(8)], "p": [L(k) for k in range(5)]}[q])], "s SEGNO-9")
        elif c == "B":
            if a.startswith("MPREb"): k = int(a.split("_")[1]); ev(f"c {n}\tAlbum {k}\t{NOMI[k % 10]}\tAlbum • {2015+k} • 9 brani\thttps://finta/{k+20}\tRDAMPLalb{k}"); fine(n, [(None, [B(k*9+j, False, False) for j in range(9)]), ("Altre versioni", [A(k+1)])])
            elif a.startswith("UCart"): k = int(a[5:]); ev(f"c {n}\t{NOMI[k]}\t{k+2} Mln di ascoltatori al mese\t\thttps://finta/canale{k}\tRDEMart{k}"); fine(n, [("Brani più ascoltati", [B(k+j*10) for j in range(5)], "VLPLspe002"), ("Album", [A(j) for j in range(7)]), ("Potrebbero piacerti", [R(j) for j in range(6)])])
            elif a.startswith("VLPL"): ev(f"c {n}\tPlaylist {a[-3:]}\tYouTube Music\t120 brani • 6 ore\thttps://finta/{int(a[-3:])+7}\tRDAMPL{a[2:]}"); fine(n, [(None, [B(k) for k in range(100)])], "b BRANI-1")
            else: fine(n, [("Playlist in evidenza", [L(k) for k in range(5)]), ("Album", [A(k) for k in range(9)])])
        elif c == "R": v, *p = a.split(" "); k = int(v[5:]) if v[5:].isdigit() else 50; fine(n, [(None, [B((k+j*7) % 300) for j in range(25)])])
        elif c == "U": ev("\t".join([f"u {n}"]+[a+x for x in ("", " live", " acustico", " testo", " cover")]))
        elif c == "T":
            if "senzatesto" not in M: [ev(f"t {n}\t{1000+k*3000}\t{x}") for k, x in enumerate(["Cammino piano sotto la pioggia", "e conto i passi fino a te", "", "La strada è lunga e non finisce, ma ci sono i lampioni e qualcuno che canta in fondo al viale", "La la la"]*6)]
            ev(f"f {n} 30")
        elif c == "S": "salti" in M and [ev(f"s {n} 0 9000"), ev(f"s {n} 20000 25000")]; ev(f"f {n} 0")
    def mini(l):
        k, g, w, h, u = l[2:].split(" ", 4); k, g, w, h = int(k), int(g), int(w), int(h); M = modo()
        if "errore" in M or "senzafoto" in M: ev(f"q {k} {g}"); return
        r = foto_canale(int(u[20:].split("=")[0]), w, h) if u.startswith("https://finta/canale") else disegno(int(u[14:].split("=")[0]) if u.startswith("https://finta/") else 0, w, h)
        for y, x in enumerate(r): o = (k*MQ*MQ+y*(MQ if k < N else MG))*4; m[o:o+w*4] = x
        ev(f"m {k} {g}")
    while True:
        if select.select([0], [], [], 0 if attesa else None)[0]:
            d = os.read(0, 65536)
            if not d: return
            buf += d
            while b"\n" in buf:
                l, buf = buf.split(b"\n", 1); l = l.decode("utf-8", "replace"); nota("b", l)
                if l[:1] == "M": attesa.append(l)
                elif l[:1] == "Z": attesa.clear()
                elif l[1:2] == " " and l[0] != "X": "lento" in modo() and time.sleep(.8); fai(l)
        elif attesa: mini(attesa.pop(0))
def ascolta(ide, da):
    M = modo(); chi = f"a{os.getpid()}"; dur = 30000 if "corto" in M else 180000; pos = float(da); pausa = 0; buf = b""; ult = ultp = time.monotonic(); ev("L 1")
    if "muto" in M: time.sleep(60)
    if "errore" in M: time.sleep(.2); ev("E Questo brano non è disponibile"); ev("F"); return 1
    if "rotto" in M: time.sleep(.3); os._exit(3)
    time.sleep(.15); ev(f"P {int(pos)} {dur}"); ev("L 0"); ev("S 0")
    while True:
        if select.select([0], [], [], .02)[0]:
            d = os.read(0, 4096)
            if not d: return 0
            buf += d
            while b"\n" in buf:
                l, buf = buf.split(b"\n", 1); l = l.decode(); nota(chi, f"{ide} {l}"); c, a = l[:1], l[2:]
                if c == "P": pausa = int(a); ev(f"S {pausa}"); ult = time.monotonic()
                elif c == "G": pos = max(0, min(dur-500, int(a))); ev("L 1"); ev("L 0"); ev(f"P {int(pos)} {dur}")
        t = time.monotonic(); pausa or (pos := pos+(t-ult)*1000); ult = t
        if pos >= dur: ev(f"P {dur} {dur}"); ev("F"); return 0
        if t-ultp > .5 and not pausa: ultp = t; ev(f"P {int(pos)} {dur}")
if __name__ == "__main__":
    a = sys.argv[1:]; nota("avvio", " ".join(a)); os.set_blocking(3, False)
    sys.exit(brani() if a == ["brani"] else ascolta(a[1], int(a[2])) if a[:1] == ["ascolta"] and len(a) == 3 and len(a[1]) == 11 else 2)
