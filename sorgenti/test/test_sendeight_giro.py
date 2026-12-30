#!/usr/bin/env python3
"""Prova l'app SendEight: il nome, righe rotte dal programma, in verticale, uscire mentre arriva, il programma che muore. Il programma finto e gli attrezzi sono quelli di test_sendeight.py; stessi argomenti di test_ipadui.py."""
import os
_t = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "test_sendeight.py"), encoding="utf-8").read()
exec(compile(_t[:_t.index("try:\n")], "test_sendeight.py", "exec"))
try:
    time.sleep(.8); tap(*bt("SendEight")); check("si apre", wait(lambda: ON in ids()), ids()); wait(lambda: ult("r") == "r1")
    # ---- nome, verticale, guasti
    tap(*bi(V)); time.sleep(.3); tap(*bi(NOME)); time.sleep(.4); [tap(*KEY["\b"], .03, .05) for _ in range(6)]; typ("casa\n"); check("il nome si cambia, si salva e vale subito", wait(lambda: (ult("AVVIO") or "").lower().startswith("avvio casa|")) and rd(DOC+"/.sendeight/nome").lower() == "casa", cm()[-3:])
    for x in ("Q", "q\t9\t1\tz", "G", "F\t1", "D\tx", "T", "Z\tboh", "q\t-1\t\t", "G\tr\tx\ty"): di(x)
    check("righe rotte: resta in piedi", alive()); 
    if NO in ids(): tap(*bi(NO)); di("X\tno")
    if VIA in ids(): tap(*bi(VIA))
    gira(0, 16000); time.sleep(.6); shot("se15-verticale"); check("in verticale si tocca bene", *bello()); tap(*bi(V+2)); time.sleep(.4); shot("se16-verticale-ricevuti"); check("anche i ricevuti", *bello()); gira(-16000, 0)
    di("Q\t1\t5\tAnna", "q\t0\t5\ta.txt"); tap(*bi(SI)); tap(*HOME); check("uscendo mentre arriva si chiude tutto", wait(lambda: not vivo())); tap(*bt("SendEight")); check("e si riapre", wait(vivo) and wait(lambda: V in ids()))
    subprocess.run(["pkill", "-9", "-f", RUN+"/ns/se"]); time.sleep(1); check("il programma muore: l'interfaccia no", alive()); shot("se17-morto"); check("nessuna uscita dell'interfaccia", alive())
finally:
    p.kill(); p.wait(); subprocess.run(["pkill", "-f", RUN+"/"])
print("ERRORI:", bad); sys.exit(bad != 0)
