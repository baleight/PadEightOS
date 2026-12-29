#!/usr/bin/env python3
"""Prova l'app Posta (Geary sul PC, e qui lo schermo): l'interfaccia col programma nv vero (AppStorEight/navigatore/nv.c, coi controlli di gcc) e un PC finto, che e'
questa prova: si collega, manda immagini e guarda che cosa arriva. Stessi strumenti e argomenti di test_ipadui.py; la parte del PC, con Geary vero: test_posta_pc.py."""
import os, base64
QUI = os.path.dirname(os.path.abspath(__file__)); _s = open(QUI+"/test_navigatore.py", encoding="utf-8").read()
exec(compile(_s[:_s.index("gira(-16000, 0); p = subprocess")].replace("3132", "3133"), "test_navigatore.py", "exec"))
B_POKB, MENO, PIU, RIAPRI = range(NB["B_APP"]+760, NB["B_APP"]+764); POSTA = CA["posta"]
def F_(w=1024, h=676, c=0xffffff): return Foglio(w, h, c)
gira(-16000, 0); p = subprocess.Popen([EXE], stdout=subprocess.DEVNULL, env={})
def alive(): return p.poll() is None
try:
    time.sleep(.8); wr(CAVO, "0"); time.sleep(1.3); home = region(fb(), 0, 120, 1024, 560)
    # ---- senza cavo
    tap(*POSTA); check("senza PC: l'avviso", wait(lambda: schermo() == "MAIL")); time.sleep(.4); shot("p01-senza-cavo"); a = region(fb(), 200, 100, 624, 400); wr(CAVO, "1"); check("col cavo cambia", wait(lambda: region(fb(), 200, 100, 624, 400) != a, 4)); time.sleep(.3); shot("p02-pc-spento")
    # ---- il PC risponde
    c = PC(); check("il PC si collega", c.s is not None and c.aspetta(lambda x: x.startswith("V 1 1024 676 0"))); check("e sa che si guarda", c.aspetta(lambda x: x == "v 1"), c.r); time.sleep(.3); shot("p03-apro")
    F = F_(); F.riempi(100, 100, 200, 100, ROSSO); c.quadro(F); check("la pagina compare", wait(lambda: simile(px(200, 36+150), ROSSO)), hex(px(200, 186))); c.manda("T", "In arrivo • prova"); time.sleep(.3); shot("p04-pagina")
    n = len(c.leggi()); tap(200, 186); check("un tocco arriva dove deve", c.aspetta(lambda x: vic(x, "t g 0 200 150")) and c.aspetta(lambda x: vic(x, "t s 0 200 150")), c.r[n:])
    n = len(c.leggi()); drag((500, 600), (500, 300)); check("e una strisciata", wait(lambda: sum(x.startswith("t m") for x in c.leggi()[n:]) > 4), c.r[n:])
    # ---- tastiera
    tap(500, 500); c.manda("K", "1 normale 300 460 4 20"); check("un campo toccato apre la tastiera", wait(lambda: ce_n(NB["B_KEY"]) or any(b[0] >= NB["B_KEY"] and b[0] < NB["B_ROW"] for b in pulsanti())), len(pulsanti())); time.sleep(.3); shot("p05-tastiera"); n = len(c.leggi()); scrivi("ciao\n"); check("si scrive", c.dopo(n, "x c", "x i", "x a", "x o", "k invio"), c.r[n:])
    check("la pagina sale: il campo resta in vista", not simile(px(200, 186), ROSSO)); tap(*BACK); check("Indietro chiude la tastiera", wait(lambda: simile(px(200, 186), ROSSO))); c.manda("K", "0")
    # ---- Indietro
    n = len(c.leggi()); c.manda("B", "1"); time.sleep(.2); tap(*BACK); check("Indietro torna indietro in Geary", c.dopo(n, "k indietro"), c.r[n:]); check("e l'app resta", schermo() == "MAIL"); c.manda("B", "0"); time.sleep(.2); tap(*BACK); check("dalla prima pagina si esce", wait(lambda: schermo() == "HOME")); check("il PC smette di mandare", c.aspetta(lambda x: x == "v 0"))
    tap(*POSTA); check("rientrando la pagina c'e' subito", wait(lambda: simile(px(200, 186), ROSSO), 2)); n = len(c.leggi()); tap(*bi(MENO)); tap(*bi(PIU)); check("caratteri", c.aspetta(lambda x: x == "k meno") and c.aspetta(lambda x: x == "k piu"), c.r[n:])
    # ---- app recenti: la scheda ha la pagina vera
    cnt += 1
    for i in range(9): put(512, 740-32*i, 1, 512, 740); time.sleep(.02)
    time.sleep(.75); shot("p06-recenti"); check("nella scheda c'e' la pagina", simile(px(52+16+50, 150+48+37), ROSSO, 12), hex(px(118, 235))); put(512, 480, 0, 512, 740); time.sleep(.3); tap(190, 290); check("e si torna", wait(lambda: simile(px(200, 186), ROSSO)))
    # ---- un collegamento, un avviso, gli errori
    c.manda("M", "Scaricato sul PC: documento.pdf"); time.sleep(.4); shot("p07-avviso"); time.sleep(2.6)
    c.manda("E", "Sul PC manca Geary"); time.sleep(.4); shot("p08-errore"); check("un errore si legge, e c'e' Riapri", ce_n(RIAPRI)); tap(*bi(RIAPRI)); check("Riapri", c.aspetta(lambda x: x == "v 1")); c.quadro(F); wait(lambda: simile(px(200, 186), ROSSO))
    c.manda("X"); check("chiuso con la sua crocetta: si puo' riaprire", wait(lambda: ce_n(RIAPRI))); tap(*bi(RIAPRI)); c.quadro(F); check("riaperta", wait(lambda: simile(px(200, 186), ROSSO)))
    # ---- un file da File
    dati = os.urandom(100001); open(DOC+"/foto è mia.bin", "wb").write(dati); open(DOC+"/aaa.txt", "w").write("ciao\n"); tap(*HOME); tap(*FILE); time.sleep(.4); fl = sorted((x for x in os.listdir(DOC) if x[0] != "."), key=lambda s: s.encode()); tap(*riga_file(fl.index("foto è mia.bin"))); time.sleep(.2); check("in File c'e' Invia", ce("Invia") or any("Invia" in b[6] for b in pulsanti()), [b[6] for b in pulsanti()]); n = len(c.leggi())
    tap(*bi("B_FSEND")); check("si passa a Posta", wait(lambda: schermo() == "MAIL"))
    def arrivato():
        v = [x for x in c.leggi()[n:] if x[:1] == "f"]; return v and v[0] == f"f {len(dati)} foto è mia.bin" and b"".join(base64.b64decode(x[3:]) for x in v[1:]) == dati
    check("il file arriva intero", wait(arrivato, 6), [x[:60] for x in c.r[n:]][:3]); c.manda("O", "preso"); time.sleep(.3)
    k = n; n = len(c.leggi()); tap(*HOME); tap(*FILE); time.sleep(.4); tap(*riga_file(fl.index("foto è mia.bin"))); time.sleep(.2); tap(*bi("B_FSEND")); wait(lambda: any(x[:1] == "f" for x in c.leggi()[n:])); c.via(); time.sleep(.6); c = PC(); n = 0; check("se il PC cade a meta', riparte da capo", wait(arrivato, 8), [x[:40] for x in c.r][:4]); c.manda("O", "preso"); c.quadro(F); time.sleep(.4)
    # ---- da Contatti
    open(DOC+"/contatti.vcf", "w").write("BEGIN:VCARD\r\nVERSION:3.0\r\nN:Rossi;Anna;;;\r\nFN:Anna Rossi\r\nEMAIL:anna@esempio.it\r\nEND:VCARD\r\n"); tap(*HOME); tap(*CA["contatti"]); time.sleep(.6); tap(200, 123); time.sleep(.4); shot("p10-contatto"); n = len(c.leggi()); tap(970, 178)
    check("da Contatti si scrive un'email", c.aspetta(lambda x: x == "w Anna Rossi <anna@esempio.it>") and schermo() == "MAIL", c.r[n:])
    # ---- girare, dormire, il cavo
    gira(0, 16000); check("in verticale", c.aspetta(lambda x: x == "s 768 932"), c.r[-4:]); G = F_(768, 932, BLU); c.quadro(G); check("riempita", wait(lambda: simile(pv(400, 500) & 0xffffff, BLU))); vshot("p11-verticale"); gira(-16000, 0); c.aspetta(lambda x: x == "s 1024 676"); c.quadro(F); wait(lambda: simile(px(200, 186), ROSSO))
    wr(CAVO, "0"); c.via(); check("cavo staccato: l'avviso", wait(lambda: not simile(px(200, 186), ROSSO), 4)); time.sleep(1.2); shot("p12-staccato"); tap(*HOME); tap(*FILE); time.sleep(.4); tap(*riga_file(0)); time.sleep(.2); check("senza cavo File non propone Invia", not any("Invia" in b[6] for b in pulsanti())); wr(CAVO, "1"); time.sleep(1.3)
    # ---- cose storte dal PC
    tap(*HOME); tap(*POSTA); c = PC(); R = random.Random(5)
    for i in range(60): c.crudo(struct.pack("<IB", R.choice((0, 3, 20, 400)), R.randrange(256))+R.randbytes(R.choice((0, 3, 20, 400)))) if i % 3 else c.manda(R.choice("TKBEXOMCP"), R.randbytes(R.randint(0, 60)))
    time.sleep(.5); c.via(); time.sleep(.4); c = PC(); c.quadro(F); check("roba storta: si ricollega e va avanti", wait(lambda: simile(px(200, 186), ROSSO), 4) and alive()); check("nessun errore di memoria", not guai(), guai())
    # ---- account Google: la Posta non c'entra piu'
    check("nell'app non resta niente sull'iPad", not os.path.exists(RUN+"/posta.conf") and not os.path.exists(RUN+"/posta"))
    tap(*HOME); check("ancora viva, e la Home e' a posto", wait(lambda: schermo() == "HOME") and alive())
finally:
    p.kill(); p.wait()
print("ERRORI:", bad); sys.exit(bad != 0)
