#!/usr/bin/env python3
"""parole.py FREQUENZE DIZIONARIO.dic DIZIONARIO.aff USCITA - prepara le parole suggerite dalla tastiera (desktop/sugg.h).

FREQUENZE: righe "parola numero", dalla piu' usata (it_50k.txt di github.com/hermitdave/FrequencyWords, CC BY-SA 4.0, ricavato dai
sottotitoli di OpenSubtitles.org). Il dizionario di hunspell it_IT (github.com/LibreOffice/dictionaries, GPL 3) serve soltanto per
scartare nomi stranieri, errori e accenti mancanti: dentro il risultato non finisce nulla di suo.
USCITA: una parola per riga in ordine alfabetico senza accenti; la prima lettera dice quanto e' usata ('a' = moltissimo)."""
import collections, math, re, sys, unicodedata
N = 20000
FQ, DIC, AFF, OUT = sys.argv[1:5]
leggi = lambda f: open(f, encoding="utf-8", errors="replace").read().split("\n")
dic = {}
for l in leggi(DIC)[1:]:
    if l and l[0] != "/": w, _, f = l.strip().partition("/"); dic.setdefault(w, set()).update(f)
sfx, pfx, visti = collections.defaultdict(list), collections.defaultdict(list), set()
for q in map(str.split, leggi(AFF)):
    if len(q) < 4 or q[0] not in ("SFX", "PFX"): continue
    if (q[0], q[1]) not in visti: visti.add((q[0], q[1])); continue
    st, ad, co = q[2].replace("0", ""), q[3].split("/")[0].replace("0", ""), q[4] if len(q) > 4 else "."
    (sfx if q[0] == "SFX" else pfx)[ad].append((q[1], st, re.compile(co+"$" if q[0] == "SFX" else "^"+co)))
def radice(w, serve=None):
    if w in dic and (serve is None or serve in dic[w]): return True
    for k in range(min(len(w), 12)+1):
        for fl, st, co in sfx.get(w[len(w)-k:], ()):
            s = w[:len(w)-k]+st
            if s in dic and fl in dic[s] and (serve is None or serve in dic[s]) and co.search(s): return True
    return False
def buona(w): return radice(w) or any(co.search(st+w[k:]) and radice(st+w[k:], fl) for k in range(1, min(len(w), 8)) for fl, st, co in pfx.get(w[:k], ()))
# quelle che una tastiera non deve proporre
VIA = re.compile(r"cazz|stronz|merd|puttan|fott[aeiou]|^fic[ah]|^figa|troi[ae]$|troion|coglion|cul[oi]$|vaffan|^scop[aoi]|zoccol[ae]$|^negr|froci|incul|pompin|sborr|^tett[ae]$|^cag[aoh]|^pisci|bastard|minchi|^chiava|checc[ah]|finocchi[oa]$|sperma|masturb|^porn|bocchin|mignott|bagasc|stupr")
ROMANI = re.compile("(?!(mi|di|vi|ci|li|mix)$)m*(cm|cd|d?c{0,3})(xc|xl|l?x{0,3})(ix|iv|v?i{0,3})$")
piatta = lambda w: "".join(c for c in unicodedata.normalize("NFD", w) if not unicodedata.combining(c)).lower()
ok, no = [], collections.Counter()
for l in leggi(FQ):
    w, _, n = l.partition(" ")
    if len(w) < 2 or not re.fullmatch("[a-zàèéìòù]+", w) or VIA.search(w) or ROMANI.match(w): continue
    if buona(w): ok.append((w, int(n)))
    elif buona(w.capitalize()): ok.append((w.capitalize(), int(n)))
    else: no[w] += int(n)
usate = {}
for w, n in ok:                                 # chi scrive "perche" voleva "perché"
    if w != piatta(w) and w.islower(): n += no.pop(piatta(w), 0)
    usate[w] = n
ok = sorted(usate.items(), key=lambda x: -x[1])[:N]
top = math.log(ok[0][1]); giu = top-math.log(ok[-1][1])
righe = sorted((piatta(w), chr(97+min(15, int((top-math.log(n))/giu*16)))+w) for w, n in ok)
open(OUT, "w", encoding="utf-8").write("".join(r+"\n" for _, r in righe))
print(len(righe), "parole,", sum(len(r.encode())+1 for _, r in righe), "byte")
