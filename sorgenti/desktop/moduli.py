#!/usr/bin/env python3
"""Le app separate di ipadui.

  moduli.py sistema CARTELLA COMPILATORE OPZIONI...      dal sorgente del sistema (desktop/ipadui.c) prepara in CARTELLA:
        ipadui.h   le dichiarazioni che servono a un'app (macro, tipi, funzioni e variabili del sistema)
        mod_sym.h  la tabella nome -> indirizzo, inclusa in fondo a ipadui.c
  moduli.py app CARTELLA USCITA APP[,APP...] COMPILATORE OPZIONI...    compila APP/ID.c in USCITA/ID/ID.mod e controlla che chieda solo
        cose che il sistema (o un'altra app, servizi.h) offre davvero. APP: la cartella di un'app; il suo nome e' l'ID

  moduli.py nomi CARTELLA COMPILATORE OPZIONI...         prepara in CARTELLA nomi.h, la tabella di quello che il browser offre alle app
        (browser/nomi.c), per quel processore
  moduli.py motore CARTELLA USCITA APP[,APP...] COMPILATORE OPZIONI...    compila APP/motore.c, la parte dell'app che parla con Internet
        (browser/app.h), in USCITA/ID/motore.mod e controlla che chieda solo cose di nomi.h. Chi non ce l'ha si salta

  moduli.py patto CARTELLA FILE [APP...]                 le app pubblicate sono compilate con le misure e i numeri del sistema di quel giorno.
        Controlla che tutto quello che usano (FILE: funzioni, strutture, macro e costanti di ipadui.h e servizi.h) sia ancora uguale: se no
        bisogna rimetterlo com'era, o cambiare APP_API e pubblicarle tutte di nuovo. Con delle APP aggiunge a FILE anche quello che usano loro
        (lo fa negozio.py quando le pubblica): finche' APP_API e' la stessa non si toglie mai niente, perche' le versioni vecchie girano ancora

Le OPZIONI sono le stesse con cui si compila ipadui.c (o, per gli ultimi due, il browser). I sorgenti del sistema restano normali: tutto "static", in un file solo."""
import os, re, subprocess, sys
DESK = os.path.dirname(os.path.abspath(__file__))
INTERE = {"imin", "imax", "iabs", "mix"}        # piccole e usate dappertutto: ogni app ha la sua copia, senza passare dalla tabella
FUORI = {"servizi.h"}                           # nelle app queste sono funzioni vere: vedi in fondo a ipadui.h
PAROLE = {"static", "const", "extern", "volatile", "inline", "unsigned", "signed", "int", "char", "short", "long", "void", "struct", "union", "enum", "float", "double"}

def pezzi(testo):
    """Le dichiarazioni a livello piu' esterno: (testo, dove comincia il corpo della funzione, o None)"""
    prof = par = 0; ini = 0; corpo = None; i = 0; interessa = re.compile(r'[{}();"\']')
    while True:
        m = interessa.search(testo, i)
        if not m: break
        c = m.group(); i = m.end()
        if c in "\"'":
            while testo[i] != c: i += 2 if testo[i] == "\\" else 1
            i += 1
        elif c == "(": par += 1
        elif c == ")": par -= 1
        elif c == "{":
            if not prof and not par:
                testa = testo[ini:m.start()]
                if testa.rstrip().endswith(")") and "=" not in re.sub(r"\([^()]*\)", "", testa): corpo = m.start()
            prof += 1
        elif c == "}":
            prof -= 1
            if not prof and corpo is not None: yield testo[ini:i].strip(), corpo-ini-(len(testo[ini:i])-len(testo[ini:i].lstrip())); ini = i; corpo = None
        elif not prof and not par: yield testo[ini:i].strip(), None; ini = i

def togli(testo, apre="{", chiude="}"):         # il contenuto delle graffe, per guardare solo la forma
    o = []; p = 0
    for c in re.sub(r'"(?:\\.|[^"\\])*"|\'(?:\\.|[^\'\\])+\'', '""', testo):
        if c == apre:
            if not p: o.append("@")
            p += 1
        elif c == chiude: p -= 1
        elif not p: o.append(c)
    return "".join(o)

