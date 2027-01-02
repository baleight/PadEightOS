#!/usr/bin/env python3
"""Prova la Posta con l'account Google gia' collegato, senza password: il permesso lo mette la prova (google.nuovo), perche' da questo iPad non si collega piu'. Gmail e'
posta_finta.py, che accetta solo i gettoni di google_finto.py; veri i motori (browser/google.h, app/posta/motore.c), il sistema e l'app. Stessi argomenti di test_ipadui.py."""
import os
_p = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "test_google_app.py"), encoding="utf-8").read()
exec(compile(_p[_p.index("import os\n"):_p.rindex("gira(-16000, 0); p = subprocess.Popen")], "test_google_app.py", "exec"))
import posta_finta, random; _r = open(QUI+"/test_posta_rete.py", encoding="utf-8").read()
exec(compile("\n".join(l for l in _r[:_r.index("sys.path.insert")].split("\n") if l.startswith(("import", "from"))), "r", "exec")); exec(compile(_r[_r.index("def semplice("):_r.index("BASE = 20000")], "test_posta_rete.py", "exec"))
PD = RUN+"/tlsp"; os.makedirs(PD); PP = PD+"/posta"; open(PD+"/p.c", "w").write('#define _GNU_SOURCE\n#include "app/posta/motore.c"\nint main(int c, char **v) { return motore(c - 1, v + 1); }\n')
subprocess.run(["gcc", "-g", "-O1", "-w", "-fsanitize=address,undefined", "-I", RAD, "-I", QUI+"/../browser", "-o", PP, PD+"/p.c", "-lcurl"], check=True)
class Validi:                                   # i gettoni che Gmail accetta: quelli dati da Google per la posta, e non scaduti
    def __contains__(s, t): return g.valido(t, G.GMA) == 200
BASE = 20000+os.getpid() % 38*1000; s = posta_finta.Server(PD, user=g.chi, stile="gmail"); s.gettoni = Validi(); messaggi(s); s.avvia(BASE)
f = open(RUN+"/ns/nsfb", encoding="utf-8").read(); a = 'if sys.argv[1:3] == ["--app", "meteo"]:'; assert f.count(a) == 1
f = f.replace(a, f'''if sys.argv[1:3] == ["--app", "posta"]:
    open("{RUN}/posta.arg", "a").write("|".join(sys.argv[3:])+"\\n"); os.environ.update(METEO_CA="{s.ca}", ASAN_OPTIONS="detect_leaks=0:log_path={RUN}/asan"); c = "{RUN}/posta/conf"; t = open(c, encoding="utf-8").read()
    t = t.replace("imap.gmail.com", "localhost:{BASE+993}").replace("smtp.gmail.com", "localhost:{BASE+465}"); open(c, "w", encoding="utf-8").write(t); os.execv("{PP}", ["{PP}"]+sys.argv[3:])
'''+a); open(RUN+"/ns/nsfb", "w", encoding="utf-8").write(f)
def lista(n="lista0"): return [x.split("\t") for x in (rd(RUN+"/posta/"+n) or "").split("\n")[1:] if x]
def motore_posta():                             # il programma della Posta e' acceso
    return any(os.path.realpath(f"/proc/{x}/exe") == PP for x in os.listdir("/proc") if x.isdigit())
