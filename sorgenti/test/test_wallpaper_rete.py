#!/usr/bin/env python3
"""Prova Wallpaper quando la rete non va: niente Wi-Fi, pagine che mancano, file che non sono immagini o arrivano a meta', un sito lento, il motore che muore; e
che al sito vada solo quello che serve. Stessi strumenti e argomenti di test_ipadui.py."""
import os
exec(compile(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "wall_testa.py"), encoding="utf-8").read(), "wall_testa.py", "exec"))
def avviso(): return pix(290, 655) == ruolo("INV_SURFACE")
modo("no"); avvia()
try:
    tap(*bt("Wallpaper")); check("se il sito non risponde lo dice", wait(avviso, 6)); shot("wr01-niente"); check("i film si leggono lo stesso", celle() == 12); modo(""); check("e da solo riprova", wait(piene, 25)); check("l'avviso se ne va", wait(lambda: not avviso())); shot("wr02-torna")
    film(0); time.sleep(.6); modo("no"); tap(*bi(CEL+2)); time.sleep(1.2); shot("wr03-immagine"); check("un'immagine che non arriva: non si imposta", st(OK_) == "off" and alive()); modo(""); tap(512, 300); check("toccandola si riprova", pronta())
    for m in ("rotto", "tronco"): modo(m); tap(*bi(GIU)); time.sleep(1.6); shot("wr04-"+m); check("un file "+m+": si resta in piedi", alive() and S() == S_WP)
    modo("rotto"); tap(*bi(GIU)); time.sleep(1); check("quello che non e' un'immagine non si tiene", len(scaricate(".jpg")) == 0, scaricate(".jpg")); modo("lento"); tap(*bi(GIU)); time.sleep(.6); shot("wr05-aspetta"); tap(*bi(GIU)); check("col sito lento vale l'ultima chiesta", pronta() and len(scaricate(".jpg")) <= 2, scaricate(".jpg")); modo("")
    n = len(chieste()); subprocess.run(["pkill", "-9", "-f", NS+"/nsfb"]); time.sleep(.6); check("se il motore muore l'interfaccia no", alive()); tap(*bi(GIU)); v = pronta(); shot("wr09-riparte"); check("e la successiva lo fa ripartire", v and len(chieste()) > n, (v, n, chieste(n-3), st(GIU), vivi("nsfb"), vivi()))
    for _ in range(5): tap(*bi(SU)); pronta()
    check("delle immagini intere ne resta una", len(scaricate(".jpg")) == 1, scaricate(".jpg")); os.remove(RUN+"/wifi.ok"); time.sleep(1.5); tap(*HOME); check("uscendo non resta niente", wait(lambda: not scaricate("") and not vivi("nsfb") and not vivi()))
    n = len(chieste()); tap(*bt("Wallpaper")); time.sleep(2.5); shot("wr06-senza-wifi"); check("senza Wi-Fi si passa dal PC, e se non c'e' lo dice", len(chieste()) == n and wait(avviso, 4)); tap(*bi(MIE)); time.sleep(.5); check("le mie foto vanno lo stesso", alive() and not avviso()); shot("wr07-mie"); tap(*bi(TUTTE)); wr(RUN+"/wifi.ok", "1"); check("quando il Wi-Fi arriva ricomincia da solo", wait(piene, 10)); shot("wr08-arrivato")
    u = {l.split("|")[1] for l in rd(RUN+"/sfondi.chieste").split("\n")[:-1]}; check("al sito va un nome di programma generico", u == {"ipad1-linux-wallpaper/1.1"}, u); check("in piedi fino alla fine", alive())
finally: p.kill(); p.wait(); sito.kill()
print("ERRORI:", bad); sys.exit(bad != 0)
