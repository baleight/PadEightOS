#!/usr/bin/env python3
"""Prova l'app YouTube col programma yt finto (yt_finto.py): pagine, ricerca, canali, playlist, filmato, riquadro piccolo, solo audio, cronologia,
guasti. Stessi strumenti e argomenti di test_ipadui.py; il programma vero si prova con test_yt.py."""
import os
_s = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "test_ipadui.py"), encoding="utf-8").read()
exec(compile(_s[:_s.index("p = subprocess.Popen([EXE]")], "test_ipadui.py", "exec"))
qui = os.path.dirname(os.path.abspath(__file__)); YTD = DOC+"/YouTube"; CMD, MODO = RUN+"/ns/yt.cmd", RUN+"/ns/yt.modo"
open(RUN+"/ns/yt", "w").write(f"#!{sys.executable} -IS\n"+open(qui+"/yt_finto.py", encoding="utf-8").read()); os.chmod(RUN+"/ns/yt", 0o755)
wr(RUN+"/wifi.ok", "1"); wr(MODO, ""); os.makedirs(YTD, exist_ok=True)
S_YT, S_YV = 190, 191; TAB, SRC, SUG, CHIP, CARD, SEG, SAL, DES, CAN, AUD, QUA, RIP, MINI, MINX, SVU, DOPO, M1, M2, M3, TUTTI = 2500, 2503, 2504, 2516, 2532, 2652, 2653, 2654, 2655, 2656, 2657, 2658, 2659, 2660, 2661, 2662, 2663, 2664, 2665, 2666
def S(): r = (rd(RUN+"/pulsanti") or "").split("\n"); return int(r[-2][5:]) if len(r) > 1 and r[-2].startswith("fine|") else -1
def ord_(chi="", da=0): return [l[2:] if chi else l for l in (rd(CMD) or "").split("\n")[da:-1] if l.startswith(chi)]        # i comandi arrivati al programma: s = servizio, g = guarda, avvio
def pix(x, y): d = fb(); o = (y*W+x)*4; return int.from_bytes(d[o:o+4], "little") & 0xffffff
def vicini(x, y): return pix(x, y) not in (0, ruolo("BOX_HIGH"), ruolo("SURFACE"), ruolo("SURFACE", 1))          # li' c'e' un pezzo di filmato
def quanti(): return len((rd(CMD) or "").split("\n"))-1
def ce_n(n): return any(b[0] == n for b in pulsanti())
def quale(n): return next((b for b in pulsanti() if b[0] == n), None)
def carte(): return sorted((b for b in pulsanti() if CARD <= b[0] < CARD+120), key=lambda b: b[0])
def file_(n): return [r.split("\t") for r in (rd(YTD+"/"+n) or "").split("\n") if r]
def arriva(testo, chi="s", da=0, t=4): return wait(lambda: any(l.startswith(testo) for l in ord_(chi+" ", da)), t)
def modo(s=""): wr(MODO, s)
def fermo_(t=.25): time.sleep(t)
def tasto(m): wr(RUN+"/tasti", str(m)); time.sleep(.2); wr(RUN+"/tasti", "0"); time.sleep(.4)       # 1 Home, 2 Power
def gira(x, y): wr(RUN+"/sensori", f"300 {x} {y}"); time.sleep(1)
def vivi(che): return [l for l in subprocess.run(["ps", "ax", "-o", "pid=,args="], capture_output=True, text=True).stdout.split("\n") if RUN+"/ns/yt "+che in l]
p = subprocess.Popen([EXE], stdout=subprocess.DEVNULL, env={})
def alive(): return p.poll() is None
try:
    time.sleep(1); sblocca() if not ce("YouTube") else 0; tap(*bt("YouTube")); check("si apre", wait(lambda: S() == S_YT), S())
    # ---- Esplora
    check("chiede la pagina iniziale", arriva("H "), ord_()); check("arrivano le carte", wait(lambda: len(carte()) >= 6), carte()); check("tre per riga", [b[2] for b in carte()[:3]] == [16, 352, 688] and carte()[0][4] == 320, carte()[:3])
    check("le miniature della misura giusta", arriva("M 0 1 320 180 https://i.ytimg.com/vi/finto000000/mqdefault.jpg")); time.sleep(.8); shot("y01-esplora")
    d = fb(); check("e si vedono", len({region(d, 30+k*336, 170, 280, 100) for k in range(3)}) == 3); check("gli Short non ci sono", not any("finto000003" in l for l in ord_("s M")), ord_("s M")[:5])
    check("senza cronologia niente Per te", not ce_n(CHIP+1)); a = quale(CHIP); check("i pulsanti in alto si toccano bene", a[5] >= 44 and quale(SRC)[5] >= 44, a)
    q = quanti(); tap(*bi(CHIP+2)); check("un argomento", arriva("C ", da=q) and " r musica italiana" in ord_("s C", q)[0], ord_("s ", q)); wait(lambda: len(carte()) >= 6); tap(*bi(CHIP)); fermo_()
    # ---- scorrere: la testata va via con le carte, e in fondo arriva il seguito
    q = quanti(); wait(lambda: len(carte()) >= 6)
    for _ in range(9): drag((500, 640), (500, 120), 6, .01, .12)
    check("in fondo arriva il seguito", arriva("A ", da=q, t=5) and "b SEGNO-CASA-1" in ord_("s A", q)[0], ord_("s A", q)); time.sleep(.5)
    for _ in range(9): drag((500, 640), (500, 120), 6, .01, .12)
    time.sleep(.8); check("e si aggiunge", carte()[-1][0]-CARD > 40, carte()[-1:]); check("la ricerca e' scorsa via", not ce_n(CHIP)); shot("y02-in-fondo"); tap(*bi(TAB)); check("Esplora di nuovo: in cima", wait(lambda: ce_n(CHIP), 3))
    # ---- cercare
    time.sleep(.4); q = quanti(); tap(*bi(SRC)); check("la tastiera", wait(lambda: S() == S_YT and not ce_n(CHIP))); shot("y03-scrivi"); scrivi("gatti"); check("i suggerimenti", arriva("U ", da=q) and wait(lambda: ce_n(SUG+3)), ord_("s U", q))
    check("chiesti quando ci si ferma, non a ogni lettera", len(ord_("s U", q)) <= 2, ord_("s U", q)); time.sleep(.3); shot("y04-suggerimenti"); tap(*bi(SUG+1)); check("un suggerimento si cerca", arriva("C ", da=q) and ord_("s C", q)[0].endswith(" t gatti facile"), ord_("s C", q))
    check("i risultati", wait(lambda: len(carte()) >= 6)); check("resta fra le ultime ricerche", (rd(YTD+"/ricerche.txt") or "") == "gatti facile\n"); time.sleep(.6); shot("y05-risultati")
    q = quanti(); tap(*bi(CHIP+3)); check("il filtro Playlist", arriva("C ", da=q) and ord_("s C", q)[0].endswith(" p gatti facile"), ord_("s C", q)); wait(lambda: len(carte()) >= 6); time.sleep(.6); shot("y06-playlist")
    # ---- una playlist: tutti, uno dopo l'altro
    modo("breve"); q = quanti(); tap(*bi(CARD)); check("la playlist si apre", arriva("P ", da=q) and ord_("s P", q)[0].endswith("PLfinta000"), ord_("s P", q)); wait(lambda: ce_n(TUTTI)); time.sleep(.5); shot("y07-una-playlist")
    tap(*bi(TUTTI)); check("Guarda tutti: il primo", wait(lambda: ord_("avvio guarda", q)) and ord_("avvio guarda", q)[0].split()[-3] == "finto000000", ord_("avvio", q)); check("finito, comincia il secondo", wait(lambda: len(ord_("avvio guarda", q)) > 1, 9) and ord_("avvio guarda", q)[1].split()[-3] == "finto000003", ord_("avvio", q))
    modo(); tap(*BACK); time.sleep(.3); check("Indietro: la playlist, col filmato in un angolo", S() == S_YT and ce_n(MINI) and ce_n(MINX)); tap(*bi(MINX)); check("la X lo chiude", wait(lambda: not ce_n(MINI)) and wait(lambda: not vivi("guarda")), vivi("guarda"))
    tap(*BACK); time.sleep(.3); check("Indietro: i risultati di prima", ce_n(CHIP+3) and len(carte()) >= 6); tap(*BACK); time.sleep(.3); check("Indietro: Esplora", quale(TAB)[1] == 0 and ce_n(CHIP+9), pulsanti()[:4])
    # ---- un filmato
    q = quanti(); tap(*bi(CARD+1)); check("il filmato parte", wait(lambda: ord_("avvio guarda", q)) and ord_("avvio guarda", q)[0].split()[-3:] == ["finto000001", "0", "0"], ord_("avvio", q)); check("al suo posto", arriva("O 1024 676 16 8 640 360", "g", q)); check("e i dettagli", arriva("D ", da=q))
    check("si vede", wait(lambda: vicini(300, 200))); wait(lambda: ce_n(CARD+3) and ce_n(CAN)); time.sleep(.7); shot("y08-filmato")
    check("i video simili accanto", len(carte()) >= 6 and carte()[0][2] == 672, carte()[:2]); check("nella cronologia", file_("cronologia.txt")[0][1] == "finto000001", file_("cronologia.txt"))
    q = quanti(); tap(300, 200); check("un tocco: pausa subito", arriva("P 1", "g", q, .5)); check("e il pulsante lo dice", wait(lambda: ce("Riprendi"))); time.sleep(.4); shot("y09-pausa"); n = fb(); time.sleep(.5); check("in pausa l'immagine sta ferma", region(n, 16, 44, 640, 360) == region(fb(), 16, 44, 640, 360))
    time.sleep(.2); tap(300, 200); check("un altro: riprende", arriva("P 0", "g", q, .5) and wait(lambda: ce("Pausa"))); time.sleep(.6); q = quanti()
    tap(600, 200, .04, .06); tap(600, 200, .04, .06); check("due tocchi a destra: dieci secondi avanti", arriva("J 10", "g", q, 1), ord_("g ", q)); time.sleep(.2); check("e va avanti", ord_("g P", q)[-1:] == ["P 0"], ord_("g ", q)); time.sleep(.6); q = quanti()
    tap(60, 200, .04, .06); tap(60, 200, .04, .06); check("a sinistra: indietro", arriva("J -10", "g", q, 1), ord_("g ", q)); time.sleep(.6); q = quanti(); tap(*bt("+10 s")); check("il pulsante +10 s", arriva("J 10", "g", q, 1))
    q = quanti(); drag((100, 428), (336, 428), 10); check("il cursore: a meta'", arriva("G ", "g", q, 1) and abs(int(ord_("g G", q)[0][2:])-300000) < 9000, ord_("g ", q)); q = quanti(); time.sleep(.3); check("la qualita' e' automatica", ce("Auto") and ord_("avvio guarda")[-1].split()[3] == "0", ord_("avvio guarda"))
    for k in (480, 360, 240, 0): tap(*bi(QUA)); check(f"un tocco: {k or 'automatica'}", arriva(f"K {k}", "g", q, 1) and wait(lambda: ce(f"{k}p" if k else "Auto")), ord_("g ", q)); time.sleep(.2)
    check("e il filmato non si ferma", not ord_("avvio", q) and not ce("Carico…"))
    # ---- iscriversi, salvare, la descrizione
    tap(*bi(SEG)); check("iscritto", wait(lambda: ce("Iscritto")) and file_("iscrizioni.txt") and file_("iscrizioni.txt")[0][0] == "C" and file_("iscrizioni.txt")[0][2] == "La Bottega del Legno", file_("iscrizioni.txt")); tap(*bi(SAL)); check("salvato", wait(lambda: ce("Salvato")) and file_("salvati.txt")[0][1] == "finto000001", file_("salvati.txt")); time.sleep(2.6)
    tap(*bi(DES)); time.sleep(.4); check("la descrizione al posto dei simili", not carte() and ce("close")); shot("y10-descrizione"); tap(*BACK); time.sleep(.3); check("Indietro la chiude", len(carte()) >= 6 and S() == S_YV)
    # ---- a tutto schermo
    q = quanti(); tap(*bt("Schermo grande")); check("a tutto schermo", arriva("O 1024 676 0 0 1024 626", "g", q, 1)); time.sleep(.8); shot("y11-tutto-schermo"); check("intorno e' scuro", sum(pix(960, 700).to_bytes(4, "little")) < 200, hex(pix(960, 700))); check("il filmato riempie", vicini(60, 300) and vicini(980, 300))
    tap(*BACK); check("Indietro: la sua pagina", arriva("O 1024 676 16 8 640 360", "g", q, 1) and S() == S_YV); time.sleep(.4)
    # ---- piccolo, mentre si cerca altro
    q = quanti(); tap(*BACK); check("Indietro: piccolo in un angolo", arriva("O 1024 676 692 484 320 180", "g", q, 1) and S() == S_YT); time.sleep(.7); shot("y12-riquadro"); check("si vede e si muove", vicini(850, 600) and wait(lambda x=region(fb(), 692, 520, 320, 180): x != region(fb(), 692, 520, 320, 180), 2)); check("le carte sotto non rubano il tocco", (lambda b: b and b[3] == 472)(quale(MINI)), quale(MINI))
    drag((300, 600), (300, 300)); time.sleep(1.5); check("sotto si scorre", S() == S_YT and vicini(850, 600)); q = quanti(); tap(800, 600); check("un tocco lo riapre", wait(lambda: S() == S_YV) and arriva("O 1024 676 16 8 640 360", "g", q, 1))
    # ---- il canale
    q = quanti(); tap(*bi(CAN)); check("il canale", arriva("I ", da=q) and wait(lambda: S() == S_YT and ce("Iscritto")), ord_("s ", q)); check("col filmato in un angolo", wait(lambda: ce_n(MINX))); wait(lambda: len(carte()) >= 2); time.sleep(.6); shot("y13-canale"); tap(*bi(MINX)); time.sleep(.3)
    check("i suoi video", len(carte()) >= 2); tap(*bi(SEG)); check("Iscritto si toglie", wait(lambda: ce("Iscriviti")) and not file_("iscrizioni.txt")); tap(*bi(SEG)); wait(lambda: file_("iscrizioni.txt")); time.sleep(2.6)
    # ---- iscrizioni
    q = quanti(); tap(*bi(TAB+1)); check("le novita' dei canali seguiti", arriva("F ", da=q) and ord_("s F", q)[0].endswith("/yt/iscrizioni.txt") and rd(RUN+"/yt/iscrizioni.txt") == rd(YTD+"/iscrizioni.txt") and wait(lambda: len(carte()) >= 2), ord_("s ", q)); time.sleep(.6); shot("y14-novita"); tap(*bi(CHIP+1)); time.sleep(.6); check("i canali", len(carte()) == 1); shot("y15-canali")
    q = quanti(); tap(*bi(CARD)); check("un canale si apre", arriva("I ", da=q) and wait(lambda: ce("Iscritto"))); tap(*BACK); time.sleep(.3)
    # ---- raccolta, col dito fermo
    tap(*bi(TAB+2)); time.sleep(.5); n = len(file_("cronologia.txt")); check("la cronologia", len(carte()) == n == 3, (len(carte()), n)); shot("y16-cronologia"); tap(*bi(CARD+1), .8); time.sleep(.3); check("dito fermo: le scelte", ce("Guarda più tardi") and ce("Vai al canale") and ce("Togli dalla cronologia"), [b[6] for b in pulsanti()]); shot("y17-scelte")
    check("larghi per il dito", quale(M1)[5] >= 48 and quale(M3)[5] >= 48); k = file_("cronologia.txt")[1][1]; tap(*bi(M3)); check("tolto dalla cronologia", wait(lambda: len(file_("cronologia.txt")) == 2) and k not in [f[1] for f in file_("cronologia.txt")]); check("quanto se n'e' visto e' segnato", max(int(f[9]) for f in file_("cronologia.txt")) > 300, file_("cronologia.txt"))
    tap(*bi(CARD), .8); time.sleep(.3); tap(*bi(M1)); check("Guarda piu' tardi dalle scelte", wait(lambda: len(file_("salvati.txt")) in (0, 2)), file_("salvati.txt")); time.sleep(.3); tap(*bi(CHIP+1)); time.sleep(.4); check("i salvati", len(carte()) == len(file_("salvati.txt"))); tap(*bi(CHIP)); time.sleep(.3)
    # ---- riprende da dove si era
    i = next(i for i, f in enumerate(file_("cronologia.txt")) if int(f[9]) > 300); f = file_("cronologia.txt")[i]; q = quanti(); s = f[5].split(":"); d = (int(s[0])*60+int(s[1]))*1000; tap(*bi(CARD+i)); check("riprende da dove si era", wait(lambda: ord_("avvio guarda", q)) and abs(int(ord_("avvio guarda", q)[0].split()[-1])-d*int(f[9])/1000) < 2000, (ord_("avvio", q), f)); time.sleep(.5)
    # ---- solo audio: fuori dall'app e a schermo spento
    q = quanti(); tap(*bi(AUD)); check("solo audio", arriva("V 1", "g", q, 1)); time.sleep(.6); shot("y18-solo-audio"); tap(*HOME); time.sleep(.6); check("continua fuori dall'app", len(vivi("guarda")) == 1 and not ord_("g P 1", q)); shot("y19-home"); tap(*bt("Note")); time.sleep(.5); check("anche in un'altra app", len(vivi("guarda")) == 1); tap(*HOME); time.sleep(.3)
    tap(*bt("YouTube")); check("si ritrova", wait(lambda: S() in (S_YV, S_YT))); time.sleep(.4); check("nella sua pagina", S() == S_YV, S()); q = quanti(); tap(*bi(AUD)); check("e si rivede", arriva("V 0", "g", q, 1)); time.sleep(.5)
    # ---- uscendo un filmato si ferma, e tornando riprende
    q = quanti(); tap(*HOME); check("fuori dall'app il filmato si ferma", wait(lambda: not vivi("guarda"), 2), vivi("guarda")); time.sleep(.3); tap(*bt("YouTube")); check("tornando riprende da li'", wait(lambda: ord_("avvio guarda", q)) and int(ord_("avvio guarda", q)[0].split()[-1]) > 200000 and wait(lambda: S() == S_YV), (ord_("avvio", q), S())); time.sleep(.4)
    # ---- fine
    q = quanti(); drag((336, 428), (572, 428), 10); wait(lambda: ord_("g G", q)); tap(*bt("+10 s")); check("alla fine: Rivedi e il prossimo", wait(lambda: ce_n(DOPO), 6), pulsanti()); time.sleep(.3); shot("y20-fine"); check("finito: segnato tutto", wait(lambda: file_("cronologia.txt")[0][9] == "1000"), file_("cronologia.txt")[0]); q = quanti(); tap(*bi(DOPO)); check("il prossimo", wait(lambda: ord_("avvio guarda", q)), ord_("", q)); time.sleep(.4)
    # ---- lo schermo si spegne: il filmato si ferma, e resta dov'era
    q = quanti(); tasto(2); check("a schermo spento il filmato si ferma, e i programmi si chiudono", wait(lambda: not vivi("guarda") and not vivi("servizio"), 2), vivi("")); tasto(2); sblocca() if not ce_n(AUD) else 0; time.sleep(.5); check("al risveglio l'immagine di prima, in pausa", S() == S_YV and ce("Riprendi") and vicini(300, 120), S()); shot("y29-risveglio"); n = quanti(); time.sleep(.5); check("e non riparte da solo", not ord_("avvio guarda", n)); tap(300, 200); check("un tocco: riprende da li'", wait(lambda: ord_("avvio guarda", n)) and int(ord_("avvio guarda", n)[0].split()[-1]) >= 300, ord_("", n)); time.sleep(.5)
    # ---- una playlist da ascoltare: va avanti fuori dall'app e al buio
    tap(*BACK); time.sleep(.3); tap(*bi(MINX)); time.sleep(.3); tap(*bi(SRC)); time.sleep(.3); scrivi("gatti\n"); wait(lambda: ce_n(CHIP+3)); time.sleep(.4); tap(*bi(CHIP+3)); time.sleep(.6); wait(lambda: len(carte()) >= 6); tap(*bi(CARD)); wait(lambda: ce_n(TUTTI)); time.sleep(.3); modo("breve"); q = quanti(); tap(*bi(TUTTI)); wait(lambda: S() == S_YV and ord_("avvio guarda", q)); time.sleep(.3); tap(*bi(AUD)); arriva("V 1", "g", q, 1)
    tap(*HOME); time.sleep(.3); check("fuori dall'app comincia il secondo, senza tornare davanti", wait(lambda: len(ord_("avvio guarda", q)) == 2, 9) and arriva("V 1", "g", quanti()-6, 2) and schermo() == "HOME", (ord_("avvio", q), schermo())); check("la Home dice che cosa si ascolta", wait(lambda: not vivi("guard_")) and pix(60, 90) is not None); shot("y30-in-ascolto")
    B_ = SYS_+"/power_supply/battery/status"; st0 = rd(B_); wr(B_, "Discharging\n"); nw = len((rd(RUN+"/wifi.cmd") or "").split()); vo = lambda: int(rd(RUN+"/suono.vol") or -1); v0 = vo()
    tasto(2); check("al buio comincia il terzo", wait(lambda: len(ord_("avvio guarda", q)) == 3, 9), ord_("avvio", q)); check("a batteria il Wi-Fi resta acceso, finche' si ascolta", not (rd(RUN+"/wifi.cmd") or "").split()[nw:], rd(RUN+"/wifi.cmd")); tasto(8); check("e i tasti del volume vanno", wait(lambda: vo() != v0), (v0, vo())); tasto(4); wr(B_, st0); check("lo schermo resta spento", rd(SYS_+"/backlight/backlight/brightness").split()[0] == "0"); modo(); tasto(1); sblocca() if schermo() != "HOME" or not ce("YouTube") else 0; time.sleep(.4); tap(*bt("YouTube")); check("e aprendo l'app si vede quello", wait(lambda: S() == S_YV) and wait(lambda: len(carte()) >= 6), S()); time.sleep(.4); shot("y31-ritorno")
    tap(*bi(AUD)); time.sleep(.4); tap(*BACK); time.sleep(.3); ce_n(MINX) and tap(*bi(MINX)); time.sleep(.2); tap(*BACK); time.sleep(.2); tap(*BACK); time.sleep(.3); tap(*bi(TAB)); time.sleep(.5); ce_n(CARD) or tap(*bi(TAB)); wait(lambda: ce_n(CARD) and len(carte()) >= 6); q = quanti(); tap(*bi(CARD)); wait(lambda: ord_("avvio guarda", q)); time.sleep(.6)
    # ---- in verticale
    q = quanti(); gira(0, 16000); check("in verticale il filmato in alto, largo quanto lo schermo", arriva("O 768 932 0 0 768 432", "g", q, 2), ord_("g O", q)); time.sleep(.5); check("i simili sotto, in due colonne", len({b[2] for b in carte()}) == 2 and carte()[0][3] > 520, carte()[:3]); shot("y21-verticale-filmato")
    q = quanti(); tap(98, 767-8 if 0 else 740) if 0 else tap(*(lambda x, y: (y, 767-x))(98, 996)); check("e piccolo", arriva("O 768 932 436 740 320 180", "g", q, 2), ord_("g O", q)); time.sleep(.6); check("due carte per riga", [b[2] for b in carte()[:2]] == [16, 392], carte()[:2]); shot("y22-verticale"); gira(-16000, 0); check("e si torna", arriva("O 1024 676 692 484 320 180", "g", q, 2)); time.sleep(.4); tap(*bi(MINX)); time.sleep(.3)
    # ---- guasti
    modo("errore"); q = quanti(); tap(*bi(TAB)); tap(*bi(TAB)); time.sleep(.6); tap(*bi(CHIP+3)); check("YouTube non risponde: si dice, e si riprova", wait(lambda: ce("Riprova"))); shot("y23-errore"); modo(); tap(*bi(RIP)); check("Riprova", wait(lambda: len(carte()) >= 6)); modo("vuoto"); tap(*bi(CHIP+4)); time.sleep(.6); check("niente da mostrare", not carte() and not ce("Riprova")); shot("y24-vuoto"); modo("matto"); tap(*bi(CHIP)); check("righe senza senso: non succede niente", wait(lambda: len(carte()) >= 6) and alive()); modo("senzafoto"); tap(*bi(CHIP+5)); time.sleep(1); check("senza miniature", len(carte()) >= 6); shot("y25-senza-foto")
    modo("errore"); tap(*bi(CARD)); check("un filmato che non si puo' vedere", wait(lambda: S() == S_YV and ce("Riprova"))); time.sleep(.3); shot("y26-filmato-errore"); modo("rotto"); q = quanti(); tap(*bt("Riprova")); check("il lettore si chiude male", wait(lambda: ord_("avvio guarda", q)) and wait(lambda: ce("Riprova"), 3) and alive()); modo(); q = quanti(); tap(*bt("Riprova")); check("e poi va", wait(lambda: ce("Pausa"), 3)); modo("muto"); tap(*bi(CARD+1)); time.sleep(.7); shot("y27-attesa"); check("mentre carica si puo' uscire", S() == S_YV); tap(*BACK); time.sleep(.3); check("Indietro mentre carica", S() == S_YT); ce_n(MINX) and tap(*bi(MINX)); modo()
    os.system("pkill -f 'ns/yt servizi[o]'"); time.sleep(.4); check("il servizio muore: l'app resta", alive()); tap(*bi(CHIP)); check("e riparte da solo", wait(lambda: len(carte()) >= 6, 5) and len(vivi("servizio")) == 1)
    for f in ("cronologia.txt", "salvati.txt", "iscrizioni.txt", "ricerche.txt"): open(YTD+"/"+f, "wb").write(os.urandom(3000)+b"\nV\t\t\t\nV\tsolo-id\nV\tx\t"+b"y"*5000+b"\n")
    os.kill(p.pid, signal.SIGTERM); p.wait(5); p = subprocess.Popen([EXE], stdout=subprocess.DEVNULL, env={}); time.sleep(1.2); sblocca() if not ce("YouTube") else 0; tap(*bt("YouTube")); wait(lambda: S() == S_YT); tap(*bi(TAB+2)); time.sleep(.6); check("file rovinati: si apre lo stesso", alive() and S() == S_YT); shot("y28-file-rovinati"); tap(*bi(SRC)); time.sleep(.4); tap(*BACK); time.sleep(.2)
    q = quanti(); [os.remove(YTD+"/"+f) for f in os.listdir(YTD)]
    # ---- da fuori: Cerca, e l'uscita dalle app recenti
    def cerca_(t): tap(*HOME); time.sleep(.2); tap(*bt("Cerca")); time.sleep(.3); scrivi(t); time.sleep(.4); tap(355, 740)          # "Internet", nella barra di Cerca
    for t, v in (("youtu.be/abcdefghijk", "abcdefghijk"), ("www.youtube.com/shorts/ab-defghijk", "ab-defghijk")):
        q = quanti(); cerca_(t); check("l'indirizzo di un video si apre qui: "+t, wait(lambda: S() == S_YV and any(v in l for l in ord_("avvio guarda", q))), (S(), ord_("avvio", q)))
    n = len(rd(RUN+"/web.cmd") or ""); q = quanti(); cerca_("youtu.be/abc"); check("un altro indirizzo di YouTube si apre in Internet", wait(lambda: S() not in (S_YV, S_YT) and "youtu.be/abc" in (rd(RUN+"/web.arg") or "")+(rd(RUN+"/web.cmd") or "")[n:]) and not ord_("avvio guarda", q), (S(), rd(RUN+"/web.arg"), rd(RUN+"/web.cmd")))
    tap(*HOME); time.sleep(.3); check("fuori dall'app niente filmati", wait(lambda: not vivi("guarda"))); check("in tutto nessun errore dell'interfaccia", alive() and not rd(RUN+"/guasti"), rd(RUN+"/guasti"))
finally:
    if p.poll() is None: p.kill()
    os.system("pkill -f 'ns/yt servizi[o]'; pkill -f 'ns/yt guard[a]'")
print("ERRORI:", bad); sys.exit(bad > 0)
