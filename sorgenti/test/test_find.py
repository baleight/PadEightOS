#!/usr/bin/env python3
"""Prova Cerca (find.h): app, conti, impegni, note, libri, musica, radio, podcast, video e preferiti trovati mentre si scrive; che
cosa apre un tocco, dove torna Indietro, i pulsanti che cercano fuori. In prova l'elenco dei risultati e' anche in run/trovati, una
riga "tipo|testo|dettaglio" (= conto, A app, N nota, F preferito; per quelli delle app la scritta a destra: TIPI li abbrevia).
Stessi strumenti e argomenti di test_ipadui.py."""
import os
_s = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "test_ipadui.py"), encoding="utf-8").read()
exec(compile(_s[:_s.index("p = subprocess.Popen([EXE]")], "test_ipadui.py", "exec"))
import datetime
ARC = RUN+"/arc"; shutil.rmtree(DOC, ignore_errors=True); shutil.rmtree(ARC, ignore_errors=True)
for d in (DOC+"/Libri", ARC+"/Musica/Album del mare", ARC+"/Video"): os.makedirs(d)
def scr(p, s): open(p, "w", encoding="utf-8").write(s)
scr(DOC+"/nota-1.txt", "Lista della spesa\n[ ] pane\n[x] latte fresco\n[ ] uova\n")
scr(DOC+"/nota-2.txt", "Vacanze in città\nPrenotare il treno per Bologna e chiamare l'albergo vicino alla stazione, quello con il giardino grande e la colazione compresa nel prezzo\nPerché no?\n")
scr(DOC+"/nota-3.txt", "americani\r\nseconda riga\r\nparola cercata qui\r\n")
g = datetime.datetime.now(datetime.timezone.utc).date(); dom, ieri = g+datetime.timedelta(1), g-datetime.timedelta(1)
scr(DOC+"/agenda.txt", f"{ieri} Riunione vecchia a Bologna\n{dom} 15:30 Riunione nuova a Bologna\n{dom} Compleanno di Anna\n1940-02-29 Anniversario antico\n-123-45-67 Anniversario sbagliato\n")
scr(DOC+"/preferiti.txt", "https://www.debian.org/\tDebian, il sistema\nhttps://it.wikipedia.org/\tWikipedia\n")
scr(DOC+"/podcast.txt", "Storia in breve|http://feed/storia?x=1\n")
scr(DOC+"/Libri/La Divina Commedia - Dante Alighieri.txt", "# Inferno\nNel mezzo del cammin\n" * 30)
open(ARC+"/Musica/Album del mare/Canzone di giugno.mp3", "wb").write(b"\xff\xfb\x90\x00" + bytes(4000))
open(ARC+"/Video/Mare calmo.ipv", "wb").write(b"IPV1"+struct.pack("<HHII", 640, 360, 20, 20*754)+bytes(64))
scr(RUN+"/ns/musica", f'#!/bin/sh\nwhile read -r l; do echo "$l" >>{RUN}/mus.cmd; done\n'); os.chmod(RUN+"/ns/musica", 0o755)
scr(RUN+"/ns/yt", f"#!{sys.executable} -IS\n"+open(os.path.dirname(os.path.abspath(__file__))+"/yt_finto.py", encoding="utf-8").read()); os.chmod(RUN+"/ns/yt", 0o755)       # il programma di YouTube, finto
for f in ("trovati", "web.arg", "web.cmd", "leggi.arg", "mus.cmd", "video.arg", "wifi.ok"):
    if os.path.exists(RUN+"/"+f): os.remove(RUN+"/"+f)
CERCA, CAMPO, INT, WIKI, DIZ, YT, MAPPE, TAST, CANC, INVIO = (796, 72), (500, 68), (355, 740), (744, 740), (893, 740), (489, 740), (613, 740), (944, 740), (944, 447), (936, 563)
riga = lambda i, x=400: (x, 100+i*56+28)
TIPI = {"Agenda": "D", "Contatto": "C", "Posta": "E", "Libro": "L", "Brano": "M", "Radio": "R", "Podcast": "P", "Video": "V"}
def tr(): return [[TIPI.get(x[0], x[0])]+x[1:] for x in (l.split("|") for l in (rd(RUN+"/trovati") or "").split("\n")[:-1])]
def tipi(): return "".join(r[0] for r in tr())
def titolo(): return region(fb(), 330, 4, 340, 30)
def cerca(s, apri=True):
    if apri: tap(*HOME); tap(*CERCA); time.sleep(.2)
    else: tap(*CAMPO); [tap(*CANC, after=.05) for _ in range(40)]
    scrivi(s); time.sleep(.15); return tr()
