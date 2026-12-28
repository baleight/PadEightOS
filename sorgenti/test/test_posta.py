#!/usr/bin/env python3
"""Prova l'app Posta: account, elenco, lettura, allegati, risposta, inoltro, bozza, cestino, cartelle, ricerca, posta nuova. Stessi strumenti e
argomenti di test_ipadui.py; il servizio e' quello vero (app/posta/motore.c, compilato per il PC), contro il server finto di posta_finta.py."""
import os
QUI = os.path.dirname(os.path.abspath(__file__))
_s = open(QUI+"/test_ipadui.py", encoding="utf-8").read()
exec(compile(_s[:_s.index("p = subprocess.Popen([EXE]")], "test_ipadui.py", "exec"))
sys.path.insert(0, QUI); import posta_finta, random
_r = open(QUI+"/test_posta_rete.py", encoding="utf-8").read()
exec(compile("\n".join(l for l in _r[:_r.index("sys.path.insert")].split("\n") if l.startswith(("import", "from"))), "r", "exec"))
exec(compile(_r[_r.index("def semplice("):_r.index("BASE = 20000")], "test_posta_rete.py", "exec"))
D = RUN+"/tls"; os.makedirs(D); PROG = D+"/posta"
open(D+"/p.c", "w").write('#define _GNU_SOURCE\n#include "app/posta/motore.c"\nint main(int c, char **v) { return motore(c - 1, v + 1); }\n')
subprocess.run(["gcc", "-g", "-O1", "-w", "-fsanitize=address,undefined", "-I", RAD, "-I", QUI+"/../browser", "-o", PROG, D+"/p.c", "-lcurl"], check=True)
BASE = 20000+os.getpid() % 38*1000
s = posta_finta.Server(D, user="prova@posta.prova"); messaggi(s); s.avvia(BASE)
f = open(RUN+"/ns/nsfb", encoding="utf-8").read(); a = 'if sys.argv[1:3] == ["--app", "meteo"]:'; assert f.count(a) == 1
f = f.replace(a, f'''if sys.argv[1:3] == ["--app", "posta"]:
    open("{RUN}/posta.arg", "a").write("|".join(sys.argv[3:])+"\\n"); os.environ["METEO_CA"] = "{s.ca}"; os.environ["ASAN_OPTIONS"] = "detect_leaks=0"; os.execv("{PROG}", ["{PROG}"]+sys.argv[3:])
'''+a); open(RUN+"/ns/nsfb", "w", encoding="utf-8").write(f)
os.makedirs(DOC, exist_ok=True); open(RUN+"/wifi.ok", "w").write("10.0.0.7\n"); open(RUN+"/parole.txt", "w").write("acasa\nadue\nauno\n")
IT["@"] = (10+7*67//8-3, 422+2*58+26); IT["è"] = IT["è"]
POSTA = CA["posta"]; CONTATTI = CA["contatti"]; PO = RUN+"/posta"
AGG, CERCA, SCRIVI, SELEZ, ACCOUNT = (357, 740), (485, 740), (623, 740), (781, 740), (940, 740)
PREC, SEG, SU, GIU, RISP, ELIM, ALTRO = (321, 740), (385, 740), (459, 740), (523, 740), (740, 740), (866, 740), (972, 740)
SPED, ALLEGA, CC, BUTTA, TASTI = (352, 740), (480, 740), (588, 740), (706, 740), (961, 740)
SI, NO, APRI, SALVA = (642, 470), (384, 470), (384, 425), (639, 425)
A_TUTTI, INOLTRA, DA_LEGG, IN_CONT, ORIG, LIBRO = (384, 345), (639, 345), (384, 409), (639, 409), (384, 473), (639, 473)
campo = lambda i: (1000, 36+14+i*52+22)         # nella schermata dell'account
testata = lambda i: (1000, 36+6+i*50+22)        # nella scrittura
def lista(n="lista0"):
    r = (rd(PO+"/"+n) or "").split("\n"); return [x.split("\t") for x in r[1:] if x]
def riga(uid): return (400, 98+84*[m["uid"] for m in reversed(s.box[0].msgs)].index(uid)+40)      # in ordine di arrivo, dal piu' recente
def msg(uid, k=0): return next((m for m in s.box[k].msgs if m["uid"] == uid), None)
def visto(uid): return "\\Seen" in msg(uid)["flags"]
def pix(x, y): return struct.unpack_from("<I", fb(), (y*W+x)*4)[0] & 0xffffff
def togli(n): [tap(*IT[c_], .02, .03) for c_ in [CANC_]*n]
CANC_ = "bs"; IT["bs"] = (10+56*67//4-3, 422+26)
def tieni(x, y, t=.75): tap(x, y, t, .3)
def titolo(): return region(fb(), 330, 4, 340, 30)
def bozza(): return rd(DOC+"/.bozza.txt")
def dati(): return rd(DOC+"/.bozza.dat") or ""
def spedito(i=-1): return email.message_from_bytes(s.spediti[i][2], policy=email.policy.default)
p = subprocess.Popen([EXE], stdout=subprocess.DEVNULL, env={})
def alive(): return p.poll() is None
try:
    time.sleep(.8); shot("p00-home"); home = fb()
    # ---- account
    tap(*POSTA); time.sleep(.3); shot("p01-account"); check("senza account si apre l'account", region(fb(), 0, 60, 1024, 300) != region(home, 0, 60, 1024, 300) and not os.path.exists(RUN+"/posta.arg"))
    tap(*campo(0)); shot("p02-campo"); scrivi("mario rossi\n"); scrivi("prova@gmail.com"); shot("p03-gmail"); togli(9); scrivi("posta.prova\nsbagliata"); shot("p04-altro")
    tap(*campo(4)); togli(16); scrivi(f"localhost:{BASE+993}"); tap(*campo(5)); togli(16); scrivi(f"localhost:{BASE+465}"); shot("p05-server"); scrivi("\n")
    check("si prova l'account, con una copia dei dati nella cartella del servizio", wait(lambda: "/posta/conf" in (rd(RUN+"/posta.arg") or ""), 4), rd(RUN+"/posta.arg")); time.sleep(1.5); shot("p06-sbagliata")
    check("password sbagliata: non si salva niente", wait(lambda: not os.path.exists(RUN+"/posta.prova"), 8) and not os.path.exists(RUN+"/posta.conf"), os.listdir(RUN)); tap(512, 470); time.sleep(.3)
    tap(*campo(2)); togli(9); scrivi("segreta"); tap(387, 740); shot("p07-provo"); check("account salvato", wait(lambda: os.path.exists(RUN+"/posta.conf"), 8), os.listdir(RUN))
    c = rd(RUN+"/posta.conf") or ""; check("coi campi giusti, leggibile solo da root", c == f"nome=Mario Rossi\nindirizzo=prova@posta.prova\npassword=segreta\nutente=\nimap=localhost:{BASE+993}\nsmtp=localhost:{BASE+465}\n" and os.stat(RUN+"/posta.conf").st_mode & 0o777 == 0o600, c)
    # ---- elenco
    check("arriva l'elenco", wait(lambda: len(lista()) == 13 and os.path.exists(PO+"/cartelle"), 10), len(lista())); time.sleep(3.2); shot("p08-elenco"); vis = fb()       # quando l'avviso se n'e' andato
    check("le cartelle", (rd(PO+"/cartelle") or "").count("\n") == 7, rd(PO+"/cartelle"))
    drag((500, 600), (500, 300)); time.sleep(1); shot("p09-scorso"); check("scorre", region(fb(), 0, 100, 1024, 500) != region(vis, 0, 100, 1024, 500)); check("e torna su", any(drag((500, 200), (500, 690)) or wait(lambda: region(fb(), 0, 100, 1000, 600) == region(vis, 0, 100, 1000, 600), 1.5) for _ in range(5)))
    # ---- lettura
    u = M["cit"]; tap(*riga(u)); time.sleep(.8); shot("p10-messaggio"); check("si legge un messaggio", titolo() != region(vis, 330, 4, 340, 30)); tap(*GIU); time.sleep(.8); shot("p11-dopo"); check("la freccia apre quello dopo, che diventa letto", wait(lambda: visto(M["cid"]), 4))
    tap(*GIU); time.sleep(1); shot("p12-allegati"); check("anche quello con gli allegati", wait(lambda: visto(M["all"]), 4)); tap(400, 682); time.sleep(.3); shot("p13-allegato"); tap(*SALVA)
    check("allegato nei Documenti", wait(lambda: os.path.exists(DOC+"/perché così.csv"), 8) and open(DOC+"/perché così.csv", "rb").read() == b"uno;due\n", os.listdir(DOC)); time.sleep(.3); shot("p14-salvato")
    tap(100, 682); time.sleep(.3); tap(*SALVA); time.sleep(.15); shot("p15-scarico"); check("un file grande, uguale all'originale", wait(lambda: os.path.exists(DOC+"/relazione finale.pdf") and os.path.getsize(DOC+"/relazione finale.pdf") == len(GRANDE), 15) and open(DOC+"/relazione finale.pdf", "rb").read() == GRANDE)
    time.sleep(2.2); tap(100, 682); time.sleep(.3); shot("p16-gia"); tap(*APRI); time.sleep(.3); shot("p17-pdf"); tap(620, 682); time.sleep(.3); shot("p18-nota"); tap(*APRI); time.sleep(1.2); shot("p19-nota-aperta"); tap(*BACK); time.sleep(.5); shot("p20-indietro")
    check("un testo si apre in Note, e Indietro torna al messaggio", titolo() != region(vis, 330, 4, 340, 30) and not any(x.startswith("nota-") for x in os.listdir(DOC)), os.listdir(DOC))
    tap(*BACK); time.sleep(.4); check("Indietro torna all'elenco", region(fb(), 0, 712, 1024, 56) == region(vis, 0, 712, 1024, 56)); shot("p21-elenco")
    # ---- risposta
    tap(*riga(M["cit"])); time.sleep(.6); tap(*RISP); time.sleep(.6); shot("p22-risposta"); b = bozza() or ""; check("la risposta cita il messaggio", b.startswith("\n\nIl 24 dicembre 2026 alle 9:00 Anna ha scritto:\n> Va bene, ci vediamo domani") or b.startswith("\n\nIl 24 dicembre 2026 alle 09:00 Anna ha scritto:\n> Va bene, ci vediamo domani"), b[:200]); check("destinatario e oggetto", "A Anna <anna@x.it>\n" in dati() and "O Re: Ciao\n" in dati(), dati())
    scrivi("ci vengo, a domani."); check("si scrive in cima", wait(lambda: (bozza() or "").startswith("Ci vengo, a domani.\n\nIl 24"), 5), (bozza() or "")[:80]); shot("p23-scritta"); n = len(s.spediti); tap(*SPED); time.sleep(.3); shot("p24-spedisco")
    check("spedita", wait(lambda: len(s.spediti) == n+1, 8)); m = spedito(); check("a chi, oggetto, testo", m["To"] == "Anna <anna@x.it>" and m["Subject"] == "Re: Ciao" and m["From"] == "Mario Rossi <prova@posta.prova>" and m.get_content().replace("\r", "").startswith("Ci vengo, a domani.\n\nIl 24 dicembre"), m.as_string()[:600])
    check("la bozza se ne va", wait(lambda: not os.path.exists(DOC+"/.bozza.dat") and not os.path.exists(DOC+"/.bozza.txt"), 6), os.listdir(DOC)); check("una copia fra gli inviati", wait(lambda: len(s.box[1].msgs) == 1, 8), s.log[-12:]); time.sleep(.5); shot("p25-spedito")
    tap(*BACK); time.sleep(.3)
    # ---- bozza e messaggio nuovo
    tap(*SCRIVI); time.sleep(.4); shot("p26-nuovo"); scrivi("lia@x.it, nessuno\nprova di posta\nquesto e' il testo"); time.sleep(.2); shot("p27-scritto"); tap(*HOME); time.sleep(.3); check("andando via la bozza resta", bozza() == "Questo e' il testo" and "A lia@x.it, nessuno\n" in dati() and "O Prova di posta\n" in dati(), (bozza(), dati()))
    tap(*POSTA); time.sleep(1); shot("p28-bozza"); tap(*SCRIVI); time.sleep(.4); shot("p29-ripresa"); tap(*TASTI); time.sleep(.3); n = len(s.spediti); tap(*SPED); time.sleep(.4); shot("p30-nessuno"); check("un nome che non e' un indirizzo: non si spedisce", len(s.spediti) == n)
    togli(9); tap(*ALLEGA); time.sleep(.4); shot("p31-file"); tap(400, 130); time.sleep(.3); shot("p32-scelto"); tap(891, 740); time.sleep(.6); shot("p33-allegato")
    check("un allegato nella bozza", wait(lambda: "\nL " in dati(), 3), dati()); tap(*SPED); check("spedito con l'allegato", wait(lambda: len(s.spediti) == n+1, 10), len(s.spediti)); m = spedito(); check("indirizzo pulito e allegato", m["To"] == "lia@x.it" and len(list(m.iter_attachments())) == 1, m.as_string()[:500]); time.sleep(.6)
    # ---- eliminare
    u = M["pec"]; tap(*riga(u)); time.sleep(.8); tap(*ELIM); check("elimina: nel cestino, senza chiedere", wait(lambda: not msg(u), 5) and len(s.box[3].msgs) == 2, len(s.box[3].msgs)); time.sleep(.4); shot("p34-eliminato")
    a_, b_ = M["strano"], M["inol"]; r1, r2 = riga(a_), riga(b_); tieni(*r1); shot("p35-scelta"); tap(*r2); shot("p36-due"); tap(377, 740); check("due insieme", wait(lambda: not msg(a_) and not msg(b_), 5) and len(s.box[3].msgs) == 4, len(s.box[3].msgs)); time.sleep(.5); shot("p37-tolti")
    tap(*SELEZ); tap(*riga(M["html"])); shot("p38-scelto"); tap(570, 740); check("segnare come letto", wait(lambda: visto(M["html"]), 5)); time.sleep(.3)
    # ---- cartelle
    shot("p39-cartelle"); tap(364, 66); time.sleep(1.2); shot("p40-cartella")
    check("si apre il Cestino", len(lista("lista3")) == len(s.box[3].msgs) == 4, os.listdir(PO)); tap(*BACK); time.sleep(.6); check("Indietro torna a In arrivo", region(fb(), 0, 36, 100, 60) == region(vis, 0, 36, 100, 60)); shot("p41-arrivo")
    # ---- ricerca
    tap(*CERCA); time.sleep(.3); shot("p42-cerca"); scrivi("offerte\n"); check("si cerca sul server", wait(lambda: len(lista("listas")) >= 1, 6)); time.sleep(.5); shot("p43-trovati"); tap(400, 140); time.sleep(.8); shot("p44-trovato"); check("e si apre", wait(lambda: visto(M["alt"]), 4)); tap(*BACK); time.sleep(.4); tap(*BACK); time.sleep(.4); shot("p45-tornato")
    # ---- inoltro, a tutti, contatti
    tap(*riga(M["all"])); time.sleep(.6); tap(*ALTRO); time.sleep(.3); shot("p46-altro"); tap(*INOLTRA); time.sleep(1.5); shot("p47-inoltro"); check("inoltrando arrivano anche gli allegati", wait(lambda: dati().count("\nL ") == 3, 10), dati()); check("e il testo", "Messaggio inoltrato" in (bozza() or "") and "O Fwd: Documenti\n" in dati(), (bozza() or "")[:200])
    tap(*TASTI); time.sleep(.2); tap(*BUTTA); time.sleep(.3); shot("p48-butta"); tap(*SI); time.sleep(.5); shot("p49-buttata"); check("buttata", not os.path.exists(DOC+"/.bozza.dat"))
    tap(*BACK); time.sleep(.3); drag((500, 600), (500, 200)); time.sleep(.8); shot("p50-giu")
    # ---- posta nuova mentre si fa altro
    tap(*HOME); time.sleep(.3); v0 = fb(); s.box[0].add(semplice("Zia Pina <pina@x.it>", "Auguri", "Tanti auguri a tutti.\n")); check("la posta nuova si vede sulla Home", wait(lambda: region(fb(), POSTA[0]-61, POSTA[1]-57, 122, 176) != region(v0, POSTA[0]-61, POSTA[1]-57, 122, 176), 15)); time.sleep(.2); shot("p51-nuova")
    # ---- mittente in Contatti, suggerimenti nel campo A
    tap(*POSTA); time.sleep(1); [drag((500, 200), (500, 690)) for _ in range(3)]; time.sleep(1); tap(*riga(M["cid"])); time.sleep(.6); tap(*ALTRO); time.sleep(.2); tap(*IN_CONT); time.sleep(.4); shot("p52-mittente"); tap(377, 740); time.sleep(.4); shot("p53-salvato"); check("mittente nei Contatti", "EMAIL:foto@x.it" in (rd(DOC+"/contatti.vcf") or ""), rd(DOC+"/contatti.vcf")); tap(*BACK); time.sleep(.4); shot("p54-al-messaggio")
    check("e Indietro riporta al messaggio", schermo() == "READ", schermo()); tap(*BACK); time.sleep(.3); tap(*SCRIVI); time.sleep(.4); scrivi("fot"); time.sleep(.3); shot("p55-suggerito"); tap(80, 393); time.sleep(.2); scrivi("ann"); time.sleep(.3); shot("p56-due"); tap(80, 393); time.sleep(.2); shot("p57-presi"); scrivi("\n"); scrivi("a due\nciao")
    tap(*HOME); time.sleep(.3); check("i nomi suggeriti diventano indirizzi", "A Foto <foto@x.it>, Anna Bianchi <anna@x.it>, \n" in dati() or "A Foto <foto@x.it>, Anna <anna@x.it>, \n" in dati(), dati())
    # ---- da File: Invia, con la bozza da buttare
    tap(*FILE); time.sleep(.4); f0 = fb(); tap(400, 170); time.sleep(.2); shot("p58-file"); tap(822, 740); time.sleep(.4); shot("p59-bozza-persa"); tap(*SI); time.sleep(.5); shot("p60-invia"); check("Invia da File", dati().count("\nL ") == 1 and "O \n" in dati(), dati())
    scrivi("lia@x.it\n"); tap(*TASTI); n = len(s.spediti); tap(*SPED); time.sleep(.3); shot("p61-senza-oggetto"); check("senza oggetto si chiede", len(s.spediti) == n); tap(*SI); check("e poi si spedisce", wait(lambda: len(s.spediti) == n+1, 10)); time.sleep(.5); shot("p62-in-file"); check("si torna in File", pix(20, 60) == struct.unpack_from("<I", f0, (60*W+20)*4)[0] & 0xffffff)
    # ---- cestino: qui si chiede
    tap(*HOME); tap(*POSTA); time.sleep(.8); tap(364, 66); time.sleep(1.2); n = len(s.box[3].msgs); tap(400, 140); time.sleep(1); shot("p63-nel-cestino"); tap(*ELIM); time.sleep(.3); shot("p64-chiede"); check("dal cestino si chiede", len(s.box[3].msgs) == n); tap(*SI); check("e poi sparisce", wait(lambda: len(s.box[3].msgs) == n-1, 5)); time.sleep(.4); shot("p65-sparito")
    # ---- originale in Internet e ritorno; ricerca generale; app aperte
    tap(*BACK); time.sleep(.6); tap(*riga(M["cid"])); time.sleep(.6); tap(*ALTRO); time.sleep(.2); tap(*ORIG); time.sleep(1.5); shot("p66-originale"); check("l'originale si apre in Internet", "/pagina/pagina.html" in (rd(RUN+"/web.arg") or "")+(rd(RUN+"/web.cmd") or "") and any(x.startswith("cid") for x in os.listdir(RUN+"/pagina")), (rd(RUN+"/web.arg"), rd(RUN+"/web.cmd"))); tap(*BACK); time.sleep(.6); shot("p67-di-ritorno"); check("e Indietro torna al messaggio", schermo() == "READ", schermo())
    tap(*HOME); tap(796, 72); time.sleep(.3); scrivi("offerte"); time.sleep(.6); shot("p68-cerca"); tap(400, 128); time.sleep(.8); shot("p69-dal-cerca"); check("Cerca trova anche i messaggi", schermo() == "READ", schermo())
    # ---- il servizio cade, o il server non risponde
    subprocess.run(["pkill", "-f", PROG]); time.sleep(.6); shot("p70-caduto"); tap(*BACK); time.sleep(.3); tap(*HOME); tap(*POSTA); time.sleep(1.5); shot("p71-riparte"); check("il servizio riparte da solo", len(lista()) == len(s.box[0].msgs), (len(lista()), len(s.box[0].msgs)))
    s.pw = "cambiata"; tap(*HOME); subprocess.run(["pkill", "-f", PROG]); time.sleep(.6); tap(*POSTA); time.sleep(2.5); shot("p72-password"); s.pw = "segreta"; tap(*AGG); time.sleep(1.5); shot("p73-torna")
    # ---- togliere l'account
    tap(*ACCOUNT); time.sleep(.3); shot("p74-account"); tap(916, 740); time.sleep(.3); shot("p75-togli"); tap(*SI); time.sleep(.4); shot("p76-tolto"); check("account e messaggi tolti", not os.path.exists(RUN+"/posta.conf") and not any(x.startswith(("m", "lista")) for x in os.listdir(PO)), os.listdir(PO))
    time.sleep(1); check("ancora viva", alive())
finally:
    p.kill(); p.wait(); subprocess.run(["pkill", "-f", RUN+"/"])
print("ERRORI:", bad); sys.exit(bad != 0)
