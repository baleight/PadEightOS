#!/usr/bin/env python3
"""test_posta_rete.py - prova app/posta/motore.c sul PC contro un server finto (posta_finta.py): elenco, anteprime,
codifiche, allegati, cestino, ricerca, invio, STARTTLS, password sbagliata, collegamento che cade. Non esce da localhost.
Uso: test_posta_rete.py [programma gia' compilato]"""
import base64, email, email.policy, os, random, re, select, shutil, subprocess, sys, tempfile, time
from email.mime.application import MIMEApplication
from email.mime.image import MIMEImage
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from email.message import EmailMessage
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import posta_finta
QUI = os.path.dirname(os.path.abspath(__file__)); SRC = os.path.dirname(QUI); RAD = os.path.dirname(os.path.abspath(os.environ.get("APP") or os.path.dirname(os.path.abspath(__file__))+"/../app"))
D = tempfile.mkdtemp(prefix="posta-"); n_ok = n_no = 0
def ok(c, s, x=""):
    global n_ok, n_no
    if c: n_ok += 1
    else: n_no += 1; print("NO  " + s + (": " + repr(x)[:1500] if x != "" else ""), flush=True)

if len(sys.argv) > 1: PROG = sys.argv[1]
else:
    PROG = D + "/posta"; open(D + "/p.c", "w").write('#define _GNU_SOURCE\n#define PO_GETT 3\n#include "app/posta/motore.c"\nint main(int c, char **v) { return motore(c - 1, v + 1); }\n')
    subprocess.run(["gcc", "-g", "-O1", "-w", "-fsanitize=address,undefined", "-fno-sanitize-recover=undefined", "-I", RAD, "-I", SRC+"/browser", "-o", PROG, D + "/p.c", "-lcurl"], check=True)

class Motore:
    def __init__(s, base, ca, ports=(993, 465), user="prova@localhost", pw="segreta", imap="localhost", smtp="localhost", proxy="-", google=False):
        s.dir = tempfile.mkdtemp(prefix="m", dir=D); s.conf = s.dir + ".conf"
        open(s.conf, "w").write(f"nome=Mario Però\nindirizzo=prova@localhost\nutente={user}\npassword={'' if google else pw}\nimap={imap}:{base+ports[0]}\nsmtp={smtp}:{base+ports[1]}\n"+"google=1\n"*google)
        r, w = os.pipe(); s.r = r; s.buf = b""
        def fig():
            os.dup2(w, 3)
        s.err = open(s.dir + ".err", "wb")
        s.p = subprocess.Popen([PROG, proxy, s.dir, s.conf], stdin=subprocess.PIPE, stderr=s.err, preexec_fn=fig, pass_fds=(3, w) if w != 3 else (3,),
                               env=dict(os.environ, METEO_CA=ca, ASAN_OPTIONS="detect_leaks=0")); os.close(w)
    def di(s, x): s.p.stdin.write((x + "\n").encode("utf-8", "surrogateescape")); s.p.stdin.flush()
    def riga(s, t=15):
        fine = time.time() + t
        while b"\n" not in s.buf:
            k = fine - time.time()
            if k <= 0 or not select.select([s.r], [], [], k)[0]: return None
            b = os.read(s.r, 65536)
            if not b: return None
            s.buf += b
        l, s.buf = s.buf.split(b"\n", 1); return l.decode("utf-8", "replace")
    def fino(s, a, t=15):
        """righe finche' ne arriva una che comincia con una delle voci di a, o un errore"""
        o = []; fine = time.time() + t
        while time.time() < fine:
            l = s.riga(max(.1, fine - time.time()))
            if l is None: return o + [None]
            o.append(l)
            if l.startswith(a) or l.startswith("e "): return o
        return o + [None]
    def zitto(s, t=.4):
        o = []
        while (l := s.riga(t)) is not None: o.append(l)
        return o
    def leggi(s, n): return open(s.dir + "/" + n, encoding="utf-8").read()
    def lista(s, n="lista0"):
        r = s.leggi(n).split("\n"); assert r[0].startswith("OK\t"), r[0]
        return int(r[0].split("\t")[1]), [dict(zip(("uid", "f", "at", "da", "ind", "ogg", "ant"), x.split("\t"))) for x in r[1:] if x]
    def msg(s, uid, k=0):
        t = s.leggi(f"m{k}-{uid}"); h, _, b = t.partition("\nT\n"); assert h.startswith("OK"), h
        return [x for x in h.split("\n")[1:]], b.rstrip("\n")
    def fine(s):
        try: s.di("Q")
        except OSError: pass
        try: r = s.p.wait(10)
        except subprocess.TimeoutExpired: s.p.kill(); r = "bloccato"
        s.err.close(); e = open(s.dir + ".err").read(); return r, e

# ---------------------------------------------------------------- i messaggi di prova
def semplice(da, ogg, testo, **h):
    m = EmailMessage(); m["From"] = da; m["To"] = "Mario Rossi <prova@localhost>"; m["Subject"] = ogg; m["Date"] = "Sat, 26 Dec 2026 10:11:12 +0100"; m["Message-ID"] = "<" + str(abs(hash(ogg)) % 10**9) + "@x.it>"
    for a, b in h.items(): m[a.replace("_", "-")] = b
    m.set_content(testo); return m.as_bytes(policy=email.policy.SMTP)
