#!/usr/bin/env python3
"""Prova l'app Contatti: scheda nuova, modifica, ricerca, importazione di un .vcf del telefono, compleanni in Agenda e nella Home, tocchi sulla
scheda, Cerca. Stessi strumenti e argomenti di test_ipadui.py."""
import os
_s = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "test_ipadui.py"), encoding="utf-8").read()
exec(compile(_s[:_s.index("p = subprocess.Popen([EXE]")], "test_ipadui.py", "exec"))
CONTATTI, AGENDA = CA["contatti"], CA["agenda"]; IT["@"] = (10+7*67//8-3, 422+2*58+26); IT["bs"] = (10+56*67//4-3, 422+26)
NUOVO, MODIF, ELIM, SALVA, SI = (352, 740), (480, 740), (608, 740), (377, 740), (642, 470)
campo = lambda i: (12+506*(i//5)+480, 36+14+i % 5*52+22); riga = lambda i: (200, 98+50*i+25); voce = lambda i: (700, 156+56*i+27)
VCF = DOC+"/contatti.vcf"; oggi = time.gmtime()          # come wall() in ipadui.c, che nelle prove legge l'ora UTC
def vcf(): return (open(VCF, encoding="utf-8", newline="").read() if os.path.exists(VCF) else "").replace("\r\n", "\n")
def togli(n): [tap(*IT["bs"], .02, .03) for _ in range(n)]
def schede(): return [x for x in vcf().split("BEGIN:VCARD\n") if x]
def nomi(): return [re.search(r"^FN:(.*)$", x, re.M)[1] for x in schede()]
os.makedirs(DOC, exist_ok=True); open(RUN+"/parole.txt", "w").write("acasa\nadue\nauno\n")
# come lo esportano iPhone e Android: gruppi, righe piegate, quoted-printable, foto, proprieta' sconosciute
FOTO_B64 = "\r\n ".join(["PHOTO;ENCODING=b;TYPE=JPEG:/9j/4AAQSkZJRg"] + ["A"*70]*40)
TEL = f"""BEGIN:VCARD\r
VERSION:3.0\r
PRODID:-//Apple Inc.//iPhone OS 17.0//EN\r
N:Verdi;Giuseppe;;;\r
FN:Giuseppe Verdi\r
ORG:Teatro alla Scala;\r
item1.EMAIL;type=INTERNET;type=pref:g.verdi@scala.it\r
item1.X-ABLabel:_$!<Work>!$_\r
TEL;type=CELL;type=VOICE;type=pref:+39 333 123 4567\r
TEL;type=WORK:02 88791\r
ADR;type=HOME;type=pref:;;Via Filodrammatici 2;Milano;MI;20121;Italia\r
BDAY:1813-{oggi.tm_mon:02d}-{oggi.tm_mday:02d}\r
X-SOCIALPROFILE;type=twitter:http://twitter.com/verdi\r
NOTE:Riga uno\\nriga due\\, con una nota piuttosto lunga che il telefono pi\r
 ega in due righe\r
{FOTO_B64}\r
END:VCARD\r
BEGIN:VCARD\r
VERSION:2.1\r
N;CHARSET=UTF-8;ENCODING=QUOTED-PRINTABLE:Per=C3=B2;Niccol=C3=B2;;;\r
FN;CHARSET=UTF-8;ENCODING=QUOTED-PRINTABLE:Niccol=C3=B2 Per=C3=B2\r
TEL;CELL:3401112223\r
END:VCARD\r
BEGIN:VCARD\r
VERSION:3.0\r
FN:Anna Rossi\r
N:Rossi;Anna;;;\r
TEL;TYPE=HOME:059 123456\r
BDAY:--0101\r
END:VCARD\r
"""
p = subprocess.Popen([EXE], stdout=subprocess.DEVNULL, env={})
def alive(): return p.poll() is None
try:
    time.sleep(.8); shot("k00-home"); home = fb(); tap(*CONTATTI); time.sleep(.3); shot("k01-vuoto"); vuoto = fb(); check("senza contatti nessun file", not os.path.exists(VCF))
    # ---- scheda nuova
    tap(*NUOVO); time.sleep(.3); shot("k02-nuovo"); scrivi("anna maria\nrossi\n\n3331234567\n"); tap(*campo(5)); scrivi("anna@x.it"); tap(*campo(8)); scrivi("31/2/1980"); shot("k03-campi"); tap(*SALVA); time.sleep(.3); shot("k04-data"); check("una data che non esiste non si salva", not os.path.exists(VCF))
    togli(9); scrivi("23-12-80"); tap(*campo(7)); scrivi("via roma 1, 50122 firenze"); shot("k05-tutti"); tap(*SALVA); time.sleep(.4); shot("k06-scheda")
    v = vcf(); check("salvato in vCard", v == "BEGIN:VCARD\nVERSION:3.0\nFN:Anna Maria Rossi\nN:Rossi;Anna Maria;;;\nTEL;TYPE=CELL:3331234567\nEMAIL:anna@x.it\nADR:;;Via Roma 1\\, 50122 Firenze;;;;\nBDAY:1980-12-23\nEND:VCARD\n", v)
    # ---- importare la rubrica del telefono, da File
    open(DOC+"/rubrica.vcf", "w", encoding="utf-8", newline="").write(TEL); tap(*HOME); tap(*FILE); time.sleep(.4); tap(400, 170); time.sleep(.2); shot("k07-file"); tap(950, 740); time.sleep(.6); shot("k08-importati")
    check("quattro contatti in ordine di cognome o nome", nomi() == ["Anna Maria Rossi", "Anna Rossi", "Giuseppe Verdi", "Niccolò Però"], nomi())
    g = next((x for x in schede() if "Verdi" in x), ""); check("i dati del telefono", all(x in g for x in ("EMAIL:g.verdi@scala.it\n", "TEL;TYPE=CELL:+39 333 123 4567\n", "TEL;TYPE=WORK:02 88791\n", "ADR;TYPE=HOME:;;Via Filodrammatici 2;Milano;MI;20121;Italia\n", "X-SOCIALPROFILE;TYPE=TWITTER:http://twitter.com/verdi\n", "che il telefono piega in due righe\n")), g)
    check("senza foto", "PHOTO" not in vcf() and len(vcf()) < 2000, len(vcf()))
    tap(*HOME); tap(*FILE); time.sleep(.4); tap(400, 170); tap(950, 740); time.sleep(.5); shot("k09-di-nuovo"); check("importando due volte non si raddoppiano", len(schede()) == 4, nomi())
    # ---- scheda e tocchi
    tap(*riga(2)); time.sleep(.3); shot("k10-verdi"); tap(*voce(0)); time.sleep(.3); shot("k11-copiato"); tap(*HOME); nota_nuova(); time.sleep(.3); shot("k11b-incolla"); tap(80, 393); time.sleep(2); check("il numero toccato si copia", (rd(DOC+"/nota-1.txt") or "") == "+39 333 123 4567", rd(DOC+"/nota-1.txt")); tap(*HOME); tap(*CONTATTI); time.sleep(.3)
    tap(*riga(2)); time.sleep(.2); tap(*voce(2)); time.sleep(.4); shot("k12-email"); check("senza account Scrivi porta all'account", not os.path.exists(DOC+"/.bozza.dat")); tap(*HOME); tap(*CONTATTI); time.sleep(.3)
    # ---- modificare: cio' che l'app non conosce resta
    tap(*riga(2)); tap(*MODIF); time.sleep(.3); shot("k13-modifica"); tap(*campo(3)); togli(20); scrivi("333 999"); tap(*campo(4)); shot("k14-scritto"); tap(*SALVA); time.sleep(.4); shot("k15-salvato")
    n = next((x for x in schede() if "Verdi" in x), ""); check("cambia solo il numero", n == g.replace("+39 333 123 4567", "333 999"), (g, n))
    # ---- ricerca
    tap(200, 68); time.sleep(.2); scrivi("scala"); time.sleep(.3); shot("k16-cerca"); a = fb(); scrivi("\n"); time.sleep(.3); shot("k17-trovato"); tap(*BACK); time.sleep(.3); shot("k18-tutti")
    tap(200, 68); scrivi("pero"); time.sleep(.2); shot("k19-accento"); tap(*riga(0)); time.sleep(.3); shot("k20-pero"); tap(*BACK); time.sleep(.2)
    # ---- compleanni
    tap(*HOME); time.sleep(.3); shot("k21-home"); check("il compleanno di oggi nella Home", region(fb(), 200, 80, 624, 28) != region(home, 200, 80, 624, 28)); tap(*AGENDA); time.sleep(.3); shot("k22-agenda"); a = region(fb(), 0, 36, 1024, 600); tap(850, 127); time.sleep(.3); shot("k23-dal-compleanno"); check("dal compleanno si apre la scheda", region(fb(), 0, 36, 1024, 600) != a)
    tap(*HOME); tap(*bi("B_FIND")); time.sleep(.3); scrivi("verdi"); time.sleep(.6); shot("k24-cerca"); check("Cerca trova il contatto", schermo() == "FIND" and len(righe()) >= 1, righe()); tap(*riga_n(0)); time.sleep(.4); shot("k25-da-cerca"); check("e ne apre la scheda", schermo() != "FIND" and ce("Modifica")); tap(*BACK); time.sleep(.3); shot("k26-indietro"); check("Indietro torna ai risultati", schermo() == "FIND")
    # ---- eliminare
    tap(*HOME); tap(*CONTATTI); time.sleep(.3); tap(*riga(0)); tap(*ELIM); time.sleep(.3); shot("k27-elimina"); tap(*SI); time.sleep(.4); check("eliminato", nomi() == ["Anna Rossi", "Giuseppe Verdi", "Niccolò Però"], nomi()); shot("k28-tolto")
    check("ancora viva", alive())
finally:
    p.kill(); p.wait(); subprocess.run(["pkill", "-f", RUN+"/ns/"])
print("ERRORI:", bad); sys.exit(bad != 0)
