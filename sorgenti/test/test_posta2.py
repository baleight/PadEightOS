#!/usr/bin/env python3
"""Seconda prova dell'app Posta: allegati di vari tipi, rispondi a tutti, salva nei Libri, indirizzi nel testo, invio da Foto, bozze gia' cominciate."""
import os
QUI = os.path.dirname(os.path.abspath(__file__))
_t = open(QUI+"/test_posta.py", encoding="utf-8").read()
exec(compile(_t[:_t.index("\np = subprocess.Popen([EXE]")], "test_posta.py", "exec"))
open(RUN+"/posta.conf", "w").write(f"nome=Mario Rossi\nindirizzo=prova@localhost\npassword=segreta\nutente=prova@posta.prova\nimap=localhost:{BASE+993}\nsmtp=localhost:{BASE+465}\n")
subprocess.run(["magick", "-size", "640x480", "xc:#2040c0", RUN+"/blu.jpg"], check=True); subprocess.run(["magick", "-size", "640x480", "xc:#c04020", DOC+"/foto-01.jpg"], check=True)
VCF = "BEGIN:VCARD\r\nVERSION:3.0\r\nN:Neri;Ugo;;;\r\nFN:Ugo Neri\r\nTEL;TYPE=CELL:3331234567\r\nEMAIL:ugo@x.it\r\nEND:VCARD\r\n"
m = MIMEMultipart("mixed"); m["From"] = "Ugo Neri <ugo@x.it>"; m["To"] = "prova@localhost"; m["Subject"] = "Allegati vari"
m.attach(MIMEText("Guarda https://www.esempio.it/pagina?a=1 e scrivi a lia@x.it quando puoi.\n", "plain", "utf-8"))
for nome, dati_, tipo in (("foto.jpg", open(RUN+"/blu.jpg", "rb").read(), "jpeg"), ("ugo.vcf", VCF.encode(), "vcard"), ("pagina.html", b"<h1>Pagina allegata</h1>", "html"), ("dati.bin", b"\0\1\2", "octet-stream")):
    a = MIMEApplication(dati_, tipo); a.add_header("Content-Disposition", "attachment", filename=nome); m.attach(a)