def dichiara(testo):
    """static T a = 1, *b, c[3] = {..}; -> (extern T a, *b, c[3];, [a, b, c])"""
    t = testo[:-1]; prof = 0; parti = [""]; salta = False; i = 0
    m = re.match(r"((?:static|const|volatile|\s)*(?:struct|union)\s*\w*\s*)\{", t)      # il tipo comincia con una struttura scritta li'
    testa = ""
    if m:
        p = 0
        for i in range(m.end()-1, len(t)):
            p += {"{": 1, "}": -1}.get(t[i], 0)
            if not p: break
        testa = t[:i+1]; t = t[i+1:]
    i = 0
    while i < len(t):
        c = t[i]
        if c in "\"'":
            j = i+1
            while t[j] != c: j += 2 if t[j] == "\\" else 1
            if not salta: parti[-1] += t[i:j+1]
            i = j+1; continue
        if c in "{[(": prof += 1
        if c in "}])": prof -= 1
        if c == "," and not prof: parti.append(""); salta = False
        elif c == "=" and not prof: salta = True
        elif not salta: parti[-1] += c
        i += 1
    nomi = []
    for p in parti:
        q = re.sub(r"\[[^\]]*\]", "", p); f = re.search(r"\(\s*\*+\s*(?:const\s*)?(\w+)\s*(?:\(|\))", q)       # puntatore a funzione
        w = [x for x in re.findall(r"[A-Za-z_]\w*", q) if x not in PAROLE]
        n = f.group(1) if f else w[-1] if w else None
        if n: nomi.append(n)
    return re.sub(r"\bstatic\b", "extern", (testa+",".join(parti)), count=1).strip()+";", nomi

def sistema(cart, cc):
    os.makedirs(cart, exist_ok=True); open(cart+"/mod_sym.h", "w").close()
    r = subprocess.run([*cc, "-I"+cart, "-E", "-dD", DESK+"/ipadui.c"], stdout=subprocess.PIPE, check=True).stdout.decode()
    macro = []; codice = []; mio = False; riga = re.compile(r'# \d+ "([^"]*)"')
    for l in r.split("\n"):                     # solo quello che viene dai file del sistema, non dalle librerie
        if l.startswith("#"):
            m = riga.match(l)
            if m: d = os.path.abspath(m.group(1)); mio = os.path.dirname(d) == DESK and os.path.basename(d) not in FUORI
            elif mio and re.match(r"#\s*(define|undef)\b", l): macro.append(l)
        elif mio: codice.append(l)
    fuori = []; nomi = set(); dopo = []         # dopo: i prototipi, da tenere solo se la funzione c'e' davvero
    for p, corpo in pezzi("\n".join(codice)):
        if p in (";", "") or p.startswith("_Static_assert"): continue
        if corpo is not None:                   # una funzione
            testa = p[:corpo].strip(); n = re.search(r"(\w+)\s*\(", re.sub(r"__attribute__\s*\(\(.*?\)\)", "", testa)).group(1)
            if not re.match(r"static\b", testa): continue
            if n in INTERE: fuori.append(p); continue
            if n not in nomi: fuori.append((n, re.sub(r"\bstatic\b", "extern", testa, count=1)+";")); nomi.add(n)
            continue
        f = togli(p)
        if re.match(r"\s*(typedef|enum)\b", f) or re.fullmatch(r"\s*(struct|union)\s+\w+\s*@?\s*;", f): fuori.append(p); continue
        if not re.match(r"(static|const)\b", p): continue
        g = re.sub(r"=.*", "", f, flags=re.S)
        if "=" not in f and re.search(r"^[^(=]*?\b\w+\s*\((?!\s*\*)", g): dopo.append((len(fuori), p)); continue
        d, ns = dichiara(p); fuori.append(d); nomi.update(ns)
    visti = set()
    for k, (pos, p) in enumerate(dopo):         # al loro posto: possono servire ai tipi che seguono
        for q in _prototipi(p):
            n = re.search(r"(\w+)\s*\(", q).group(1)
            if n in nomi and n not in visti: fuori.insert(pos+len(visti), (n, re.sub(r"\bstatic\b", "extern", q, count=1))); visti.add(n)
    with open(cart+"/ipadui.h", "w") as o:
        o.write("// Generato da desktop/moduli.py dai sorgenti del sistema (desktop/): non modificare. Un'app comincia con #include \"ipadui.h\".\n#pragma once\n#include <nolibc.h>\n#include <linux/fb.h>\n")
        fatti = set()
        for x in fuori:
            if isinstance(x, str): o.write(x+"\n")
            elif x[0] not in fatti: o.write(x[1]+"\n"); fatti.add(x[0])
        o.write("\n".join(macro)+"""
#pragma GCC visibility push(default)
#define SERV(r, n, a) extern r n a;
#include "servizi.h"
#undef SERV
#pragma GCC visibility pop
#define APP __attribute__((visibility("default"), used)) struct app app
#define APP_HEAD(i, n) .api = APP_API, .size = sizeof(struct app), .id = i, .name = n
""")
    with open(cart+"/mod_sym.h", "w") as o:
        o.write("// Generato da desktop/moduli.py: le cose del sistema che un'app puo' chiedere, in ordine alfabetico.\nconst struct mo_sym mo_sym[] = {\n")
        for n in sorted(nomi, key=lambda s: s.encode()): o.write('{"%s", &%s},\n' % (n, n))
        o.write("};\nconst int mo_syms = sizeof mo_sym / sizeof mo_sym[0];\n")
    print(f"sistema: {len(nomi)} nomi per le app")

