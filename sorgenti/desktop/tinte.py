#!/usr/bin/env python3
"""tinte.py - calcola sul PC i colori del sistema e li scrive in tema_dati.h; sull'iPad si leggono soltanto.

  tinte.py > tema_dati.h        le tabelle: i sette accenti di GleamOS x chiaro/scuro x ruoli, e le coppie fondo/simbolo delle icone
  tinte.py prova                controlla il contrasto di tutte le combinazioni (4,5:1 i testi, 3:1 i simboli); esce con 1 se una non va

I ruoli sono quelli di Material Design 3 (m3.material.io). Il colore si ragiona in HCT: H tinta e C intensita' di CAM16, T tono = L* di
CIELAB. A parita' di tono la luminosita' e' la stessa per ogni tinta, quindi anche il contrasto. Formule: CIE 248:2022 (CAM16) e CIE 15.

I sette accenti e i fondi sono quelli di GleamOS (src/gleam-glass-ui.c, licenza MIT: licenze/GleamOS-MIT.txt). Dove il bianco sopra l'accento
non si leggerebbe (meno di 4,5:1) l'accento diventa un po' piu' scuro o, se e' molto chiaro, ci si scrive sopra in scuro."""
import math, sys

PARTENZA = 0x1FA5C3                             # il turchese di partenza: tinta 0 delle icone
TINTE = 24                                      # le tinte delle icone, ogni 15 gradi
ACCENTI = [("Zaffiro", 0x2B8ADA), ("Smeraldo", 0x10B981), ("Viola", 0x8B5CF6), ("Corallo", 0xF43F5E), ("Ambra", 0xF59E0B), ("Ghiaccio", 0x06B6D4), ("Grafite", 0x64748B)]
CHIARO = dict(SURFACE=0xF2F5FA, SURFACE_DIM=0xD8DEE8, BOX_LOWEST=0xFFFFFF, BOX_LOW=0xF6F8FB, BOX=0xE9EEF5, BOX_HIGH=0xE4E8F0, BOX_HIGHEST=0xDCE2EC, ON_SURFACE=0x161A24, ON_SURFACE_VAR=0x48526A, OUTLINE=0x6B7689,
              OUTLINE_VAR=0xC9D1DE, INV_SURFACE=0x1B1E26, ON_INV_SURFACE=0xF4F7FC, CARD=0xFFFFFF, THUMB=0xFFFFFF)
SCURO = dict(SURFACE=0x1B1E26, SURFACE_DIM=0x14161C, BOX_LOWEST=0x14161C, BOX_LOW=0x20242E, BOX=0x242936, BOX_HIGH=0x2A303E, BOX_HIGHEST=0x343C4E, ON_SURFACE=0xF4F7FC, ON_SURFACE_VAR=0xBCC4D3, OUTLINE=0x98A2B5,
             OUTLINE_VAR=0x394154, INV_SURFACE=0xF4F7FC, ON_INV_SURFACE=0x161A24, CARD=0x242936)

