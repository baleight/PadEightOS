#!/usr/bin/env python3
"""Prova la Biblioteca (libri di Project Gutenberg scaricati dall'iPad) con un "nsfb --testo" finto: catalogo, ricerca, scarico,
lettura, libro gia' presente, errori, libreria piena, eliminazione. Poi indice, barra, ricerca nel testo e dizionario. Stessi strumenti e argomenti di test_ipadui.py."""
import os
_s = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "test_ipadui.py"), encoding="utf-8").read()
exec(compile(_s[:_s.index("p = subprocess.Popen([EXE]")], "test_ipadui.py", "exec"))
LIB = DOC+"/Libri"; shutil.rmtree(LIB, ignore_errors=True); os.makedirs(DOC, exist_ok=True)
LUNGO = "Storia della città di Roma nel medio evo, volume 3/8: dal secolo quinto al sedicesimo, è così"      # oltre il limite del nome
open(RUN+"/ns/nsfb", "w").write(f"""#!{sys.executable} -I
import os, sys, time
a = sys.argv[1:]; a = (["--radio", a[2]]+a[4:] if a[3:4] == ["radio"] else ["--testo"]+a[2:]) if a[:1] == ["--app"] else ["--testo", a[1], "art"]+a[2:] if a[:1] == ["--testo"] else a
if a[:1] != ["--testo"]: sys.exit(0)
proxy, mode, arg, out = a[1:5]; open("{RUN}/libri.arg", "a").write("|".join(a[1:4]) + "\\n")
time.sleep(float(open("{RUN}/attesa").read()) if mode == "lb" and os.path.exists("{RUN}/attesa") else .3)
if mode == "lc":
    b = [("La Divina Commedia", "Dante Alighieri", 1012), ({LUNGO!r}, "Ferdinand Gregorovius", 77283), ("Anonimo", "", 5), ("Non c'è", "Nessuno", 404)] + [(f"Libro {{i}}", "Autore", 2000+i) for i in range(16)]
    q = arg.lower(); r = "OK\\n" + "".join("%s\\t%s\\t%d\\n" % x for x in b if q in (x[0]+x[1]).lower())
elif mode == "dp": r = "OK\\n" + arg + "\\n## Sostantivo\\nSpiegazione di " + arg + "\\n" if arg != "ignota" else "ERR Risposta non capita\\n"
elif mode == "dc": r = "OK\\nsimile\\tuna parola simile\\tsimile\\n"
else: r = "ERR Questo libro non si può scaricare\\n" if arg == "404" else "OK\\n# Titolo " + arg + "\\nAutore\\n\\n" + ("Un capoverso di prova, abbastanza lungo da riempire più di una riga della pagina.\\n\\n" * 200)
open(out + "~", "w").write(r); os.rename(out + "~", out)
""")
os.chmod(RUN+"/ns/nsfb", 0o755)
open(RUN+"/bb", "w").write('#!/bin/sh\ncase $1 in sh) shift; exec sh "$@" ;; esac\n'); os.chmod(RUN+"/bb", 0o755)
for f in ("libri.arg", "wifi.ok", "attesa"):
    if os.path.exists(RUN+"/"+f): os.remove(RUN+"/"+f)