def _prototipi(p):                              # "static int a(int), b(void);" -> uno per uno
    m = re.match(r"((?:static\s+|const\s+|unsigned\s+|struct\s+\w+\s+|\w+\s+)+)(\**\s*\w+\s*\(.*)", p, re.S)
    if not m: return [p]
    out = []; prof = 0; cur = ""
    for c in m.group(2):
        if c == "(": prof += 1
        if c == ")": prof -= 1
        if (c == "," or c == ";") and not prof: out.append(m.group(1)+cur.strip()+";"); cur = ""
        else: cur += c
    return out

def app(cart, uscita, ids, cc):
    offerti = {m.group(1) for m in re.finditer(r'^\{"(\w+)"', open(cart+"/mod_sym.h").read(), re.M)}
    servizi = {m.group(1) for m in re.finditer(r"^SERV\([^,]+,\s*(\w+)", open(DESK+"/servizi.h").read(), re.M)}
    arm = "arm" in os.path.basename(cc[0]); nm = "arm-none-eabi-nm" if arm else "nm"
    for dove in ids:
        dove = os.path.abspath(dove); i = os.path.basename(dove)
        os.makedirs(f"{uscita}/{i}", exist_ok=True); f = f"{uscita}/{i}/{i}.mod"
        opz = [o for o in cc[1:] if o not in ("-static", "-fno-pic", "-no-pie") and not o.startswith("-l")]
        gcc = subprocess.run([*cc[:1], *[o for o in opz if o.startswith("-m")], "-print-libgcc-file-name"], capture_output=True, text=True).stdout.strip()
        r = subprocess.run([cc[0], *opz, "-fPIC", "-shared", "-fvisibility=hidden", "-ffunction-sections", "-fdata-sections", "-I"+cart, "-I"+DESK, "-I"+os.path.dirname(dove),
            "-Wl,--hash-style=sysv,-z,noexecstack,-z,max-page-size=4096,--gc-sections,-e,0,-soname,"+i, "-o", f, f"{dove}/{i}.c", gcc])
        if r.returncode: sys.exit(f"app {i}: non si compila")
        ha = set(subprocess.run([nm, "-D", "--defined-only", "--format=posix", f], capture_output=True, text=True).stdout.split("\n"))
        if not any(x.startswith("app ") for x in ha): sys.exit(f"app {i}: manca la riga APP = {{...}}")
        for l in subprocess.run([nm, "-D", "--undefined-only", "--format=posix", f], capture_output=True, text=True).stdout.split("\n"):
            n = l.split(" ")[0]
            if n and n not in offerti and n not in servizi: sys.exit(f"app {i}: usa \"{n}\", che il sistema non offre")

WEB = os.path.normpath(os.path.join(DESK, "..", "browser"))
def mancanti(f, *o): return [n for n in (l.split(" ")[0] for l in subprocess.run(["llvm-nm", *o, "--undefined-only", "--format=posix", f], capture_output=True, text=True, check=True).stdout.split("\n")) if n]

def nomi(cart, cc):                             # come si chiamano su questo processore le funzioni elencate in nomi.c
    os.makedirs(cart, exist_ok=True); o = cart+"/nomi.o"
    subprocess.run([*cc, "-w", "-c", "-fno-builtin", "-o", o, WEB+"/nomi.c"], check=True); n = sorted(set(mancanti(o)) - {"_GLOBAL_OFFSET_TABLE_"}, key=lambda s: s.encode()); os.unlink(o)
    with open(cart+"/nomi.h", "w") as h:
        h.write("/* Generato da desktop/moduli.py da browser/nomi.c: quello che il browser offre alle app, in ordine alfabetico. */\n")
        for x in n: h.write(f'extern char NM_{x}[] __asm__("{x}");\n')
        h.write("static const struct { const char *n; const void *p; } nomi[] = {\n"+"".join(f'\t{{"{x}", NM_{x}}},\n' for x in n)+"};\nstatic const int nomi_n = sizeof nomi / sizeof nomi[0];\n")
    print(f"browser: {len(n)} nomi per le app")