# ------------------------------------------------------------------ CAM16, condizioni di visione di sRGB (sfondo L* 50, contorno medio)
M16 = ((0.401288, 0.650173, -0.051461), (-0.250268, 1.204414, 0.045854), (-0.002079, 0.048952, 0.953127))
INV = ((1.86206786, -1.01125463, 0.14918677), (0.38752654, 0.62144744, -0.00897398), (-0.01584150, -0.03412294, 1.04996444))
BIANCO = (95.047, 100.0, 108.883)
def lin(v): v /= 255; return 100*(v/12.92 if v <= .040449936 else ((v+.055)/1.055)**2.4)
def delin(v): v /= 100; return 255*(v*12.92 if v <= .0031308 else 1.055*v**(1/2.4)-.055)
def xyz(c): r, g, b = (lin(c >> s & 255) for s in (16, 8, 0)); return .41233895*r+.35762064*g+.18051042*b, .2126*r+.7152*g+.0722*b, .01932141*r+.11916382*g+.95034478*b
def rgb(x, y, z): return 3.2413774792388685*x-1.5376652402851851*y-.49885366846268053*z, -.9691452513005321*x+1.8758853451067872*y+.04156585616912061*z, .05562093689691305*x-.20395524564742123*y+1.0571799111220335*z
def y_di(t): return 100*(((t+16)/116)**3 if t > 8 else t/903.2962962962963)
def tono(c): y = xyz(c)[1]/100; return 116*y**(1/3)-16 if y > 216/24389 else y*24389/27
def mat(m, v): return tuple(sum(a*b for a, b in zip(r, v)) for r in m)
LA = 200/math.pi*y_di(50)/100; N = y_di(50)/BIANCO[1]; Cc, Nc = .69, 1.0       # contorno medio: F 1, c 0,69, Nc 1
K = 1/(5*LA+1); FL = K**4*LA+.1*(1-K**4)**2*(5*LA)**(1/3); Z = 1.48+math.sqrt(N); NBB = .725/N**.2
D = max(0, min(1, 1-1/3.6*math.exp((-LA-42)/92))); RW = mat(M16, BIANCO); DC = [D*100/w+1-D for w in RW]
def adatta(v): f = (FL*abs(v)/100)**.42; return math.copysign(400*f/(f+27.13), v)
def torna(v): a = abs(v); return math.copysign(100/FL*(27.13*a/(400-a))**(1/.42), v) if a < 400 else math.copysign(1e9, v)
AW = (lambda r, g, b: (2*r+g+.05*b)*NBB)(*(adatta(d*w) for d, w in zip(DC, RW)))
def cam(c):                                     # -> tinta, intensita'
    r, g, b = (adatta(d*v) for d, v in zip(DC, mat(M16, xyz(c))))
    a, bb = (11*r-12*g+b)/11, (r+g-2*b)/9; h = math.degrees(math.atan2(bb, a)) % 360
    J = 100*((2*r+g+.05*b)*NBB/AW)**(Cc*Z); et = .25*(math.cos(math.radians(h if h >= 20.14 else h+360)+2)+3.8)
    t = 50000/13*et*Nc*NBB*math.hypot(a, bb)/((20*r+20*g+21*b)/20+.305); al = t**.9*(1.64-.29**N)**.73
    return h, al*math.sqrt(J/100)
def da_jch(J, C, h):                            # -> r, g, b lineari, anche fuori gamma
    al = C/math.sqrt(J/100) if J > 0 else 0; t = (al/(1.64-.29**N)**.73)**(1/.9); hr = math.radians(h); et = .25*(math.cos(hr+2)+3.8)
    ac = AW*(J/100)**(1/Cc/Z); p1 = et*50000/13*Nc*NBB; p2 = ac/NBB; gam = 23*(p2+.305)*t/(23*p1+11*t*math.cos(hr)+108*t*math.sin(hr))
    a, b = gam*math.cos(hr), gam*math.sin(hr)
    v = ((460*p2+451*a+288*b)/1403, (460*p2-891*a-261*b)/1403, (460*p2-220*a-6300*b)/1403)
    return rgb(*mat(INV, [torna(x)/d for x, d in zip(v, DC)]))
def hct(h, c, t):                               # il colore con quella tinta e quel tono, e l'intensita' chiesta o la piu' alta possibile
    if t <= 0: return 0
    if t >= 100: return 0xFFFFFF
    Y = y_di(t)
    def prova(C):
        a, b = 0.0, 100.0
        for _ in range(48):
            m = (a+b)/2; r = da_jch(m, C, h)
            if .2126*r[0]+.7152*r[1]+.0722*r[2] < Y: a = m
            else: b = m
        return r, all(-.02 <= x <= 100.02 for x in r)
    r, ok = prova(c)
    if not ok:
        a, b = 0.0, c
        for _ in range(24):
            m = (a+b)/2
            if prova(m)[1]: a = m
            else: b = m
        r = prova(a)[0]
    o = 0
    for x in r: o = o << 8 | max(0, min(255, round(delin(max(0, x)))))
    return o

def lum(c): return .2126*lin(c >> 16 & 255)+.7152*lin(c >> 8 & 255)+.0722*lin(c & 255)
def contrasto(a, b): a, b = lum(a), lum(b); return (max(a, b)+5)/(min(a, b)+5)

