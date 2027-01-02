#!/usr/bin/env python3
"""Prova le impostazioni di Internet, la barra dei preferiti e la pagina di apertura, col browser finto di test_ipadui.py. Stessi argomenti."""
import os
QUI = os.path.dirname(os.path.abspath(__file__))
_s = open(QUI+"/test_ipadui.py", encoding="utf-8").read()
exec(compile(_s[:_s.index("p = subprocess.Popen([EXE]")], "test_ipadui.py", "exec"))
CONF = RUN+"/internet.conf"; FAV = DOC+"/preferiti.txt"; os.remove(CONF); wr(SYS_+"/net/usb0/carrier", "0"); os.makedirs(DOC, exist_ok=True); open(RUN+"/wifi.ok", "w").write("1")
S = RUN+"/ns/nsfb"; t = open(S).read(); a = 'open(R+"/web.arg", "w").write(sys.argv[-1])'; assert a in t
open(S, "w").write(t.replace(a, a+'; open(R+"/web.tutti", "a").write(" ".join(sys.argv[1:])+"\\n")').replace('if c == "G": ev("U "+cur)', 'if c == "G" and "vuota" in a: cur = a; ev("L 1"); ev("U "+a); ev("M Vuota"); paint(255); ev("P 0 0"); ev("L 0"); elenco(); continue\n    if c == "G": ev("U "+cur)'))
def cmds(): return (rd(RUN+"/web.cmd") or "").split("\n")[:-1]
def tutti(): return (rd(RUN+"/web.tutti") or "").split("\n")[:-1]
def cnf(): return (rd(CONF) or "").split("\n")
def px(x, y): return fb()[(y*W+x)*4]
def ha(n): return any(b[0] == n for b in pulsanti())
def b0(k): return bi(B_ROW+k)
ING, ALTRI, TESTO, BARRA = 301, 300, 303, 200
DDG = "https://html.duckduckgo.com/html/"
def avvia():
    global p; p = subprocess.Popen([EXE], stdout=subprocess.DEVNULL, env={}); time.sleep(.8)
