#!/usr/bin/env python3
"""test_google_rete.py - prova sul PC la parte che parla con Google (browser/google.h) contro un Google finto (google_finto.py): gettoni, impegni, contatti, iscrizioni,
pagine, permessi tolti o mancanti, risposte rovinate. Non esce da questo PC. Uso: test_google_rete.py [programma gia' compilato]"""
import datetime as D, os, random, re, select, shutil, subprocess, sys, tempfile, time
QUI = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, QUI); sys.dont_write_bytecode = True; import google_finto as G
SRC = os.path.dirname(QUI); T = tempfile.mkdtemp(prefix="google-"); bad = 0
def check(n, ok, x=""):
    global bad; print("OK  " if ok else "ERR ", n, "" if ok else repr(x)[:1500], flush=True); bad += not ok
if len(sys.argv) > 1: PROG = os.path.abspath(sys.argv[1])
else:
    PROG = T+"/google"; open(T+"/g.c", "w").write('#define _GNU_SOURCE\n#include "testo.h"\n#include "google.h"\nint main(int c, char **v) { return c == 3 ? google_main(v[1], v[2]) : 2; }\n')
    subprocess.run(["gcc", "-g", "-O1", "-Wall", "-Wextra", "-Wno-unused-function", "-fsanitize=address,undefined", "-fno-sanitize-recover=undefined", "-I", SRC+"/browser", "-o", PROG, T+"/g.c", "-lcurl"], check=True)
a, b = (open(f, encoding="utf-8").read().split("\n", 1)[1] if os.path.exists(f) else None for f in (SRC+"/browser/json.h", os.environ.get("APP", SRC+"/app")+"/../youtube/json.h")); check("json.h e' lo stesso del programma di YouTube", b is None or a == b)

class Prog:
    def __init__(s, g, rin, cl=(G.CLIENTE, G.SEGRETO), nome="q", saluta=True, ca=None):
        s.dir = f"{T}/{nome}"; shutil.rmtree(s.dir, True); os.makedirs(s.dir); r, w = os.pipe(); s.r = r; s.b = b""; s.err = open(s.dir+".err", "w+")
        s.p = subprocess.Popen(["bash", "-c", f'exec "$0" "$@" 3>&{w}', PROG, "-", s.dir], pass_fds=[w], stdin=subprocess.PIPE, stderr=s.err, env={**os.environ, "GOOGLE_PROVA": f"{g.ip}:{g.porta}", "METEO_CA": ca or g.ca, "ASAN_OPTIONS": "detect_leaks=0"}); os.close(w)
        if saluta: s.di(f"I {cl[0]} {cl[1]} {rin}")
    def di(s, x):
        try: s.p.stdin.write((x+"\n").encode()); s.p.stdin.flush()
        except BrokenPipeError: pass
    def riga(s, t=10):
        fine = time.time()+t
        while b"\n" not in s.b:
            if not select.select([s.r], [], [], max(0, fine-time.time()))[0]: return None
            d = os.read(s.r, 65536)
            if not d: return None
            s.b += d
        l, s.b = s.b.split(b"\n", 1); return l.decode()
    def chiedi(s, x): s.di(x); return s.riga()
    def file(s, n): return open(f"{s.dir}/{n}", encoding="utf-8").read() if os.path.exists(f"{s.dir}/{n}") else None
    def via(s): s.p.stdin.close(); return s.p.wait(5)

