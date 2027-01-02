#!/usr/bin/env python3
"""Prova l'account Google nelle app: la pagina di AppStorEight e chi scarica (desktop/google.h). Collegarne uno nuovo non si puo' piu' (il consenso passava da Chrome, sul
PC): qui il permesso lo mette la prova, scrivendo google.nuovo, e si guarda che chi ce l'ha gia' continui ad aggiornarsi. Il programma che parla con Google e' quello vero
(browser/google.h, coi controlli di gcc) contro il server finto di google_finto.py. Stessi strumenti e argomenti di test_ipadui.py."""
import os, stat
_v = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "test_verticale.py"), encoding="utf-8").read()
exec(compile(_v[:_v.index("os.makedirs(DOC, exist_ok=True)")], "test_verticale.py", "exec"))
CAVO = SYS_+"/net/usb0/carrier"; os.makedirs(DOC, exist_ok=True)
def px(x, y): return struct.unpack_from("<I", fb(), (y*W+x)*4)[0] & 0xffffff
def simile(a, b, d=6): return all(abs((a >> k & 255)-(b >> k & 255)) <= d for k in (0, 8, 16))
def ce_n(n): return any(b[0] == n for b in pulsanti())
def guai(): return [open(RUN+"/"+f).read()[:1500] for f in os.listdir(RUN) if f.startswith(("asan", "ubsan"))]
QUI = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, QUI); import google_finto as G, datetime as DT
D = RUN+"/tls"; os.makedirs(D); PROG = D+"/google"; open(D+"/g.c", "w").write('#define _GNU_SOURCE\n#include "testo.h"\n#include "google.h"\nint main(int c, char **v) { return c == 3 ? google_main(v[1], v[2]) : 2; }\n')
subprocess.run(["gcc", "-g", "-O1", "-w", "-fsanitize=address,undefined", "-I", QUI+"/../browser", "-o", PROG, D+"/g.c", "-lcurl"], check=True)
g = G.Google(D); g.mondo(); f = open(RUN+"/ns/nsfb", encoding="utf-8").read(); a = 'if sys.argv[1:3] == ["--app", "meteo"]:'; assert f.count(a) == 1
f = f.replace(a, f'''if sys.argv[1:2] == ["--google"]:
    open("{RUN}/google.arg", "a").write("|".join(sys.argv[2:])+"\\n"); os.environ.update(METEO_CA="{g.ca}", GOOGLE_PROVA="{g.ip}:{g.porta}", ASAN_OPTIONS="detect_leaks=0:log_path={RUN}/asan"); os.execv("{PROG}", ["{PROG}"]+sys.argv[2:])
'''+a); open(RUN+"/ns/nsfb", "w", encoding="utf-8").write(f)
WIFI = RUN+"/wifi.ok"; DIR = RUN+"/google"; wr(WIFI, "10.0.0.7\n"); L_ACC = NB["B_ACC"]; PAG, VAI, ORA, VIA, ALTRO, COSA = range(NB["B_ROW"]+300, NB["B_ROW"]+306)
dialogo = lambda: ce_n(NB["B_NO"])          # una domanda, o un avviso da chiudere
scr_n = lambda: int((rd(RUN+"/pulsanti") or "\nfine|-1\n").split("\n")[-2][5:]); STO = SCHERMI.index("STORE")
def pagina(): tap(*HOME); time.sleep(.2); tap(*bt("AppStorEight")); time.sleep(.3); ce_n(L_ACC) and tap(*bi(L_ACC)); return wait(lambda: ce_n(COSA), 2)
def cose(): return (rd(DIR+"/permesso") or " - - - - -").split(" ")[4]
def acceso(i): b = next(b for b in pulsanti() if b[0] == COSA+i); return simile(px(W-20-68+20, b[3]+b[5]//2-9), ruolo("PRIMARY"), 12)         # il colore dell'interruttore
def si(rin, quali, chi=None): return f"si {G.CLIENTE} {G.SEGRETO} {rin} {quali} {chi or g.chi}"
def mette(rin, quali, chi=None): wr(RUN+"/google.nuovo~", si(rin, quali, chi)[3:]+"\n"); os.replace(RUN+"/google.nuovo~", RUN+"/google.nuovo"); return wait(lambda: not os.path.exists(RUN+"/google.nuovo"), 5)
def viste(n, x): return [v for v in g.viste[n:] if x in v[2]]
gira(-16000, 0); p = subprocess.Popen([EXE], stdout=subprocess.DEVNULL, env={})
def alive(): return p.poll() is None
try:
    time.sleep(1.5); tap(*HOME); time.sleep(.2); tap(*bt("AppStorEight")); time.sleep(.5); check("senza un account la voce Account non c'e'", scr_n() == STO and not ce_n(L_ACC), [b[:7] for b in pulsanti()]); shot("g01-senza-account"); check("e niente e' partito", not os.path.exists(DIR) and not g.viste, g.viste)
    rin = g.rinnovo((G.GMA, G.CAL, G.PER)); tap(*HOME); time.sleep(.3); mette(rin, "posta,agenda,contatti")
    check("c'e' un permesso: la pagina si apre, e scarica", wait(lambda: scr_n() == STO and ce_n(VIA)) and wait(lambda: os.path.exists(DIR+"/agenda.txt") and os.path.exists(DIR+"/contatti.vcf"), 8), os.listdir(DIR) if os.path.exists(DIR) else None); time.sleep(.6); shot("g05-collegato")
    check("il permesso lo legge solo il sistema", all(stat.S_IMODE(os.stat(DIR+"/"+x).st_mode) == 0o600 for x in os.listdir(DIR)) and stat.S_IMODE(os.stat(DIR).st_mode) == 0o700 and rd(DIR+"/permesso") == f"{G.CLIENTE} {G.SEGRETO} {rin} posta,agenda,contatti posta,agenda,contatti {g.chi}\n", rd(DIR+"/permesso")); check("con chi, per le app", rd(DIR+"/chi") == g.chi+"\tposta,agenda,contatti\n", rd(DIR+"/chi"))
    check("non resta in giro", not os.path.exists(RUN+"/google.nuovo") and rin not in "".join(rd(RUN+"/"+x) or "" for x in ("google.arg", "google.log", "navi.log")) and rin not in subprocess.run(["ps", "axeww"], capture_output=True, text=True).stdout); v = next(v for v in g.viste if v[2].endswith("/events")); og = DT.date.today(); check("gli impegni da quaranta giorni fa a fra un anno", v[3]["timeMin"][:10] == (og-DT.timedelta(40)).isoformat() and v[3]["timeMax"][:10] == (og+DT.timedelta(400)).isoformat(), v[3])
    check("le iscrizioni non le ha chieste", not viste(0, "subscriptions") and not os.path.exists(DIR+"/iscrizioni.txt")); check("e il programma si chiude, quando non serve", wait(lambda: subprocess.run(["pgrep", "-f", PROG], capture_output=True).returncode, 5))
    # ---- quello che non cambia non si riscrive
    m = os.stat(DIR+"/contatti.vcf").st_mtime_ns, os.stat(DIR+"/contatti.vcf").st_ino; n = len(g.viste); tap(*bi(ORA)); check("Aggiorna adesso", wait(lambda: viste(n, "connections") and viste(n, "/events"), 5)); time.sleep(.5); check("lo stesso file non si riscrive", m == (os.stat(DIR+"/contatti.vcf").st_mtime_ns, os.stat(DIR+"/contatti.vcf").st_ino)); g.persone.append({"names": [{"displayName": "Nuovo Arrivato"}]}); tap(*bi(ORA)); check("uno cambiato si'", wait(lambda: "Nuovo Arrivato" in (rd(DIR+"/contatti.vcf") or ""), 5))
    # ---- gli interruttori
    tap(*bi(COSA+2)); check("spento: via i contatti", wait(lambda: not os.path.exists(DIR+"/contatti.vcf")) and cose() == "posta,agenda" and rd(DIR+"/chi") == g.chi+"\tposta,agenda\n", cose()); tap(*bi(COSA+2)); check("riacceso: tornano, senza chiedere a Google un altro si'", wait(lambda: os.path.exists(DIR+"/contatti.vcf"), 5) and cose() == "posta,agenda,contatti" and scr_n() == STO)
    tap(*bi(COSA+3)); time.sleep(.4); shot("g06-non-permesso"); check("YouTube non c'era nel permesso: non si accende", cose() == "posta,agenda,contatti" and scr_n() == STO and not acceso(3) and not dialogo(), cose())
    r2 = g.rinnovo(); mette(r2, "posta,agenda,contatti,youtube"); check("arrivano le iscrizioni", wait(lambda: (rd(DIR+"/iscrizioni.txt") or "").count("\n") == 70, 8), rd(DIR+"/iscrizioni.txt")); check("i contatti intanto sono rimasti", os.path.exists(DIR+"/contatti.vcf")); time.sleep(.4); shot("g07-tutti")
    # ---- la Posta vuole un gettone
    def gett(forza=""): os.path.exists(RUN+"/google.gettone") and os.unlink(RUN+"/google.gettone"); wr(RUN+"/google.vuole", forza); wait(lambda: not os.path.exists(RUN+"/google.vuole"), 6); return (rd(RUN+"/google.gettone") or "").strip()
    t = gett(); check("un gettone per la posta", re.fullmatch(r"OK \d+ ya29\.\S+", t) and g.gettoni[t.split()[2]][0] == {G.GMA} and stat.S_IMODE(os.stat(RUN+"/google.gettone").st_mode) == 0o600, t); n = len(g.viste); check("la seconda volta e' lo stesso", gett() == t and not viste(n, "/token")); t2 = gett("1"); check("se e' stato rifiutato se ne chiede un altro", t2.startswith("OK ") and t2 != t, t2)
    os.unlink(WIFI); wr(CAVO, "0\n"); time.sleep(1.2); check("senza Internet quello che c'e' vale ancora", gett() == t2); check("ma uno nuovo no", gett("1") == "ERR Non c'è Internet", gett("1")); wr(WIFI, "10.0.0.7\n"); time.sleep(1.2)
    # ---- guasti
    g.guasti["/calendar/v3/users/me/calendarList"] = (403, "accessNotConfigured", "Google Calendar API has not been used in project 1 before or it is disabled."); m = os.path.getmtime(DIR+"/agenda.txt"); pagina(); tap(*bi(ORA)); time.sleep(1.5); shot("g08-guasto"); check("un guasto non tocca quello che c'era", os.path.getmtime(DIR+"/agenda.txt") == m); g.guasti.clear(); check("e dopo un po' riprova", wait(lambda: False, 1) or wait(lambda: viste(len(g.viste)-9, "/events"), 7))
    p.terminate(); p.wait(); n = len(g.viste); p = subprocess.Popen([EXE], stdout=subprocess.DEVNULL, env={}); check("al riavvio e' ancora collegato", wait(lambda: viste(n, "/events"), 6)); check("e la pagina lo dice", pagina() and ce_n(VIA)); time.sleep(.3); shot("g09-riavviato")
    g.rinnovi.clear(); g.gettoni.clear(); tap(*bi(ORA)); check("permesso tolto da Google: si dice", wait(lambda: ce_n(VIA) and not ce_n(ORA), 6)); time.sleep(.2); shot("g10-scaduto"); check("quello che era arrivato resta", os.path.exists(DIR+"/agenda.txt")); check("alla Posta si spiega", gett().startswith("ERR Google non accetta"), gett()); n = len(g.viste); time.sleep(1.5); check("e non si insiste", len(g.viste) == n)
    r3 = g.rinnovo(); mette(r3, "posta,agenda,contatti,youtube", "altro@example.org"); check("un altro account: riparte da capo", wait(lambda: scr_n() == STO and "altro@example.org" in (rd(DIR+"/chi") or "")) and wait(lambda: os.path.exists(DIR+"/iscrizioni.txt"), 6)); time.sleep(.4)
    gira(0, 16000); time.sleep(.5); vshot("g11-in-piedi"); check("in piedi c'e' tutto, e ci sta", all(ce_n(x) for x in (ORA, VIA, COSA, COSA+3)) and all(b[2]+b[4] <= 768 for b in pulsanti() if b[0] >= PAG), pulsanti()); gira(-16000, 0); time.sleep(.5)
    # ---- scollegare
    tap(*bi(VIA)); check("Scollega chiede", wait(dialogo)); time.sleep(.2); shot("g12-scollega"); tap(*bt("Scollega", -1)); check("Google lo sa", wait(lambda: r3 not in g.rinnovi, 5)); check("e qui non resta niente", wait(lambda: not os.path.exists(DIR)) and not os.path.exists(RUN+"/google.gettone"), os.path.exists(DIR) and os.listdir(DIR)); check("la pagina non ha piu' niente da toccare", wait(lambda: not ce_n(VIA) and not ce_n(COSA))); time.sleep(.2); shot("g12b-scollegato"); tap(*BACK); time.sleep(.3); check("e la voce Account sparisce", scr_n() == STO and not ce_n(L_ACC), [b[:7] for b in pulsanti()]); check("alla Posta: non c'e' piu'", gett() == "ERR L'account Google non è più collegato", gett())
    wr(RUN+"/google.nuovo", si(g.rinnovo(), "agenda")[3:]+"\n"); wait(lambda: os.path.exists(DIR+"/agenda.txt"), 6); check("solo l'agenda", sorted(os.listdir(DIR)) == ["agenda.txt", "chi", "permesso"], os.listdir(DIR)); os.unlink(WIFI); time.sleep(1.2); tap(*bi(VIA)); wait(dialogo); tap(*bt("Scollega", -1)); check("senza Internet si toglie lo stesso, e si dice che Google non lo sa", wait(lambda: not os.path.exists(DIR)) and wait(dialogo, 4)); time.sleep(.2); shot("g13-google-non-lo-sa")
    # ---- righe storte
    for b in ("x", "a b c d e f\n", "si si si\n", "\x01\x02\n", G.CLIENTE+" "+"s"*3000+"\n", f"{G.CLIENTE} {G.SEGRETO} r\x1fr posta x\n", f"{G.CLIENTE} {G.SEGRETO} {'r'*1100} posta x\n"): open(RUN+"/google.nuovo", "wb").write(b.encode()); wait(lambda: not os.path.exists(RUN+"/google.nuovo")); time.sleep(.1)
    check("permessi storti: non si collega niente", alive() and not os.path.exists(DIR+"/permesso"), rd(DIR+"/permesso")); check("nessun guaio", not guai(), guai())
finally:
    p.kill(); p.wait(); g.shutdown()
print("ERRORI:", bad); sys.exit(bad != 0)