# ------------------------------------------------------------------ i ruoli
H0, C0 = cam(PARTENZA); T0 = tono(PARTENZA)
def base(i, scuro):                             # Material Design 3 per la tinta i, 0..TINTE-1: quello che GleamOS non dice viene da qui
    h = (H0+i*360/TINTE) % 360; H = lambda c, t, d=0: hct((h+d) % 360, c, t)
    if not scuro: r = [
        ("PRIMARY", PARTENZA if not i else H(min(C0, 40), T0)), ("ON_PRIMARY", H(16, 10)),
        ("ACCENT", H(40, 38)),                  # lo stesso colore piu' scuro: scritte, collegamenti e simboli sui fondi
        ("PRIMARY_BOX", H(24, 90)), ("ON_PRIMARY_BOX", H(32, 22)),
        ("SECONDARY", H(16, 38)), ("ON_SECONDARY", 0xFFFFFF), ("SECONDARY_BOX", H(13, 91)), ("ON_SECONDARY_BOX", H(16, 20)),
        ("TERTIARY", H(26, 38, 70)), ("ON_TERTIARY", 0xFFFFFF), ("TERTIARY_BOX", H(22, 90, 70)), ("ON_TERTIARY_BOX", H(26, 20, 70)),
        ("ERROR", hct(25, 72, 40)), ("ON_ERROR", 0xFFFFFF), ("ERROR_BOX", hct(25, 22, 90)), ("ON_ERROR_BOX", hct(25, 60, 25)),
        ("GOOD", hct(145, 48, 40)), ("GOOD_BOX", hct(145, 28, 90)), ("ON_GOOD_BOX", hct(145, 36, 22)),
        ("WARN", hct(70, 60, 42)), ("WARN_BOX", hct(75, 30, 90)), ("ON_WARN_BOX", hct(65, 40, 25)),
        ("SURFACE", H(5, 97.5)), ("SURFACE_DIM", H(7, 87)), ("BOX_LOWEST", 0xFFFFFF), ("BOX_LOW", H(6, 95.5)), ("BOX", H(7, 93.5)), ("BOX_HIGH", H(8, 91.5)), ("BOX_HIGHEST", H(9, 89.5)),
        ("ON_SURFACE", H(6, 11)), ("ON_SURFACE_VAR", H(9, 33)), ("OUTLINE", H(9, 50)), ("OUTLINE_VAR", H(9, 80)),
        ("INV_SURFACE", H(7, 20)), ("ON_INV_SURFACE", H(5, 95)), ("INV_PRIMARY", H(30, 80)),
        ("CARD", H(2, 99.4)), ("TRACK", H(18, 87)), ("THUMB", 0xFFFFFF), ("ON_THUMB", H(40, 38)),
        ("GOOD_BAR", hct(145, 38, 58)), ("WARN_BAR", hct(68, 56, 60)), ("ERROR_BAR", hct(25, 58, 57))]
    else: r = [
        ("PRIMARY", H(min(C0, 40)*.86, 70)), ("ON_PRIMARY", H(18, 10)),
        ("ACCENT", H(28, 80)),
        ("PRIMARY_BOX", H(22, 30)), ("ON_PRIMARY_BOX", H(20, 91)),
        ("SECONDARY", H(12, 80)), ("ON_SECONDARY", H(14, 18)), ("SECONDARY_BOX", H(12, 28)), ("ON_SECONDARY_BOX", H(12, 90)),
        ("TERTIARY", H(22, 80, 70)), ("ON_TERTIARY", H(24, 18, 70)), ("TERTIARY_BOX", H(20, 30, 70)), ("ON_TERTIARY_BOX", H(18, 91, 70)),
        ("ERROR", hct(25, 44, 78)), ("ON_ERROR", hct(25, 50, 16)), ("ERROR_BOX", hct(25, 44, 29)), ("ON_ERROR_BOX", hct(25, 22, 90)),
        ("GOOD", hct(145, 40, 78)), ("GOOD_BOX", hct(145, 30, 28)), ("ON_GOOD_BOX", hct(145, 26, 90)),
        ("WARN", hct(75, 46, 80)), ("WARN_BOX", hct(70, 32, 30)), ("ON_WARN_BOX", hct(75, 26, 90)),
        ("SURFACE", H(4, 8)), ("SURFACE_DIM", H(4, 6)), ("BOX_LOWEST", H(4, 5)), ("BOX_LOW", H(5, 12)), ("BOX", H(6, 15)), ("BOX_HIGH", H(7, 19)), ("BOX_HIGHEST", H(8, 24)),
        ("ON_SURFACE", H(4, 90)), ("ON_SURFACE_VAR", H(7, 79)), ("OUTLINE", H(8, 60)), ("OUTLINE_VAR", H(8, 32)),
        ("INV_SURFACE", H(5, 90)), ("ON_INV_SURFACE", H(6, 18)), ("INV_PRIMARY", H(38, 40)),
        ("CARD", H(6, 17)), ("TRACK", H(14, 33)), ("THUMB", H(18, 10)), ("ON_THUMB", H(28, 80)),
        ("GOOD_BAR", hct(145, 34, 68)), ("WARN_BAR", hct(72, 44, 72)), ("ERROR_BAR", hct(25, 44, 68))]
    return r