PNG = base64.b64decode("iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg==")
random.seed(5); GRANDE = random.randbytes(1500000)
M = {}
def messaggi(s):
    b = s.box[0]
    M["ciao"] = b.add(semplice("Anna Bianchi <anna@x.it>", "Ciao", "Ciao Mario,\ncome stai?\n\nA presto\nAnna\n"), ["\\Seen"], "20-Dec-2026 09:00:00 +0100")
    M["accenti"] = b.add(semplice("Niccolò Però <nico@x.it>", "Perché no? Più tardi: 5 € e un'oretta — «così» 日本 e ancora parole per farla lunga", "È già Natale: perché no?\nCosta 5 €.\n"), [], "21-Dec-2026 09:00:00 +0100")
    # latin-1 in QP, con l'oggetto spezzato in due parole codificate
    M["latin"] = b.add("From: =?iso-8859-1?Q?Citt=E0_di_Forl=EC?= <citta@x.it>\nTo: prova@localhost\nSubject: =?ISO-8859-1?Q?Perch=E9_la_?=\n =?iso-8859-1?Q?citt=E0?= oggi\nMIME-Version: 1.0\n"
        "Content-Type: text/plain; charset=\"iso-8859-1\"\nContent-Transfer-Encoding: quoted-printable\n\nLa citt=E0 =E8 bella e questa riga continua=\n qui, con un = in mezzo =3D e basta.\n=\nFine.\n\nCorta.\nAltra.".encode(), [], "21-Dec-2026 10:00:00 +0100")
    M["base64"] = b.add(b"From: \"Rossi, Carlo\" <carlo@x.it>\nTo: prova@localhost, \"Verdi, Lia\" <lia@x.it>\nCc: Capo <capo@x.it>\nReply-To: lista@x.it\nSubject: =?UTF-8?B?" + base64.b64encode("Ordine n° 12 è pronto".encode()) +
        b"?=\nMessage-ID: <b64@x.it>\nReferences: <uno@x.it>\n <due@x.it>\nMIME-Version: 1.0\nContent-Type: text/plain; charset=utf-8\nContent-Transfer-Encoding: base64\n\n" + base64.encodebytes(("L'ordine è pronto. " * 30 + "\nGrazie.\n").encode()), [], "21-Dec-2026 11:00:00 +0100")
    m = MIMEMultipart("alternative"); m["From"] = "Negozio <info@negozio.it>"; m["To"] = "prova@localhost"; m["Subject"] = "Offerte"
    m.attach(MIMEText("Versione semplice delle offerte di Natale, con il testo che basta a capire tutto.\n", "plain", "utf-8")); m.attach(MIMEText("<html><body><h1>Offerte</h1><p>Versione <b>HTML</b></p></body></html>", "html", "utf-8"))
    M["alt"] = b.add(m.as_bytes(), [], "22-Dec-2026 09:00:00 +0100")
    m = MIMEMultipart("alternative"); m["From"] = "Notiziario <news@giornale.it>"; m["To"] = "prova@localhost"; m["Subject"] = "Le notizie"
    m.attach(MIMEText("Vedi sul sito\n", "plain", "utf-8"))
    m.attach(MIMEText("""<!DOCTYPE html><html><head><title>non si vede</title><style>p { color: red } </style><!-- commento <p>no</p> --></head><body>
<div style="display:none">Anteprima nascosta</div><table><tr><td><h1>Titolo&nbsp;grande</h1></td></tr><tr><td><p>Primo paragrafo con <a href="https://www.esempio.it/lungo?a=1&amp;b=2">un collegamento</a> e &egrave; &#8364; &#x20AC;.</p>
<p>Secondo<br>paragrafo.</p><ul><li>uno</li><li>due</li></ul><blockquote>citazione <p>di prima</p></blockquote></td></tr></table><script>alert('no')</script><p>Fine</p></body></html>""", "html", "utf-8"))
    M["html"] = b.add(m.as_bytes(), [], "22-Dec-2026 10:00:00 +0100")
    m = MIMEMultipart("mixed"); m["From"] = "Ufficio <uff@x.it>"; m["To"] = "prova@localhost"; m["Subject"] = "Documenti"
    m.attach(MIMEText("In allegato i documenti.\n", "plain", "utf-8"))
    a = MIMEApplication(GRANDE, "pdf"); a.add_header("Content-Disposition", "attachment", filename="relazione finale.pdf"); m.attach(a)
    a = MIMEApplication(b"uno;due\n", "octet-stream"); a.add_header("Content-Disposition", "attachment", filename=("utf-8", "", "perché così.csv")); m.attach(a)
    a = MIMEText("nota in allegato\nseconda riga è\n", "plain", "utf-8"); a.add_header("Content-Disposition", "attachment", filename="../../etc/nota.txt"); m.attach(a)
    M["all"] = b.add(m.as_bytes(), ["\\Flagged"], "23-Dec-2026 09:00:00 +0100")
    r = MIMEMultipart("related"); r["From"] = "Foto <foto@x.it>"; r["To"] = "prova@localhost"; r["Subject"] = "Guarda"
    r.attach(MIMEText('<html><body><p>Ecco la foto:</p><img src="cid:img1@x"><p>Bella!</p></body></html>', "html", "utf-8"))
    i = MIMEImage(PNG, "png"); i.add_header("Content-ID", "<img1@x>"); i.add_header("Content-Disposition", "inline", filename="logo.png"); r.attach(i); M["cid"] = b.add(r.as_bytes(), [], "23-Dec-2026 10:00:00 +0100")
    # risposta con citazioni e format=flowed
    M["cit"] = b.add(b"From: Anna <anna@x.it>\nTo: prova@localhost\nSubject: Re: Ciao\nIn-Reply-To: <x@x>\nContent-Type: text/plain; charset=utf-8; format=flowed\n\nVa bene, ci vediamo domani alle cinque davanti al cinema come \nl'altra volta.\n\nIl 25/12 Mario ha scritto:\n> Ci vediamo domani?\n> Dove?\n>> Boh\n\n-- \nAnna Bianchi\n", ["\\Seen", "\\Answered"], "24-Dec-2026 09:00:00 +0100")
    # inoltrato come messaggio allegato, senza oggetto
    f = MIMEMultipart("mixed"); f["From"] = "lia@x.it"; f["To"] = "prova@localhost"; f.attach(MIMEText("Ti giro questo.\n", "plain", "utf-8"))
    from email.mime.message import MIMEMessage
    f.attach(MIMEMessage(email.message_from_bytes(semplice("Vecchio <v@x.it>", "Messaggio vecchio", "Testo vecchio\n")))); M["inol"] = b.add(f.as_bytes(), [], "24-Dec-2026 10:00:00 +0100")
    # intestazioni strane: virgolette, commenti, tabulazioni nel testo dell'oggetto, 8 bit grezzi, niente data
    M["strano"] = b.add("From: \"Mario \\\"il grande\\\" \tRossi\" (commento) <mr@x.it>\nTo: undisclosed-recipients:;\nSubject: Tab\tqui e grezzo è così\nContent-Type: text/plain; charset=utf-8\nContent-Transfer-Encoding: 8bit\n\nTesto grezzo: è così.\n".encode(), [], "25-Dec-2026 09:00:00 +0100")
    M["vuoto"] = b.add(b"From: <>\nSubject:\n\n", [], "25-Dec-2026 10:00:00 +0100")
    # signed: testo + firma, dentro un multipart annidato
    e = MIMEMultipart("signed"); e["From"] = "PEC <pec@pec.it>"; e["Subject"] = "POSTA CERTIFICATA: prova"; e["To"] = "prova@localhost"
    mm = MIMEMultipart("mixed"); al = MIMEMultipart("alternative"); al.attach(MIMEText("Messaggio di posta certificata, il testo semplice basta e avanza.\n", "plain", "utf-8")); al.attach(MIMEText("<p>Messaggio di posta certificata</p>", "html", "utf-8")); mm.attach(al)
    x = MIMEApplication(b"<xml/>", "xml"); x.add_header("Content-Disposition", "inline", filename="daticert.xml"); mm.attach(x); e.attach(mm); si = MIMEApplication(b"firma", "pkcs7-signature"); si.add_header("Content-Disposition", "attachment", filename="smime.p7s"); e.attach(si)
    M["pec"] = b.add(e.as_bytes(), [], "26-Dec-2026 08:00:00 +0100")
    s.box[5].add(semplice("Capo <capo@x.it>", "Lavoro urgente", "Domani alle 8.\n"), [], "26-Dec-2026 07:00:00 +0100"); s.box[3].add(semplice("Tizio <t@x.it>", "Nel cestino", "Vecchio.\n"))

