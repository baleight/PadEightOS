#!/usr/bin/env python3
"""Prova l'app Wallpaper coi suoi programmi veri e un sito finto: i film, un film, l'anteprima, il dito, la sfocatura, lo sfondo impostato e tolto. Stessi strumenti e argomenti di test_ipadui.py."""
import os
exec(compile(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "wall_testa.py"), encoding="utf-8").read(), "wall_testa.py", "exec"))
def aspro(b, w, h):                             # quanto un punto si stacca da quelli ai lati: cala con la sfocatura
    g = b[1::4]; q = [abs(g[y*w+x-3]-2*g[y*w+x]+g[y*w+x+3]) for y in range(3, h-3, 9) for x in range(3, w-3, 5) if min(abs(x+200-319), abs(x+200-703)) > 5]; return sum(q)/len(q)
N = FILM[0][2]
fai(DOC+"/alta.jpg", "color=c=0x3040c0", 600, 1600); fai(DOC+"/mare.png", "color=c=0x30a040", 1000, 700); open(DOC+"/rotta.jpg", "wb").write(b"\xff\xd8"+bytes(4000)); fai(DOC+"/.nascosta.jpg", "color=c=0xff0000", 100, 100)
avvia()
try:
    tap(*bt("Wallpaper")); check("si apre", wait(lambda: S() == S_WP), S()); check("i film: i primi dodici", wait(lambda: celle() == 12)); check("con la loro figura", wait(piene, 8)); sys.exit("le immagini non arrivano: "+(rd(RUN+"/sfondi.chieste") or "nessuna richiesta")) if bad else None; time.sleep(.3); shot("w01-film"); check("scaricate quelle che si vedono, e poi la pagina dopo", wait(lambda: chieste() == [f"thumb-{f}001.png" for f, _, _ in FILM[:24]]), chieste())
    check("in fondo alla prima pagina non si torna indietro", st(SU) == "dis" and st(GIU) == "txt"); tap(*bi(GIU)); tap(*bi(GIU)); check("la terza ha gli ultimi", wait(lambda: celle() == len(FILM)-24) and st(GIU) == "dis"); drag((300, 300), (700, 310)); drag((300, 300), (700, 310)); check("il dito a destra: la prima", wait(lambda: celle() == 12 and st(SU) == "dis"))
    tap(*bi(CEL)); check("un film: le sue immagini", wait(lambda: len(scaricate(".png")) >= 23 and piene(), 8), scaricate(".png")); time.sleep(.3); shot("w01b-un-film"); check("di quelle dei film resta la prima", {f"{FILM[0][0]}{i:03d}.png" for i in range(1, 13)} <= set(scaricate(".png")))
    tap(*bi(CEL+6)); check("un'immagine si apre", pronta()); time.sleep(.2); shot("w02-anteprima"); a = [b for b in pulsanti() if b[0] > B_WP and b[1] != 17]; check("tutto si tocca bene", all(b[4] >= 48 and b[5] >= 44 for b in a), a)
    r0 = riq(); drag((400, 300), (500, 300), 12, .03); r1 = riq(); check("il dito la sposta", r0 != r1); d = {q: sum(abs(r0[(y*600+x)*4+1]-r1[(y*600+x+q)*4+1]) for y in range(10, 470, 30) for x in range(10, 280, 9) if not any(abs(x+200+k-u) < 5 for k in (0, q) for u in (319, 703))) for q in range(70, 131)}; q = min(d, key=d.get); check("di quanto si e' mosso il dito", abs(q-100) <= 6, (q, d[q]))
    drag((200, 300), (840, 300)); drag((200, 300), (840, 300)); drag((200, 300), (840, 300)); r2 = riq(); drag((300, 300), (800, 300)); check("al bordo si ferma", riq() == r2); drag((800, 300), (300, 300))
    r3 = riq(); g = [aspro(r3, 600, 480)]
    for k in (1, 2, 3): r3 = riq(); tap(*bi(SF_+k)); wait(lambda: riq() != r3, 6); time.sleep(.4); g.append(aspro(riq(), 600, 480)); shot(f"w03-sfocata-{k}")
    check("la sfocatura si vede subito, sempre di piu'", g[0] > g[1] > g[2] > g[3], g); s0 = sfondo_(); tap(*bi(OK_)); check("Imposta: lo sfondo cambia", messo(s0)); check("e si ricorda quale, come e dove", wait(lambda: conf_()[-1:] == [FILM[0][0]+'007'] and conf_()[0].split()[0] == "3"), conf_())
    check("il sistema usa quello", rd(DOC+"/.sfondo") == OUT and rd(DOC+"/.gleam").split()[2] == "3"); check("adesso si puo' togliere", wait(lambda: st(VIA) == "txt")); time.sleep(.4); shot("w04-impostato"); dove = conf_()[0]
    tap(*BACK); time.sleep(.8); check("Indietro: la griglia, col segno su quella scelta", len([b for b in pulsanti() if b[0] >= CEL]) == 12 and pix(16+2*250+204, 50+220+26) in (ruolo("PRIMARY"), ruolo("ON_PRIMARY")), hex(pix(16+2*250+204, 50+220+26))); shot("w05-griglia-scelta")
    tap(*bi(CEL+1)); pronta(); tap(*bi(SF_)); time.sleep(.4); tap(*BACK); time.sleep(.3); tap(*bi(CEL+6)); check("riaprendola torna com'era", pronta() and conf_()[0] == dove); time.sleep(.3); check("sfocatura compresa", aspro(riq(), 600, 480) < g[2], (aspro(riq(), 600, 480), g))
    tap(*HOME); check("uscendo il programma si chiude, e la memoria torna libera", wait(lambda: not vivi()) and not os.path.exists(RUN+"/foto.fb") and not os.path.exists(RUN+"/foto.fb.w")); time.sleep(.5); shot("w06-home"); h = fb(); s = sfondo_(); check("e le immagini scaricate se ne vanno", not scaricate("") and not vivi("nsfb")); check("la Home ha lo sfondo", h[(700*W+3)*4:(700*W+3)*4+3] == s[(700*W+3)*4:(700*W+3)*4+3])
    # nitida, e via subito dall'app: lo sfondo arriva lo stesso
    tap(*bt("Wallpaper")); time.sleep(.6); shot("w06b-segno"); film(0); tap(*bi(CEL+8)); pronta(); tap(*bi(SF_)); time.sleep(.5); s0 = sfondo_(); tap(*bi(OK_), .05, .02); tap(*HOME); check("toccando Imposta e uscendo subito", messo(s0) and wait(lambda: not vivi()) and conf_()[-1] == FILM[0][0]+'009', conf_()); time.sleep(.5); shot("w07-home-nitida")
    check("in piedi fino alla fine", alive())
finally: p.kill(); p.wait(); sito.kill()
print("ERRORI:", bad); sys.exit(bad != 0)
