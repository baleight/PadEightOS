#!/usr/bin/env python3
"""Prova Notizie e Wiki con un "nsfb --testo" finto: notiziari, lettura, ripiego sul sommario, ricerca, voci, apertura in
Internet. Stessi strumenti e argomenti di test_ipadui.py."""
import os
_s = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "test_ipadui.py"), encoding="utf-8").read()
exec(compile(_s[:_s.index("p = subprocess.Popen([EXE]")], "test_ipadui.py", "exec"))
os.makedirs(DOC, exist_ok=True)
open(RUN+"/ns/nsfb", "w").write(f"""#!{sys.executable} -I
import os, sys, time
a = sys.argv[1:]; a = (["--radio", a[2]]+a[4:] if a[3:4] == ["radio"] else ["--testo"]+a[2:]) if a[:1] == ["--app"] else ["--testo", a[1], "art"]+a[2:] if a[:1] == ["--testo"] else a
open("{RUN}/testo.arg", "a").write("|".join(a) + "\\n")
if not a or a[0] != "--testo":          # il browser vero e proprio: aspetta che l'interfaccia chiuda il comando
    for l in sys.stdin: open("{RUN}/web.cmd", "a").write(l)
    sys.exit(0)
proxy, mode, arg, out = a[1:5]
time.sleep(.3)
par = " ".join(["La prova scorre lungo la riga e continua ancora per riempire la pagina."] * 3)
if mode == "rss":
    if os.path.exists("{RUN}/senzarete"): r = "ERR Non riesco a collegarmi\\n"
    else: r = "OK\\n" + "".join(f"Titolo numero {{i}} del notiziario {{arg.split('/')[-1]}} con la città e l'ora{{' e un seguito molto lungo' * (i % 3)}}\\thttp://sito/{{'rotta' if i == 1 else 'pagina'}}{{i}}\\t25/12 {{23-i:02}}:30\\tSommario della notizia {{i}}: perché è così, già però.\\n" for i in (*range(5, 14), *range(5)))      # in disordine: l'iPad le mette dalla piu' recente
elif mode == "art":
    r = "ERR Questa pagina non si legge qui\\n" if "rotta" in arg else "OK\\nTitolo della pagina - Sito\\n" + "".join(f"## Parte {{k}}\\n{{par}}\\n{{par}}\\n" for k in range(6))
elif mode == "tr": t = arg.split("\\n", 1)[1]; r = "OK\\n" + ("Traduzione di " + t + ". ") * (6 if len(t) > 40 else 1) + "\\t" + t + "\\nAltra\\tSimile\\n"
elif mode == "wc":
    r = "ERR Risposta non capita\\n" if arg.lower() == "rotto" else "OK\\n" + ("" if arg.lower() == "niente" else "".join(f"Roma {{i}}\\tvoce di prova numero {{i}}\\tRoma_({{i}})_città\\n" for i in range(12)))
else:
    r = "OK\\nRoma 0\\nRoma è la capitale.\\n## Storia\\n" + (par + "\\n") * 12
open(out + "~", "w").write(r); os.rename(out + "~", out)
""")
os.chmod(RUN+"/ns/nsfb", 0o755)
for f in ("testo.arg", "web.cmd", "wifi.ok", "senzarete"):
    if os.path.exists(RUN+"/"+f): os.remove(RUN+"/"+f)