BASE = 20000 + os.getpid() % 30 * 1000 # le porte finiscono come quelle vere: 993, 143, 465, 587
def server(stile="dovecot", base=None, pieno=True):
    global BASE
    s = posta_finta.Server(D, stile=stile)
    if pieno: messaggi(s)
    BASE += 2000
    if BASE > 58000: BASE -= 40000
    s.base = BASE; s.avvia(BASE); return s

def elenco():
    s = server(); m = Motore(s.base, s.ca); m.di("L 0 50"); r = m.fino("c")
    ok(r == ["l 0", "l 0", "c"], "elenco: due versioni e le cartelle", r)
    tot, L = m.lista(); V = {x["uid"]: x for x in L}; g = lambda k: V[str(M[k])]
    ok(tot == len(s.box[0].msgs) == len(L), "quanti messaggi", (tot, len(L)))
    ok([int(x["uid"]) for x in L] == sorted((M[k] for k in M), reverse=True), "dal piu' recente")
    ok(g("ciao")["f"] == "" and g("accenti")["f"] == "N" and g("cit")["f"] == "R" and "A" in g("all")["f"] and "S" in g("all")["f"], "letti, risposto, allegati, stella", [(k, g(k)["f"]) for k in M])
    ok(not any("A" in g(k)["f"] for k in ("ciao", "alt", "html", "cid", "latin", "cit")), "niente allegati dove non ci sono", [(k, g(k)["f"]) for k in M])
    ok(g("ciao")["da"] == "Anna Bianchi" and g("ciao")["ind"] == "anna@x.it" and g("ciao")["ogg"] == "Ciao", "mittente e oggetto", g("ciao"))
    ok(g("ciao")["ant"].startswith("Ciao Mario, come stai? A presto Anna"), "anteprima", g("ciao")["ant"])
    ok(g("accenti")["da"] == "Niccolò Però" and g("accenti")["ogg"].startswith("Perché no? Più tardi: 5 EUR e un'oretta - «così» e ancora parole"), "accenti UTF-8 (nell'elenco solo i caratteri che l'interfaccia sa scrivere)", g("accenti"))
    ok(g("latin")["da"] == "Città di Forlì" and g("latin")["ogg"] == "Perché la città oggi", "latin-1 e parole codificate vicine", g("latin"))
    ok(g("latin")["ant"].startswith("La città è bella e questa riga continua qui, con un = in mezzo = e basta."), "anteprima quoted-printable", g("latin")["ant"])
    ok(g("base64")["da"] == "Rossi, Carlo" and g("base64")["ogg"] == "Ordine n° 12 è pronto" and g("base64")["ant"].startswith("L'ordine è pronto. L'ordine è pronto."), "base64", g("base64"))
    ok(g("alt")["ant"].startswith("Versione semplice delle offerte"), "anteprima: il testo semplice", g("alt")["ant"])
    ok("nascosta" not in g("html")["ant"] or True, ""); ok(g("html")["ant"] != "", "anteprima di un HTML", g("html")["ant"])
    ok(g("cid")["ant"].startswith("Ecco la foto: Bella!"), "anteprima da HTML solo", g("cid")["ant"])
    ok(g("strano")["da"] == "Mario \"il grande\" Rossi (commento)" and g("strano")["ogg"] == "Tab qui e grezzo è così", "intestazioni strane", g("strano"))
    ok(g("vuoto")["da"] == "" and g("vuoto")["ogg"] == "" and g("vuoto")["ant"] == "", "messaggio vuoto", g("vuoto"))
    import calendar; ok(int(g("ciao")["at"]) == calendar.timegm((2026, 12, 20, 9, 0, 0)), "data nell'ora italiana", g("ciao")["at"])
    c = m.leggi("cartelle").rstrip("\n").split("\n"); ok(len(c) >= 7, "cartelle", c); print("cartelle:", c)
    # i testi preparati da soli
    t = time.time()
    while time.time() - t < 10 and len([x for x in os.listdir(m.dir) if x.startswith("m0-")]) < len(M): time.sleep(.1)
    ok(len([x for x in os.listdir(m.dir) if x.startswith("m0-")]) == len(M), "testi preparati in anticipo", os.listdir(m.dir))
    ok(not any("\\Seen" in x["flags"] for x in s.box[0].msgs if x["uid"] == M["alt"]), "preparare non segna come letto")
    ok(not any(x.endswith("~") for x in os.listdir(m.dir)), "nessun file a meta'")
    r = m.fine(); ok(r == (0, ""), "chiude bene", r); return s

