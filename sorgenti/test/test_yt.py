#!/usr/bin/env python3
"""test_yt.py PROGRAMMA CARTELLA - prova "yt guarda" (AppStorEight/youtube) con filmati finti: sincronia fra immagine e suono, pausa, salti,
muto, pagina che gira, qualita', fine. Con un ffmpeg qualunque sul PC."""
import os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from yt_attrezzi import *
P, U = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2]); os.makedirs(U, exist_ok=True); err = 0
def check(n, ok, come=""):
    global err; print("OK " if ok else "ERR", n, "" if ok else come, flush=True); err += not ok
chiaro = lambda l: l.pix(l.W//2, 50+288 if l.W > l.H else 216) & 255 > 180
def lampi_visti(l):
    o = []
    for t, _, c in l.quadri:
        if c and (not o or t-o[-1] > .3): o.append(t)
    return o
def scarti(l, da=0):                            # per ogni lampo, quanto dopo si sente il bip piu' vicino (s)
    v = [t for t in lampi_visti(l) if t > da]; return [min(((s-t) for s in l.suono.forti), key=abs, default=9) for t in v if t > l.visti("L 0")[0][0]+.05]

for nome, kw in (("insieme, 25 al secondo", {}), ("separati, 30 al secondo", {"sep": True, "fps": 30, "gop": 150}), ("480p e 48000 Hz", {"w": 854, "h": 480, "audio": 48000}), ("22050 Hz", {"audio": 22050})):
    f = lampi(U, **kw); l = Lettore(P, U+"/l", "guarda", *f); l.guarda = chiaro; l.di("O 1024 676 0 50 1024 576")
    check(nome+": parte", l.aspetta(lambda: l.visti("L 0"), 5), l.ev[-4:]); t0 = l.visti("L 0")[0][0]; time.sleep(6)
    s = scarti(l); q = [t for t, d, c in l.quadri if t0+1 < t < t0+5]; fps = kw.get("fps", 25)
    print("    ", [round(x*1000) for x in s]); check(nome+": lampo e bip insieme (entro 45 ms)", len(s) >= 5 and max(map(abs, s)) < .045, [round(x*1000) for x in s])
    check(nome+": tutti i fotogrammi", abs(len(q)-4*fps) <= 2, len(q)); d = [b-a for a, b in zip(q, q[1:])]; check(nome+": a passo regolare", max(d) < 2.2/fps, round(max(d)*1000)); check(nome+": nessun buco nel suono", not l.suono.buchi, l.suono.buchi)
    check(nome+": durata", 20000 <= int(l.visti("P")[-1][1].split()[2]) <= 20100, l.visti("P")[-1]); check(nome+": si chiude", l.chiudi() == 0)

f = lampi(U); l = Lettore(P, U+"/l", "guarda", *f); l.guarda = chiaro; l.aspetta(lambda: l.visti("L 0")); time.sleep(2.3)
# ---- pausa: si ferma subito, e riprende da dov'era
l.di("P 1"); t = time.monotonic(); check("pausa", l.aspetta(lambda: l.visti("S 1"), 1)); check("subito", l.visti("S 1")[-1][0]-t < .12, l.visti("S 1")[-1][0]-t); n = len(l.quadri); time.sleep(1); check("in pausa niente immagini nuove", len(l.quadri) == n, len(l.quadri)-n)
p0 = int(l.visti("P")[-1][1].split()[1]); l.di("P 0"); l.aspetta(lambda: l.visti("S 0"), 1); t = time.monotonic(); l.aspetta(lambda: len(l.quadri) > n, 2); check("riprende", l.quadri[-1][0]-t < .35, l.quadri[-1][0]-t); time.sleep(3.2)
s = scarti(l, t); check("dopo la pausa ancora insieme", len(s) >= 2 and max(map(abs, s)) < .04, [round(x*1000) for x in s]); p1 = int(l.visti("P")[-1][1].split()[1]); check("da dov'era", 2300 < p1-p0 < 3500, (p0, p1))
# ---- salti: avanti, indietro, a un istante
t = time.monotonic(); n = len(l.quadri); l.di("J 5"); check("salta avanti: l'immagine arriva subito", l.aspetta(lambda: len(l.quadri) > n, 1.5), len(l.quadri)-n); time.sleep(2.6); p2 = int(l.visti("P")[-1][1].split()[1]); check("salta avanti: di quanto", 5000 < p2-p1 < 9300, (p1, p2)); s = scarti(l, t+.6); check("dopo il salto ancora insieme", len(s) >= 1 and max(map(abs, s)) < .04, [round(x*1000) for x in s])
t = time.monotonic(); l.di("G 3000"); time.sleep(2.6); p3 = int(l.visti("P")[-1][1].split()[1]); check("va a tre secondi", 4500 < p3 < 6200, p3); s = scarti(l, t+.6); check("e ancora insieme", len(s) >= 1 and max(map(abs, s)) < .04, [round(x*1000) for x in s])
for k in range(12): l.di("J 1"); time.sleep(.02)
l.aspetta(lambda: l.ev[-1][1][0] != "L", 1); time.sleep(1.2); p4 = int(l.visti("P")[-1][1].split()[1]); check("dodici salti di fila si sommano", 16000 < p4 <= 19500, p4)
l.di("G 0"); time.sleep(1.5); l.di("J -30"); time.sleep(1.5); check("non prima dell'inizio", 0 <= int(l.visti("P")[-1][1].split()[1]) < 2200, l.visti("P")[-1])
# ---- muto: il filmato continua, e il suono torna insieme all'immagine
l.di("G 2000"); time.sleep(.7); l.di("A 0"); time.sleep(.4); n = len(l.suono.forti); q = len(l.quadri); time.sleep(2.2); check("muto", len(l.suono.forti) == n and len(l.quadri)-q > 45, (len(l.suono.forti)-n, len(l.quadri)-q)); t = time.monotonic(); l.di("A 1"); time.sleep(2.7); s = scarti(l, t+.3); check("il suono torna, insieme all'immagine", len(s) >= 2 and max(map(abs, s)) < .04, [round(x*1000) for x in s])
# ---- la pagina gira: la misura nuova, anche in pausa
l.di("O 768 932 0 0 768 432"); check("gira", l.aspetta(lambda: l.visti("W 768"), 1)); time.sleep(.3); check("il filmato in alto, largo quanto lo schermo", l.quadri[-1][1] == "D 0 0 768 432", l.quadri[-1]); l.di("P 1"); l.aspetta(lambda: l.ev[-1][1] == "S 1" or l.visti("S 1"), 1); time.sleep(.3); n = len(l.quadri)
l.di("O 1024 676 0 50 1024 576"); check("in pausa si ridisegna", l.aspetta(lambda: len(l.quadri) > n, 1) and l.quadri[-1][1] == "D 0 50 1024 576", l.quadri[-1]); l.di("O 1024 676 600 10 400 300"); l.aspetta(lambda: l.quadri[-1][1] == "D 600 47 400 225", 1); check("un riquadro piccolo: proporzioni giuste", l.quadri[-1][1] == "D 600 47 400 225", l.quadri[-1]); check("fuori dal riquadro e' vuoto", l.pix(100, 100) == 0 and l.pix(700, 30) == 0 and l.pix(700, 150) != 0)
n = len(l.quadri); l.di("G 9000"); check("un salto in pausa mostra l'immagine", l.aspetta(lambda: len(l.quadri) > n, 1.5)); time.sleep(.5); n = len(l.quadri); time.sleep(.6); check("e resta in pausa", len(l.quadri) == n, len(l.quadri)-n); l.di("P 0"); time.sleep(.5); check("poi riprende", len(l.quadri) > n+5)
l.di("G 18500"); check("arriva alla fine", l.aspetta(lambda: l.visti("F"), 5), l.ev[-3:]); check("ed esce da solo", l.p.wait(3) == 0); check("l'ultimo istante e' la durata", l.visti("P")[-1][1].split()[1] == l.visti("P")[-1][1].split()[2], l.visti("P")[-1]); l.chiudi()
# ---- cose storte
l = Lettore(P, U+"/l", "guarda", "/non/esiste.mp4"); check("un file che non c'e'", l.aspetta(lambda: l.visti("F"), 3) and l.visti("E"), l.ev); l.chiudi()
open(U+"/rotto.mp4", "wb").write(os.urandom(300000)); l = Lettore(P, U+"/l", "guarda", U+"/rotto.mp4"); check("un file che non e' un filmato", l.aspetta(lambda: l.visti("F"), 3) and l.visti("E"), l.ev); l.chiudi()
b = bytearray(open(f[0], "rb").read()); b[len(b)//2:len(b)//2+4000] = os.urandom(4000); open(U+"/graffi.mp4", "wb").write(b); l = Lettore(P, U+"/l", "guarda", U+"/graffi.mp4"); l.aspetta(lambda: l.visti("L 0")); l.di("G 9000"); time.sleep(4); check("un file graffiato continua", int(l.visti("P")[-1][1].split()[1]) > 11000 and l.p.poll() is None, l.ev[-3:]); l.chiudi()
l = Lettore(P, U+"/l", "guarda", *f); l.aspetta(lambda: l.visti("L 0")); l.pigro = .15; time.sleep(4); p = int(l.visti("P")[-1][1].split()[1]); check("se chi guarda e' lento si saltano fotogrammi, non il tempo", 3000 < p < 4600, p); check("e lo dice", l.aspetta(lambda: l.visti("T"), 3) and int(l.visti("T")[-1][1].split()[2]) > 40, l.visti("T")); check("il suono non si interrompe", not l.suono.buchi, l.suono.buchi); l.chiudi()
l = Lettore(P, U+"/l", "guarda", *f); l.aspetta(lambda: l.visti("L 0")); time.sleep(1); l.pigro = .39; time.sleep(5); l.pigro = 0; time.sleep(3); l.guarda = chiaro; t = time.monotonic(); time.sleep(3); s = scarti(l, t); check("dopo un ingorgo si rimette in pari", len(s) >= 2 and max(map(abs, s)) < .045, [round(x*1000) for x in s]); l.chiudi()
# ---- con un YouTube finto: la qualita' cambia da sola e senza fermarsi, solo audio e ritorno, indirizzi scaduti, rete lenta
F = {h: lampi(U, 60, w, h, 30, sep=True, gop=90) for h, w in ((480, 854), (360, 640), (240, 426))}; file = {h: v[0] for h, v in F.items()}; file["a"] = F[360][1]; PAG, TUTTO = "O 1024 676 16 8 640 360", "O 1024 676 0 0 1024 626"
def apre(t, *a, pag=PAG, **k): l = Lettore(P, U+"/l", "guarda", "finto_12345", *(a or ("0", "0")), env=t.env, **k); l.guarda = lambda l: l.pix(512, 313) & 255 > 180 if l.quadri and l.quadri[-1][1].split()[3] == "1024" else l.pix(336, 188) & 255 > 180; l.di(pag); l.aspetta(lambda: l.visti("L 0"), 6); return l
def pause(l, da): q = [t for t, _, _ in l.quadri if t > da]; return max((b-a for a, b in zip(q, q[1:])), default=9)
alt = lambda l: l.visti("K")[-1][1].split()[1]; t = Tubo(file); l = apre(t); t0 = time.monotonic(); check("in rete: si comincia da 360p", alt(l) == "360" and l.visti("K")[-1][1] == "K 360 0 480 360 240", l.visti("K")); check("senza chiedere le altre qualita'", {k for _, k, _, _ in t.chiesti} == {360, "a"}, t.chiesti)
time.sleep(2.5); l.di(TUTTO); check("a tutto schermo sale a 480p da solo", l.aspetta(lambda: alt(l) == "480", 7), l.visti("K")); time.sleep(3); l.di(PAG); check("nel riquadro torna a 360p", l.aspetta(lambda: alt(l) == "360", 10), l.visti("K")); time.sleep(2)
l.di("K 240"); check("240p a mano", l.aspetta(lambda: alt(l) == "240", 5) and l.visti("K")[-1][1].split()[2] == "240", l.visti("K")); time.sleep(1.5); s = scarti(l); check("mai una pausa", pause(l, t0) < .12, round(pause(l, t0)*1000)); check("ne' un buco nel suono", not l.suono.buchi, l.suono.buchi); check("lampo e bip sempre insieme", len(s) > 15 and max(map(abs, s)) < .045, [round(x*1000) for x in s]); check("una richiesta sola a YouTube", t.player == 1, t.player)
l.di("K 0"); t1 = time.monotonic(); l.di("V 1"); time.sleep(.5); n = len(l.quadri); c = len(t.chiesti); time.sleep(3); check("solo audio: il filmato non si scarica piu'", len(l.quadri) == n and all(k == "a" for _, k, _, _ in t.chiesti[c:]), t.chiesti[c:]); p0 = int(l.visti("P")[-1][1].split()[1]); l.di("V 0"); check("e quando serve torna", l.aspetta(lambda: len(l.quadri) > n+5, 4)); time.sleep(2.5); s = scarti(l, t1+4); check("al punto giusto", len(s) >= 2 and max(map(abs, s)) < .045, [round(x*1000) for x in s]); check("il suono non si e' accorto di niente", not l.suono.buchi and l.suono.aperto == 1, (l.suono.buchi, l.suono.aperto))
l.di("P 1"); l.aspetta(lambda: l.ev[-1][1] == "S 1" or l.visti("S 1"), 1); l.di("V 1"); time.sleep(.4); n = len(l.quadri); l.di("V 0"); check("anche in pausa", l.aspetta(lambda: len(l.quadri) > n, 4)); time.sleep(.5); n = len(l.quadri); time.sleep(.5); check("e resta in pausa", len(l.quadri) == n); l.di("P 0"); l.di("G 50000"); time.sleep(1); l.di("V 1"); check("fino alla fine", l.aspetta(lambda: l.visti("F"), 14), l.ev[-3:]); check("esce da solo", l.p.wait(3) == 0); l.chiudi()
# ---- mentre si prepara un'altra qualita' si salta, si cambia idea, si chiude
l = apre(t); time.sleep(2.2)
for c in ("K 480", "G 20000", "K 240", "K 480", "J 10", TUTTO, PAG, "K 0", "V 1", "K 480", "V 0", "J -5", TUTTO): l.di(c); time.sleep(.23)
time.sleep(1.5); t0 = time.monotonic(); n = len(l.quadri); time.sleep(3); check("comandi a raffica: va avanti", len(l.quadri)-n > 80 and pause(l, t0) < .12, (len(l.quadri)-n, round(pause(l, t0)*1000))); check("con la qualita' chiesta per ultima", l.aspetta(lambda: alt(l) == "480", 6), l.visti("K")[-3:]); s = scarti(l, t0); check("e il suono insieme", len(s) >= 2 and max(map(abs, s)) < .045, [round(x*1000) for x in s]); l.di("K 360"); time.sleep(.15); check("si chiude mentre prepara", l.chiudi() == 0)
# ---- gli indirizzi scadono: se ne chiedono altri, e si riprende da li'. Subito, e nel mezzo di un filmato grosso
t.male = {360: 2}; n = t.player; l = apre(t, "0", "10000"); check("un indirizzo che non va: se ne chiede un altro", l.aspetta(lambda: 10500 < int(l.visti("P")[-1][1].split()[1]) < 12000, 5) and t.player == n+3 and not l.visti("E"), (t.player-n, l.visti("P")[-1], l.visti("E"))); l.chiudi()
G = lampi(U, 40, 640, 360, 30, sep=True, gop=90, grosso=True); t4 = Tubo({480: G[0], 360: G[0], 240: F[240][0], "a": G[1]}); l = apre(t4); time.sleep(1); n = t4.player; t4.male = {360: 1}; l.di("G 30000"); check("nel mezzo: si riprende da li'", l.aspetta(lambda: t4.player > n, 6) and l.aspetta(lambda: 30300 < int(l.visti("P")[-1][1].split()[1]) < 32000, 5) and not l.visti("E"), (t4.player-n, l.visti("P")[-1], l.visti("E"))); l.chiudi()
# ---- la rete non basta: si ferma ad aspettare, e se succede ancora scende di qualita' da solo
t4.lento = 260000; l = apre(t4); check("rete lenta: scende a 240p", l.aspetta(lambda: alt(l) == "240", 40), (l.visti("K"), l.visti("L")[-4:])); time.sleep(5); t0 = time.monotonic(); time.sleep(4); check("e va liscio", pause(l, t0) < .12, round(pause(l, t0)*1000)); l.chiudi()
t.no = "Video privato"; l = Lettore(P, U+"/l", "guarda", "finto_12345", "0", "0", env=t.env); check("un video che non si puo' vedere: dice perche'", l.aspetta(lambda: l.visti("F"), 8) and l.visti("E")[0][1] == "E Video privato", l.ev); l.chiudi(); t.no = None
# ---- un film largo e un video girato: la misura giusta, e i nomi di YouTube
V = lampi(U, 20, 480, 854, 30, sep=True, gop=60); V2 = lampi(U, 20, 360, 640, 30, sep=True, gop=60); t2 = Tubo({854: V[0], 640: V2[0], "a": V[1]}, {854: 480, 640: 360}); l = apre(t2); l.aspetta(lambda: len(l.quadri) > 3); check("girato: tutto dentro, al centro", l.quadri[-1][1] == "D 234 8 203 360", l.quadri[-1]); l.di("O 1024 676 692 484 320 180"); l.aspetta(lambda: l.quadri[-1][1].split()[4] == "180", 1); check("anche piccolo", l.quadri[-1][1] == "D 801 484 101 180", l.quadri[-1]); l.chiudi()
W = lampi(U, 20, 640, 268, 30, sep=True, gop=60); t3 = Tubo({268: W[0], "a": W[1]}, {268: 360}); l = apre(t3); l.aspetta(lambda: len(l.quadri) > 3); check("un film largo: 360p, con le strisce sopra e sotto", l.visti("K")[-1][1] == "K 360 0 360" and l.quadri[-1][1] == "D 16 54 640 268", (l.visti("K"), l.quadri[-1])); l.chiudi()
print("ERRORI:", err); sys.exit(err > 0)
