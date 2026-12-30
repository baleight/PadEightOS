#!/usr/bin/env python3
"""Prova l'app SendEight con un programma "se" finto (quello vero: test_sendeight_rete.py): ricevere, rifiutare, testi, salvare nei Documenti, mandare file e testi,
dispositivi vicini, uscite a meta'. Qui si riceve; test_sendeight_manda.py e test_sendeight_giro.py prendono da qui l'inizio, fino a "try:". Stessi strumenti e argomenti di test_ipadui.py."""
import os
_s = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "test_ipadui.py"), encoding="utf-8").read()
exec(compile(_s[:_s.index("p = subprocess.Popen([EXE]")], "test_ipadui.py", "exec"))
shutil.rmtree(DOC, ignore_errors=True); os.makedirs(DOC); os.makedirs(RUN+"/arc", exist_ok=True); open(DOC+"/lettera.txt", "w").write("cara Anna"); open(DOC+"/foto.jpg", "wb").write(b"x"*2000)
CMD, DI = RUN+"/se.cmd", RUN+"/se.di"; RIC = RUN+"/ricevuti"
with open(RUN+"/ns/se", "w") as f: f.write(f"""#!{sys.executable} -I
import os, sys, threading, time
open({CMD!r}, "a").write("AVVIO "+"|".join(sys.argv[1:])+"\\n"); os.makedirs(sys.argv[2], exist_ok=True)
def di(s): os.write(3, (s+"\\n").encode())
def leggi():                                    # la prova detta le righe in un file
    while 1:
        if os.path.exists({DI!r}): t = open({DI!r}, encoding="utf-8").read(); os.remove({DI!r}); os.write(3, t.encode())
        time.sleep(.03)
di("P"); di("W\\t10.0.0.7"); threading.Thread(target=leggi, daemon=True).start()
for l in sys.stdin: open({CMD!r}, "a").write(l)
""")
os.chmod(RUN+"/ns/se", 0o755)
def cm(): return (rd(CMD) or "").split("\n")[:-1]
def ult(k): return next((c for c in reversed(cm()) if c.startswith(k)), None)
def di(*r): wr(DI, "".join(x+"\n" for x in r)); wait(lambda: not os.path.exists(DI)); time.sleep(.35)
def vivo(): return subprocess.run(["pgrep", "-f", RUN+"/ns/se"], capture_output=True).returncode == 0
def ids(): return [b[0] for b in pulsanti()]
B = 2000+1600; V, ON, SI, NO, FERMA, COPIA, VIA, NOME, FILE, TESTO, VUOTA, CERCA, IND, APRI, SALVA, TUTTI, DEL, DELSI, DV = [B+i for i in (1, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21)]; RC = DV+24
FP = "AB"*32; ANNA = f"D\t{FP}\t10.0.0.9\t53317\thttps\tmobile\tTelefono di Anna"
def gira(x, y): wr(RUN+"/sensori", f"300 {x} {y}"); time.sleep(1.2)
def arriva(i, nome, dati, dove=None): q = dove or f"{RUN}/sendeight/r0.{i}"; open(q, "wb").write(dati); return f"F\t{i}\t{q}\t{nome}"
def bello(): a = [b for b in pulsanti() if b[0] >= B]; return all(b[4] >= 48 and b[5] >= 44 and b[2] >= 0 and b[2]+b[4] <= max(W, H) for b in a), a
gira(-16000, 0)
p = subprocess.Popen([EXE], stdout=subprocess.DEVNULL, env={})
def alive(): return p.poll() is None
try:
    time.sleep(.8); check("a riposo il programma non gira", not vivo()); tap(*bt("SendEight")); check("si apre", wait(lambda: ON in ids()), ids()); check("parte il programma, coi suoi posti", wait(lambda: ult("AVVIO") == f"AVVIO iPad|{RUN}/sendeight|{DOC}/.sendeight|{DOC}|{RUN}/arc"), cm())
    check("riceve, e dice quanto: 160000 KB liberi meno 60 MB", wait(lambda: ult("r") == "r1" and ult("m") == "m 100000000"), cm()); time.sleep(.4); shot("se01-ricevi"); check("si tocca bene", *bello())
    tap(*bi(ON)); check("spento", wait(lambda: ult("r") == "r0"), cm()); shot("se02-spento"); tap(*bi(ON)); check("riacceso", wait(lambda: ult("r") == "r1"))
    # ---- quanto ci sta: conta anche il posto fra i file, meno quello per salvare i Documenti
    prima_ = rd(RUN+"/memoria.stato"); wr(RUN+"/memoria.stato", "ok 6000000 30171136\n"); wr(PROC+"/posto", "50000\n"); check("se il posto fra i file cala lo dice da sola", wait(lambda: ult("m") == "m 37200000", 6), ult("m"))
    wr(PROC+"/posto", "9000\n"); check("e senza posto non si riceve niente", wait(lambda: ult("m") == "m 0", 6), ult("m")); os.remove(PROC+"/posto"); wr(RUN+"/memoria.stato", prima_) if prima_ else os.remove(RUN+"/memoria.stato"); check("poi torna come prima", wait(lambda: ult("m") == "m 100000000", 6), ult("m"))
    # ---- ricevere
    di("Q\t7\t5300000\tTelefono di Anna", *[f"q\t{i}\t1000\tfoto {i}.jpg" for i in range(7)]); check("chiede il permesso", SI in ids() and NO in ids(), ids()); shot("se03-chiede"); tap(*bi(V+1)); check("intanto non si cambia pagina", SI in ids())
    tap(*bi(NO)); check("rifiutato", wait(lambda: cm()[-1] == "n"), cm()); di("X\tRifiutato"); check("e si torna pronti", ON in ids(), ids())
    di("Q\t2\t3000\tTelefono di Anna", "q\t0\t2000\tmare.jpg", "q\t1\t1000\tnote.txt"); tap(*bi(SI)); check("accettato", wait(lambda: ult("s") == "s") and FERMA in ids(), cm()); di("G\tr\t1500\t3000"); time.sleep(1.6); di("G\tr\t2000\t3000"); shot("se04-arriva")
    di(arriva(0, "mare.jpg", b"m"*2000), arriva(1, "note.txt", b"n"*1000), "K\tr"); check("i file sono arrivati, e sono nostri", sorted(os.listdir(RIC)) == ["mare.jpg", "note.txt"] and not os.listdir(RUN+"/sendeight"), os.listdir(RIC)); check("si vedono in Ricevuti", RC in ids() and RC+1 in ids(), ids()); shot("se05-ricevuti"); check("si toccano bene", *bello())
    di("Q\t1\t5\tTelefono di Anna", "q\t0\t5\tmare.jpg"); tap(*bi(SI)); di(arriva(0, "mare.jpg", b"altro"), "K\tr"); check("stesso nome: nessuno si copre", open(RIC+"/mare.jpg").read(1) == "m" and open(RIC+"/mare (2).jpg").read() == "altro", os.listdir(RIC))
    open(RUN+"/segreto", "w").write("s"); di("Q\t1\t5\tX"); tap(*bi(SI)); di(f"F\t0\t{RUN}/segreto\tpreso", f"F\t0\t{RUN}/sendeight/../segreto\tpreso", arriva(1, "../fuori", b"1"), arriva(2, ".nascosto", b"1")); check("percorsi strani dal programma: ignorati", os.path.exists(RUN+"/segreto") and len(os.listdir(RIC)) == 3 and not os.path.exists(RUN+"/fuori"), os.listdir(RIC))
    os.symlink(RUN+"/segreto", RUN+"/sendeight/r9.9"); di(f"F\t0\t{RUN}/sendeight/r9.9\tlink"); check("e i collegamenti anche", len(os.listdir(RIC)) == 3, os.listdir(RIC)); tap(*bi(FERMA)); check("Annulla", wait(lambda: cm()[-1] == "a"), cm()[-3:]); di("X\tAnnullato")
    # ---- salvare
    tap(*bi(V+2)); time.sleep(.3); n = sorted(os.listdir(RIC)); tap(*bi(RC)); tap(*bi(SALVA)); check("salvato nei Documenti", wait(lambda: len(os.listdir(RIC)) == 2 and len([x for x in os.listdir(DOC) if x[0] != "."]) == 3), (os.listdir(RIC), os.listdir(DOC)))
    wr(RUN+"/memoria.stato", "ok 100 1048577\n"); open(DOC+"/pieno.bin", "wb").write(os.urandom(1_100_000)); a = len(os.listdir(RIC)); tap(*bi(RC)); tap(*bi(SALVA)); time.sleep(.4); check("se i Documenti sono pieni non si salva", len(os.listdir(RIC)) == a, os.listdir(RIC)); shot("se06-pieno"); os.remove(DOC+"/pieno.bin"); os.remove(RUN+"/memoria.stato")
    tap(*bi(DEL)); time.sleep(.4); shot("se06b-elimina"); tap(*bi("B_YES")); check("eliminato, dopo la domanda", wait(lambda: len(os.listdir(RIC)) == a-1), os.listdir(RIC))
    # ---- un testo
    di("T\tTelefono di Anna\tciao\\nguarda https://esempio.it \\\\o/"); check("un testo arrivato", COPIA in ids(), ids()); shot("se07-testo"); tap(*bi(COPIA)); time.sleep(.3); tap(*bi(VIA)); check("chiuso", wait(lambda: ON in ids()))
finally:
    p.kill(); p.wait(); subprocess.run(["pkill", "-f", RUN+"/"])
print("ERRORI:", bad); sys.exit(bad != 0)