def finche(h, c, t, passo, fondi, minimo):      # il tono piu' vicino a t che si legge su tutti i fondi
    while 0 < t < 100:
        x = hct(h, c, t)
        if all(contrasto(x, f) >= minimo for f in fondi): return x
        t += passo
    raise SystemExit("nessun tono va bene")
def ruoli(a, scuro):                            # a: l'accento
    col = ACCENTI[a][1]; h, c = cam(col); t = tono(col); i = TINTE if c < 18 else round((h-H0) % 360/(360/TINTE)) % TINTE; r = dict(base(i, scuro)); r.update(SCURO if scuro else CHIARO)
    if t > 61: r["PRIMARY"], r["ON_PRIMARY"] = col, 0x0D1420
    else: r["PRIMARY"], r["ON_PRIMARY"] = finche(h, c, t, -.5, [0xFFFFFF], 4.5), 0xFFFFFF
    fondi = [r[k] for k in FONDI]
    r["ACCENT"] = finche(h, c, 80 if scuro else min(t, 45), 1 if scuro else -1, fondi+[r["PRIMARY_BOX"], r["SECONDARY_BOX"]], 4.5)
    r["ON_THUMB"] = r["ACCENT"] if not scuro else r["PRIMARY"]
    if scuro: r["THUMB"] = 0xFFFFFF; r["ON_THUMB"] = finche(h, c, 45, -1, [0xFFFFFF], 4.5)
    r["INV_PRIMARY"] = finche(h, c, 45 if scuro else 75, -1 if scuro else 1, [r["INV_SURFACE"]], 4.5)
    for k, x, y in (("ERROR", 25, 72), ("GOOD", 145, 48), ("WARN", 70, 60)): r[k] = finche(x, y if not scuro else y*.62, 80 if scuro else 40, 1 if scuro else -1, fondi+([r["SECONDARY_BOX"]] if k == "ERROR" else []), 4.5)
    r["ON_ERROR"] = 0x2B0605 if scuro else 0xFFFFFF
    return list(r.items())
def icona(i, scuro):                            # fondo e simbolo tenui, lo stesso tono per tutte: figurine, copertine, pedine
    h = (H0+i*360/TINTE) % 360
    return (hct(h, 21, 30), hct(h, 30, 84)) if scuro else (hct(h, 23, 89), hct(h, 42, 36))
def viva(i, scuro): return hct((H0+i*360/TINTE) % 360, 58, 43 if scuro else 49), 0xFFFFFF        # le icone delle app: il fondo, e il simbolo che e' sempre bianco

# (scritta, fondo): 4,5:1. I fondi su cui si scrive
FONDI = "SURFACE CARD BOX_LOWEST BOX_LOW BOX BOX_HIGH BOX_HIGHEST".split()
TESTI = [(s, f) for f in FONDI for s in "ON_SURFACE ON_SURFACE_VAR ACCENT ERROR GOOD WARN".split()] + [("ON_"+n, n) for n in
         "PRIMARY PRIMARY_BOX SECONDARY SECONDARY_BOX TERTIARY TERTIARY_BOX ERROR ERROR_BOX GOOD_BOX WARN_BOX INV_SURFACE THUMB".split()] + [
         ("INV_PRIMARY", "INV_SURFACE"), ("ON_SURFACE", "PRIMARY_BOX"), ("ON_SURFACE", "SECONDARY_BOX")]