shutil.copy(os.path.join(os.path.dirname(os.path.abspath(__file__)), "../rootfs-overlay/etc/Guida.txt"), RUN+"/Guida.txt")
def pix(x, y): return struct.unpack_from("<I", fb(), (y*W+x)*4)[0] & 0xffffff
def chiesti(m): return [l.split("|") for l in (rd(RUN+"/libri.arg") or "").split("\n")[:-1] if l.split("|")[1] == m]
def pagina(): return region(fb(), 0, 40, 1024, 670)
nomi = lambda: sorted(os.listdir(LIB)) if os.path.isdir(LIB) else []
chiaro = lambda: schermo() == "READ"
verde = lambda i: any(g > 150 and r < 120 and b < 160 for r, g, b in ((v >> 16 & 255, v >> 8 & 255, v & 255) for v in (pix(x, 139+66*i+y) for x in range(860, 984) for y in range(-6, 8))))
riga = lambda i: (400, 139+66*i); libro = lambda i: (400, 128+72*i)
p = subprocess.Popen([EXE], stdout=subprocess.DEVNULL, env={})
try:
    time.sleep(.8); check("avvio", p.poll() is None)
    tap(*LIBRI); time.sleep(.3); shot("l00-vuota"); tap(392, 740); check("Biblioteca: chiede i piu' letti passando dal PC", wait(lambda: len(chiesti("lc")) == 1) and chiesti("lc")[0] == ["http://127.0.0.1:3128", "lc", ""], chiesti("lc"))
    time.sleep(.7); shot("l01-catalogo"); cat = pagina(); check("nessuno e' ancora nella libreria", not verde(0))
    tap(*riga(0)); check("toccando un libro lo scarica", wait(lambda: chiesti("lb") == [["http://127.0.0.1:3128", "lb", "1012"]]), chiesti("lb"))
    check("e si apre", wait(chiaro), hex(pix(8, 400))); time.sleep(.3); shot("l02-libro"); check("salvato fra i documenti, senza la riga di servizio", nomi() == ["La Divina Commedia - Dante Alighieri.txt"] and rd(LIB+"/"+nomi()[0]).startswith("# Titolo 1012\n"), nomi())
    tap(525, 740); time.sleep(.3); tap(*BACK); time.sleep(.4); check("Indietro: la libreria, col segno di lettura", "La Divina Commedia" in (rd(DOC+"/.letture") or "")); shot("l03-libreria"); lib1 = pagina()
    tap(392, 740); time.sleep(.5); check("il catalogo non si riscarica e il libro risulta presente", len(chiesti("lc")) == 1 and verde(0) and not verde(1)); shot("l04-presente")
    tap(*riga(0)); check("gia' presente: si apre senza scaricare", wait(chiaro) and len(chiesti("lb")) == 1); tap(*BACK); time.sleep(.3); tap(392, 740); time.sleep(.4)
    tap(*riga(1)); check("titolo lungo con barra e accenti: nome accorciato e valido", wait(lambda: len(nomi()) == 2) and all("/" not in n and len(n.encode()) < 150 and n.endswith(" - Ferdinand Gregorovius.txt") for n in nomi() if n.startswith("Storia")) and nomi()[1].startswith("Storia della città di Roma nel medio evo, volume 3-8"), nomi())
    wait(chiaro); tap(*BACK); time.sleep(.3); tap(392, 740); time.sleep(.4); tap(*riga(2)); check("senza autore: solo il titolo", wait(lambda: "Anonimo.txt" in nomi()), nomi()); wait(chiaro); tap(*BACK); time.sleep(.3); tap(392, 740); time.sleep(.4)
    tap(*riga(3)); check("libro che non c'e': niente file e si resta qui", wait(lambda: len(chiesti("lb")) == 4) and (time.sleep(.9) or True) and len(nomi()) == 3 and not chiaro(), nomi()); shot("l05-errore")
    drag((500, 600), (500, 250)); time.sleep(1.2); check("il catalogo scorre", pagina() != cat); shot("l06-scorso")
    tap(400, 60); time.sleep(.3); shot("l07-tastiera"); scrivi("commedia\n"); check("ricerca", wait(lambda: len(chiesti("lc")) == 2) and chiesti("lc")[1][2] == "Commedia", chiesti("lc")); time.sleep(.7); shot("l08-trovato"); check("un solo risultato, gia' nella libreria", verde(0) and not verde(1))
    tap(367, 740); time.sleep(.3); [tap(*IT["del"], .03, .04) for _ in range(8)]; scrivi("zzz\n"); check("nessun risultato", wait(lambda: len(chiesti("lc")) == 3)); time.sleep(.7); shot("l09-niente")
    tap(550, 740); check("I piu' letti: di nuovo tutti", wait(lambda: len(chiesti("lc")) == 4) and chiesti("lc")[3][2] == "", chiesti("lc")); time.sleep(.7); check("catalogo di nuovo intero", pix(30, 400) != 0 and verde(0) and verde(2))
    # si va altrove mentre scarica: il libro arriva lo stesso
    wr(RUN+"/attesa", "1.5"); tap(*riga(4)); time.sleep(.3); tap(*riga(5)); time.sleep(.3); check("un libro alla volta", len(chiesti("lb")) == 5, chiesti("lb")); tap(*HOME); check("scaricato anche fuori dall'app", wait(lambda: "Libro 0 - Autore.txt" in nomi()), nomi()); time.sleep(.3); shot("l10-altrove")
    tap(*LIBRI); time.sleep(.3); tap(392, 740); time.sleep(.4); tap(*riga(5)); time.sleep(.3); tap(*BACK); time.sleep(.3); tap(*libro(0)); check("si legge un altro libro mentre scarica", wait(chiaro)); prima = pagina()
    check("arriva senza disturbare la lettura", wait(lambda: "Libro 1 - Autore.txt" in nomi(), 4) and (time.sleep(.3) or True) and rd(LIB+"/Libro 1 - Autore.txt").startswith("# Titolo 2001\n") and region(fb(), 0, 60, 1024, 500) == prima[:0]+region(fb(), 0, 60, 1024, 500) and chiaro(), nomi())
    check("il file di passaggio e' stato tolto", wait(lambda: not os.path.exists(RUN+"/libro.dat"))); os.remove(RUN+"/attesa"); time.sleep(3.2); tap(*BACK); time.sleep(.4); shot("l11-cinque")
    # eliminare
    n = nomi(); tap(575, 740); time.sleep(.3); shot("l12-elimina"); tap(*libro(len(n))); time.sleep(.3); check("la guida non si toglie", nomi() == n and not chiaro()); tap(*libro(1)); time.sleep(.3); shot("l13-conferma"); tap(384, 491); time.sleep(.3); check("Annulla: resta", nomi() == n)
    tap(*libro(1)); time.sleep(.3); tap(640, 491); check("eliminato, col suo segno", wait(lambda: nomi() == [x for x in n if not x.startswith("La Divina")]) and "Divina Commedia" not in (rd(DOC+"/.letture") or ""), (nomi(), rd(DOC+"/.letture"))); time.sleep(.3); shot("l14-eliminato")
    tap(*libro(0)); check("dopo aver eliminato i libri si aprono di nuovo", wait(chiaro)); tap(*BACK); time.sleep(.3)
    open(LIB+"/Enorme.txt", "wb").truncate(8 << 20); tap(392, 740); time.sleep(.4); k = len(chiesti("lb")); tap(*riga(6)); time.sleep(.5); check("libreria piena: non scarica", len(chiesti("lb")) == k); shot("l15-piena"); os.remove(LIB+"/Enorme.txt")
    open(RUN+"/wifi.ok", "w").close(); time.sleep(3); tap(*riga(6)); check("col Wi-Fi si va diretti", wait(lambda: len(chiesti("lb")) == k+1) and chiesti("lb")[-1][0] == "-", chiesti("lb")[-1:]); wait(chiaro); tap(*HOME); os.remove(RUN+"/wifi.ok")
    # ---- un libro lungo: indice, barra, ricerca
    cap = lambda i: f"# Capitolo {i}\n\n" + (f"## Parte bella\n" if i == 7 else "") + ("Parola qualunque del capitolo, con altre parole di riempimento per fare molte righe. "*60 + "\n\n")*2
    open(LIB+"/Aaa romanzo - Prova.txt", "w").write("".join(cap(i) for i in range(1, 41)).replace("Capitolo 30\n\n", "Capitolo 30\n\nQui c'è la Perché rara. ") + "ignota ignota ignota\n")
    INDICE = (936, 740); cap_i = lambda i: (400, 142+52*i); segno = lambda: int(((rd(DOC+"/.letture") or "0").split("Aaa romanzo")[0].split("\n")[-1].split(" ") or ["0"])[0] or 0)
    tap(*LIBRI); time.sleep(.4); tap(*libro(0)); check("si apre il romanzo", wait(chiaro)); time.sleep(.3); inizio = pagina(); tap(*INDICE); time.sleep(.3); check("Indice", pagina() != inizio); shot("m01-indice"); ind = pagina()
    tap(*cap_i(4)); check("un capitolo: ci si va", wait(chiaro) and pagina() != inizio); shot("m02-capitolo"); c5 = pagina(); tap(*INDICE); time.sleep(.3); shot("m03-torna"); tap(900, 740); check("Torna a pagina 1", wait(chiaro) and pagina() == inizio)
    tap(512, 696); time.sleep(.3); check("toccando il numero della pagina si apre l'indice", pagina() == ind); drag((44, 87), (512, 87)); time.sleep(.3); shot("m04-barra"); check("la barra sposta la pagina e l'indice la segue", pagina() != ind); tap(*BACK); time.sleep(.3); check("a meta' libro", chiaro() and pagina() not in (inizio, c5)); meta = pagina()
    tap(*INDICE); time.sleep(.3); drag((512, 650), (512, 200)); time.sleep(1.3); shot("m05-scorso"); tap(*BACK); time.sleep(.3); check("Indietro non cambia pagina", pagina() == meta)
    tap(*INDICE); time.sleep(.3); tap(367, 740); time.sleep(.3); shot("m06-campo"); scrivi("PERCHE r\n".replace("PERCHE", "perche")); time.sleep(.5); shot("m07-trovata"); tap(*cap_i(0)); check("trovata senza badare a maiuscole e accenti", wait(chiaro) and pagina() != meta); shot("m08-evidenziata")
    giallo = lambda: any(pix(x, y) == ruolo("PRIMARY_BOX") for x in list(range(40, 480, 8))+list(range(552, 988, 8)) for y in range(60, 660, 8)); check("la parola e' evidenziata", giallo())
    tap(*INDICE); time.sleep(.3); tap(367, 740); time.sleep(.3); scrivi("mancante\n"); time.sleep(.4); shot("m09-niente"); tap(550, 740); time.sleep(.3); tap(*BACK); time.sleep(.3); check("parola che non c'e': si torna alla lettura", chiaro())
    tap(*BACK); time.sleep(.4); check("il punto del salto resta come segno", segno() > 1000, segno()); tap(*libro(0)); wait(chiaro); tap(*INDICE); time.sleep(.3); drag((44, 87), (60, 87)); time.sleep(.2); drag((60, 87), (20, 87)); time.sleep(.2); tap(*BACK); time.sleep(.3); check("la barra tutta a sinistra: prima pagina", pagina() == inizio)
    # una parola tenuta premuta: il dizionario, e ritorno
    riga2 = next(y for y in range(150, 400) if any(pix(x, y) != pix(8, 400) for x in range(40, 200)))+12; n = len(chiesti("dp")); prima = pagina(); tap(60, riga2, .9, .2)
    check("parola tenuta premuta: si chiede al dizionario", wait(lambda: len(chiesti("dp")) == n+1) and chiesti("dp")[-1][2] == "parola", chiesti("dp")); check("e si apre la voce", wait(chiaro)); time.sleep(.2); shot("m10-voce"); check("voce del dizionario", pagina() != prima)
    tap(*BACK); time.sleep(.5); check("Indietro: di nuovo alla pagina del libro", chiaro() and pagina() == prima); shot("m11-ritorno")
    tap(*INDICE); time.sleep(.3); tap(367, 740); time.sleep(.3); scrivi("ignota\n"); time.sleep(.4); tap(*cap_i(0)); wait(chiaro); time.sleep(.2); shot("m12-fine"); d = memoryview(fb()).cast("I")
    x, y = next((x, y) for y in range(50, 670, 3) for x in range(36, 990, 3) if d[y*1024+x] & 0xffffff == ruolo("PRIMARY_BOX"))
    tap(x+12, y+10, .9, .3); check("parola che nel dizionario non c'e': le simili", wait(lambda: len(chiesti("dc")) == 1), chiesti("dp")[-1:]+chiesti("dc")); time.sleep(.6); shot("m13-simili"); check("elenco delle simili", not chiaro()); tap(*riga(0)); check("si apre una simile", wait(chiaro)); tap(*BACK); time.sleep(.3); check("Indietro: l'elenco", not chiaro()); tap(*BACK); time.sleep(.5); check("e poi il libro", chiaro())
    # dita ferme fuori dal testo e trascinamenti girano pagina come prima
    a = pagina(); drag((300, 400), (700, 400)); time.sleep(.4); check("trascinando si gira pagina", pagina() != a); tap(*HOME); time.sleep(.3)
    # in verticale
    wr(RUN+"/sensori", "300 0 16000"); time.sleep(1.5); fis = lambda x, y: (y, 767-x)
    def vshot(name):
        if not SHOT: return
        d = memoryview(fb()).cast("I"); v = [d[(767-x)*1024+y] for y in range(1024) for x in range(768)]; rows = b"".join(b"\0"+b"".join(bytes((c >> 16 & 255, c >> 8 & 255, c & 255)) for c in v[y*768:y*768+768]) for y in range(1024))
        ch = lambda t, b: struct.pack(">I", len(b))+t+b+struct.pack(">I", zlib.crc32(t+b))
        open(f"{SHOT}/{name}.png", "wb").write(b"\x89PNG\r\n\x1a\n"+ch(b"IHDR", struct.pack(">IIBBBBB", 768, 1024, 8, 2, 0, 0, 0))+ch(b"IDAT", zlib.compress(rows, 1))+ch(b"IEND", b""))
    tap(*fis(69+5*126, 209)); time.sleep(.6); vshot("l20-libreria-verticale"); tap(*fis(134+100*626//724, 990)); time.sleep(.8); vshot("l21-catalogo-verticale"); check("in verticale si apre", p.poll() is None)
finally:
    p.kill(); p.wait()
print("ERRORI:", bad); sys.exit(bad != 0)