p = subprocess.Popen([EXE], stdout=subprocess.DEVNULL, env={})
try:
    time.sleep(.8); shot("f00-home"); casa = fb(); tap(*CERCA); time.sleep(.3); shot("f01-vuota"); T = titolo(); check("il pulsante apre Cerca", region(casa, 0, 100, 1024, 300) != region(fb(), 0, 100, 1024, 300))
    scrivi("latt"); time.sleep(.2); check("una nota, dalla riga giusta e senza casella", tr() == [["N", "latte fresco", "Lista della spesa"]], tr()); shot("f02-latte")
    r = cerca("citta", 0); check("senza accento trova \"città\"", ["N", "Vacanze in città", ""] in r and ["A", "Mappe", ""] in r, r)
    r = cerca("can", 0); check("solo all'inizio delle parole (non \"americani\")", [x[:2] for x in r] == [["A", "YouTube"], ["A", "Musica"], ["A", "SpotifEight"], ["M", "Canzone di giugno"]], r)
    r = cerca("bologna riu", 0); check("piu' parole insieme, prima gli impegni futuri", [x[1] for x in r] == ["Riunione nuova a Bologna", "Riunione vecchia a Bologna"] and r[0][2].endswith(", ore 15:30") and str(dom.day) in r[0][2], r)
    r = cerca("domani", 0); check("impegni di domani", sorted(x[1] for x in r) == ["Compleanno di Anna", "Riunione nuova a Bologna"], r)
    r = cerca("anniversario", 0); check("anche prima del 1970, e una data senza senso non fa danni", ["D", "Anniversario antico", "Giovedì 29 febbraio 1940"] in r and len(r) == 2, r)
    r = cerca("bologna", 0); check("impegni e note", tipi() == "DDN", r); shot("f03-bologna")
    r = cerca("mare", 0); check("musica (dal nome dell'album) e video con la durata", r == [["M", "Canzone di giugno", "Album del mare"], ["V", "Mare calmo", "12:34"]], r)
    r = cerca("dante", 0); check("un libro, con l'autore a parte", r == [["L", "La Divina Commedia", "Dante Alighieri"]], r)
    r = cerca("rai", 0); check("le radio", tipi() == "RRR", r); r = cerca("storia", 0); check("i podcast seguiti", r == [["P", "Storia in breve", ""]], r)
    r = cerca("debian", 0); check("i preferiti", r == [["F", "Debian, il sistema", "https://www.debian.org/"]], r)
    r = cerca("sve", 0); check("le parti di un'app", ["A", "Sveglia", ""] == r[0], r); r = cerca("luminosita", 0); check("un'app da un altro nome", r == [["A", "Sistema", ""]], r)
    r = cerca("12x3,5", 0); check("un conto", r[:1] == [["=", "= 42", ""]], r); shot("f04-conto"); r = cerca("7-2x3", 0); check("precedenza della moltiplicazione", r[:1] == [["=", "= 1", ""]], r)
    r = cerca("2048", 0); check("un numero da solo non e' un conto", r == [["A", "2048", ""]], r); r = cerca("5/", 0); check("un conto a meta' non dice niente", r == [], r); r = cerca("8/(1+3)", 0) if "(" in IT else cerca("8/4-1", 0); check("divisione", r[:1] in ([["=", "= 2", ""]], [["=", "= 1", ""]]), r)
    r = cerca("zzz", 0); check("niente trovato", r == [], r); shot("f05-niente")
    # aprire
    r = cerca("latte"); tap(*riga(0)); time.sleep(.4); check("un tocco apre la nota", titolo() != T); shot("f06-nota"); tap(*TAST); time.sleep(.3); scrivi("z"); check("il cursore e' sulla parola trovata", wait(lambda: "[x] zlatte" in (rd(DOC+"/nota-1.txt") or ""), 5), rd(DOC+"/nota-1.txt"))
    tap(*CANC); tap(*TAST); time.sleep(.2); tap(*BACK); time.sleep(.4); shot("f07-tornati"); check("Indietro torna ai risultati", titolo() == T and wait(lambda: tr() and tr()[0][1] == "latte fresco", 3), tr())
    r = cerca("cercata"); tap(*riga(0)); time.sleep(.4); tap(*BACK); time.sleep(.3); check("nota coi ritorni a capo di Windows", titolo() == T)
    r = cerca("riunione nuova"); tap(*riga(0)); time.sleep(.4); shot("f08-agenda"); check("un impegno apre il suo giorno", titolo() != T); tap(*BACK); time.sleep(.3); check("e Indietro torna", titolo() == T)
    r = cerca("commedia"); tap(*INVIO); time.sleep(.5); shot("f09-libro"); check("Invio apre il primo", titolo() != T and "Commedia" in (rd(DOC+"/.letture") or "Commedia")); tap(*BACK); time.sleep(.4); check("dal libro si torna qui", titolo() == T)
    r = cerca("mare"); tap(*riga(0)); check("un brano si ascolta", wait(lambda: "G 0" in (rd(RUN+"/mus.cmd") or ""), 3), rd(RUN+"/mus.cmd")); tap(*BACK); time.sleep(.3); tap(*riga(1)); check("un video si apre", wait(lambda: (rd(RUN+"/video.arg") or "").endswith("Mare calmo.ipv"), 3), rd(RUN+"/video.arg")); tap(*BACK); time.sleep(.5); check("dal video si torna qui", titolo() == T); shot("f10-dopo-video")
    r = cerca("debian"); tap(*riga(0)); check("un preferito si apre in Internet", wait(lambda: rd(RUN+"/web.arg") == "https://www.debian.org/", 4), rd(RUN+"/web.arg"))
    r = cerca("scacchi"); tap(*riga(0)); time.sleep(.6); shot("f11-scacchi"); check("un gioco", titolo() != T); r = cerca("12x3,5"); tap(*riga(0)); time.sleep(.3); shot("f12-calcolo"); tap(*BACK); time.sleep(.2)
    r = cerca("timer"); tap(*riga(0)); time.sleep(.3); a = fb(); tap(*HOME); tap(*OROL); time.sleep(.3); check("Timer apre quella parte dell'Orologio", region(a, 480, 716, 530, 50) == region(fb(), 480, 716, 530, 50)); shot("f13-timer"); tap(380, 740)
    # cercare fuori
    r = cerca("città è"); tap(*INT); check("Internet: parole con le percentuali", wait(lambda: " https://html.duckduckgo.com/html/?kl=it-it&q=citt%C3%A0%20%C3%A8" in (rd(RUN+"/web.cmd") or ""), 4), rd(RUN+"/web.cmd")); time.sleep(.3)
    r = cerca("repubblica.it"); tap(*INVIO); check("un indirizzo si apre com'e'", wait(lambda: " https://repubblica.it" in (rd(RUN+"/web.cmd") or ""), 4), rd(RUN+"/web.cmd"))
    r = cerca("firenze"); tap(*WIKI); check("Wikipedia", wait(lambda: "|wc|firenze" in (rd(RUN+"/leggi.arg") or ""), 4), rd(RUN+"/leggi.arg")); time.sleep(.5); shot("f14-wiki"); tap(*BACK); time.sleep(.3); check("da Wikipedia si torna qui", titolo() == T); tap(*DIZ); check("Dizionario", wait(lambda: "|dc|firenze" in (rd(RUN+"/leggi.arg") or ""), 4), rd(RUN+"/leggi.arg"))
    tap(*BACK); time.sleep(.3); tap(*YT); check("YouTube", wait(lambda: " t firenze\n" in (rd(RUN+"/ns/yt.cmd") or ""), 4), rd(RUN+"/ns/yt.cmd")); time.sleep(.6); shot("f14b-youtube"); tap(*BACK); time.sleep(.3); check("da YouTube si torna qui", titolo() == T)
    r = cerca("firenze"); tap(*MAPPE); time.sleep(.5); check("Mappe", titolo() != T and p.poll() is None); shot("f15-mappe")
    # gesto, tastiera, elenco lungo, testo lungo
    tap(*HOME); time.sleep(.3); drag((512, 300), (520, 560)); time.sleep(.3); check("dalla Home, il dito in giu' apre Cerca", titolo() == T); tap(*HOME); drag((512, 560), (520, 300)); time.sleep(.2); check("in su no", titolo() != T); tap(*HOME)
    r = cerca("a"); check("tanti risultati, ma non troppi", 10 < len(r) <= 48, len(r)); shot("f16-tanti"); a = fb(); drag((500, 380), (500, 150)); time.sleep(.8); check("l'elenco scorre", region(a, 40, 110, 600, 280) != region(fb(), 40, 110, 600, 280)); tap(777, 680); time.sleep(.2); shot("f17-senza-tastiera"); check("la tastiera si chiude col suo tasto", region(a, 0, 430, 1024, 270) != region(fb(), 0, 430, 1024, 270)); tap(*CAMPO)
    scrivi("bcdefghi"*9); check("testo troppo lungo: si ferma", p.poll() is None); shot("f18-lungo")
    r = cerca("latte"); os.remove(DOC+"/nota-1.txt"); tap(*riga(0)); time.sleep(.4); check("nota sparita nel frattempo: un avviso", titolo() == T and p.poll() is None)
    put(0, 0, 0, 0, 0); check("ancora viva", p.poll() is None)
finally:
    p.kill(); p.wait(); subprocess.run(["pkill", "-f", RUN+"/ns/"])
print("ERRORI:", bad); sys.exit(bad != 0)