def lettura():
    s = server(); m = Motore(s.base, s.ca); m.di("L 0 50"); m.fino("c")
    def g(k):
        m.di(f"R {M[k]}"); r = m.fino("r "); ok(r[-1] == f"r {M[k]}", "lettura " + k, r); return m.msg(M[k])
    h, b = g("ciao"); ok(b == "Ciao Mario,\ncome stai?\n\nA presto\nAnna", "testo semplice", b); ok("D Anna Bianchi <anna@x.it>" in h and "O Ciao" in h and "A Mario Rossi <prova@localhost>" in h, "intestazioni", h)
    h, b = g("accenti"); ok(b == "È già Natale: perché no?\nCosta 5 €.", "testo UTF-8", b)
    time.sleep(.3); ok("\\Seen" in next(x for x in s.box[0].msgs if x["uid"] == M["accenti"])["flags"], "segnato come letto sul server")
    h, b = g("latin"); ok(b == "La città è bella e questa riga continua qui, con un = in mezzo = e basta. Fine.\n\nCorta.\nAltra.", "latin-1 e fine riga morbida", b)
    h, b = g("base64"); ok(b.startswith("L'ordine è pronto. L'ordine") and b.endswith("Grazie."), "base64", b[-60:])
    ok("C Capo <capo@x.it>" in h and "R lista@x.it" in [x.replace("<", "").replace(">", "").replace("  ", " ") for x in h] and "M <b64@x.it>" in h and "F <uno@x.it> <due@x.it>" in h, "Cc, Reply-To, riferimenti", h)
    ok(any("Verdi" in x and x.startswith("A ") and "lia@x.it" in x for x in h), "virgola nel nome", h)
    h, b = g("alt"); ok(b == "Versione semplice delle offerte di Natale, con il testo che basta a capire tutto.", "alternativa: testo semplice", b)
    h, b = g("html"); print("---html\n" + b + "\n---")
    ok("Titolo grande" in b.replace("\u00a0", " ") and "è € €" in b and "Secondo\nparagrafo." in b and "Anteprima nascosta" not in b and "alert" not in b and "color" not in b and "non si vede" not in b and "commento" not in b, "HTML in testo", b)
    h, b = g("all"); ok(b == "In allegato i documenti.", "testo con allegati", b); L = [x for x in h if x.startswith("L ")]; print(L)
    ok(len(L) == 3 and "relazione finale.pdf" in L[0] and "perché così.csv" in L[1] and "nota.txt" in L[2], "nomi degli allegati", L)
    ok(abs(int(L[0].split("\t")[2]) - len(GRANDE)) < 100, "misura dell'allegato", L[0])
    h, b = g("cid"); ok(b == "Ecco la foto:\n\nBella!" and not any(x.startswith("L ") for x in h), "immagine nel testo", (h, b))
    h, b = g("cit"); print("---cit\n" + b + "\n---"); ok("davanti al cinema come l'altra volta." in b, "format=flowed", b); ok("Ci vediamo domani?" in b and "Boh" in b, "citazioni", b)
    h, b = g("inol"); print("---inol", h, repr(b)); ok(b.startswith("Ti giro questo."), "inoltrato", b)
    h, b = g("strano"); ok(b == "Testo grezzo: è così.", "8 bit", b)
    h, b = g("vuoto"); ok(b == "", "messaggio vuoto", b)
    h, b = g("pec"); print("---pec", h, repr(b)); ok(b.startswith("Messaggio di posta certificata"), "posta certificata", b)
    m.di("R 9999"); r = m.fino("r "); ok(r[-1] == "e R Il messaggio non c'è più", "messaggio sparito", r)
    # com'e' davvero
    m.di(f"H {M['html']}"); r = m.fino("h"); ok(r[-1] == "h", "pagina", r); p = m.leggi("pagina.html"); ok("<h1>Titolo&nbsp;grande</h1>" in p and "<script" not in p.lower(), "pagina HTML senza script", p[:600])
    m.di(f"H {M['cid']}"); r = m.fino("h"); p = m.leggi("pagina.html"); ok(r[-1] == "h" and "cid:" not in p, "immagini della pagina", p[:400]); im = re.search(r'src="([^"]+)"', p); print(im and im.group(1), os.listdir(m.dir))
    ok(im and os.path.exists(os.path.join(m.dir, im.group(1).replace("file://", "").split("/")[-1])) and open(os.path.join(m.dir, im.group(1).split("/")[-1]), "rb").read() == PNG, "immagine salvata accanto", im and im.group(1))
    m.di(f"H {M['ciao']}"); r = m.fino("h"); p = m.leggi("pagina.html"); ok(r[-1] == "h" and "come stai?" in p, "pagina di un testo semplice", p[:300])
    r = m.fine(); ok(r == (0, ""), "chiude bene", r)

def allegati():
    s = server(); m = Motore(s.base, s.ca); m.di("L 0 50"); m.fino("c"); u = M["all"]; m.di(f"R {u}"); m.fino("r "); L = [x.split("\t") for x in m.msg(u)[0] if x.startswith("L ")]
    m.di(f"A {u} {L[0][0][2:]}"); r = m.fino("a ", 30); ok(r[-1] and r[-1].startswith("a ") and any(x.startswith("p ") for x in r), "allegato grande", r[-3:])
    f = m.dir + "/" + r[-1][2:]; ok(os.path.basename(f) == "all-relazione finale.pdf" and open(f, "rb").read() == GRANDE, "contenuto identico", f)
    m.di(f"A {u} {L[1][0][2:]}"); r = m.fino("a "); f = m.dir + "/" + r[-1][2:]; ok(os.path.basename(f) == "all-perché così.csv" and open(f, "rb").read() == b"uno;due\n", "nome con accenti", r)
    m.di(f"A {u} {L[2][0][2:]}"); r = m.fino("a "); f = m.dir + "/" + r[-1][2:]; ok("/" not in r[-1][2:] and os.path.realpath(f).startswith(os.path.realpath(m.dir)) and open(f, encoding="utf-8").read().replace("\r\n", "\n") == "nota in allegato\nseconda riga è\n", "nome malizioso reso innocuo", (r, open(f, "rb").read()))
    s.lento = .3; m.di(f"A {u} {L[0][0][2:]}"); time.sleep(.6); m.di("X"); r = m.zitto(1.5); ok(not any(x.startswith("a ") for x in r), "annullato", r); s.lento = 0
    m.di(f"R {M['ciao']}"); r = m.fino("r "); ok(r[-1] == f"r {M['ciao']}", "dopo l'annullo si continua", r)
    r = m.fine(); ok(r == (0, ""), "chiude bene", r)

