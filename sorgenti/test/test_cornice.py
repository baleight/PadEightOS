#!/usr/bin/env python3
"""Prova l'app Cornice col suo programma vero (AppStorEight/cornice), compilato per il PC, e foto finte di un colore solo: scelte, album, tutto schermo,
passaggi, dito, foto affiancate, foto rovinate, cavo e batteria, verticale, partenza da sola. Stessi strumenti e argomenti di test_ipadui.py."""
import os
_s = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "test_ipadui.py"), encoding="utf-8").read()
exec(compile(_s[:_s.index("p = subprocess.Popen([EXE]")], "test_ipadui.py", "exec"))
ARC = RUN+"/arc"; shutil.rmtree(DOC, ignore_errors=True); shutil.rmtree(ARC, ignore_errors=True); CONF = DOC+"/.cornice"
for d in (DOC, ARC+"/Mare", ARC+"/Monti/Inverno"): os.makedirs(d)
subprocess.run(["gcc", "-O2", "-w", "-o", RUN+"/ns/cornice", RAD+"/cornice/cornice.c", "-ljpeg", "-lpng", "-lm"], check=True)
def fai(p, c, w, h): subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-f", "lavfi", "-i", f"color=c=0x{c:06x}:s={w}x{h}", "-frames:v", "1", "-q:v", "2", p], check=True)
ROSSO, VERDE, BLU, GIALLO, CIANO, VIOLA = 0xc83020, 0x30a040, 0x3040c0, 0xd0c030, 0x30b0c0, 0x9030a0
fai(DOC+"/a.jpg", ROSSO, 1600, 1200); fai(DOC+"/b.jpg", VERDE, 900, 1200); fai(DOC+"/c.jpg", BLU, 900, 1200); fai(DOC+"/d.jpg", GIALLO, 3000, 1000)
open(DOC+"/c-rotta.jpg", "wb").write(b"\xff\xd8"+bytes(4000)); open(DOC+"/schermata-1.png", "wb").write(b"no"); fai(ARC+"/Mare/foto 10.jpg", VIOLA, 1024, 768); fai(ARC+"/Mare/foto 9.jpg", CIANO, 1024, 768); fai(ARC+"/Monti/Inverno/x.png", BLU, 800, 600)
S_CO, S_CQ = 194, 195; B_CO = 2700; VIA, ALB, MENO, PIU, PAS, LEV, TUTTO, PAUSA, PRIMA, DOPO, SCELTE, ANT, CELL = [B_CO+i for i in (1, 2, 3, 4, 5, 8, 13, 14, 15, 16, 17, 20, 21)]
def S(): r = (rd(RUN+"/pulsanti") or "").split("\n"); return int(r[-2][5:]) if len(r) > 1 and r[-2].startswith("fine|") else -1
def pix(x, y): d = fb(); o = (y*W+x)*4; return int.from_bytes(d[o:o+4], "little") & 0xffffff
def vic(v, c, t=9): return all(abs((v >> s & 255)-(c >> s & 255)) <= t for s in (0, 8, 16))
def che(x=700, y=300): v = pix(x, y); return next((n for n, c in (("rosso", ROSSO), ("verde", VERDE), ("blu", BLU), ("giallo", GIALLO), ("ciano", CIANO), ("viola", VIOLA)) if vic(v, c)), hex(v))
def ids(): return [b[0] for b in pulsanti()]
def conf_(): return (rd(CONF) or "").split("\n")
def cavo(si): wr(RUN+"/carica.stato", "pc 500\n" if si else "batteria 500\n"); time.sleep(1.2)
def luce(): return int(rd(SYS_+"/backlight/backlight/brightness") or 0)
def vivi(): return subprocess.run(["pgrep", "-f", RUN+"/ns/cornice"], capture_output=True).returncode == 0
def gira(x, y): wr(RUN+"/sensori", f"300 {x} {y}"); time.sleep(1.2)
def tasto(m): wr(RUN+"/tasti", str(m)); time.sleep(.2); wr(RUN+"/tasti", "0"); time.sleep(.4)
wr(RUN+"/carica.stato", "pc 500\n"); p = subprocess.Popen([EXE], stdout=subprocess.DEVNULL, env={})
def alive(): return p.poll() is None
try:
    time.sleep(.8); shot("c00-home"); tap(*bt("Cornice")); check("si apre sulle scelte", wait(lambda: S() == S_CO), S()); check("con gli album contati", wait(lambda: aspetto("Avvia la cornice") == "acc")); time.sleep(.8); shot("c01-scelte")
    check("l'anteprima e' una foto", che(60, 228) in ("rosso", "verde", "giallo", "viola", "ciano", "blu"), che(60, 228)); a = [b for b in pulsanti() if b[0] >= B_CO]; check("tutto si tocca bene", all(b[4] >= 48 and b[5] >= 48 for b in a), a)
    # ---- le scelte
    tap(*bi(LEV)); check("in ordine di nome: si salva", wait(lambda: conf_()[0] == "10 0 0 1 1 1 0"), conf_()); check("e l'anteprima e' la prima", wait(lambda: che(100, 100) == "rosso"), che(100, 100))
    tap(*bi(PIU)); tap(*bi(PIU)); check("ogni 30 secondi", conf_()[0].split()[0] == "30", conf_()); [tap(*bi(MENO)) for _ in range(5)]; check("il minimo e' 5", conf_()[0].split()[0] == "5" and aspetto("") is not None, conf_()); tap(*bi(PIU)); tap(*bi(LEV+3)); check("senza ora", conf_()[0] == "10 0 0 1 1 0 0", conf_()); shot("c02-scelte")
    # ---- a tutto schermo, senza barre
    tap(*bi(VIA)); check("parte", wait(lambda: S() == S_CQ), S()); check("la foto riempie tutto, anche dove c'erano le barre", wait(lambda: che(5, 5) == che(1018, 762) == che(500, 20) == "rosso"), (che(5, 5), che(1018, 762))); shot("c03-prima"); check("e di pulsanti non ce ne sono", ids() == [TUTTO], ids())
    time.sleep(1.3); check("l'ora in alto a destra non torna fuori", che(1000, 10) == "rosso" and che(980, 20) == "rosso")
    wr(RUN+"/svelta", "1"); V = []; check("passa alla seconda con una dissolvenza", wait(lambda: V.append(pix(200, 300)) or vic(V[-1], VERDE), 4), hex(V[-1])); m = [v for v in V if not vic(v, ROSSO, 14) and not vic(v, VERDE, 14)]; check("i colori si mescolano", len(m) > 5, len(m)); os.remove(RUN+"/svelta")
    check("due in piedi stanno affiancate", che(200, 300) == "verde" and che(800, 300) == "blu", (che(200, 300), che(800, 300))); check("con una riga nera in mezzo", wait(lambda: pix(511, 300) == 0), hex(pix(511, 300))); shot("c04-due"); time.sleep(1.5); check("e ci resta", che(200, 300) == "verde")
    # ---- le barre e i comandi
    tap(512, 300); check("un tocco: le barre", wait(lambda: ce("Pausa") and ce("Successiva")), ids()); time.sleep(.3); shot("c05-barre"); check("la foto non si muove", che(200, 300) == "verde"); tap(*bi(DOPO)); check("Successiva: quella larga, intera", wait(lambda: che(500, 384) == "giallo"), che(500, 384)); time.sleep(.6)
    v = pix(500, 60); check("e sopra il suo fondo sfocato, piu' scuro", vic(v, 0x686018, 14), hex(v)); shot("c06-larga"); tap(*bi(PRIMA)); check("Precedente", wait(lambda: che(200, 300) == "verde")); time.sleep(1.2)
    tap(*bi(PAUSA)); wr(RUN+"/svelta", "1"); time.sleep(1.8); check("in pausa resta quella", che(200, 300) == "verde" and ce("Riprendi")); tap(*bi(PAUSA)); check("e poi riprende", wait(lambda: che(500, 384) == "giallo", 5)); os.remove(RUN+"/svelta"); time.sleep(1.4)
    check("le barre se ne vanno da sole", wait(lambda: ids() == [TUTTO], 7), ids()); check("e la foto torna su tutto lo schermo", wait(lambda: vic(pix(500, 20), 0x686018, 14)), hex(pix(500, 20)))
    # ---- col dito
    cnt += 1; put(800, 300, 1, 800, 300); time.sleep(.05); [(put(800-i*30, 300, 1, 800, 300), time.sleep(.03)) for i in range(1, 11)]; time.sleep(.15); check("il dito la trascina, e si vede la prossima", che(900, 300) == "ciano", che(900, 300)); shot("c07-dito"); put(500, 300, 0, 800, 300); check("lasciandola, passa", wait(lambda: che(100, 300) == "ciano"), che(100, 300)); time.sleep(.6)
    check("in ordine: foto 9 prima di foto 10", che() == "ciano"); drag((800, 300), (760, 300), 8, .05); time.sleep(.5); check("un piccolo spostamento non basta", che() == "ciano", che()); drag((800, 300), (300, 300), 5, .02); check("un colpo: foto 10", wait(lambda: che() == "viola"), che()); time.sleep(.9)
    drag((200, 300), (700, 300), 5, .02); check("all'indietro", wait(lambda: che() == "ciano"), che()); time.sleep(.9); check("niente barre", ids() == [TUTTO], ids())
    # ---- il cavo: con quello lo schermo resta acceso
    wr(RUN+"/auto", "1"); time.sleep(1.5); check("col cavo resta acceso", luce() > 0, luce()); cavo(0); check("a batteria si spegne", wait(lambda: luce() == 0, 6), luce()); os.remove(RUN+"/auto"); cavo(1); tasto(1); check("si riaccende", wait(lambda: luce() > 0)); time.sleep(.3); (S() != S_CQ or not ids()) and sblocca(); time.sleep(.5); check("con la stessa foto", che(700, 200) == "ciano", che(700, 200))
    # ---- in verticale
    gira(0, 16000); check("in verticale si ridispone: due larghe una sopra l'altra", wait(lambda: S() == S_CQ and che(100, 300) in ("ciano", "viola") and che(900, 300) in ("ciano", "viola") and che(100, 300) != che(900, 300), 5), (che(100, 300), che(900, 300))); shot("c08-verticale"); gira(-16000, 0); check("e torna", wait(lambda: che(100, 300) == che(900, 300) == "ciano", 5), (che(100, 300), che(900, 300)))
    tap(500, 300); tap(*BACK); check("Indietro: le scelte", wait(lambda: S() == S_CO), S()); time.sleep(.6); check("l'anteprima torna", che(100, 100) == "rosso", che(100, 100)); gira(0, 16000); time.sleep(.5); shot("c09-scelte-verticale"); gira(-16000, 0)
    # ---- gli album
    tap(*bi(ALB)); check("gli album", wait(lambda: ce_n(CELL+3) if "ce_n" in globals() else CELL+3 in ids()), ids()); time.sleep(.7); shot("c10-album"); check("con le copertine", che(320, 100) == "rosso" and che(600, 100) == "ciano" and che(860, 100) == "blu", [che(x, 100) for x in (320, 600, 860)]); tap(*bi(CELL+2)); check("se ne sceglie uno", wait(lambda: conf_()[1:] == [ARC+"/Mare", ""]), conf_()); shot("c11-scelto"); tap(*BACK); check("e la cornice mostra quello", wait(lambda: che(100, 100) == "ciano"), che(100, 100)); time.sleep(.4); shot("c12-un-album")
    tap(*bi(VIA)); check("solo quelle", wait(lambda: che() == "ciano", 4)); time.sleep(.5); drag((800, 300), (300, 300), 5, .02); check("poi la seconda", wait(lambda: che() == "viola")); time.sleep(.9); drag((800, 300), (300, 300), 5, .02); check("e si ricomincia", wait(lambda: che() == "ciano")); time.sleep(.6)
    # ---- il programma cade: riparte
    subprocess.run(["pkill", "-9", "-f", RUN+"/ns/cornice"]); check("se il programma cade, riparte", wait(vivi, 4) and wait(lambda: che() == "ciano", 5), che()); check("ancora viva", alive()); tap(*HOME, .05, .1); tap(512, 300) if S() == S_CQ and ids() == [TUTTO] else 0; tap(*HOME); check("Home: il programma si chiude", wait(lambda: schermo() == "HOME") and wait(lambda: not vivi()), (S(), vivi())); check("e la sua memoria pure", not os.path.exists(RUN+"/cornice.fb"))
    # ---- parte da sola
    tap(*bt("Cornice")); time.sleep(.6); tap(*bi(LEV+4)); check("Parte da sola: salvato", conf_()[0].split()[6] == "1", conf_()); tap(*HOME); time.sleep(.3); check("in carica e senza tocchi, parte", wait(lambda: S() == S_CQ, 8), S()); wait(lambda: che() == "ciano", 4); shot("c13-da-sola"); tap(500, 300); check("un tocco: si torna dov'eri", wait(lambda: schermo() == "HOME"), S())
    import hashlib; sale = bytes(range(16)); h = hashlib.sha256(sale+b"1234").digest()
    for _ in range(20000): h = hashlib.sha256(h+sale).digest()
    apre = lambda: (sblocca(), time.sleep(.3), [tap(404+i % 3*108, 306+i//3*76, .04, .05) for i in range(4)], time.sleep(.3)); wr(RUN+"/codice", f"1 4 {sale.hex()} {h.hex()}\n"); check("con un codice (codice.h)", wait(lambda: not pulsanti(), 3)); apre(); check("lo si scrive", wait(lambda: schermo() == "HOME")); check("parte da sola anche cosi'", wait(lambda: S() == S_CQ, 8), S()); time.sleep(.4); tap(500, 300); time.sleep(.3)
    check("ma chi la ferma trova il blocco", not pulsanti()); shot("c13b-blocco"); apre(); check("e col codice torna dov'era", wait(lambda: schermo() == "HOME"), S()); os.remove(RUN+"/codice"); time.sleep(1.3)
    cavo(0); time.sleep(4.5); check("a batteria no", schermo() == "HOME", S()); cavo(1); nota_nuova(); scrivi("ciao"); check("anche dalle Note", wait(lambda: S() == S_CQ, 8), S()); wait(lambda: che() == "ciano", 4); tap(500, 300); check("e ci si torna", wait(lambda: schermo() == "NOTE"), S()); check("con quello che si scriveva", "ciao" in (rd(DOC+"/nota-1.txt") or ""), rd(DOC+"/nota-1.txt")); tap(*HOME)
    # ---- senza foto
    tap(*bt("Cornice")); time.sleep(.4); tap(*bi(LEV+4)); tap(*HOME); shutil.rmtree(ARC); os.makedirs(ARC); [os.remove(DOC+"/"+f) for f in os.listdir(DOC) if f.endswith(("jpg", "png"))]; tap(*bt("Cornice")); time.sleep(.8); shot("c14-nessuna"); check("senza foto lo dice, e non si avvia", not ce("Avvia la cornice") and alive(), ids()); tap(*HOME)
    fai(DOC+"/sola.jpg", VERDE, 700, 1400); tap(*bt("Cornice")); time.sleep(.8); tap(*bi(ALB)); time.sleep(.4); tap(*bi(CELL)); tap(*BACK); time.sleep(.5); tap(*bi(LEV+3)); tap(*bi(VIA)); check("una sola, in piedi: al centro", wait(lambda: che(512, 384) == "verde", 4), che(512, 384)); time.sleep(1.2); v = pix(100, 300); check("coi lati sfocati", vic(v, 0x185020, 14), hex(v)); shot("c15-una"); check("e l'ora sopra", any(pix(x, 768-80) == 0xffffff for x in range(30, 200)))
    check("ancora viva", alive())
finally:
    p.kill(); p.wait(); subprocess.run(["pkill", "-f", RUN+"/"])
print("ERRORI:", bad); sys.exit(bad != 0)