def ferma(): p.terminate(); p.wait(5); time.sleep(.2)
def alive(): return p.poll() is None
avvia()
try:
    # ---- apertura e ricerca
    tap(*WEB); check("si apre subito il sito del motore", wait(lambda: rd(RUN+"/web.arg") == DDG), rd(RUN+"/web.arg")); check("la pagina e' piu' bassa: c'e' la barra", "-h 636" in tutti()[-1], tutti()[-1:])
    check("caratteri e JavaScript di fabbrica", "--font_size=140" in tutti()[-1] and "--enable_javascript=1" in tutti()[-1], tutti()[-1:]); time.sleep(.4); shot("i01-apertura")
    check("la pagina sotto la barra", px(500, 90) == 200 and px(500, 45) != 200, (px(500, 90), px(500, 45)))
    tap(*bi("B_WADDR")); scrivi("example.org/a\n"); check("un sito", wait(lambda: cmds()[-1:] == ["G https://example.org/a"]), cmds()[-1:]); time.sleep(.4)
    tap(200, 200); check("tocco: coordinate della pagina, senza la barra", wait(lambda: (lambda c: c[0] == "T" and abs(int(c[1])-200) < 4 and abs(int(c[2])-124) < 4)(cmds()[-1].split())), cmds()[-1])
    # ---- la barra
    tap(*bi("B_WFAV")); check("la stella lo mette fra i preferiti", rd(FAV) == "https://example.org/a\tTitolo di prova\n", rd(FAV)); check("e compare nella barra", wait(lambda: ha(B_ROW+BARRA)), pulsanti()); shot("i02-barra")
    tap(*bi("B_WADDR")); scrivi("example.org/b\n"); wait(lambda: cmds()[-1] == "G https://example.org/b"); time.sleep(.3); tap(*b0(BARRA)); check("un tocco nella barra lo apre", wait(lambda: cmds()[-1] == "G https://example.org/a"), cmds()[-1]); acceso = lambda: struct.unpack_from("<I", fb(), (45*W+16)*4)[0] & 0xffffff == ruolo("PRIMARY_BOX"); check("e resta acceso", wait(acceso)); tap(*bi("B_WADDR")); scrivi("example.org/z\n"); check("cambiando pagina si spegne", wait(lambda: cmds()[-1] == "G https://example.org/z") and wait(lambda: not acceso()))
    # ---- la pagina che resta vuota
    tap(*bi("B_WADDR")); scrivi("vuota.it\n"); check("pagina vuota: lo si dice", wait(lambda: ha(B_ROW+TESTO), 6), pulsanti()); check("e si offre il solo testo, non il PC", ce("Mostra solo il testo"), pulsanti()); shot("i03-vuota"); tap(*b0(TESTO)); time.sleep(.6); shot("i04-solo-testo"); check("il pulsante mostra il testo della pagina", schermo() == "READ" or not ha(B_ROW+TESTO), schermo()); tap(*BACK); check("Indietro: di nuovo la pagina", wait(lambda: ha(NB["B_WADDR"])))
    tap(*bi("B_WADDR")); scrivi("example.org/c\n"); check("un'altra pagina: l'avviso va via", wait(lambda: cmds()[-1] == "G https://example.org/c") and wait(lambda: not ha(B_ROW+TESTO)))
    # ---- impostazioni
    tap(*b0(ING)); time.sleep(.3); shot("i05-impostazioni"); check("si aprono le impostazioni", ha(B_ROW+1) and ha(B_ROW+20), pulsanti())
    tap(*b0(1)); check("Bing: salvato", wait(lambda: cnf()[0] == "2 1 2 1 2 2"), cnf()); check("la pagina iniziale cerca con Bing", "www.bing.com/search" in rd(RUN+"/inizio.html"))
    tap(*BACK); time.sleep(.3); tap(*bi("B_WADDR")); scrivi("gatti neri\n"); check("cerca con Bing", wait(lambda: cmds()[-1] == "G https://www.bing.com/search?q=gatti%20neri"), cmds()[-1])
    tap(*b0(ING)); time.sleep(.2); tap(*b0(2)); tap(*BACK); time.sleep(.3); tap(*bi("B_WADDR")); scrivi("gatto\n"); check("cerca con Wikipedia", wait(lambda: cmds()[-1] == "G https://it.wikipedia.org/w/index.php?search=gatto"), cmds()[-1])
    tap(*b0(ING)); time.sleep(.2); check("Wikipedia: salvata col numero di prima", cnf()[0] == "4 1 2 1 2 2", cnf()); check("Google non c'e' piu', ne' Chrome", not ha(B_ROW+3) and not any(x in str(b[6]) for b in pulsanti() for x in ("Google", "Chrome", "PC")), pulsanti()); tap(*b0(0)); shot("i06-motori"); tap(*BACK); time.sleep(.3); tap(*bi("B_WADDR")); scrivi("gatto\n"); check("di nuovo DuckDuckGo", wait(lambda: cmds()[-1] == "G "+DDG+"?kl=it-it&q=gatto"), cmds()[-1]); shot("i07-avviso")
    # ---- l'indirizzo di apertura
    tap(*b0(ING)); time.sleep(.2); tap(*b0(6)); time.sleep(.3); shot("i08-indirizzo"); scrivi("ciao\n"); time.sleep(.2); check("un indirizzo a meta' non si accetta", cnf()[1] == "", cnf()); scrivi(".it/x\n"); check("un indirizzo scelto", wait(lambda: cnf()[:2] == ["1 3 2 1 2 2", "https://ciao.it/x"]), cnf()); shot("i09-scelto")
    # ---- caratteri e JavaScript: il browser riparte con la pagina di prima
    n = len(tutti()); tap(*b0(9)); tap(*b0(11)); tap(*BACK); check("caratteri e JavaScript: il browser riparte", wait(lambda: len(tutti()) == n+1, 5), tutti()); check("con le scelte nuove", "--font_size=200" in tutti()[-1] and "--enable_javascript=0" in tutti()[-1], tutti()[-1:])
    check("e la pagina di prima", tutti()[-1].endswith(" "+DDG+"?kl=it-it&q=gatto"), tutti()[-1:]); check("una volta sola", (time.sleep(1), len(tutti()))[1] == n+1); shot("i10-riparte")
    # ---- preferiti: riordinare, rinominare, togliere
    open(FAV, "w").write("".join(f"https://sito{i}.it/\tSito numero {i}\n" for i in range(14))); tap(*b0(ING)); check("cambiati da fuori: si rileggono", wait(lambda: ha(B_ROW+30))); shot("i11-tanti")
    tap(*b0(41)); check("la freccia lo porta su", wait(lambda: rd(FAV).startswith("https://sito1.it/\tSito numero 1\nhttps://sito0.it/")), rd(FAV)[:80]); tap(*b0(13)); time.sleep(.3); shot("i12-pagina2"); check("seconda pagina", ha(B_ROW+22) and not ha(B_ROW+23), [b[0] for b in pulsanti()])
    tap(*b0(13)); time.sleep(.2); tap(*b0(60)); time.sleep(.3); shot("i13-cambia"); [tap(*IT["\b"], .03, .05) for _ in range(3)]; scrivi("X"); tap(*b0(14)); check("il nome nuovo", wait(lambda: rd(FAV).split("\n")[0].lower() == "https://sito1.it/\tsito numerx"), rd(FAV)[:60]); check("gli altri ci sono tutti", rd(FAV).count("\n") == 14)
    tap(*b0(80)); time.sleep(.3); shot("i14-togli"); tap(382, 470); check("Annulla: resta", rd(FAV).count("\n") == 14); tap(*b0(80)); tap(642, 470); check("Togli: via solo lui", wait(lambda: rd(FAV).count("\n") == 13 and "sito1.it" not in rd(FAV)), rd(FAV)[:60])
    tap(*b0(20)); check("un tocco lo apre", wait(lambda: cmds()[-1] == "G https://sito0.it/"), cmds()[-1]); time.sleep(.3); shot("i15-barra-piena")
    # ---- la barra si toglie
    tap(*b0(ALTRI)); time.sleep(.3); tap(*b0(10)); check("senza barra: la pagina si allunga", wait(lambda: cmds()[-1] == "W 1024 676"), cmds()[-1]); tap(*BACK); time.sleep(.4); check("e non c'e' piu'", not ha(B_ROW+BARRA)); shot("i16-senza-barra"); tap(*b0(ING)); time.sleep(.2); tap(*b0(10)); check("e torna", wait(lambda: cmds()[-1] == "W 1024 636"), cmds()[-1])
    # ---- cancella
    n = len(tutti()); tap(*b0(12)); time.sleep(.2); shot("i17-cancella"); tap(642, 470); tap(*BACK); check("cancella: riparte dalla pagina di apertura", wait(lambda: len(tutti()) == n+1 and tutti()[-1].endswith(" https://ciao.it/x"), 5), tutti()[-1:]); check("niente pagine viste", "Viste di recente" not in rd(RUN+"/inizio.html"))
    # ---- in verticale, scuro
    tap(*b0(ING)); time.sleep(.2); prima = cnf(); check("viva", alive())
    ferma(); v = rd(RUN+"/ui.conf").split() if rd(RUN+"/ui.conf") else ["0"]*28; v[21] = "2"; open(RUN+"/ui.conf", "w").write(" ".join(v)+"\n"); wr(RUN+"/sensori", "300 -16000 0"); avvia(); wr(RUN+"/sensori", "300 0 16000"); time.sleep(1.5)
    q = lambda n: (lambda b: (b[1], 767-b[0]))(bi(n)); tap(*(lambda b: (b[1], 767-b[0]))(next((x[2]+x[4]//2, x[3]+x[5]//2) for x in pulsanti() if x[0] == NB["B_NAVI"]))); check("in verticale la pagina e' giusta", wait(lambda: "-w 768 -h 892" in tutti()[-1]), tutti()[-1:]); time.sleep(.5); shot("i20-verticale")
    tap(*q(B_ROW+ING)); time.sleep(.4); shot("i21-verticale-impostazioni"); L = [b for b in pulsanti() if b[3] < 960]; check("tutto dentro lo schermo", all(b[2] >= 0 and b[2]+b[4] <= 768 and b[3]+b[5] <= 972 for b in L), L); check("e niente sopra a qualcos'altro", not [(a, b) for i, a in enumerate(L) for b in L[i+1:] if a[2] < b[2]+b[4] and b[2] < a[2]+a[4] and a[3] < b[3]+b[5] and b[3] < a[3]+a[5]])
    tap(*q(B_ROW+60)); time.sleep(.4); shot("i22-verticale-cambia"); os.remove(RUN+"/sensori"); os.remove(RUN+"/ui.conf")
    # ---- dopo un riavvio, e con un file rovinato
    ferma(); avvia(); tap(*WEB); check("dopo un riavvio le scelte restano", wait(lambda: tutti()[-1].endswith(" https://ciao.it/x") and "--font_size=200" in tutti()[-1]), tutti()[-1:]); check("e il file non cambia", cnf() == prima, cnf())
    for rotto in (b"", b"99 -4 7 88888888888 x\nfile:///etc/passwd\n", b"\xff"*3000, b"1 3 2 1 2\n", b"\n\n\n"):
        ferma(); open(CONF, "wb").write(rotto); n = len(tutti()); avvia(); tap(*WEB); check("file rovinato: valori di fabbrica", wait(lambda: len(tutti()) == n+1) and tutti()[-1].endswith(" "+DDG) and "--font_size=140" in tutti()[-1], (rotto[:20], tutti()[-1:]))
    # ---- chi aveva scelto Google e Chrome, col cavo attaccato: resta il browser dell'iPad, e cerca con DuckDuckGo
    ferma(); wr(CONF, "3 1 2 1 2 2\n\n"); wr(SYS_+"/net/usb0/carrier", "1\n"); n = len(tutti()); avvia(); time.sleep(1.2); tap(*WEB); check("col cavo e la vecchia scelta Google: il browser dell'iPad, su DuckDuckGo", wait(lambda: len(tutti()) == n+1) and tutti()[-1].endswith(" "+DDG) and ha(NB["B_WADDR"]), (schermo(), tutti()[-1:]))
    time.sleep(.4); tap(*bi("B_WADDR")); scrivi("gatto\n"); check("e cerca con DuckDuckGo", wait(lambda: cmds()[-1] == "G "+DDG+"?kl=it-it&q=gatto"), cmds()[-1]); wr(SYS_+"/net/usb0/carrier", "0\n")
    ferma(); os.remove(RUN+"/wifi.ok"); avvia(); tap(*WEB); check("senza Wi-Fi: la nostra pagina", wait(lambda: rd(RUN+"/web.arg").endswith("inizio.html")), rd(RUN+"/web.arg")); check("viva alla fine", alive())
finally: p.kill()
print("ERRORI:", bad); sys.exit(bad != 0)
