#!/usr/bin/env python3
"""Prova bin/ui-run con un'interfaccia e un fbdesk finti: chi riparte, quando si va senza app e quando si passa a fbdesk. Uso: test_uirun.py"""
import os, subprocess, sys, tempfile, time
QUI = os.path.dirname(os.path.abspath(__file__)); T = tempfile.mkdtemp(prefix="uirun-"); BB = os.environ.get("BUSYBOX") or subprocess.run(["sh", QUI+"/busybox.sh"], stdout=subprocess.PIPE, text=True, check=True).stdout.strip(); bad = 0
def ok(c, s, x=""):
    global bad
    bad += not c; print("OK  " if c else "ERR ", s, "" if c else x, flush=True)
os.mkdir(T+"/bin"); os.symlink(BB, T+"/bin/busybox"); s = open(QUI+"/../rootfs-overlay/bin/ui-run").read(); open(T+"/ui-run", "w").write(s)
open(T+"/fbdesk", "w").write(f"#!/bin/sh\necho fbdesk >>{T}/giri\nsleep 30\n")
def prova(corpo, secondi):                      # corpo: che cosa fa l'interfaccia finta; $1 = "sicura" o niente; $n = quante volte e' partita
    for f in ("giri", "app.caduta", "app.dire", "detto", "ipadui.exit"): os.path.exists(T+"/"+f) and os.remove(T+"/"+f)
    open(T+"/ui", "w").write(f"#!/bin/sh\necho \"ui$1\" >>{T}/giri; n=$(grep -c ui {T}/giri)\n{corpo}\n"); [os.chmod(T+"/"+f, 0o755) for f in ("ui", "fbdesk")]
    p = subprocess.Popen(["/bin/sh", T+"/ui-run"], env={"PATH": T+"/bin:/usr/bin:/bin", "FBDESK": T+"/fbdesk", "UI": T+"/ui", "RUNDIR": T}, start_new_session=True); time.sleep(secondi); os.killpg(p.pid, 9); p.wait()
    return open(T+"/giri").read().split()
r = prova("exit 139", 9); ok(r[:6] == ["ui"]*3+["uisicura"]*2+["fbdesk"], "tre errori senza colpevole: senza app, poi fbdesk", r)
r = prova('[ "$1" = sicura ] && { [ -e %s/riprova ] && sleep 30; touch %s/riprova; exit 0; }; [ -e %s/riprova ] && sleep 30; exit 139' % (T, T, T), 7); ok(r[:5] == ["ui"]*3+["uisicura", "ui"], "uscendo bene dalla modalita' senza app si riprova con le app", r)
r = prova(f"[ -s {T}/app.dire ] && cat {T}/app.dire >>{T}/detto && rm {T}/app.dire; [ $n -gt 6 ] && sleep 30; printf meteo >{T}/app.caduta; exit 139", 10); ok(r == ["ui"]*7, "se la colpa e' di un'app si riparte sempre", r); e = open(T+"/ipadui.exit").read(); ok("rc=139) meteo" in e, "e si scrive di quale", e); d = open(T+"/detto").read(); ok(d == "meteo"*6, "ogni volta che riparte l'interfaccia sa chi e' caduta", d)
r = prova(f"[ $n = 1 ] && {{ printf meteo >{T}/app.caduta; exit 139; }}; [ -e {T}/app.dire ] && [ $n = 3 ] && echo vecchio >>{T}/giri; [ $n -gt 3 ] && sleep 30; exit 139", 6); ok("vecchio" not in r and r[:4] == ["ui"]*4, "una caduta gia' detta non resta li'", r)
r = prova("[ $n -gt 4 ] && sleep 30; exit 0", 7); ok(r == ["ui"]*5, "chiusa apposta: si riparte", r)
sys.exit(bad > 0)