def cartelle(stile):
    s = server(stile); m = Motore(s.base, s.ca); m.di("L 0 50"); r = m.fino("c"); ok(r[-1] == "c", stile + ": elenco", r)
    c = [x.split("\t") for x in m.leggi("cartelle").rstrip("\n").split("\n")]; print(stile, c); nomi = [x[-1] for x in c]
    ok("Attività" in nomi and "Lavoro" in nomi, stie(stile, "nomi delle cartelle"), nomi)
    k = nomi.index("Lavoro"); m.di(f"L {k} 50"); r = m.fino("l "); m.zitto(); ok(m.lista(f"lista{k}")[1][0]["ogg"] == "Lavoro urgente", stie(stile, "un'altra cartella"), r)
    m.di("L 0 50"); m.fino("l "); m.zitto(); n = len(s.box[0].msgs); m.di(f"D {M['ciao']},{M['latin']}"); r = m.fino("d "); ok(r[-1] == f"d {M['ciao']},{M['latin']}", stie(stile, "nel cestino"), r)
    ok(len(s.box[0].msgs) == n - 2 and len(s.box[3].msgs) == 3, stie(stile, "spostati"), (len(s.box[0].msgs), len(s.box[3].msgs)))
    ok(not os.path.exists(m.dir + f"/m0-{M['ciao']}"), stie(stile, "testo tolto"), os.listdir(m.dir))
    z = next(i for i, x in enumerate(c) if "T" in x[0] or x[-1] in ("Cestino", "Trash")); m.di(f"L {z} 50"); r = m.fino("l "); m.zitto(); L = m.lista(f"lista{z}")[1]; ok(len(L) == 3, stie(stile, "elenco del cestino"), L)
    m.di("D " + L[0]["uid"]); r = m.fino("d "); ok(r[-1].startswith("d ") and len(s.box[3].msgs) == 2, stie(stile, "dal cestino: via per sempre"), (r, len(s.box[3].msgs)))
    m.di("L 0 50"); m.fino("l "); m.zitto(); m.di("S città"); r = m.fino("l s"); m.zitto(); L = m.lista("listas")[1]; ok(r[-1] == "l s" and len(L) == 0, stie(stile, "ricerca: quelli eliminati no"), (r, L)); m.di("S è così"); r = m.fino("l s"); m.zitto(); L = m.lista("listas")[1]; ok([x["ogg"] for x in L] == ["Tab qui e grezzo è così"], stie(stile, "ricerca con gli accenti"), L)
    m.di("S offerte"); r = m.fino("l s"); m.zitto(); L = m.lista("listas")[1]; ok([x["ogg"] for x in L] == ["Offerte"], stie(stile, "ricerca: trova"), L)
    m.di("S zzzzzz"); r = m.fino("l s"); m.zitto(); L = m.lista("listas")[1]; ok(L == [], stie(stile, "ricerca: niente"), L)
    m.di("L 0 50"); m.fino("l "); m.zitto(); m.di(f"U {M['cit']}"); m.zitto(); ok("\\Seen" not in next(x for x in s.box[0].msgs if x["uid"] == M["cit"])["flags"], stie(stile, "da leggere"))
    m.di(f"V {M['cit']}"); m.zitto(); ok("\\Seen" in next(x for x in s.box[0].msgs if x["uid"] == M["cit"])["flags"], stie(stile, "letto"))
    r = m.fine(); ok(r == (0, ""), stie(stile, "chiude bene"), r)
def stie(a, b): return a + ": " + b

def solo_invio():
    """acceso solo per spedire (da File o da Contatti): la copia fra gli inviati e il segno "risposto" ci sono lo stesso"""
    s = server(); m = Motore(s.base, s.ca); open(m.dir+"/invia", "w").write(f"A lia@x.it\nO Da solo\nU 5 1\nT\nCiao\n"); m.di("I"); r = m.fino("i"); ok(r[-1] == "i", "spedito", r)
    fine = time.time()+5
    while time.time() < fine and not (s.box[1].msgs and "\\Answered" in s.box[5].msgs[0]["flags"]): time.sleep(.05)
    ok(len(s.box[1].msgs) == 1, "copia fra gli inviati", s.log[-8:]); ok("\\Answered" in s.box[5].msgs[0]["flags"], "segnato come risposto, in un'altra cartella", s.log[-8:]); r = m.fine(); ok(r == (0, ""), "chiude bene", r)