SIMBOLI = [("OUTLINE", f) for f in FONDI] + [("ON_SURFACE_VAR", "SECONDARY_BOX"), ("ACCENT", "PRIMARY_BOX"), ("ACCENT", "SECONDARY_BOX"), ("ERROR", "SECONDARY_BOX"), ("GOOD_BAR", "CARD"), ("WARN_BAR", "CARD"), ("ERROR_BAR", "CARD")]      # 3:1
FISSI = [("seppia: testo", 0x4a3b28, 0xf1e5c8, 4.5), ("seppia: collegamento", 0x1854be, 0xf1e5c8, 4.5), ("seppia: parola trovata", 0x4a3b28, 0xffde78, 4.5)]      # la pagina del lettore (leggi.h)
def prova():
    bad = n = 0; peggio = {}
    for t, a, b, minimo in FISSI:
        k = contrasto(a, b); n += 1; peggio[t] = k
        if k < minimo: bad += 1; print(f"NO  {t}: {k:.2f} < {minimo}")
    for i in range(max(TINTE, len(ACCENTI))):
        for s in (0, 1):
            r = dict(ruoli(i, s)) if i < len(ACCENTI) else {}
            for lista, minimo in ((TESTI, 4.5), (SIMBOLI, 3.0)) if r else ():
                for a, b in lista:
                    k = contrasto(r[a], r[b]); n += 1; peggio[a, b] = min(peggio.get((a, b), 99), k)
                    if k < minimo: bad += 1; print(f"NO  {ACCENTI[i][0]} {'scuro' if s else 'chiaro'}: {a} su {b} {k:.2f} < {minimo}")
            if i < TINTE:
                a, b = icona(i, s); k = contrasto(a, b); n += 1; peggio["icona"] = min(peggio.get("icona", 99), k)
                if k < 4.5: bad += 1; print(f"NO  icona {i} {'scuro' if s else 'chiaro'}: {k:.2f}")
                k = contrasto(*viva(i, s)); n += 1; peggio["icona viva"] = min(peggio.get("icona viva", 99), k)
                if k < 4.5: bad += 1; print(f"NO  icona viva {i} {'scuro' if s else 'chiaro'}: {k:.2f}")
    print(f"{n} combinazioni, {bad} sotto il minimo; le piu' vicine al limite:", ", ".join(f"{x if isinstance(x, str) else ' su '.join(x)} {k:.2f}" for x, k in sorted(peggio.items(), key=lambda v: v[1])[:5]))
    return not bad
def scrivi():
    nomi = [n for n, _ in ruoli(0, 0)]; e = lambda v: "{" + ",".join(f"0x{c:06x}" for c in v) + "}"
    print("// generato da tinte.py: non modificare a mano\n// i ruoli (Material Design 3): BOX = container, ON_x = quello che si scrive sopra x, ACCENT = il colore principale per scritte e simboli")
    print("enum { " + ", ".join("C_"+n for n in nomi) + ", C_N };")
    print("// i colori sono di GleamOS (licenza MIT, licenze/GleamOS-MIT.txt)\n#define AS_ACC %d\nstatic const char *const as_accenti[AS_ACC] = {%s};" % (len(ACCENTI), ", ".join(f'"{n}"' for n, _ in ACCENTI)))
    print(f"#define AS_HUES {TINTE}                 // le tinte delle icone, ogni {360//TINTE} gradi\nstatic const unsigned as_roles[AS_HUES + 1][2][C_N] = {{       // [accento][scuro]. Le righe da AS_ACC in poi ripetono le prime: le app gia' pubblicate la vogliono di questa misura")
    for i in (j % len(ACCENTI) for j in range(TINTE+1)): print(" {" + e(c for _, c in ruoli(i, 0)) + ",\n  " + e(c for _, c in ruoli(i, 1)) + "},")
    print("};\nstatic const unsigned as_icon[AS_HUES][2][2] = {               // [tinta][scuro]: fondo, simbolo")
    for i in range(TINTE): print(" {" + e(icona(i, 0)) + "," + e(icona(i, 1)) + "},")
    print("};\nstatic const unsigned as_vive[AS_HUES][2] = {" + ",".join(e((viva(i, 0)[0], viva(i, 1)[0])) for i in range(TINTE)) + "};      // [tinta][scuro]: il fondo delle icone delle app, col simbolo bianco")
if __name__ == "__main__":
    if sys.argv[1:] == ["prova"]: sys.exit(not prova())
    scrivi()
