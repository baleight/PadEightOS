#!/usr/bin/env python3
"""Prova l'account Google dentro le app: Agenda, Contatti e YouTube coi dati dell'account accanto ai propri, e che scollegando sparisca tutto.
Tutto finto e tutto insieme: Google (google_finto.py) e YouTube (yt_finto.py); veri il motore
(browser/google.h), il sistema e le app. La Posta con l'account Google la prova test_posta_google.py. Stessi strumenti e argomenti di test_ipadui.py."""
import os
_g = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "test_google.py"), encoding="utf-8").read()
exec(compile(_g[_g.index("import os, stat"):_g.rindex("gira(-16000, 0); p = subprocess.Popen")], "test_google.py", "exec"))
import random
YTD = DOC+"/YouTube"; open(RUN+"/ns/yt", "w").write(f"#!{sys.executable} -IS\n"+open(QUI+"/yt_finto.py", encoding="utf-8").read()); os.chmod(RUN+"/ns/yt", 0o755); wr(RUN+"/ns/yt.modo", "")
B = lambda n: NB["B_"+n]; ROW = NB["B_ROW"]; ACG = NB["B_APP"]+760; TAB, CHIP, CARD = NB["B_APP"]+500, NB["B_APP"]+516, NB["B_APP"]+532; IT["@"] = (10+7*67//8-3, 422+2*58+26)
def app_(n): tap(*HOME); time.sleep(.3); tap(*bt(n)); time.sleep(.6)
def spento(n): b = next((b for b in pulsanti() if b[0] == B(n)), None); return b is None or "norm acc red key mod on tile row sw off out txt ico find chip chon fab dis".split()[b[1]] in ("dis", "off")
def righe_(): return [b for b in pulsanti() if ROW <= b[0] < ROW+900]
def collega(cose_="posta,agenda,contatti,youtube", chi=None): wr(RUN+"/google.nuovo~", si(g.rinnovo(), cose_, chi)[3:]+"\n"); os.replace(RUN+"/google.nuovo~", RUN+"/google.nuovo"); return wait(lambda: not os.path.exists(RUN+"/google.nuovo"), 5)
def scollega(): pagina(); tap(*bi(VIA)); wait(dialogo); time.sleep(.2); tap(*bt("Scollega", -1)); return wait(lambda: not os.path.exists(DIR), 6)
def giorno(y=0): return [b for b in pulsanti() if ROW+100 <= b[0] < ROW+200]
wr(RUN+"/versione", "1.3\n"); os.makedirs(DOC, exist_ok=True); og = DT.date.today(); dom = (og+DT.timedelta(1)).isoformat()
open(DOC+"/agenda.txt", "w").write(f"{og.isoformat()} 08:15 Mio di oggi\n{dom} 08:30 Mio di domani\n{dom} 23:50 Ultimo\n"); MIA = rd(DOC+"/agenda.txt")
open(DOC+"/contatti.vcf", "w", newline="").write("BEGIN:VCARD\r\nVERSION:3.0\r\nN:Bianchi;Anna;;;\r\nFN:Anna Bianchi\r\nTEL;TYPE=CELL:+39 333 1234567\r\nEMAIL:ANNA@example.org\r\nEMAIL:a.bianchi@example.com\r\nEND:VCARD\r\nBEGIN:VCARD\r\nVERSION:3.0\r\nN:Zeta;Lia;;;\r\nFN:Lia Zeta\r\nEMAIL:lia@x.it\r\nEND:VCARD\r\n")
gira(-16000, 0); p = subprocess.Popen([EXE], stdout=subprocess.DEVNULL, env={})
def alive(): return p.poll() is None
try:
    # ---- con la Posta 2, che era Geary sul PC, la sua voce non c'e'; con quella dell'iPad si'
    time.sleep(1.5); check("collegato", collega() and wait(lambda: all(os.path.exists(DIR+"/"+x) for x in ("agenda.txt", "contatti.vcf", "iscrizioni.txt")), 9), os.path.exists(DIR) and os.listdir(DIR)); check("la pagina si apre", pagina()); v = [b[0] for b in pulsanti() if COSA <= b[0] < COSA+4]; check("le voci sono quattro", len(v) == 4, v); y = bi(COSA)[1]; wr(RUN+"/ns/posta.nv", ""); pagina(); v = [b[0] for b in pulsanti() if COSA <= b[0] < COSA+4]; check("con la Posta 2 tre", v == [COSA+1, COSA+2, COSA+3] and bi(COSA+1)[1] == y, v); time.sleep(.3); shot("a00-senza-posta"); os.remove(RUN+"/ns/posta.nv")
    # ---- Contatti: i nostri e i suoi
    app_("Contatti"); r = righe_(); check("quattro: i due nostri, e i suoi senza il doppione", wait(lambda: len(righe_()) == 4, 4), r); time.sleep(.3); tap(*bi(ROW)); time.sleep(.3); shot("a10-contatti"); check("Anna, che c'e' in tutti e due, e' la nostra", not spento("COEDIT") and not spento("CODEL")); g_ = [i for i in range(4) if (tap(*bi(ROW+i)), time.sleep(.25), spento("COEDIT"))[2]]; check("quelli di Google non si cambiano", len(g_) == 2, g_); tap(*bi(ROW+g_[0])); time.sleep(.3); shot("a11-contatto-google")
    v = rd(DOC+"/contatti.vcf"); tap(*bi(B("CODEL"))); time.sleep(.3); check("ne' si tolgono", not dialogo()); tap(*bi(B("CONEW"))); time.sleep(.4); scrivi("ugo"); tap(*bi(B("COSAVE"))); time.sleep(.5); v2 = open(DOC+"/contatti.vcf", encoding="utf-8").read(); check("salvandone uno nostro, quelli di Google non finiscono nei Documenti", v2.count("BEGIN:VCARD") == 3 and "Perö" not in v2 and "Però" not in v2 and "solo.posta" not in v2, v2); check("e adesso sono cinque", wait(lambda: len(righe_()) == 5), len(righe_()))
    g.persone.append({"names": [{"displayName": "Carla Ultima"}], "emailAddresses": [{"value": "carla@x.it"}]}); pagina(); tap(*bi(ORA)); wait(lambda: "Carla Ultima" in (rd(DIR+"/contatti.vcf") or ""), 6); app_("Contatti"); check("uno nuovo compare da solo", wait(lambda: len(righe_()) == 6, 4), len(righe_()))
    # ---- Agenda
    app_("Agenda"); check("oggi: il nostro e il suo, per ora", wait(lambda: len(giorno()) == 2, 4), giorno()); shot("a20-agenda"); tap(*bi(ROW+101)); time.sleep(.3); shot("a21-uno-di-google"); check("il suo non si elimina", spento("ADEL")); tap(*bi(ROW+100)); time.sleep(.2); check("il nostro si'", not spento("ADEL")); k = next(b[0] for b in pulsanti() if ROW <= b[0] < ROW+42 and b[2]+b[4]//2 == bi(ROW+og.day-1+(og.replace(day=1).weekday()))[0]) if 0 else ROW+og.replace(day=1).weekday()+og.day
    if k < ROW+42: tap(*bi(k)); time.sleep(.3); check("domani: tre, con quello di Google in mezzo", len(giorno()) == 3, giorno()); shot("a22-domani"); tap(*bi(ROW+101)); time.sleep(.3); shot("a23-domani-google"); check("quello in mezzo e' il suo", spento("ADEL"))
    check("nei Documenti niente", rd(DOC+"/agenda.txt") == MIA); fr = g.impegni[g.chi]; fr += [{"id": f"z{i}", "status": "confirmed", "summary": f"Impegno {i}", "start": {"dateTime": f"{og.isoformat()}T{10+i % 12}:{i:02d}:00+01:00"}, "end": {"dateTime": f"{og.isoformat()}T{10+i % 12}:{i+5:02d}:00+01:00"}} for i in range(30)]; m_ = os.path.getmtime(DIR+"/agenda.txt"); pagina(); tap(*bi(ORA)); wait(lambda: "Impegno 29" in (rd(DIR+"/agenda.txt") or ""), 6)
    app_("Agenda"); time.sleep(.5); n = len(giorno()); shot("a24-tanti"); b = giorno()[-1]; check("un giorno pieno: si vedono quelli che ci stanno", 5 <= n <= 12 and b[3]+b[5] <= 712, giorno()); x, y = b[2]+100, b[3]; drag((x, y-20), (x, y-320)); quieto(); check("e gli altri scorrendo", giorno()[0][0] > ROW+100, giorno()[:2]); shot("a25-scorso")
    # ---- Cerca e la Home
    tap(*HOME); time.sleep(.5); shot("a26-home"); tap(*bt("Cerca")); time.sleep(.4); scrivi("impegno 29"); time.sleep(.6); shot("a27-cerca"); r = [b for b in pulsanti() if ROW <= b[0] < ROW+900]; check("Cerca lo trova", len(r) >= 1, r); tap(r[0][2]+100, r[0][3]+r[0][5]//2); time.sleep(.6); check("e lo apre nel suo giorno, scelto e in vista", scr_n() == SCHERMI.index("AGENDA") and spento("ADEL"), schermo()); shot("a28-da-cerca")
    # ---- YouTube
    app_("YouTube"); tap(*bi(TAB+1)); time.sleep(.5); tap(*bi(CHIP+1)); check("YouTube: le settanta iscrizioni", wait(lambda: ce("Canali: 70"), 4), [b[6] for b in pulsanti()]); time.sleep(.4); shot("a30-youtube")
    # ---- un altro account
    check("nella cartella del programma che parla con Google non resta niente", os.listdir(RUN+"/gapi") == [], os.listdir(RUN+"/gapi"))
    collega("posta,agenda", "altro@example.org"); wait(lambda: "altro@" in (rd(DIR+"/chi") or ""), 5)
    check("e quello che non e' piu' spuntato non c'e' piu'", not os.path.exists(DIR+"/contatti.vcf") and not os.path.exists(DIR+"/iscrizioni.txt"), os.listdir(DIR)); app_("Contatti"); check("in Contatti restano i nostri", wait(lambda: len(righe_()) == 3, 4), len(righe_()))
    # ---- scollegare
    collega("posta,agenda"); time.sleep(1.5)
    app_("Agenda"); check("prima di scollegare: tanti", len(giorno()) > 2, len(giorno())); check("scollegato", scollega()); check("ne' di quello che era arrivato da Google", os.listdir(RUN+"/gapi") == [], os.listdir(RUN+"/gapi")); app_("Agenda"); check("in Agenda resta il nostro", wait(lambda: len(giorno()) == 1, 4), giorno()); shot("a50-scollegato"); check("coi Documenti com'erano", rd(DOC+"/agenda.txt") == MIA); app_("YouTube"); time.sleep(.4); check("e in YouTube nessun canale", not ce("Canali: 70"))
    check("nessun guaio", alive() and not guai(), guai())
finally:
    p.kill(); p.wait(); g.shutdown(); os.system("pkill -f 'ns/yt servizi[o]'")
print("ERRORI:", bad); sys.exit(bad != 0)