def motore(cart, uscita, ids, cc):
    offerti = {m.group(1) for m in re.finditer(r'^\t\{"(\w+)"', open(cart+"/nomi.h").read(), re.M)}
    for dove in ids:
        dove = os.path.abspath(dove); i = os.path.basename(dove)
        if not os.path.exists(dove+"/motore.c"): continue
        os.makedirs(f"{uscita}/{i}", exist_ok=True); f = f"{uscita}/{i}/motore.mod"
        r = subprocess.run([*cc, "-w", "-Os", "-fPIC", "-c", "-fvisibility=hidden", "-Dmotore=__attribute__((visibility(\"default\"),used))motore", "-fno-stack-protector", "-fno-unwind-tables",
            "-fno-asynchronous-unwind-tables", "-ffunction-sections", "-fdata-sections", "-U_FORTIFY_SOURCE", "-D__NO_CTYPE", "-D_GNU_SOURCE", "-I"+WEB, "-I"+os.path.dirname(dove), "-o", f+".o", dove+"/motore.c"])
        if r.returncode: sys.exit(f"app {i}: motore.c non si compila")
        r = subprocess.run([*cc, "-shared", "-nostdlib", "-Wl,--hash-style=sysv,-z,noexecstack,-z,max-page-size=4096,--gc-sections,-s,-soname,"+i, "-o", f, f+".o"]); os.unlink(f+".o")
        if r.returncode: sys.exit(f"app {i}: motore.c non si collega")
        for n in mancanti(f, "-D"):
            if n not in offerti: sys.exit(f"app {i}: motore.c usa \"{n}\", che il browser non offre (browser/nomi.c)")

# ---- il patto con le app pubblicate
PAROLA = re.compile(r"[A-Za-z_]\w*"); PULISCI = re.compile(r'/\*.*?\*/|//[^\n]*', re.S)
def _nudo(s): return re.sub(r"\s+", " ", re.sub(r"\s*([^\w\s\"])\s*", r"\1", PULISCI.sub(" ", s))).strip()
def definizioni(cart):
    """nome -> testo, per tutto cio' che un'app puo' usare: costanti col loro numero, macro, tipi, funzioni, variabili"""
    t = open(cart+"/ipadui.h", encoding="utf-8").read().split("#pragma GCC visibility")[0]; d = {}; corpo = []; num = {}
    for l in t.split("\n"):
        m = re.match(r"#\s*define\s+(\w+)(\(.*?\))?\s*(.*)", l)
        if m: d[m.group(1)] = "macro "+(m.group(2) or "")+" "+_nudo(m.group(3))
        elif not l.startswith(("#", "//")): corpo.append(l)
    for q, inizio in pezzi("\n".join(corpo)):
        if q in (";", ""): continue
        m = re.match(r"(typedef\s+)?enum\b[^{]*\{(.*)\}\s*(\w*)\s*;", q, re.S)
        if m:
            v = -1
            for x in re.split(r",(?![^()]*\))", PULISCI.sub(" ", m.group(2))):
                if not x.strip(): continue
                n, _, e = x.partition("="); n = n.strip()
                if e:
                    e = PAROLA.sub(lambda w: w.group() if w.group() not in num and w.group() not in d else str(num[w.group()]) if w.group() in num else "("+d[w.group()].split(" ", 2)[-1]+")", e)
                    v = int(eval(e, {"__builtins__": {}}))
                else: v += 1
                num[n] = v; d[n] = f"numero {v}"
            if m.group(3): d[m.group(3)] = "tipo enum"
            continue
        if inizio is not None: d[re.search(r"(\w+)\s*\(", q[:inizio]).group(1)] = "funzione "+_nudo(q); continue
        m = re.match(r"(?:extern\s+|const\s+)*(?:struct|union)\s+(\w+)\s*\{", q)
        if m: d["struct "+m.group(1)] = "tipo "+_nudo(togli_dopo(q))
        if re.match(r"typedef\b", q):
            n = re.search(r"\(\s*\*\s*(\w+)\s*\)|(\w+)\s*(?:\[[^\]]*\])*\s*;$", q); d[n.group(1) or n.group(2)] = "tipo "+_nudo(q)
        elif q.startswith("extern"):
            for n in dichiara(q.replace("extern", "static", 1))[1] if not re.search(r"^[^(]*?\b\w+\s*\((?!\s*\*)", q) else [re.search(r"(\w+)\s*\(", q).group(1)]: d[n] = "nome "+_nudo(q)
    for m in re.finditer(r"^SERV\(([^,]+),\s*(\w+),\s*\((.*)\)\)", open(DESK+"/servizi.h", encoding="utf-8").read(), re.M): d[m.group(2)] = "servizio "+_nudo(m.group(0))
    return d
