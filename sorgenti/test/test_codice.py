#!/usr/bin/env python3
"""Il codice per sbloccare (codice.h): sceglierlo, cambiarlo, toglierlo, sbagliarlo; e che non ci sia una strada per saltarlo. Stessi strumenti e
argomenti di test_ipadui.py."""
import os
_s = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "test_ipadui.py"), encoding="utf-8").read()
exec(compile(_s[:_s.index("p = subprocess.Popen([EXE]")], "test_ipadui.py", "exec"))
import hashlib
COD = RUN+"/codice"; TAB, NO, SI = {}, (424, 614), (600, 614)
for i, c in enumerate("123456789*0<"): TAB[c] = (404+i % 3*108, 306+i//3*76)
def tasti(m, t=.25): wr(RUN+"/tasti", str(m)); time.sleep(t); wr(RUN+"/tasti", "0"); time.sleep(.35)        # 1 Home, 2 Power
def scrivi_(t): [tap(*TAB[c], .04, .05) for c in t]; time.sleep(.25)
def bloccato(): return not pulsanti()
def ce_n(n): return any(b[0] == n for b in pulsanti())
def tastierino(): return region(fb(), 356, 126+148, 8, 200) != senza          # il riquadro c'e'
def gira(x, y): wr(RUN+"/sensori", f"300 {x} {y}"); time.sleep(1)
def dorme(): tasti(2); time.sleep(.2); tasti(2)
def lancia():
    global p; p = subprocess.Popen([EXE], stdout=subprocess.DEVNULL, env={}); time.sleep(1.1)
def alive(): return p.poll() is None
def impronta(pin, sale):
    h = hashlib.sha256(sale+pin.encode()).digest()
    for _ in range(20000): h = hashlib.sha256(h+sale).digest()
    return h
lancia()
try:
    if bloccato(): sblocca(); time.sleep(.3)
    check("si parte dalla Home, senza codice", ce("Sistema") and not os.path.exists(COD)); dorme(); check("al risveglio c'e' il blocco", bloccato()); senza = region(fb(), 356, 126+148, 8, 200); sblocca(); time.sleep(.3); check("senza codice basta scorrere", ce("Sistema"))
    # ---- sceglierlo
    B_PIN, B_LOCK = NB["B_PIN"], NB["B_LOCK"]; tap(*SYS); time.sleep(.4); check("in Sistema c'e' Codice", ce_n(B_PIN)); shot("c01-sistema"); tap(*bi(B_PIN)); time.sleep(.3); check("il tastierino", bloccato()); shot("c02-nuovo")
    tap(*NO); time.sleep(.3); check("Annulla: niente di fatto", ce_n(B_PIN) and not os.path.exists(COD)); tap(*bi(B_PIN)); time.sleep(.2); scrivi_("123"); tap(*SI); time.sleep(.2); check("tre cifre sono poche", bloccato() and not os.path.exists(COD)); shot("c03-poche"); scrivi_("<<<12345678 9".replace(" ", "")); shot("c04-otto"); scrivi_("<<<<"); tap(*SI); time.sleep(.2); shot("c05-riscrivi"); scrivi_("1243"); time.sleep(.2)
    check("due codici diversi: da capo", bloccato() and not os.path.exists(COD)); shot("c06-diversi"); scrivi_("1234"); tap(*SI); time.sleep(.2); scrivi_("1234"); check("uguali: attivo", wait(lambda: os.path.exists(COD))); time.sleep(.3); shot("c07-attivo")
    t = rd(COD).split(); check("nel file c'e' solo l'impronta", len(t) == 4 and t[:2] == ["1", "4"] and "1234" not in t[2:] and bytes.fromhex(t[3]) == impronta("1234", bytes.fromhex(t[2])), t); check("che legge solo il sistema", os.stat(COD).st_mode & 0o777 == 0o600, oct(os.stat(COD).st_mode))
    tap(*HOME); time.sleep(.2); (tap(512, 500), time.sleep(.2)) if not ce("Sistema") else 0
    for _ in range(3):
        if ce("Sistema"): break
        tasti(1)
    check("e si torna a usare l'iPad", ce("Sistema"), pulsanti()[:3])
    # ---- si blocca, e senza il codice non si passa
    dorme(); check("bloccato", bloccato()); sblocca(); time.sleep(.3); check("scorrendo compare il tastierino", bloccato() and tastierino()); shot("c08-sblocca"); scrivi_("1111"); check("codice sbagliato", bloccato()); shot("c09-sbagliato")
    drag((500, 10), (500, 300)); time.sleep(.2); drag((500, 760), (500, 300)); time.sleep(.2); tasti(1); tasti(1); check("ne' coi bordi ne' con Home", bloccato()); wr(RUN+"/tasti", "2"); time.sleep(2); wr(RUN+"/tasti", "0"); time.sleep(.3); check("tenendo Power c'e' il menu", ce_n(NB["B_POFF"])); shot("c10-menu"); tasti(1); check("ma chiudendolo il blocco resta", bloccato()); shot("c11-resta")
    if not tastierino(): sblocca(); time.sleep(.3)
    scrivi_("1234"); check("col codice giusto si entra", wait(lambda: ce("Sistema")), pulsanti()[:3])
    # ---- Annulla riporta al cursore; il centro di controllo
    dorme(); sblocca(); time.sleep(.2); tap(*NO); time.sleep(.3); check("Annulla: di nuovo il cursore", bloccato() and not tastierino()); sblocca(); time.sleep(.2); scrivi_("12<234"); check("cancellare una cifra", wait(lambda: ce("Sistema")))
    tap(500, 15); time.sleep(.3); tap(*bi(NB["B_CCLOCK"])); time.sleep(.3); check("Blocca, dal centro di controllo", bloccato()); sblocca(); time.sleep(.2); check("chiede il codice", bloccato()); scrivi_("1234"); check("e poi si entra", wait(lambda: ce("Sistema")))
    tap(*SYS); time.sleep(.3); tap(*bi(B_LOCK)); time.sleep(.3); check("lo schermo di blocco non si toglie, finche' c'e' un codice", (rd(RUN+"/ui.conf") or "").split()[9:10] == ["0"], (rd(RUN+"/ui.conf") or "").split()[9:10]); shot("c12-interruttore"); time.sleep(.2)
    # ---- l'interfaccia che riparte non e' una strada
    os.kill(p.pid, signal.SIGKILL); p.wait(); lancia(); check("ripartita: bloccata", bloccato()); sblocca(); time.sleep(.2); check("e chiede il codice", bloccato()); scrivi_("1234"); check("giusto", wait(lambda: bool(pulsanti())))
    # ---- cinque errori: si aspetta
    tasti(1); dorme(); sblocca(); time.sleep(.2); [scrivi_("0000") for _ in range(5)]; shot("c13-attesa"); scrivi_("1234"); check("dopo cinque errori si aspetta, anche col codice giusto", bloccato()); time.sleep(2.6); shot("c14-di-nuovo"); scrivi_("1234"); check("e poi si puo'", wait(lambda: ce("Sistema")))
    # ---- cambiarlo
    tap(*SYS); time.sleep(.3); tap(*bi(B_PIN)); time.sleep(.2); shot("c15-adesso"); scrivi_("4321"); check("per cambiarlo ci vuole quello di adesso", bloccato()); a = rd(COD); scrivi_("1234"); time.sleep(.2); shot("c16-cambia"); scrivi_("987654"); tap(*SI); time.sleep(.2); scrivi_("987654"); check("cambiato", wait(lambda: rd(COD) != a and rd(COD).split()[1] == "6")); time.sleep(.2); tasti(1); tasti(1)
    dorme(); sblocca(); time.sleep(.2); scrivi_("1234"); time.sleep(.2); check("quello vecchio non vale", bloccato()); scrivi_("<<<<987654"); check("il nuovo si'", wait(lambda: ce("Sistema")))
    # ---- lasciato a meta': si spegne lo schermo mentre si sceglie
    tap(*SYS); time.sleep(.3); tap(*bi(B_PIN)); time.sleep(.2); scrivi_("987654"); scrivi_("55"); dorme(); check("a meta' di una scelta lo schermo si spegne: resta il codice di prima", bloccato() and not tastierino()); sblocca(); time.sleep(.2); scrivi_("987654"); check("che funziona", wait(lambda: bool(pulsanti())))
    # ---- in verticale
    tasti(1); dorme(); gira(0, 16000); d = lambda a, b: (b, 767-a); drag(d(200, 906), d(640, 906)); time.sleep(.3); shot("c17-verticale"); X, Y = 188, 254; [tap(*d(X+40+48+i % 3*108, Y+148+32+i//3*76), .04, .05) for i in ("123456789*0<".index(c) for c in "987654")]; check("anche in verticale", wait(lambda: ce("Sistema"))); tap(*[bi(NB["B_SYS"]), d(*bi(NB["B_SYS"]))][1]); time.sleep(.5); shot("c18-sistema-verticale"); gira(-16000, 0); tasti(1)
    # ---- il file che arriva tardi (all'avvio) o che si toglie dal PC
    b = rd(COD); os.remove(COD); time.sleep(1.4); check("tolto dal PC: non c'e' piu'", ce("Sistema")); dorme(); sblocca(); time.sleep(.3); check("e basta scorrere", ce("Sistema")); open(COD, "w").write(b); check("se arriva tardi, si blocca appena c'e'", wait(bloccato, 3)); sblocca(); time.sleep(.3); check("e lo chiede", bloccato()); os.remove(COD); time.sleep(1.4); check("tolto mentre lo si chiede: torna il cursore", bloccato() and not tastierino()); sblocca(); time.sleep(.3); check("e si entra", ce("Sistema"))
    for t in ("", "1 4 zz", b[:60], b.replace("1 ", "2 ", 1), "x"*500): open(COD, "w").write(t); time.sleep(1.2); check("un file rovinato non chiude fuori", ce("Sistema") and alive(), t[:20])
    # ---- toglierlo
    open(COD, "w").write(b); wait(bloccato, 3); sblocca(); time.sleep(.2); scrivi_("987654"); wait(lambda: ce("Sistema")); tap(*SYS); time.sleep(.3); tap(*bi(B_PIN)); time.sleep(.2); scrivi_("987654"); time.sleep(.2); shot("c19-togli"); tap(*SI); time.sleep(.3); check("Togli il codice", not os.path.exists(COD) and ce_n(B_PIN)); shot("c20-tolto"); tasti(1); dorme(); sblocca(); time.sleep(.3); check("di nuovo basta scorrere", ce("Sistema"))
    check("viva fino alla fine", alive() and not rd(RUN+"/guasti"))
finally:
    if p.poll() is None: p.kill()
print("ERRORI:", bad); sys.exit(bad > 0)