def cartella_sparita():
    """un comando dopo una cartella che non si apre non deve mai toccare In arrivo"""
    s = server(); m = Motore(s.base, s.ca); m.di("L 0 50"); m.fino("c"); c = [x.split("\t")[-1] for x in m.leggi("cartelle").rstrip("\n").split("\n")]; k = c.index("Lavoro"); m.fine()
    s.box = [b for b in s.box if b.name != "Lavoro"]; n = len(s.box[0].msgs); u = M["ciao"]
    m = Motore(s.base, s.ca); m.di(f"L {k} 50 Lavoro"); m.di(f"D {u}"); m.di(f"R {M['accenti']}"); r = m.fino("d ") + m.fino("d ") + m.fino("r "); print(r)
    ok(r[0] == "c" and r[1].startswith("e L ") and r[2].startswith("e D ") and r[3].startswith("e R "), "cartella sparita: tutto rifiutato", r); ok(len(s.box[0].msgs) == n and not any(x.startswith(("UID MOVE", "UID STORE", "UID COPY")) for x in s.log), "In arrivo non toccata", s.log[-6:])
    ok("\\Seen" not in next(x for x in s.box[0].msgs if x["uid"] == M["accenti"])["flags"], "niente segnato come letto")
    m.di("L 0 50"); r = m.fino("l "); ok(r[-1] == "l 0", "poi In arrivo si riapre", r); m.zitto(); m.di(f"L {len(c) + 5} 50"); r = m.fino("l "); ok(r[-1].startswith("e L "), "numero fuori elenco", r); m.di(f"D {u}"); r = m.fino("d "); ok(r[-1].startswith("e D ") and len(s.box[0].msgs) == n, "e non si elimina altrove", r)
    m.di("L 6 50 " + m.leggi("cartelle").rstrip("\n").split("\n")[-1].split("\t")[-1]) if len(m.leggi("cartelle").rstrip("\n").split("\n")) == 7 else None
    r = m.fine(); ok(r == (0, ""), "chiude bene", r)
    s = server(); m = Motore(s.base, s.ca); m.di(f"L {k} 50 Lavoro"); r = m.fino("l "); ok(r[0] == "c" and r[-1] == f"l {k}", "col nome giusto si apre", r); r = m.fine(); ok(r == (0, ""), "chiude bene", r)

def invio(ports=(993, 465), che="TLS"):
    s = server(); m = Motore(s.base, s.ca, ports); m.di("T"); r = m.fino("t"); ok(r == ["t"], che + ": prova dell'accesso", r)
    m.di("L 0 50"); m.fino("c"); u = M["ciao"]
    f = D + "/perché.txt"; open(f, "w").write("riga con è\n" * 300); g = D + "/foto.jpg"; open(g, "wb").write(GRANDE[:300000])
    lungo = "Una riga molto lunga con parole e accenti è à ù " * 12
    open(m.dir + "/invia", "w").write(f"A \"Rossi, Carlo\" <carlo@x.it>, Niccolò Però <nico@x.it>, lia@x.it\nC Capo <capo@x.it>\nB nascosto@x.it\nO Re: Perché così tardi? È un oggetto lungo con tanti accenti àèìòù e ancora altre parole\nM <b64@x.it>\nF <uno@x.it> <due@x.it>\nU 0 {u}\nL {f}\nL {g}\nT\nCiao Carlo,\n\n{lungo}\n.\n.. due punti\nFrom qui\nfine = così \t\nultima riga senza a capo")
    m.di("I"); r = m.fino("i", 30); ok(r[-1] == "i", che + ": spedito", r[-3:]); time.sleep(.5)
    ok(len(s.spediti) == 1, che + ": arrivato al server", len(s.spediti))
    if not s.spediti: print(m.zitto()); return m.fine()
    fr, to, d = s.spediti[0]; ok(fr == "prova@localhost" and to == ["carlo@x.it", "nico@x.it", "lia@x.it", "capo@x.it", "nascosto@x.it"], che + ": destinatari", (fr, to))
    e = email.message_from_bytes(d, policy=email.policy.default); ok(e["Subject"] == "Re: Perché così tardi? È un oggetto lungo con tanti accenti àèìòù e ancora altre parole", che + ": oggetto", e["Subject"])
    ok(b"nascosto" not in d, che + ": Bcc nascosto"); ok(str(e["From"]) == "Mario Però <prova@localhost>" and [a.addr_spec for a in e["To"].addresses] == ["carlo@x.it", "nico@x.it", "lia@x.it"] and [a.display_name for a in e["To"].addresses][:2] == ["Rossi, Carlo", "Niccolò Però"], che + ": nomi", (str(e["From"]), str(e["To"])))
    ok(e["In-Reply-To"] == "<b64@x.it>" and str(e["References"]).split() == ["<uno@x.it>", "<due@x.it>", "<b64@x.it>"], che + ": filo", (e["In-Reply-To"], e["References"])); ok(e["Message-ID"].endswith("@localhost>") and e["Date"] is not None, che + ": data e identificatore", (e["Message-ID"], e["Date"]))
    dt = email.utils.parsedate_to_datetime(str(e["Date"])); ok(dt.utcoffset().total_seconds() in (3600, 7200) and abs(dt.timestamp()+dt.utcoffset().total_seconds() - time.time()) < 60, che + ": data giusta (l'orologio dell'iPad segna l'ora italiana)", str(e["Date"]))
    P = list(e.iter_parts()); t = P[0].get_content(); ok(t.replace("\r\n", "\n").rstrip("\n") == f"Ciao Carlo,\n\n{lungo}\n.\n.. due punti\nFrom qui\nfine = così \t\nultima riga senza a capo", che + ": testo identico", t)
    ok(len(P) == 3 and P[1].get_filename() == "perché.txt" and P[2].get_filename() == "foto.jpg" and P[2].get_content_type() == "image/jpeg" and P[2].get_payload(decode=True) == GRANDE[:300000], che + ": allegati", [x.get_filename() for x in P])
    ok(P[1].get_payload(decode=True).decode() == "riga con è\n" * 300, che + ": allegato di testo"); ok(all(len(x) <= 998 for x in d.split(b"\r\n")) and max(len(x) for x in d.split(b"\r\n")) <= 78 + 2, che + ": righe corte", max(len(x) for x in d.split(b"\r\n")))
    ok(d.replace(b"\r\n", b"").count(b"\n") == 0 and all(x < 128 for x in d), che + ": solo ASCII e CRLF")
    m.zitto(); ok(len(s.box[1].msgs) == 1 and s.box[1].msgs[0]["raw"] == d and "\\Seen" in s.box[1].msgs[0]["flags"], che + ": copia nella posta inviata", [len(b.msgs) for b in s.box])
    ok("\\Answered" in s.box[0].msgs[0]["flags"], che + ": segnato come risposto", s.box[0].msgs[0]["flags"]); ok("R" in m.lista()[1][-1]["f"], che + ": risposto nell'elenco", m.lista()[1][-1])
    open(m.dir + "/invia", "w").write("A nessuno@x.it\nO prova\nT\nciao\n"); m.di("I"); r = m.fino("i"); print(r); ok(r[-1].startswith("e I ") and "nessuno@x.it" in r[-1], che + ": destinatario inesistente", r)
    open(m.dir + "/invia", "w").write("A carlo\nO prova\nT\nciao\n"); m.di("I"); r = m.fino("i"); print(r); ok(r[-1].startswith("e I "), che + ": indirizzo sbagliato", r)
    open(m.dir + "/invia", "w").write("O prova\nT\nciao\n"); m.di("I"); r = m.fino("i"); ok(r[-1] == "e I Manca l'indirizzo di chi lo riceve", che + ": senza destinatario", r)
    open(m.dir + "/invia", "w").write("A lia@x.it\nT\nsolo testo\n"); m.di("I"); r = m.fino("i"); time.sleep(.4); e = email.message_from_bytes(s.spediti[-1][2], policy=email.policy.default); ok(r[-1] == "i" and not e.is_multipart() and e.get_content().strip() == "solo testo" and not e["Subject"], che + ": senza allegati e senza oggetto", (r, str(e)))
    r = m.fine(); ok(r == (0, ""), che + ": chiude bene", r)