def campi_(): return sum(NB["B_FM"] <= b[0] < NB["B_FM"]+12 for b in pulsanti())
gira(-16000, 0); p = subprocess.Popen([EXE], stdout=subprocess.DEVNULL, env={})
def alive(): return p.poll() is None
try:
    # ---- senza account Google non se ne parla
    time.sleep(1.5); app_("Posta"); check("senza account Google: solo i campi", wait(lambda: ce("Prova e salva")) and campi_() == 6 and not ce_n(ACG), [b[6] for b in pulsanti()]); time.sleep(.3); shot("a01-posta-senza")
    check("collegato", collega() and wait(lambda: os.path.exists(DIR+"/contatti.vcf"), 9), os.path.exists(DIR) and os.listdir(DIR))
    # ---- con l'account: un tocco, nessuna password
    app_("Posta"); check("propone la casella dell'account", wait(lambda: ce("Usa questo"))); time.sleep(.2); shot("a03-usa-questo"); tap(*bi(ACG)); check("un tocco: l'elenco arriva", wait(lambda: len(lista()) == 13, 12), (len(lista()), guai())); time.sleep(.6); shot("a04-elenco")
    c = rd(RUN+"/posta.conf") or ""; check("nessuna password scritta", c == f"nome=\nindirizzo={g.chi}\npassword=\nutente=\nimap=imap.gmail.com\nsmtp=smtp.gmail.com\ngoogle=1\n", c); check("il gettone non resta sul disco", not any(os.path.exists(RUN+"/google."+x) for x in ("gettone", "vuole")) and "ya29" not in "".join(rd(RUN+"/posta/"+x) or "" for x in os.listdir(RUN+"/posta") if os.path.isfile(RUN+"/posta/"+x) and x != "invia"))
    tap(*bi(B("POACC"))); check("la pagina dell'account: solo il nome, e niente password", wait(lambda: ce("AppStorEight")) and sum(NB["B_FM"] <= b[0] < NB["B_FM"]+12 for b in pulsanti()) == 1, [b[6] for b in pulsanti()]); time.sleep(.3); shot("a05-account"); gira(0, 16000); time.sleep(.4); vshot("a06-account-in-piedi"); gira(-16000, 0); time.sleep(.4)
    tap(*BACK); time.sleep(.5); u = lista()[0][0]; tap(*bi(ROW)); check("un messaggio si legge", wait(lambda: os.path.exists(RUN+f"/posta/m0-{u}"), 6)); time.sleep(.4); tap(*BACK); time.sleep(.4)
    # ---- il gettone scade, o Google lo toglie: se ne prende un altro senza dire niente
    g.gettoni.clear(); s.cade = 1; n = len(s.offerti); m = s.box[0].add(semplice("Lia <lia@x.it>", "Arrivato dopo", "eccomi"), [], "27-Dec-2026 09:00:00 +0100"); tap(*bi(B("POREF"))); check("gettone rifiutato: ne chiede un altro da solo", wait(lambda: len(lista()) == 14, 12), (len(lista()), s.offerti[n:])); time.sleep(.5); check("e non ha detto niente", not dialogo() and scr_n() == SCHERMI.index("MAIL"), schermo())
    # ---- i destinatari suggeriti vengono anche dai contatti di Google, e la spedizione usa il gettone
    g.persone.append({"names": [{"displayName": "Carla Ultima"}], "emailAddresses": [{"value": "carla@x.it"}]}); pagina(); tap(*bi(ORA)); wait(lambda: "Carla Ultima" in (rd(DIR+"/contatti.vcf") or ""), 6)
    app_("Posta"); tap(*bi(B("PONEW"))); time.sleep(.5); scrivi("carla"); time.sleep(.5); shot("a12-suggeriti"); tap(*bt("Carla Ultima")); time.sleep(.3); scrivi("\nprova\nciao"); time.sleep(.3); tap(*bi(B("CPSEND"))); check("si scrive a un contatto di Google, e la spedizione usa il gettone", wait(lambda: s.spediti and s.spediti[-1][1] == ["carla@x.it"], 10), (s.spediti and s.spediti[-1][:2], [b[6] for b in pulsanti()])); time.sleep(.6)
    # ---- un altro account, e di nuovo il primo
    app_("Posta"); check("prima i messaggi ci sono", len(lista()) == 14, len(lista()))
    collega("posta,agenda", "altro@example.org"); wait(lambda: "altro@" in (rd(DIR+"/chi") or ""), 5); check("un altro account: i messaggi di prima spariscono", wait(lambda: not lista() and not motore_posta(), 4), os.listdir(RUN+"/posta")); app_("Posta"); check("e la Posta lo spiega", wait(lambda: ce("Vai all'account"), 3), [b[6] for b in pulsanti()]); time.sleep(.3); shot("a40-altro-account"); tap(*bt("Vai all'account")); time.sleep(.5); shot("a41-altro-account"); tap(*BACK); time.sleep(.3)
    collega("posta,agenda"); app_("Posta"); check("ricollegando il primo, la posta torna da sola", wait(lambda: len(lista()) == 14, 12), len(lista())); time.sleep(.6); shot("a42-tornata"); tap(*bi(ROW)); wait(lambda: any(x.startswith("m0-") for x in os.listdir(RUN+"/posta")), 6); time.sleep(.4)
    # ---- la sua voce spenta in AppStorEight: si riaccende da li'
    pagina(); tap(*bi(COSA)); check("spenta la voce Posta", wait(lambda: cose() == "agenda"), cose()); app_("Posta"); check("lo dice, e manda in AppStorEight", wait(lambda: ce("AppStorEight") and ce_n(ACG), 3) and not lista(), [b[6] for b in pulsanti()]); time.sleep(.3); shot("a43-spenta"); tap(*bi(ACG)); check("il pulsante porta alla pagina dell'account", wait(lambda: scr_n() == STO and ce_n(COSA)), schermo()); tap(*bi(COSA)); app_("Posta"); check("riaccesa: la posta torna", wait(lambda: len(lista()) == 14, 12), len(lista()))
    # ---- scollegare
    check("scollegato", scollega()); check("della posta non resta niente, e il suo motore e' fermo", wait(lambda: not motore_posta() and not os.listdir(RUN+"/posta"), 4), (motore_posta(), os.listdir(RUN+"/posta"))); app_("Posta"); check("la Posta lo dice, e non promette di ricollegare", wait(lambda: ce("Vai all'account"), 3) and not ce("Collega") and not ce_n(ACG) and not lista(), [b[6] for b in pulsanti()]); time.sleep(.3); shot("a51-posta-scollegata"); gira(0, 16000); time.sleep(.5); vshot("a51b-in-piedi"); gira(-16000, 0); time.sleep(.5)
    tap(*bt("Vai all'account")); time.sleep(.4); shot("a52-account-scollegato"); check("nella sua pagina niente porta ad AppStorEight", not ce_n(ACG), [b[6] for b in pulsanti()])
    tap(*bi(B("ACDEL"))); wait(dialogo); time.sleep(.2); tap(*bt("Togli", -1)); time.sleep(.5); shot("a53-tolta"); check("la casella si toglie, e se ne puo' scrivere una con la password", not os.path.exists(RUN+"/posta.conf") and campi_() == 6 and not ce_n(ACG), [b[6] for b in pulsanti()])
    check("nessun guaio", alive() and not guai(), guai())
finally:
    p.kill(); p.wait(); g.shutdown(); os.system("pkill -f 'ns/yt servizi[o]'")
print("ERRORI:", bad); sys.exit(bad != 0)
