#!/usr/bin/env python3
"""Prova il lettore di SpotifEight col programma yt finto: coda, testo, timer, album, radio (il resto in test_ascolto2.py). Stessi strumenti e
argomenti di test_ipadui.py; il programma vero si prova con test_yt_brani.py."""
import os
exec(compile(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "spe_testa.py"), encoding="utf-8").read(), "spe_testa.py", "exec"))
def a_(da=0): return [" ".join(l.split()[1:]) for l in righe_()[da:] if re.match(r"a\d", l)]          # "brano000001 P 1"
def dice(t, da=0, s=4): return wait(lambda: any(t in l for l in a_(da)), s)
def coda(): return [f[1] for f in file_("coda.txt")]
def chi(): return suona()[0] if len(suona()) == 1 else suona()
def in_coda(): return serie(X["SQ"])
try:
    time.sleep(1); sblocca() if not ce("SpotifEight") else 0; tap(*bt("SpotifEight")); wait(lambda: ce_n(X["SV"]+4)); SV, SM, CHIP, TAB = X["SV"], X["SM"], X["SCHIP"], X["STAB"]; time.sleep(.5)
    # ---- un brano dalla pagina iniziale: suona, e dietro c'e' la sua radio
    q = quanti(); tap(*bi(SV+1)); check("il brano parte", wait(lambda: avviati(q) == [ident(1)]), righe_()[q:]); check("la radio va in coda", arriva("R ", da=q) and ord_("b R", q)[0].endswith(ident(1)), ord_("b", q)); check("le parti da saltare si chiedono", arriva("S ", da=q)); check("il lettore piccolo", wait(lambda: ce_n(X["SMINI"]))); time.sleep(1.2); shot("a01-piccolo")
    tap(*bi(X["STOC"])); check("pausa", dice("P 1", q)); time.sleep(.2); tap(*bi(X["STOC"])); check("e riprende", dice("P 0", q)); tap(*bi(X["SMINI"])); check("In ascolto", wait(lambda: S() == S_SA)); time.sleep(1); shot("a02-ascolto"); check("la coda: lui e la radio", len(in_coda()) >= 9, in_coda()); check("la copertina grande", arriva("448 448", da=q))
    # ---- il cursore, avanti, indietro
    q = quanti(); drag((60, 586), (248, 586), 8); check("il cursore a meta'", dice("G ", q) and abs(int(a_(q)[-1].split()[-1])-90000) < 9000, a_(q)); time.sleep(.3); q = quanti(); tap(*bi(X["SPREV"])); check("Indietro dopo qualche secondo: da capo", dice("G 0", q), a_(q)); time.sleep(.3)
    q = quanti(); tap(*bi(X["SNEXT"])); check("Avanti: il secondo della radio", wait(lambda: avviati(q) == [ident(8)]), righe_()[q:]); check("ne suona uno solo", wait(lambda: suona() == [ident(8)]), suona()); time.sleep(.3); q = quanti(); tap(*bi(X["SPREV"])); check("Indietro subito: quello di prima", wait(lambda: avviati(q) == [ident(1)]), righe_()[q:]); time.sleep(.3)
    # ---- la coda: toccare, spostare, togliere
    q = quanti(); tap(*bi(X["SQ"]+3)); check("un brano della coda", wait(lambda: avviati(q) == [ident(22)]), avviati(q)); time.sleep(.4); b = quale(X["SQM"]+4); x, y = b[2]+b[4]//2, b[3]+b[5]//2; prima = coda(); wait(lambda: len(coda()) > 20, 7); prima = coda(); drag((x, y), (x, y-120), 14, .03); time.sleep(.3); shot("a03-spostato")
    check("la maniglia lo sposta di due posti", wait(lambda: coda()[2] == prima[4] and coda()[3] == prima[2], 7), (prima[:6], coda()[:6])); check("e quello che suona non cambia", suona() == [ident(22)] and rd(SPD+"/punto.txt").split()[1] == "4", (suona(), rd(SPD+"/punto.txt")))
    tap(*bi(X["SQ"]+1), .8); time.sleep(.3); check("il menu della coda", ce("Togli dalla coda"), titolo()); tap(*bt("Togli dalla coda")); check("tolto", wait(lambda: prima[1] not in coda() and len(coda()) == len(prima)-1, 7), coda()[:5])
    # ---- casuale e ripeti
    c0 = coda(); tap(*bi(X["SMESC"])); check("a caso: quello che suona in cima", wait(lambda: coda() != c0 and coda()[0] == ident(22) and sorted(coda()) == sorted(c0), 7), coda()[:5]); tap(*bi(X["SMESC"])); check("e di nuovo in ordine", wait(lambda: coda() == c0, 7), (c0[:5], coda()[:5])); check("sta ancora suonando lui", suona() == [ident(22)])
    # ---- il testo
    q = quanti(); tap(*bi(X["STESTO"])); check("il testo si chiede quando lo si guarda, con titolo e artista", arriva("T ", da=q) and ord_("b T", q)[0].split("\t")[1:] == ["Nina Verdi", "Alba 2"], ord_("b T")); wait(lambda: ce_n(X["SL"]+3)); check("uno solo", len(ord_("b T")) == 1); time.sleep(.6); shot("a04-testo")
    q = quanti(); tap(*bi(X["SL"]+6)); check("un tocco su una riga: si va li'", dice("G 19000", q), a_(q)); time.sleep(1.4); check("la riga segue la musica", not ce_n(X["SL"]), serie(X["SL"])[:3]); shot("a05-testo-segue"); y0 = quale(X["SL"]+8)[3]; time.sleep(3.6); check("e scorre", quale(X["SL"]+8)[3] < y0, (y0, quale(X["SL"]+8)))
    modo("senzatesto"); tap(*bi(X["SNEXT"])); time.sleep(1); check("testo che non c'e'", not serie(X["SL"])); shot("a06-senza-testo"); modo(); tap(*bi(X["SCODA"]))
    # ---- cuore, menu, timer
    time.sleep(.3); tap(*bi(X["SCUORE"])); check("il cuore: nei preferiti", wait(lambda: len(file_("preferiti.txt")) == 1)); tap(*bi(X["STIMER"])); time.sleep(.3); shot("a07-timer"); tap(*bt("30 minuti")); check("il timer si vede", wait(lambda: ce("30 min")), titolo()); tap(*bi(X["STIMER"])); time.sleep(.3); tap(*bt("Niente timer")); check("e si toglie", wait(lambda: ce("Timer")))
    q = quanti(); tap(*bi(X["SART"])); check("il nome porta all'artista", wait(lambda: S() == S_SP) and arriva("UCart", da=q)); wait(lambda: ce_n(X["SSALVA"])); time.sleep(.3)
    # ---- un album intero, uno dietro l'altro senza silenzio
    tap(*BACK); time.sleep(.3); tap(*bi(TAB+1)); time.sleep(.3); tap(*bi(X["SSRC"])); time.sleep(.2); scrivi("album\n"); wait(lambda: ce_n(SV+5)); tap(*bi(CHIP+2)); wait(lambda: ce_n(SV+5)); time.sleep(.4); tap(*bi(SV+2)); wait(lambda: ce_n(X["SPLAY"])); time.sleep(.3)
    modo("corto"); q = quanti(); tap(*bi(X["SPLAY"])); check("Riproduci: il primo dell'album", wait(lambda: avviati(q)[:1] == [ident(18)]), avviati(q)); check("negli ultimi secondi il secondo si prepara", wait(lambda: avviati(q) == [ident(18), ident(19)], 9), avviati(q)); check("fermo", dice(ident(19)+" P 1", q)); tap(*bi(X["SMINI"])); time.sleep(.6)
    n = quanti(); drag((60, 586), (455, 586), 8); check("finito il primo comincia lui, gia' pronto", dice(ident(19)+" P 0", n, 8) and avviati(n)[:1] != [ident(19)], (a_(n), avviati(n))); check("il primo si chiude", wait(lambda: ident(18) not in suona())); check("nella cronologia", wait(lambda: any(f[1] == ident(18) for f in file_("cronologia.txt"))), file_("cronologia.txt")[:2])
    tap(*bi(X["SRIPE"])); time.sleep(.2); tap(*bi(X["SRIPE"])); time.sleep(.2); shot("a08-ripeti"); n = quanti(); drag((60, 586), (460, 586), 8); check("ripeti il brano", wait(lambda: ident(19) in avviati(n), 6), avviati(n)); tap(*bi(X["SRIPE"])); time.sleep(.3)
    # ---- timer alla fine del brano
    tap(*bi(X["STIMER"])); time.sleep(.3); tap(*bt("Alla fine del brano")); time.sleep(.3); check("si legge", ce("Fine brano"), titolo()); n = quanti(); drag((60, 586), (460, 586), 8); check("alla fine si ferma", wait(lambda: not suona(), 6), suona()); time.sleep(.3); check("e non ne parte un altro", not avviati(n)); q = quanti(); tap(*bi(X["STOC"])); check("Play riparte", wait(lambda: suona() != []) and alive())
    # ---- le parti senza musica
    modo("salti"); n = quanti(); tap(*bi(X["SNEXT"])); check("si salta l'inizio senza musica", dice("G 9000", n), a_(n)); tap(*bi(X["SOPZ"])); time.sleep(.3); shot("a09-opzioni"); tap(*bi(X["SO2"])); time.sleep(.2); tap(*bi("B_NO")); check("si spegne", rd(SPD+"/opzioni.txt") == "1 1 0 1\n", rd(SPD+"/opzioni.txt")); n = quanti(); tap(*bi(X["SNEXT"])); time.sleep(1.2); check("e non si chiede piu'", not ord_("b S", n) and not any("G" in l for l in a_(n)), a_(n)); modo()
    tap(*bi(X["SOPZ"])); time.sleep(.2); tap(*bi(X["SO1"])); time.sleep(.2); tap(*bi("B_NO")); n = quanti(); tap(*bi(X["STESTO"])); time.sleep(.4); check("testi spenti: niente richieste", not ord_("b T", n)); shot("a10-testi-spenti"); tap(*bi(X["SOPZ"])); time.sleep(.2); tap(*bi(X["SO1"])); time.sleep(.2); tap(*bi("B_NO")); check("accesi: arriva", arriva("T ", da=n)); tap(*bi(X["SCODA"]))
    # ---- riproduci dopo, in fondo, la radio di un artista
    tap(*BACK); time.sleep(.3); tap(*bi(SM+4)); time.sleep(.3); tap(*bt("Riproduci dopo questo")); time.sleep(.3); tap(*bi(SM+3)); time.sleep(.3); tap(*bt("In fondo alla coda")); check("subito dopo, e in fondo", wait(lambda: coda()[-1] == ident(21) and coda()[int(rd(SPD+"/punto.txt").split()[1])+1] == ident(22), 7), (coda(), rd(SPD+"/punto.txt")))
    q = quanti(); tap(*bi(X["SRADIO"])); check("la radio dell'album", arriva("R ", da=q) and ord_("b R", q)[0].endswith("- RDAMPLalb2"), ord_("b", q)); check("parte da sola", wait(lambda: avviati(q)[:1] == [ident(50)]), avviati(q))
    # ---- una playlist lunga: la coda si allunga da sola
    tap(*BACK); time.sleep(.3); tap(*bi(CHIP+4)); wait(lambda: ce_n(SV+4)); time.sleep(.3); tap(*bi(SV+1)); wait(lambda: ce_n(X["SCASO"])); time.sleep(.4); tap(*bi(X["SPLAY"])); check("120 brani anche se la pagina ne ha mandati 100", wait(lambda: len(coda()) == 120, 8), len(coda())); q = quanti(); tap(*bi(X["SCASO"])); check("Casuale: uno a caso", wait(lambda: len(avviati(q)) >= 1) and wait(lambda: rd(SPD+"/punto.txt").split()[3] == "1", 7)); tap(*bi(X["SMINI"])); time.sleep(.4); tap(*bi(X["SMESC"])); tap(*BACK); time.sleep(.3)
finally: fine()