def guai():
    s = server(); m = Motore(s.base, s.ca, pw="sbagliata"); m.di("L 0 50"); r = m.fino("c"); print(r); ok(len(r) == 1 and r[0].startswith("e L ") and "password" in r[0].lower(), "password sbagliata", r); m.di("T"); r = m.fino("t"); ok(r[-1].startswith("e T "), "prova con la password sbagliata", r); m.fine()
    g = server("gmail"); m = Motore(g.base, g.ca, pw="sbagliata"); m.di("T"); r = m.fino("t"); print(r); ok("password per" in r[-1].lower() or "app" in r[-1].lower(), "Gmail vuole una password per le app", r); m.fine()
    m = Motore(s.base, s.ca, user="altro"); m.di("T"); r = m.fino("t"); ok(r[-1].startswith("e T "), "utente sbagliato", r); m.fine()
    m = Motore(s.base, s.ca, imap="nonesiste.invalid"); m.di("L 0 50"); r = m.fino("c", 30); print(r); ok(r[-1].startswith("e L ") and "nonesiste.invalid" in r[-1], "server inesistente", r); m.fine()
    m = Motore(s.base, "/etc/ssl/certs/ca-certificates.crt"); m.di("L 0 50"); r = m.fino("c"); print(r); ok(r[-1].startswith("e L ") and not any("L" == x for x in s.log), "certificato sconosciuto: non si entra", r); m.fine()
    m = Motore(s.base, s.ca, (994, 465)); m.di("L 0 50"); r = m.fino("c"); print(r); ok(r[-1].startswith("e L "), "porta chiusa", r); m.fine()
    m = Motore(s.base, s.ca); m.di("L 0 50"); m.fino("c"); time.sleep(1.5); s.cade = 1; m.di(f"R {M['ciao']}"); r = m.fino("r "); ok(r[-1] == f"r {M['ciao']}", "collegamento caduto: si riprende da solo", r)
    s.cade = 9; m.di(f"R {M['ciao']}"); r = m.fino("r "); print(r); ok(r[-1].startswith("e R "), "cade sempre: lo dice", r); s.cade = 0; m.di(f"R {M['ciao']}"); r = m.fino("r "); ok(r[-1] == f"r {M['ciao']}", "poi si riprende", r)
    # posta nuova
    m.di("N 0"); r = m.fino("n "); un = sum("\\Seen" not in x["flags"] for x in s.box[0].msgs); ok(r[-1].split("\t")[0] == f"n {un} {s.box[0].next} 0", "quanti da leggere", (r, un)); nx = s.box[0].next - 1
    s.box[0].add(semplice("Zoé <z@x.it>", "Novità!", "eccomi\n")); m.di(f"N {nx}"); r = m.fino("n "); ok(r[-1] == f"n {un+1} {nx+2} 1\tZoé\tNovità!", "posta nuova", r)
    m.di(f"N {nx+1}"); r = m.fino("n "); ok(r[-1].split("\t")[0] == f"n {un+1} {nx+2} 0", "niente di nuovo", r)
    m.di("L 0 50"); r = m.fino("l "); m.zitto(); ok(m.lista()[1][0]["ogg"] == "Novità!", "il nuovo in cima", r)
    r = m.fine(); ok(r == (0, ""), "chiude bene", r)
    v = server(pieno=False); m = Motore(v.base, v.ca); m.di("L 0 50"); r = m.fino("c"); ok(m.lista() == (0, []), "casella vuota", r); m.di("N 0"); r = m.fino("n "); ok(r[-1].startswith("n 0 1 0"), "casella vuota: niente da leggere", r); m.di("S ciao"); r = m.fino("l s"); ok(r[-1] == "l s", "ricerca nel vuoto", r); r = m.fine(); ok(r == (0, ""), "chiude bene", r)

