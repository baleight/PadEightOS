#!/usr/bin/env python3
"""Prova Solitario e 2048 (app/giochi/solitario.h) giocando partite vere: stesso seme del programma, stesse regole riscritte qui, e
dopo ogni mossa si confronta lo schermo. Stessi strumenti e argomenti di test_ipadui.py."""
import os
_s = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "test_ipadui.py"), encoding="utf-8").read()
exec(compile(_s[:_s.index("p = subprocess.Popen([EXE]")], "test_ipadui.py", "exec"))
SEME = 3473; G = [(137+i % 4*250, 217+i//4*314) for i in range(8)]; NUOVA, ANNULLA = (387, 740), (590, 740)
def dado(s):
    st = [s]
    def rnd(n):
        s = st[0]; s ^= (s << 13) & 0xffffffff; s ^= s >> 17; s ^= (s << 5) & 0xffffffff; st[0] = s; return s % n
    return rnd
# ------------------------------------------------------------ il solitario rifatto qui: carte = seme*13 + valore
def mazzo(seme):
    r = dado(seme); d = list(range(52))
    for i in range(51, 0, -1): j = r(i+1); d[i], d[j] = d[j], d[i]
    T = []; k = 0
    for c in range(7): T.append(d[k:k+c+1]); k += c+1
    return T, list(range(7)), d[k:], [], [0]*4
rosso = lambda c: c < 26
def sta(c, col): return c % 13 == 12 if not col else rosso(col[-1]) != rosso(c) and col[-1] % 13 == c % 13+1
def scelta(T, dn, st, wa, f):
    for c in range(7):
        if T[c] and f[T[c][-1]//13] == T[c][-1] % 13: return "f", c
    if wa and f[wa[-1]//13] == wa[-1] % 13: return "fw",
    for c in range(7):
        if T[c] and (dn[c] or T[c][0] % 13 != 12):
            for d in range(7):
                if d != c and sta(T[c][dn[c]], T[d]) and (dn[c] or T[d]): return "m", c, dn[c], d
    for d in range(7):
        if wa and sta(wa[-1], T[d]): return "w", d
    return "s",
def applica(m, T, dn, st, wa, f):
    def scopri(c):
        if T[c] and dn[c] == len(T[c]): dn[c] -= 1
    if m[0] == "f": x = T[m[1]].pop(); f[x//13] += 1; scopri(m[1])
    elif m[0] == "fw": x = wa.pop(); f[x//13] += 1
    elif m[0] == "m": _, c, i, d = m; T[d] += T[c][i:]; del T[c][i:]; scopri(c)
    elif m[0] == "w": T[m[1]].append(wa.pop())
    elif st: wa.append(st.pop())
    else: st.extend(reversed(wa)); wa.clear()
X = lambda c: 50+c*136
def Y(T, dn, c, i):
    y = 48+148+20; up = len(T[c])-dn[c]; o = 34
    if up > 1: o = min(o, (712-8-y-148-dn[c]*13)//(up-1))
    return y+min(i, dn[c])*13+max(0, i-dn[c])*o
visti = {}
def angolo(F, x, y): return b"".join(F[((y+5+r)*1024+x+5)*4:((y+5+r)*1024+x+48)*4] for r in range(24))
def guarda(s):                                  # le carte che si vedono sono quelle del modello? ('' se si')
    T, dn, st, wa, f = s; F = fb(); lista = [(T[c][i], X(c), Y(T, dn, c, i)) for c in range(7) for i in range(dn[c], len(T[c]))]
    if wa: lista.append((wa[-1], X(1), 48))
    lista += [(k*13+f[k]-1, X(3+k), 48) for k in range(4) if f[k]]
    for c, x, y in lista:
        a = angolo(F, x, y)
        if visti.setdefault(c, a) != a: return f"carta {c} a {x},{y}"
        if any(b == a for k, b in visti.items() if k != c): return f"carta {c} uguale a un'altra"
    return ""
def ok(s, t=1.5):
    e = [""]
    def f(): e[0] = guarda(s); return not e[0]
    return "" if wait(f, t) else e[0]
p = subprocess.Popen([EXE], stdout=subprocess.DEVNULL, env={})
try:
    time.sleep(.8); wr(RUN+"/seme", str(SEME)); tap(*GIOCHI); time.sleep(.3); shot("k00-giochi"); tap(*G[6]); time.sleep(.3); shot("k01-solitario")
    s = mazzo(SEME); T, dn, st, wa, f = s; check("carte date come previsto", ok(s) == "", ok(s))
    inizio = region(fb(), 0, 36, 1024, 676); tap(X(0)+50, 100); applica(("s",), *s); check("toccando il mazzo si gira una carta", ok(s) == "", ok(s)); tap(*ANNULLA); check("Annulla mossa", wait(lambda: region(fb(), 0, 36, 1024, 676) == inizio)); s = mazzo(SEME); T, dn, st, wa, f = s
    c = 6; drag((X(c)+50, Y(T, dn, c, 6)+60), (X(0)+50, 640)) if not sta(T[6][-1], T[0]) else None; check("carta lasciata dove non puo' stare: torna al suo posto", wait(lambda: region(fb(), 0, 36, 1024, 650) == inizio[:1024*650*4]))
    n = 0; err = ""; tipi = {}
    while n < 200 and (st or wa or any(dn)):
        m = scelta(*s); k = m[0]; tipi[k] = tipi.get(k, 0)+1
        if k == "f": x, y = X(m[1])+50, Y(T, dn, m[1], len(T[m[1]])-1)+70; applica(m, *s); (tap(x, y, .03, .05) if n % 2 else drag((x, y), (X(5)+40, 110)))
        elif k == "fw": applica(m, *s); (tap(X(1)+50, 110, .03, .05) if n % 2 else drag((X(1)+50, 110), (X(4), 120)))
        elif k == "m": _, a, i, d = m; x, y = X(a)+50, Y(T, dn, a, i)+8; y1 = Y(T, dn, d, max(0, len(T[d])-1))+30; applica(m, *s); drag((x, y), (X(d)+60, y1))
        elif k == "w": d = m[1]; y1 = Y(T, dn, d, max(0, len(T[d])-1))+60; applica(m, *s); drag((X(1)+50, 100), (X(d)+30, y1))
        else: applica(m, *s); tap(X(0)+50, 100, .03, .05)
        n += 1; err = ok(s) if st or wa or any(dn) else ""          # dopo l'ultima l'iPad ha gia' cominciato a finire da solo
        if err: break
        if n == 25: shot("k02-a-meta")
    check(f"partita giocata mossa per mossa ({n} mosse: {tipi})", not err and n < 200, (n, err)); shot("k03-quasi")
    check("tutto scoperto: finisce da sola", wait(lambda: all(angolo(fb(), X(3+k), 48) == visti.get(k*13+12) for k in range(4) if k*13+12 in visti) and sum(k*13+12 in visti for k in range(4)) >= 2 and len({bytes(pixr(X(c)+40, 300)) for c in range(7)}) == 1, 12) if (pixr := lambda x, y: fb()[(y*1024+x)*4:(y*1024+x)*4+4]) else 0); time.sleep(.3); shot("k04-risolto")
    # ------------------------------------------------ 2048
    S2 = 99; wr(RUN+"/seme", str(S2)); tap(*BACK); tap(*G[7]); time.sleep(.3); r = dado(S2); v = [0]*16
    def nuova():
        e = [i for i in range(16) if not v[i]]
        if e: i = e[r(len(e))]; v[i] = 1 if r(10) else 2
    def scorri(v, d):
        o = v[:]; pt = 0
        for l in range(4):
            ix = [[l*4+k, l*4+3-k, k*4+l, (3-k)*4+l][d] for k in range(4)]; q = [o[i] for i in ix if o[i]]; w = []
            while q:
                a = q.pop(0)
                if q and q[0] == a: q.pop(0); w.append(a+1); pt += 2 << a
                else: w.append(a)
            for k, i in enumerate(ix): o[i] = w[k] if k < len(w) else 0
        return o, pt
    COL = [ruolo("BOX")]+[tinta(h) for h in (17, 16, 15, 14, 13, 11, 9, 7, 5, 3, 0)]       # la casella vuota, poi una tinta per numero (tw_draw)
    def caselle():
        F = memoryview(fb()).cast("I"); q = [F[(74+i//4*150+30)*1024+212+i % 4*150+18] & 0xffffff for i in range(16)]
        return all(x == COL[min(v[i], 11)] or (v[i] and sum(F[(74+i//4*150+30)*1024+212+i % 4*150+18] & 0xffffff == COL[k] for k in range(1, 12)) == 0) for i, x in enumerate(q))
    nuova(); nuova(); check("2048: due caselle all'inizio", wait(caselle)); shot("k05-2048"); punti = 0; mosse = 0; DR = [((650, 400), (330, 400)), ((330, 400), (650, 400)), ((512, 550), (512, 220)), ((512, 220), (512, 550))]; prima = None
    for giro in range(400):
        for d in (0, 3, 1, 2):
            o, pt = scorri(v, d)
            if o != v: break
        else: break
        prima = v[:]; v[:] = o; punti += pt; nuova(); drag(*DR[d]); mosse += 1
        if not wait(caselle, 1): break
        if mosse >= 120: break
    check(f"2048: {mosse} mosse come previsto, {punti} punti", caselle() and mosse >= 40, (mosse, v)); shot("k06-2048-dopo"); finita = all(scorri(v, d)[0] == v for d in range(4))
    ora = v[:]; v[:] = prima; tap(*ANNULLA); check("Annulla: torna la mossa di prima", wait(caselle)); check("ancora viva", p.poll() is None)
    tap(*HOME); tap(*GIOCHI); tap(*G[7]); check("la partita resta", wait(caselle)); tap(*NUOVA); time.sleep(.3); check("Nuova partita", sum(1 for i in range(16) if fb()[((74+i//4*150+30)*1024+212+i % 4*150+18)*4:][:3] != COL[0].to_bytes(3, "little")) == 2)
finally:
    p.kill(); p.wait()
print("ERRORI:", bad); sys.exit(bad != 0)