def togli_dopo(q):                              # di "struct x {...} A[3], b;" solo la struttura
    p = 0
    for i in range(q.index("{"), len(q)):
        p += {"{": 1, "}": -1}.get(q[i], 0)
        if not p: return re.sub(r"^(extern|const|\s)+", "", q[:i+1])
    return q
def patto(cart, f, ids):
    d = definizioni(cart); api = re.search(r"^#define APP_API (\d+)", open(DESK+"/app.h", encoding="utf-8").read(), re.M).group(1)
    usa = set(); r = [l.split("\t") for l in open(f, encoding="utf-8").read().split("\n") if l and l[0] != "#"] if os.path.exists(f) else []
    if not r: print("patto: nessuna app pubblicata")
    elif r[0] != ["APP_API", api]: print(f"patto: APP_API e' cambiato ({r[0][1]} -> {api}): le app vanno pubblicate tutte di nuovo")
    else:
        male = [(n, v, d.get(n, "non c'e' piu'")) for n, v in r[1:] if d.get(n) != v]
        for n, v, o in male[:20]: print(f"  {n}\n    prima:  {v[:300]}\n    adesso: {o[:300]}")
        if male: sys.exit(f"patto: {len(male)} cose usate dalle app pubblicate sono cambiate. Rimettile com'erano, o cambia APP_API in desktop/app.h e pubblicale di nuovo")
        usa = {n for n, v in r[1:]}; print(f"patto: le {len(usa)} cose usate dalle app pubblicate sono uguali")
    if not ids: return
    coda = []
    for dove in ids:                            # tutte le parole dei sorgenti, coi file che includono; poi quelle dentro le definizioni trovate
        visti = set(); file = [f"{dove}/{os.path.basename(os.path.abspath(dove))}.c"]
        while file:
            x = os.path.normpath(file.pop())
            if x in visti or not os.path.exists(x): continue
            visti.add(x); s = PULISCI.sub(" ", open(x, encoding="utf-8").read()); coda += PAROLA.findall(re.sub(r'"(?:\\.|[^"\\])*"', " ", s))
            for i in re.findall(r'#\s*include\s+"([^"]+)"', s): file += [os.path.join(os.path.dirname(x), i), os.path.join(os.path.dirname(os.path.abspath(dove)), i)]
    while coda:
        n = coda.pop()
        for k in (n, "struct "+n):
            if k in d and k not in usa: usa.add(k); coda += PAROLA.findall(re.sub(r'"(?:\\.|[^"\\])*"', " ", d[k]))
    with open(f, "w", encoding="utf-8") as o:
        o.write(f"# Generato da desktop/moduli.py: le cose del sistema usate dalle app pubblicate, com'erano quando sono state compilate.\nAPP_API\t{api}\n"+"".join(f"{n}\t{d[n]}\n" for n in sorted(usa)))
    print(f"patto: scritte {len(usa)} cose")

if __name__ == "__main__":
    if sys.argv[1] == "sistema": sistema(os.path.abspath(sys.argv[2]), sys.argv[3:])
    elif sys.argv[1] == "app": app(os.path.abspath(sys.argv[2]), os.path.abspath(sys.argv[3]), sys.argv[4].split(","), sys.argv[5:])
    elif sys.argv[1] == "nomi": nomi(os.path.abspath(sys.argv[2]), sys.argv[3:])
    elif sys.argv[1] == "motore": motore(os.path.abspath(sys.argv[2]), os.path.abspath(sys.argv[3]), sys.argv[4].split(","), sys.argv[5:])
    elif sys.argv[1] == "patto": patto(os.path.abspath(sys.argv[2]), sys.argv[3], sys.argv[4:])
    else: sys.exit(__doc__)