g = G.Google(T); g.mondo(); o = D.date.today(); gg = lambda n: (o+D.timedelta(n)).isoformat(); TUTTI = (G.GMA, G.CAL, G.PER, G.YOU); A = f"A {gg(-31)} {gg(366)} Europe/Rome 0"
try:
    p = Prog(g, g.rinnovo())
    r = p.chiedi("T"); check("un gettone per la posta, che vale solo per quella", re.fullmatch(r"t 3599 ya29\.\S+", r or "") and g.gettoni[r.split()[2]][0] == {G.GMA}, r)
    r = p.chiedi(A); f = (p.file("agenda.txt") or "").split("\n"); check("gli impegni", r == "a 7" and len(f) == 8 and f[-1] == "", (r, f))
    check("con ora, luogo e calendario", f[0] == f"{gg(0)}\t23:15\t23:45\tDentista\tVia Roma 1, Modena\tMario", f[0]); check("senza titolo", f[2] == f"{gg(2)}\t18:00\t19:00\t(senza titolo)\t\tMario", f[2])
    check("tutto il giorno, per tre giorni", [x for x in f if "Vacanza" in x] == [f"{gg(k)}\t\t\tVacanza\t\tFamiglia" for k in (3, 4, 5)], f); check("a cavallo della mezzanotte: una volta sola", [x for x in f if "notte" in x] == [f"{gg(4)}\t22:00\t06:00\tTurno di notte\t\tFamiglia"], f); check("in ordine", f[:-1] == sorted(f[:-1]))
    check("un gettone solo per piu' domande, e non quello della posta", sum(v[2] == "/token" for v in g.viste) == 2, [v[:3] for v in g.viste]); check("il calendario spento non si chiede", not any("spento" in v[2] for v in g.viste))
    v = next(v for v in g.viste if v[2].endswith("/events")); check("la domanda e' come vogliono i documenti", v[3]["singleEvents"] == "true" and v[3]["timeMin"] == gg(-31)+"T00:00:00Z" and v[3]["timeZone"] == "Europe/Rome", v)
    r = p.chiedi("C"); c = p.file("contatti.vcf") or ""; check("i contatti, su piu' pagine; quello vuoto no", r == "c 3" and c.count("BEGIN:VCARD") == 3 == c.count("END:VCARD"), (r, c))
    check("una scheda intera", "N:Bianchi;Anna;;;\nFN:Anna Bianchi\nORG:Bianchi & figli\nTEL;TYPE=CELL:333 123 4567\nEMAIL;TYPE=HOME:anna@example.org\nEMAIL;TYPE=WORK:a.bianchi@example.com\nADR;TYPE=HOME:;;Via Emilia\\, 10;Modena;MO;41121;Italia\nBDAY:1985-03-07\nNOTE:Amica\\; di scuola seconda riga\n" in c, c); check("compleanno senza anno", "BDAY:--02-29" in c, c); check("solo la posta", "BEGIN:VCARD\nEMAIL:solo.posta@example.net\nEND" in c, c)
    r = p.chiedi("Y"); y = (p.file("iscrizioni.txt") or "").strip().split("\n"); check("settanta iscrizioni, su due pagine", r == "y 70" and len(y) == 70 and y[0].split("\t") == [g.canali[0][0], "Canale di prova 0", f"https://yt3.ggpht.com/{g.canali[0][0]}=s240-c"], (r, y[:2]))
    check("niente file a meta'", sorted(os.listdir(p.dir)) == ["agenda.txt", "contatti.vcf", "iscrizioni.txt"], os.listdir(p.dir))
    # ---- il gettone scade, i permessi mancano
    n = len(g.viste); g.gettoni.clear(); r = p.chiedi("Y"); check("un gettone scaduto prima del tempo: se ne chiede un altro", r == "y 70" and [v[2] for v in g.viste[n:]].count("/token") == 1, r)
    g.guasti["/v1/people/me/connections"] = (403, "x", "People API has not been used in project 1 before or it is disabled."); r = p.chiedi("C"); check("l'API spenta nel progetto: lo dice", r and r.startswith("e C Nel tuo progetto"), r); check("e i contatti di prima restano", (p.file("contatti.vcf") or "").count("BEGIN") == 3)
    g.guasti["/v1/people/me/connections"] = (429, "rateLimitExceeded", "Quota"); r = p.chiedi("C"); check("troppe domande", r and "aspettare" in r, r); g.guasti["/v1/people/me/connections"] = (503, "backendError", "x"); r = p.chiedi("C"); check("Google guasto", r and "(503)" in r, r); g.guasti.clear()
    q = g.calendari; g.calendari = q+[{"id": "sparito@x", "summary": "S", "selected": True}]; g.guasti["/calendar/v3/calendars/sparito@x/events"] = (404, "notFound", "Not Found"); r = p.chiedi(A); check("un calendario che non c'e' piu' non ferma gli altri", r == "a 7", r); g.calendari = q; g.guasti.clear()
    g.impegni[g.chi] += [{"id": "h", "status": "confirmed", "summary": "Rifiutato", "start": {"date": gg(1)}, "end": {"date": gg(2)}, "attendees": [{"self": True, "responseStatus": "declined"}]}, {"id": "i", "status": "confirmed", "eventType": "workingLocation", "summary": "Ufficio", "start": {"date": gg(1)}, "end": {"date": gg(2)}},
        {"id": "l", "status": "confirmed", "eventType": "birthday", "summary": "Compleanno di Anna", "start": {"date": gg(8)}, "end": {"date": gg(9)}}, {"id": "m", "status": "confirmed", "summary": "Fiera \U0001f600 \u20ac\t100\nseconda", "start": {"dateTime": gg(10)+"T10:00:00+01:00"}, "end": {"dateTime": gg(12)+"T12:00:00+01:00"}}]
    g.impegni["famiglia@group.calendar.google.com"] += [{"id": "n", "status": "confirmed", "summary": "Dentista", "location": "Via Roma 1, Modena", "start": {"dateTime": gg(0)+"T23:15:00+01:00"}, "end": {"dateTime": gg(0)+"T23:45:00+01:00"}}]
    r = p.chiedi(A); f = p.file("agenda.txt"); check("rifiutati e luogo di lavoro no, compleanni si'; lo stesso impegno in due calendari una volta sola", r == "a 11" and "Rifiutato" not in f and "Ufficio" not in f and "Compleanno di Anna" in f and f.count("Dentista") == 1, (r, f))
    check("piu' giorni con le ore: la prima e l'ultima", [x.split("\t")[:4] for x in f.split("\n") if "Fiera" in x] == [[gg(10), "10:00", "", "Fiera EUR 100 seconda"], [gg(11), "", "", "Fiera EUR 100 seconda"], [gg(12), "", "12:00", "Fiera EUR 100 seconda"]], f)
    r = p.chiedi(A[:-1]+"1"); check("i compleanni li da' gia' Contatti", r == "a 10" and "Compleanno" not in p.file("agenda.txt"), r)
    g.per_pagina = 1; r = p.chiedi(A); check("una pagina per impegno", r == "a 11", r); del g.per_pagina
    check("esce quando l'interfaccia chiude", p.via() == 0, open(p.dir+".err").read())
    # ---- accessi
    g.stretto = False; p = Prog(g, g.rinnovo()); r = p.chiedi("T"); check("se Google non ne da' uno piu' stretto, va bene quello solito", r and r.startswith("t ") and g.gettoni[r.split()[2]][0] == set(TUTTI), r); g.stretto = True; p.via()
    p = Prog(g, g.rinnovo((G.CAL,))); check("solo l'agenda: i contatti no, e lo dice", (p.chiedi(A) or "")[:2] == "a " and (p.chiedi("C") or "").startswith("e C Manca il permesso"), p.b); p.via()
    p = Prog(g, "1//sbagliato"); check("permesso tolto: x", p.chiedi("T") == "x" and p.chiedi(A) == "x" and p.chiedi("C") == "x"); check("e nessun file", os.listdir(p.dir) in ([], ["contatti.vcf~"]), os.listdir(p.dir)); p.via()
    p = Prog(g, g.rinnovo(), cl=(G.CLIENTE, "altro")); check("client sbagliato: x", p.chiedi("T") == "x"); p.via()
    rin = g.rinnovo(); p = Prog(g, rin); check("togliere il permesso", p.chiedi("R") == "r" and rin not in g.rinnovi); check("due volte: va bene lo stesso", p.chiedi("R") == "r"); check("poi non vale piu'", p.chiedi("T") == "x"); p.via()
    p = Prog(g, g.rinnovo(), ca="/etc/ssl/certs/ca-certificates.crt"); r = p.chiedi("T"); check("a chi non e' Google non si dice niente", r == "e T Non riesco a collegarmi a Google", r); p.via()
    porta = g.porta; g.porta = 1; p = Prog(g, g.rinnovo()); g.porta = porta; r = p.chiedi(A); check("senza rete lo dice", r == "e A Non riesco a collegarmi a Google", r); p.via()
    p = Prog(g, "x", saluta=False); p.di("T"); check("senza permesso non fa niente", p.p.wait(5) == 2)
    p = Prog(g, g.rinnovo()); p.di("Z"); p.di("A ieri domani x 0"); check("domande storte", p.riga() == "e A Non riuscito" and (p.chiedi("T") or "")[:2] == "t "); p.di("I "+"x"*5000); check("una riga troppo lunga: si chiude", p.p.wait(5) == 2)
    # ---- risposte rovinate a caso: non deve cadere
    R = random.Random(5); vero = G.Risposte.di; quanti = [0]
    def rovina(s, code, b, tipo="", **h):
        if "/token" in s.path: return vero(s, code, b, **h)
        import json; t = bytearray(json.dumps(b).encode()); quanti[0] += 1
        for _ in range(R.randint(1, 6)): t[R.randrange(len(t))] = R.choice(b'"\\{}[],:u0a 9-T\xff\xc3')
        t = bytes(t[:R.randrange(len(t))]) if R.random() < .2 else bytes(t); s.send_response(code); s.send_header("Content-Length", str(len(t))); s.end_headers(); s.wfile.write(t)
    G.Risposte.di = rovina; p = Prog(g, g.rinnovo()); ris = [p.chiedi(R.choice([A, "C", "Y"])) for _ in range(150)]; G.Risposte.di = vero
    check(f"{quanti[0]} risposte rovinate: sempre in piedi", all(r and r[0] in "acyex" for r in ris) and p.p.poll() is None, (ris[-3:], open(p.dir+".err").read()[-1500:])); check("e poi riprende", p.chiedi("Y") == "y 70"); p.via()
finally: g.shutdown(); shutil.rmtree(T, True)
print("ERRORI:", bad); sys.exit(bad != 0)