with open(DOC+"/notizie.txt", "w") as f: f.write("Mio|http://feed/mio\n# commento|http://no\nsbagliata\n")
NOTIZIE, WIKI = CA["notizie"], CA["wiki"]
def pix(x, y): return struct.unpack_from("<I", fb(), (y*W+x)*4)[0] & 0xffffff
def testi(m=None): return [l for l in (rd(RUN+"/testo.arg") or "").split("\n")[:-1] if m is None or l.split("|")[2:3] == [m]]
def pagina(): return region(fb(), 0, 40, 1024, 670)
chiaro = lambda: schermo() == "READ"
riga = lambda i: (400, 100+37+i*74)
p = subprocess.Popen([EXE], stdout=subprocess.DEVNULL, env={})
try:
    time.sleep(.8); check("avvio", p.poll() is None); home = fb(); shot("n00-home")
    tap(*NOTIZIE); check("Notizie: si scarica il primo notiziario (quello dell'utente), passando dal PC", wait(lambda: len(testi("rss")) == 1) and testi()[0].startswith("--testo|http://127.0.0.1:3128|rss|http://feed/mio|"), testi())
    time.sleep(.6); elenco = pagina(); shot("n01-elenco"); check("si vede l'elenco", pix(30, 137) != pix(1000, 90))
    tap(*riga(0)); check("toccando una notizia si scarica la pagina", wait(lambda: len(testi("art")) == 1) and "|art|http://sito/pagina0|" in testi("art")[0], testi("art"))
    check("e si apre col lettore", wait(chiaro), hex(pix(8, 400))); time.sleep(.3); p1 = pagina(); shot("n02-notizia")
    tap(525, 740); time.sleep(.4); check("pagina seguente", pagina() != p1); shot("n03-pagina2"); tap(100, 400); time.sleep(.4); check("toccando a sinistra si torna", pagina() == p1)
    tap(955, 740); check("Internet apre l'indirizzo della notizia", wait(lambda: any("http://sito/pagina0" in l and not l.startswith("--testo") for l in testi())), testi()[-2:]); shot("n04-internet")
    tap(*HOME); tap(*NOTIZIE); time.sleep(.5); check("tornando, l'elenco e' quello di prima senza riscaricare", len(testi("rss")) == 1 and pagina() == elenco, testi("rss"))
    tap(367, 740); check("Aggiorna riscarica", wait(lambda: len(testi("rss")) == 2))
    time.sleep(.8); tap(*riga(1)); check("pagina che non si legge: si apre il sommario", wait(chiaro), hex(pix(8, 400))); time.sleep(.3); shot("n05-sommario")
    tap(*BACK); time.sleep(.4); check("Indietro torna alle notizie", pagina() == elenco)
    drag((500, 600), (500, 250)); time.sleep(1.5); check("l'elenco scorre", pagina() != elenco); shot("n06-scorso")
    tap(*HOME); tap(*NOTIZIE); time.sleep(.3)
    n = len(testi("rss")); x = 12
    open(RUN+"/senzarete", "w").close(); tap(367, 740); check("senza rete l'elenco di prima resta", wait(lambda: len(testi("rss")) == n+1) and (time.sleep(.8) or True) and pix(30, 137) != 0); shot("n07-senzarete")
    os.remove(RUN+"/senzarete")
    # ---- wiki
    tap(*HOME); tap(*WIKI); time.sleep(.4); shot("n10-wiki-vuota"); check("Wiki: la prima volta c'e' la tastiera", region(fb(), 0, 420, 1024, 280) != region(home, 0, 420, 1024, 280))
    scrivi("roma\n"); check("si cerca", wait(lambda: len(testi("wc")) == 1) and testi("wc")[0].split("|")[3] == "Roma", testi("wc"))
    time.sleep(.8); voci = pagina(); shot("n11-voci")
    tap(400, 139); check("toccando una voce si scarica quella (con la sua chiave)", wait(lambda: len(testi("wp")) == 1) and testi("wp")[0].split("|")[3] == "Roma_(0)_città", testi("wp"))
    check("e si apre", wait(chiaro)); time.sleep(.3); shot("n12-voce")
    tap(870, 740); time.sleep(.3); check("Salva: la voce resta in Libri", any(n.endswith(" - Wikipedia.txt") for n in os.listdir(DOC+"/Libri")) and rd(DOC+"/Libri/"+os.listdir(DOC+"/Libri")[0]).startswith("# "), os.listdir(DOC)); shot("n13-salvata")
    FOGLIO = (0, 40, 1024, 560); voce = region(fb(), *FOGLIO); salvata = region(fb(), 830, 716, 90, 52); tap(955, 740); check("Internet apre la voce, in una scheda sua", wait(lambda: " https://it.wikipedia.org/wiki/Roma_(0)_citt%C3%A0\n" in (rd(RUN+"/web.cmd") or "")), rd(RUN+"/web.cmd")); time.sleep(.4); shot("n13b-internet")
    tap(*BACK); check("Indietro: di nuovo la voce, dov'era", wait(lambda: region(fb(), *FOGLIO) == voce)); check("e risulta ancora salvata", region(fb(), 830, 716, 90, 52) == salvata); shot("n13c-indietro"); tap(955, 740); time.sleep(.3)
    tap(*HOME); tap(*WIKI); time.sleep(.4); check("tornando, i risultati sono ancora li'", pagina() == voci and len(testi("wc")) == 1)
    tap(367, 740); time.sleep(.3); [tap(*IT["del"], .03, .04) for _ in range(4)]; scrivi("niente\n"); check("nessun risultato", wait(lambda: len(testi("wc")) == 2) and testi("wc")[-1].split("|")[3] == "niente", testi("wc")); time.sleep(.8); shot("n13-niente")
    tap(400, 60); time.sleep(.3); [tap(*IT["del"], .03, .04) for _ in range(6)]; scrivi("rotto\n"); check("errore mostrato", wait(lambda: len(testi("wc")) == 3)); time.sleep(.8); shot("n14-errore")
    open(RUN+"/wifi.ok", "w").close(); tap(367, 740); time.sleep(.3); scrivi("\n"); check("col Wi-Fi si va diretti", wait(lambda: len(testi("wc")) == 4) and testi("wc")[-1].split("|")[1] == "-", testi("wc")[-1:])
    os.remove(RUN+"/wifi.ok"); tap(*HOME)
    # ---- in verticale
    # ---- traduttore
    LING = lambda i: (12+166*(i+2)+80, 122); chiesto = lambda t: t in (rd(RUN+"/testo.arg") or "")
    tap(*HOME); tap(*WIKI); time.sleep(.3); tap(927, 740); time.sleep(.6); tap(367, 740); time.sleep(.3); [tap(944, 447, .03, .04) for _ in range(12)]; shot("n30-traduttore"); scrivi("ciao mondo\n"); check("Traduttore: dall'italiano all'inglese", wait(lambda: chiesto("|tr|it|en\nciao mondo|")), testi()[-2:]); time.sleep(.6); shot("n31-tradotto"); lista = pagina()
    tap(*LING(3)); check("cambiando lingua si ritraduce", wait(lambda: chiesto("|tr|it|de\nciao mondo|")), testi()[-2:]); time.sleep(.5); tap(170, 122); check("e girando il verso anche", wait(lambda: chiesto("|tr|de|it\nciao mondo|")), testi()[-2:]); time.sleep(.6)
    tap(400, 190); check("toccando una traduzione si legge a tutta pagina", wait(chiaro)); time.sleep(.2); shot("n32-pagina"); tap(870, 740); time.sleep(.4); f = DOC+"/Libri/ciao mondo - Traduzione.txt"; check("e si salva", (rd(f) or "").startswith("# ciao mondo\n## Italiano\nTraduzione di ciao mondo."), rd(f)); os.path.exists(f) and os.remove(f)
    tap(*BACK); time.sleep(.3); check("Indietro: l'elenco delle traduzioni", not chiaro()); tap(170, 122); time.sleep(.6); tap(367, 740); time.sleep(.3); scrivi(" questa e una frase molto piu lunga delle altre\n"); check("una frase lunga si apre da sola", wait(chiaro)); time.sleep(.2); shot("n33-lunga")
    tap(*BACK); time.sleep(.2); tap(543, 740); time.sleep(.3); check("Enciclopedia: la stessa frase, cercata li'", wait(lambda: chiesto("|wc|ciao mondo questa e")), testi()[-1:])
    wr(RUN+"/sensori", "300 0 16000"); time.sleep(1.5)
    fis = lambda x, y: (y, 767-x)
    def vfb():
        d = memoryview(fb()).cast("I"); return [d[(767-x)*1024+y] for y in range(1024) for x in range(768)]
    def vshot(name):
        if not SHOT: return
        v = vfb(); rows = b"".join(b"\0"+b"".join(bytes((c >> 16 & 255, c >> 8 & 255, c & 255)) for c in v[y*768:y*768+768]) for y in range(1024))
        ch = lambda t, b: struct.pack(">I", len(b))+t+b+struct.pack(">I", zlib.crc32(t+b))
        open(f"{SHOT}/{name}.png", "wb").write(b"\x89PNG\r\n\x1a\n"+ch(b"IHDR", struct.pack(">IIBBBBB", 768, 1024, 8, 2, 0, 0, 0))+ch(b"IDAT", zlib.compress(rows, 1))+ch(b"IEND", b""))
    vshot("n20-home-verticale")
    tap(*fis(69+19%6*126, 209+19//6*206)); time.sleep(.8); vshot("n21-notizie-verticale")
    tap(*fis(36, 990)); tap(*fis(69+20%6*126, 209+20//6*206)); time.sleep(.8); vshot("n22-wiki-verticale")
    check("in verticale le due app si aprono", p.poll() is None)
finally:
    p.kill(); p.wait()
print("ERRORI:", bad); sys.exit(bad != 0)
