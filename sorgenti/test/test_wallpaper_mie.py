#!/usr/bin/env python3
"""Prova Wallpaper con le foto dell'utente, quelle rovinate, il verticale, l'app Foto che manca, il riavvio e lo sfondo tolto. Stessi strumenti e argomenti di test_ipadui.py."""
import os
exec(compile(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "wall_testa.py"), encoding="utf-8").read(), "wall_testa.py", "exec"))
def aspro(b, w, h):                             # quanto cambia da un punto a quello accanto: cala con la sfocatura
    g = b[1::4]; q = [abs(g[y*w+x]-g[y*w+x+1]) for y in range(3, h-3, 9) for x in range(3, w-3, 5)]; return sum(q)/len(q)
N = FILM[0][2]
fai(DOC+"/alta.jpg", "color=c=0x3040c0", 600, 1600); fai(DOC+"/mare.png", "color=c=0x30a040", 1000, 700); open(DOC+"/rotta.jpg", "wb").write(b"\xff\xd8"+bytes(4000)); fai(DOC+"/.nascosta.jpg", "color=c=0xff0000", 100, 100)
avvia()
try:
    # le mie foto
    tap(*bt("Wallpaper")); time.sleep(.5); tap(*bi(MIE)); check("le mie foto: tre, senza le nascoste", wait(lambda: len([b for b in pulsanti() if b[0] >= CEL]) == 3), [b[0] for b in pulsanti()]); time.sleep(.6); shot("w08-mie"); tap(*bi(CEL)); pronta(); drag((500, 400), (500, 100)); s0 = sfondo_(); tap(*bi(SF_+1)); time.sleep(.5); tap(*bi(OK_)); check("una foto alta", messo(s0) and wait(lambda: conf_()[-1] == DOC+"/alta.jpg"), conf_()); shot("w09-mia")
    tap(*bi(GIU)); check("e una PNG", pronta()); tap(*bi(GIU)); check("una rovinata: lo dice, e non si imposta", wait(lambda: st(OK_) == "off")); time.sleep(.5); shot("w10-rotta"); tap(*bi(SF_+2)); time.sleep(.3); check("e si resta in piedi", alive() and vivi()); tap(*bi(SU)); check("e si torna a quella buona", pronta())
    # senza l'app Foto
    os.rename(NS+"/foto", NS+"/foto.via"); c0 = conf_(); tap(*bi(OK_)); time.sleep(.6); shot("w11-senza-foto"); check("senza l'app Foto lo dice, e non cambia niente", conf_() == c0 and st(OK_) == "acc"); os.rename(NS+"/foto.via", NS+"/foto")
    # in verticale
    tap(*BACK); tap(*bi(TUTTE)); wr(RUN+"/sensori", "300 0 16000"); time.sleep(1.5); shot("w12-griglia-verticale"); x, y = bi(CEL+4); tap(y, 767-x); time.sleep(1); x, y = bi(CEL+4); tap(y, 767-x); check("in verticale si apre", pronta()); time.sleep(.3); shot("w13-verticale"); b = [b for b in pulsanti() if b[0] > B_WP]; check("e tutto sta nello schermo", all(b_[2] >= 0 and b_[2]+b_[4] <= 768 for b_ in b), b); s0 = sfondo_(); x, y = bi(OK_); tap(y, 767-x); check("e si imposta", messo(s0)); wr(RUN+"/sensori", "300 -16000 0"); time.sleep(1.5); wr(RUN+"/sensori", "300 0 0"); check("girando di nuovo resta aperta", pronta()); shot("w14-orizzontale")
    # il programma che muore
    subprocess.run(["pkill", "-9", "-f", NS+"/wall"]); time.sleep(.8); check("se il programma muore l'interfaccia no", alive() and S() == S_WP); shot("w15-morto"); tap(*bi(GIU)); check("e la successiva lo fa ripartire", pronta()); tap(*HOME); tap(*bt("Wallpaper")); check("e riaprendo riparte", wait(vivi) and wait(lambda: len([b for b in pulsanti() if b[0] >= CEL]) == 12)); tap(*HOME)
    # il riavvio, anche senza l'app; e togliere lo sfondo
    s0 = sfondo_(); p.kill(); p.wait(); os.remove(RUN+"/sfondo.raw"); os.rename(D+"/app/wallpaper", D+"/wallpaper.via"); avvia(); check("dopo il riavvio, e senza piu' l'app, lo sfondo c'e' ancora", wait(lambda: sfondo_() == s0, 8)); p.kill(); p.wait(); os.rename(D+"/wallpaper.via", D+"/app/wallpaper"); avvia()
    tap(*bt("Wallpaper")); time.sleep(.6); film(0); tap(*bi(CEL)); pronta(); check("si puo' togliere", st(VIA) == "txt"); tap(*bi(VIA)); check("tolto: torna quello di Gleam, e i file se ne vanno", wait(lambda: not os.path.exists(OUT) and not os.path.exists(CONF) and not os.path.exists(DOC+"/.sfondo") and st(VIA) == "dis")); tap(*HOME); time.sleep(.6); shot("w16-tolto"); check("in piedi fino alla fine", alive())
finally: p.kill(); p.wait(); sito.kill()
print("ERRORI:", bad); sys.exit(bad != 0)