M["vari"] = s.box[0].add(m.as_bytes(), [], "26-Dec-2026 09:00:00 +0100")
M["tutti"] = s.box[0].add(b"From: \"Rossi, Carlo\" <carlo@x.it>\nTo: prova@localhost, \"Verdi, Lia\" <lia@x.it>\nCc: Capo <capo@x.it>, prova@localhost\nSubject: Cena\nMessage-ID: <cena@x.it>\nMIME-Version: 1.0\nContent-Type: text/plain; charset=utf-8\n\nChi viene?\n", [], "26-Dec-2026 09:30:00 +0100")
WEBLOG = RUN+"/posta2.web"
p = subprocess.Popen([EXE], stdout=subprocess.DEVNULL, env={})
def alive(): return p.poll() is None
try:
    time.sleep(.8); tap(*POSTA); check("l'account c'e' gia': arriva l'elenco", wait(lambda: len(lista()) == 15, 10), len(lista())); time.sleep(.8); shot("q01-elenco")
    # ---- rispondi a tutti: chi scrive e gli altri, senza se stessi
    tap(*riga(M["tutti"])); time.sleep(.7); shot("q02-cena"); tap(*ALTRO); time.sleep(.3); tap(*A_TUTTI); time.sleep(.5); shot("q03-a-tutti"); tap(*HOME); time.sleep(.3)
    check("a tutti: chi scrive, gli altri, chi era in copia", "A Rossi Carlo <carlo@x.it>\n" in dati() and "C Verdi Lia <lia@x.it>, Capo <capo@x.it>\n" in dati() and "prova@" not in dati(), dati())
    tap(*POSTA); time.sleep(.6); tap(*SCRIVI); time.sleep(.4); tap(*TASTI); time.sleep(.2); n = len(s.spediti); tap(*SPED); check("spedita a tutti", wait(lambda: len(s.spediti) == n+1, 8)); check("tre destinatari", sorted(s.spediti[-1][1]) == ["capo@x.it", "carlo@x.it", "lia@x.it"], s.spediti[-1][:2]); time.sleep(.6)
    # ---- la bozza cominciata: rispondendo ad altro si chiede
    tap(*SCRIVI); time.sleep(.3); scrivi("lia@x.it\nprima\nuno"); tap(*TASTI); tap(*BACK); time.sleep(.5); tap(*riga(M["tutti"])); time.sleep(.6); tap(*RISP); time.sleep(.3); shot("q04-c-e-gia"); tap(*NO); time.sleep(.3); check("no: la bozza di prima resta", "O prima\n" in dati().lower().replace("o prima", "O prima"), dati()); shot("q05-no")
    tap(*HOME); tap(*POSTA); time.sleep(.8); tap(*SCRIVI); time.sleep(.3); tap(*TASTI); tap(*BUTTA); time.sleep(.2); tap(*SI); time.sleep(.4); check("e si puo' buttare", not os.path.exists(DOC+"/.bozza.dat"))
    # ---- salva nei Libri
    tap(*HOME); tap(*POSTA); time.sleep(.8); tap(*riga(M["tutti"])); time.sleep(.6); tap(*ALTRO); time.sleep(.2); tap(*LIBRO); time.sleep(.4); shot("q06-libro"); L_ = os.listdir(DOC+"/Libri") if os.path.isdir(DOC+"/Libri") else []; check("il messaggio nei Libri", any("Cena" in x for x in L_), L_)
    # ---- gli allegati
    tap(*BACK); time.sleep(.5); tap(*riga(M["vari"])); time.sleep(.8); shot("q07-vari"); v = fb()
    X = [80, 235, 400, 570]
    tap(X[0], 682); time.sleep(.4); shot("q08-allegato"); tap(*APRI); check("una foto si apre in Foto", wait(lambda: abs((pix(512, 300) & 255)-0xc0) < 24 and pix(512, 300) >> 16 < 0x40, 6), hex(pix(512, 300))); shot("q09-foto"); tap(*BACK); time.sleep(.6); check("e Indietro torna al messaggio", region(fb(), 0, 100, 1024, 500) == region(v, 0, 100, 1024, 500)); shot("q10-tornato")
    tap(X[1], 682); time.sleep(.4); tap(*APRI); check("un contatto va nei Contatti", wait(lambda: "Ugo Neri" in (rd(DOC+"/contatti.vcf") or ""), 6), rd(DOC+"/contatti.vcf")); time.sleep(.4); shot("q11-contatto"); tap(*HOME); tap(*POSTA); time.sleep(.8); tap(*riga(M["vari"])); time.sleep(.7)
    tap(X[2], 682); time.sleep(.4); tap(*APRI); time.sleep(1.5); shot("q12-pagina"); w1 = fb(); check("una pagina si apre in Internet", region(w1, 0, 100, 1024, 500) != region(v, 0, 100, 1024, 500)); tap(*BACK); time.sleep(.8); shot("q13-indietro"); check("da li' si torna al messaggio", region(fb(), 0, 100, 1024, 500) == region(v, 0, 100, 1024, 500))
    tap(X[3], 682); time.sleep(.4); shot("q14-strano"); tap(*APRI); time.sleep(1); shot("q15-strano"); check("un file sconosciuto non blocca", alive())
    tap(*HOME); tap(*POSTA); time.sleep(.8); tap(*riga(M["vari"])); time.sleep(.7); tap(X[3], 682); time.sleep(.4); tap(*SALVA); check("ma si salva", wait(lambda: os.path.exists(DOC+"/dati.bin"), 6) and open(DOC+"/dati.bin", "rb").read() == b"\0\1\2", os.listdir(DOC)); time.sleep(.4)
    # ---- gli indirizzi nel testo
    shot("q16-indirizzi"); tap(380, 290); time.sleep(1); shot("q16b-sito"); w_ = (rd(RUN+"/web.arg") or "")+(rd(RUN+"/web.cmd") or ""); check("un indirizzo di Internet si apre", "https://www.esempio.it/pagina?a=1" in w_, w_[-300:]); tap(*BACK); time.sleep(.8); check("e si torna al messaggio", region(fb(), 0, 100, 1024, 500) == region(v, 0, 100, 1024, 500))
    tap(712, 290); time.sleep(.5); shot("q16c-scrivi"); tap(*HOME); time.sleep(.2); check("un indirizzo di posta comincia un messaggio", "A lia@x.it" in dati(), dati()); tap(*POSTA); time.sleep(.5); tap(*SCRIVI); time.sleep(.3); tap(*TASTI); tap(*BUTTA); time.sleep(.2); tap(*SI); time.sleep(.4)
    # ---- da Foto
    tap(*HOME); tap(*CA["foto"]); time.sleep(1); tap(137, 154); time.sleep(.8); shot("q17-foto"); tap(580, 740); time.sleep(.6); shot("q18-invia"); tap(*HOME); time.sleep(.2); check("la foto e' allegata a un messaggio nuovo", "L "+DOC+"/foto-01.jpg\n" in dati(), dati())
    tap(*POSTA); time.sleep(.6); tap(*SCRIVI); time.sleep(.3); scrivi("ugo@x.it\nuna foto\nciao"); n = len(s.spediti); tap(*TASTI); tap(*SPED); check("spedita", wait(lambda: len(s.spediti) == n+1, 10)); a = [x for x in spedito().walk() if x.get_filename()]; check("l'immagine e' quella", len(a) == 1 and a[0].get_filename() == "foto-01.jpg" and a[0].get_content_type() == "image/jpeg" and a[0].get_payload(decode=True) == open(DOC+"/foto-01.jpg", "rb").read(), [(x.get_filename(), x.get_content_type()) for x in a])
    time.sleep(.5); check("ancora viva", alive())
finally:
    p.kill(); p.wait(); subprocess.run(["pkill", "-f", RUN+"/"])
print("ERRORI:", bad); sys.exit(bad != 0)
