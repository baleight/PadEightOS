#!/usr/bin/env python3
"""Prova gli aggiornamenti da Internet e i loro avvisi (../desktop/aggiorna.h, ../desktop/store.h): lo stesso negozio finto di test_store.py, con dentro
anche un Linux piu' nuovo; bin/sistema vero, in una radice finta. L'iPad si "riavvia" rilanciando interfaccia e "sistema avvio"."""
import os
_a = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "test_store.py"), encoding="utf-8").read(); exec(compile(_a[:_a.index("\np = avvia()")], "test_store.py", "exec"))
import hashlib, lzma
# ---- due Linux: 1.6 e' la base dell'iPad, 1.7 e' nel negozio
sys.path.insert(0, S); import initramfs
RAD_ = D+"/radice"; os.makedirs(RAD_); LIN = D+"/linux"; os.makedirs(LIN)
def linux(ver, cambi={}, zimage=b"kernel"):     # initramfs con programmi finti, come lo fa build-sistema.sh
    o = D+"/sopra"; shutil.rmtree(o, True); f = {n: n.encode() for n in initramfs.COMPILATI}; f.update({"etc/versione": (ver+"\n").encode(), "browser/nsfb": b"#!/bin/sh\nexit 2\n", "etc/nucleo": hashlib.sha256(zimage+b"dtb").hexdigest()[:16].encode(), **cambi})
    for n, d in f.items(): v = o+"/"+n; os.makedirs(os.path.dirname(v), exist_ok=True); open(v, "wb").write(d); os.chmod(v, 0o644 if n.startswith("etc/") else 0o755)
    open(LIN+"/zImage", "wb").write(zimage); open(LIN+"/k48ap.dtb", "wb").write(b"dtb"); open(LIN+"/VERSIONE", "w").write(ver+"\n")
    r = subprocess.run([sys.executable, "-I", S+"/initramfs.py", "fai", LIN+"/i.xz"], env={**os.environ, "SOPRA": o}, capture_output=True, text=True); os.replace(LIN+"/i.xz", LIN+"/initramfs.cpio.xz"); return r.returncode == 0
check("il Linux dell'iPad", linux("1.6"))
for n, m, d in initramfs.leggi(lzma.open(LIN+"/initramfs.cpio.xz").read()):
    if m & 0o170000 == 0o100000: v = RAD_+"/"+n; os.makedirs(os.path.dirname(v), exist_ok=True); open(v, "wb").write(d); os.chmod(v, m & 0o777)