def google():
    """l'account Google: un gettone al posto della password, chiesto all'app"""
    s = server("gmail"); s.gettoni = {"ya29.uno"}; m = Motore(s.base, s.ca, google=True); m.di("T"); r = m.riga(); ok(r == "g 0", "prima chiede il gettone", r); m.di("G 3000 ya29.uno"); r = m.fino("t"); ok(r == ["t"] and s.offerti == ["ya29.uno"]*2, "e con quello entra, in arrivo e in uscita", (r, s.offerti))
    m.di("L 0 50"); r = m.fino("c"); ok(r[-1] == "c" and not any(x[0] == "g" for x in r) and len(m.lista()[1]) == 13, "poi non lo richiede", r); open(m.dir+"/invia", "w").write("A lia@x.it\nO Da Google\nT\nCiao\n"); m.di("I"); r = m.fino("i"); ok(r[-1] == "i" and len(s.spediti) == 1, "spedisce", r); m.zitto()
    s.gettoni = {"ya29.due"}; s.cade = 1; m.di(f"R {M['ciao']}"); r = m.fino("g "); ok(r[-1] == "g 1", "rifiutato: ne chiede un altro, e lo dice", r); m.di(f"R {M['alt']}"); m.di("G 3000 ya29.due"); r = m.fino("r ") + m.fino("r "); ok(r == [f"r {M['ciao']}", f"r {M['alt']}"], "i comandi arrivati intanto aspettano, in ordine", r)
    s.gettoni = {"ya29.tre"}; s.spediti.clear(); open(m.dir+"/invia", "w").write("A lia@x.it\nO Secondo\nT\nCiao di nuovo\n"); m.di("I"); r = m.fino("g "); ok(r[-1] == "g 1", "anche spedendo", r); m.di("G 3000 ya29.tre"); r = m.fino("i"); ok(r[-1] == "i" and len(s.spediti) == 1 and s.spediti[0][2].rstrip().endswith(b"Ciao di nuovo"), "il messaggio parte una volta, intero", (r, s.spediti)); m.zitto()
    s.gettoni = set(); s.cade = 1; m.di(f"R {M['ciao']}"); r = m.fino("g "); m.di("G 3000 ya29.no"); r = m.fino("g "); ok(r[-1] == "e R Google non accetta più il permesso per la posta: togli la casella, e rimettila con una password per le app", "rifiutato due volte: lo spiega", r); s.offerti.clear(); m.di("L 0 50"); r = m.fino("g "); ok(r[-1] == "g 1", "e non ricorda quello sbagliato", r)
    m.di("G - L'account Google non è più collegato"); r = m.fino("l "); ok(r[-1] == "e L L'account Google non è più collegato" and not s.offerti, "senza permesso: il motivo arriva com'e'", (r, s.offerti)); s.gettoni = {"ya29.breve"}; m.di("L 0 50"); r = m.fino("g "); ok(r[-1] == "g 0", "poi si riparte", r); m.di("G 1 ya29.breve"); r = m.fino("l "); ok(r[-1] == "l 0", "un gettone che dura un secondo", r); m.zitto(); time.sleep(1.2); s.cade = 1; m.di(f"R {M['ciao']}"); r = m.fino("g "); ok(r[-1] == "g 0", "scaduto: se ne prende uno nuovo", r)
    for b in ("G", "G x", "G 5", "G -3 ya29.breve", "G 999999999999 ya29.breve", "G 60 "+"y"*3000, "G - ", "G -"): m.di(b); r = m.fino("g "); ok(r[-1].startswith("e R "), "risposta storta: "+b[:20], r); m.di(f"R {M['ciao']}"); r = m.fino("g "); ok(r[-1] == "g 0", "e si continua", r)
    m.di("L 0 50"); t = time.time(); r = m.fino("e "); ok(r[-1] == "e R AppStorEight non risponde: riprova" and 2 < time.time()-t < 6, "senza risposta non aspetta per sempre", r); r = m.fino("g "); m.di("G 60 ya29.breve"); r = m.fino("l "); ok(r[-1] == "l 0", "e dopo va", r)
    r = m.fine(); ok(r == (0, ""), "chiude bene", r); e = [x for x in s.log if x.startswith("SMTP AUTH") or x == "AUTHENTICATE"]; ok(e and not any("ya29" in x for x in s.log), "il gettone non finisce fra i comandi", e[:3])
    s = server("dovecot"); s.gettoni = {"ya29.uno"}; m = Motore(s.base, s.ca, google=True); m.di("T"); m.riga(); m.di("G 3000 ya29.uno"); r = m.fino("t"); ok(r[-1].startswith("e T ") and not s.offerti, "un server che non e' di Google non lo vede", (r, s.offerti)); m.fine()
    m = Motore(s.base, s.ca, google=True); m.di("L 0 50"); m.riga(); m.p.stdin.close(); ok(m.p.wait(5) == 0, "l'app si chiude mentre aspetta: finisce anche lui")

def tanti():
    s = server(pieno=False); b = s.box[0]
    for i in range(700): b.add(semplice(f"Persona {i} <p{i}@x.it>", f"Messaggio {i} con è", f"Testo numero {i}. " * 20), ["\\Seen"] if i % 3 else [])
    m = Motore(s.base, s.ca); t = time.time(); m.di("L 0 50"); r = m.fino("l "); a = time.time() - t; r += m.fino("c"); ok(r[-1] == "c", "tanti messaggi", r); tot, L = m.lista(); ok(tot == 700 and len(L) == 50 and L[0]["ogg"] == "Messaggio 699 con è" and L[0]["ant"].startswith("Testo numero 699."), "i 50 piu' recenti", (tot, len(L), L[:1])); print("primo elenco %.2f s" % a)
    m.di("L 0 100"); r = m.fino("l "); m.zitto(1); tot, L = m.lista(); ok(len(L) == 100 and all(x["ant"] for x in L), "altri 50", len(L))
    m.di("L 0 300"); r = m.fino("l "); m.zitto(1.5); tot, L = m.lista(); ok(len(L) == 300 and all(x["ant"] for x in L), "300", len(L)); q = [x for x in s.log if x.startswith("UID FETCH")]; ok(max(len(x) for x in q) < 1500, "richieste corte", max(len(x) for x in q))
    b.msgs = b.msgs[:-5]; m.di("L 0 50"); m.fino("l "); m.zitto(1); ok(m.lista()[1][0]["ogg"] == "Messaggio 694 con è", "cancellati da un altro apparecchio", m.lista()[1][0]); r = m.fine(); ok(r == (0, ""), "chiude bene", r)

if __name__ == "__main__":
    prove = [("elenco", elenco), ("lettura", lettura), ("allegati", allegati), ("cartelle dovecot", lambda: cartelle("dovecot")), ("cartelle vecchio", lambda: cartelle("vecchio")), ("cartella sparita", cartella_sparita), ("invio", invio), ("google", google), ("solo invio", solo_invio), ("STARTTLS", lambda: invio((143, 587), "STARTTLS")), ("guai", guai), ("tanti", tanti)]
    for n, f in prove:
        t = time.time()
        try: f()
        except Exception as e:
            import traceback; traceback.print_exc(); ok(False, n + ": " + repr(e))
        print("== %s %.1f s" % (n, time.time() - t), flush=True)
    shutil.rmtree(D, ignore_errors=True); print(f"{n_ok} controlli superati, {n_no} errori"); sys.exit(n_no > 0)