os.remove(RAD_+"/bin/busybox"); shutil.copy(BB, RAD_+"/bin/busybox"); os.remove(RAD_+"/bin/memo") if os.path.exists(RAD_+"/bin/memo") else None
for a, b in (("etc/versione", "versione"), ("etc/base", "base")): os.symlink(RAD_+"/"+a, RUN+"/"+b)
open(RUN+"/ns/sistema", "w").write(f"#!/bin/sh\nPATH_PROVA={D}/bbin:/usr/bin:/bin RADICE={RAD_} APPDIR={APP} RUNDIR={RUN} RIAVVIA='touch {RUN}/riavviato' ATTESA=${{ATTESA:-20}} exec {BB} sh {S}/rootfs-overlay/bin/sistema \"$@\"\n"); os.chmod(RUN+"/ns/sistema", 0o755)
open(RUN+"/ns/alim", "w").write(f"#!/bin/sh\necho $1 >>{RUN}/alim\n"); os.chmod(RUN+"/ns/alim", 0o755)
def sis(*a): r = subprocess.run([RUN+"/ns/sistema", *a], capture_output=True, text=True, stdin=subprocess.DEVNULL); return r.returncode, r.stdout+r.stderr
def stato(): return (rd(RUN+"/sistema.stato") or "").strip()
def visti(): return (rd(RUN+"/aggiorna.conf") or "").split()
def nel_negozio(*a): r = neg("sistema", LIN, NEG, *a); return r.returncode == 0, r.stdout+r.stderr
def novita(): return region(fb(), 210, 44, 600, 80)
def quanti(): return sum(c == "/neg/catalogo" for c in chiesti)
E["SISTEMA"] = D+"/sis"; os.makedirs(D+"/sis/desktop"); shutil.copy(S+"/initramfs.py", D+"/sis/"); shutil.copy(S+"/desktop/app.h", D+"/sis/desktop/"); open(D+"/sis/NOVITA", "w").write("Si aggiorna da Internet, e avvisa.\n")
shutil.copytree(D+"/tutte/meteo", APP+"/meteo"); t = open(SCH+"/meteo/scheda.txt", encoding="utf-8").read(); open(APP+"/meteo/app.txt", "w", encoding="utf-8").write(f"app meteo\nnome {NOMI['meteo']}\nversione 1.0\napi {API}\nbreve Il tempo\n")
p = avvia()
try:
    time.sleep(.8); casa_ = novita(); check("senza aprire niente l'elenco si guarda da solo", wait(lambda: quanti() == 1, 8), chiesti); time.sleep(1.5); check("se non c'e' niente di nuovo non dice niente", novita() == casa_ and not visti(), visti())
    tap(*casa("sys")); time.sleep(.3); shot("a00-sistema"); tap(200, 90); time.sleep(.5); shot("a01-linux"); check("da Sistema si arriva a Linux: e' aggiornato", ce("Aggiornato") and not ce("Torna alla 1.6"), pulsanti()); tap(*HOME)
    # c'e' un Linux nuovo e un'app nuova
    check("Linux 1.7", linux("1.7", {"bin/ipadui": b"nuovo", "etc/altro": os.urandom(400000)})); r = nel_negozio(); check("si pubblica", r[0] and "Linux 1.7" in r[1], r); r = nel_negozio(); check("una volta sola", "Niente di nuovo" in r[1], r)
    scheda("meteo", "versione 1.0", "versione 1.1"); r = pubblica(); check("un'app nuova, e Linux resta nel catalogo", r[0] and "\nos 1.7 " in open(NEG+"/catalogo", encoding="utf-8").read(), r)
    check("un Linux cambiato con lo stesso numero no", linux("1.7", {"bin/ipadui": b"diverso"}) and not nel_negozio()[0])
    p.kill(); p.wait(); p = avvia(); time.sleep(.8); q = novita(); check("arriva l'avviso", wait(lambda: novita() != q, 9)); time.sleep(.3); shot("a02-avviso"); check("e si ricorda che cosa ha detto", len(visti()) == 2 and visti()[1] != "0", visti())
    tap(300, 90); time.sleep(.6); shot("a03-elenco"); check("toccandolo si va a Da aggiornare", schermo() == "STORE" and ce("Aggiorna tutte"), (schermo(), pulsanti())); tap(*bt("Aggiorna tutte"))
    check("l'app si aggiorna", wait(lambda: vers("meteo") == "1.1", 10), vers("meteo")); check("poi Linux si prepara", wait(lambda: stato() == "- 1.7 nuovo", 15), (stato(), rd(RUN+"/negozio.esito"))); check("e chiede di riavviare", wait(lambda: ce("Riavvia") and ce("Annulla"), 4), pulsanti()); shot("a04-riavviare"); check("quello che gira non e' cambiato", rd(RAD_+"/bin/ipadui") == "bin/ipadui")
    tap(*bt("Annulla")); time.sleep(.4); shot("a05-manca-riavvio"); check("resta il bottone Riavvia", ce("Riavvia"), pulsanti()); tap(*HOME); time.sleep(.3); shot("a06-numero"); tap(*casa("store")); time.sleep(.4); tap(*bt("Riavvia")); time.sleep(.3); tap(*bt("Riavvia")); check("che riavvia l'iPad", wait(lambda: rd(RUN+"/alim") == "riavvia\n", 4), rd(RUN+"/alim"))
    p.kill(); p.wait(); os.remove(RUN+"/sistema.riavvia"); shutil.rmtree(RUN+"/sistema.turno", True); r = sis("avvio"); check("al riavvio c'e' la 1.7, in prova", rd(RUN+"/versione") == "1.7\n" and stato() == "- 1.7 prova" and rd(RAD_+"/bin/ipadui") == "nuovo", (r, stato()))
    p = avvia(); time.sleep(.8); q = novita(); check("l'interfaccia la conferma", wait(lambda: stato() == "1.7 - ok", 9), stato()); check("e lo dice", wait(lambda: novita() != q, 4)); time.sleep(.2); shot("a07-aggiornato"); tap(300, 90); time.sleep(.5); shot("a08-scheda"); check("toccando si vedono le novita'", ce("Aggiornato") and ce("Torna alla 1.6"), pulsanti())
    # tornare indietro
    tap(*bt("Torna alla 1.6")); time.sleep(.3); shot("a09-torna"); tap(*bt("Torna indietro")); check("si torna alla base", wait(lambda: stato() == "- - ok" and os.path.exists(RUN+"/sistema.riavvia"), 6), stato()); time.sleep(.4); check("col riavvio", ce("Riavvia"), pulsanti()); p.kill(); p.wait()
    # com'era prima: la stessa novita' non si ripete
    os.remove(RUN+"/sistema.riavvia"); open(RAD_+"/etc/versione", "w").write("1.6\n"); h = visti(); p = avvia(); n = quanti(); time.sleep(.8); wait(lambda: quanti() > n, 8); time.sleep(1); tap(*casa("store")); time.sleep(.6); check("tornati alla 1.6 la 1.7 si vede fra gli aggiornamenti", any("da aggiornare (1)" in (b[6] or "").lower() for b in pulsanti()), pulsanti()); p.kill(); p.wait(); h = visti()
    p = avvia(); time.sleep(.8); q = novita(); n = quanti(); wait(lambda: quanti() > n, 8); time.sleep(2); check("una novita' gia' detta non si ripete", novita() == q and visti() == h, (h, visti())); shot("a10-solo-numero")
    # un pacchetto cambiato lungo la strada; una versione che non e' partita
    b = bytearray(open(NEG+"/pacchetti/sistema-1.7.tar.gz", "rb").read()); b[len(b)//2] ^= 1; guasto["pacchetti/sistema-1.7.tar.gz"] = bytes(b); tap(*casa("store")); time.sleep(.4); tap(*bt("Da aggiornare (1)")); time.sleep(.3); tap(*bt("Aggiorna")); time.sleep(1.5); shot("a11-falso"); check("un Linux cambiato si rifiuta", stato() == "- - ok" and not os.path.exists(APP+"/.sistema") and not os.path.exists(RUN+"/pacchetto.app"), stato()); guasto.clear(); p.kill(); p.wait()
    wr(RUN+"/sistema.stato", "- 1.7 guasto\n"); wr(RUN+"/sistema.guasta", "1.7\n"); p = avvia(); time.sleep(2); shot("a12-guasta"); check("se non e' partita lo dice una volta", not os.path.exists(RUN+"/sistema.guasta")); tap(512, 470); n = quanti(); wait(lambda: quanti() > n, 6); time.sleep(.5); tap(*casa("store")); time.sleep(.3); tap(*bt("Installate (2)")); time.sleep(.3); check("e si puo' riprovare", ce("Riprova"), pulsanti()); tap(*bt("Riprova")); check("Riprova la rimette", wait(lambda: stato() == "- 1.7 nuovo", 8), stato()); time.sleep(.5); tap(*bt("Annulla")); sis("togli"); p.kill(); p.wait(); os.path.exists(RUN+"/sistema.riavvia") and os.remove(RUN+"/sistema.riavvia")
    # chiudere l'avviso, bloccato, spento; un altro kernel; in verticale
    os.remove(RUN+"/aggiorna.conf"); p = avvia(); time.sleep(.8); q = novita(); wait(lambda: novita() != q, 9); time.sleep(.2); tap(790, 84); time.sleep(.3); check("la X lo chiude e basta", schermo() == "HOME" and novita() == q, schermo())
    p.kill(); p.wait(); os.remove(RUN+"/aggiorna.conf"); p = avvia(); time.sleep(.8); wait(lambda: novita() != q, 9); drag((400, 100), (400, 50)); time.sleep(.3); check("e anche spingendolo in su", schermo() == "HOME" and novita() == q, schermo())
    tap(*casa("sys")); tap(200, 90); time.sleep(.4); tap(500, 660); time.sleep(.3); shot("a13-spento"); check("si puo' spegnere", visti()[0] == "0", visti()); p.kill(); p.wait(); n = quanti(); p = avvia(); time.sleep(5.5); check("e allora non guarda piu' da solo", quanti() == n, chiesti[-3:])
    tap(*casa("sys")); tap(200, 90); time.sleep(.4); tap(500, 660); check("riacceso guarda subito", wait(lambda: quanti() > n, 4) and visti()[0] == "1", visti()); p.kill(); p.wait()
    check("Linux 2.0 con un altro kernel", linux("2.0", zimage=b"kernel nuovo")); r = nel_negozio(); check("si pubblica", r[0], r); n = quanti(); p = avvia(); wait(lambda: quanti() > n, 8); time.sleep(1.2); shot("a14-avviso-pc"); tap(300, 90); time.sleep(.5); shot("a15-dal-pc"); check("e si dice che serve il PC", ce("Dal PC") and not ce("Aggiorna"), pulsanti()); n = len(chiesti); tap(*bt("Dal PC")); time.sleep(.5); check("senza scaricarlo", not any("sistema-" in c for c in chiesti[n:]), chiesti[n:])
    os.remove(RUN+"/aggiorna.conf"); p.kill(); p.wait(); wr(RUN+"/sensori", "300 0 16000"); p = avvia(); time.sleep(6.5); shot("a16-verticale"); check("in verticale", p.poll() is None)
finally: p.kill(); p.wait()
print("fatto,", bad, "errori"); sys.exit(bad > 0)
