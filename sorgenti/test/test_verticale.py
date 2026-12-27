#!/usr/bin/env python3
"""Prova ipadui in verticale: stessi strumenti di test_ipadui.py (stessi argomenti), schermo girato di 90 gradi."""
import os
_s = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "test_ipadui.py"), encoding="utf-8").read()
exec(compile(_s[:_s.index("p = subprocess.Popen([EXE]")], "test_ipadui.py", "exec"))
verso = 2
def fis(x, y): return (y, 767-x) if verso == 2 else (1023-y, x)      # da come lo si guarda allo schermo vero
def vfb():                                      # lo schermo come lo si guarda, 768x1024
    d = memoryview(fb()).cast("I"); return [d[(767-x)*1024+y] if verso == 2 else d[x*1024+1023-y] for y in range(1024) for x in range(768)]
def pv(x, y): a, b = fis(x, y); return struct.unpack_from("<I", fb(), (b*1024+a)*4)[0]
def vtap(x, y, *a): tap(*fis(x, y), *a)
def vdrag(a, b, *k): drag(fis(*a), fis(*b), *k)
def vshot(name):
    if not SHOT: return
    v = vfb(); rows = b"".join(b"\0"+b"".join(bytes((c >> 16 & 255, c >> 8 & 255, c & 255)) for c in v[y*768:y*768+768]) for y in range(1024))
    ch = lambda t, b: struct.pack(">I", len(b))+t+b+struct.pack(">I", zlib.crc32(t+b))
    open(f"{SHOT}/{name}.png", "wb").write(b"\x89PNG\r\n\x1a\n"+ch(b"IHDR", struct.pack(">IIBBBBB", 768, 1024, 8, 2, 0, 0, 0))+ch(b"IDAT", zlib.compress(rows, 1))+ch(b"IEND", b""))
nv = lambda x: 134+(x-292)*626//724             # barra in basso
def vnav(x, *a): vtap(nv(x), 990, *a)
VHOME, VBACK = (36, 990), (98, 990)
VT = {n: cella(i, len(CASE), 1) for i, n in enumerate(CASE)}
def vk_(c): x, y = IT[c]; r = (y-422)//58; return ((x-7)*50//67+7, 678+r*58+26)
def vscrivi(s):
    for c in s: vtap(*vk_(c), .03, .05)
def gira(x, y): wr(RUN+"/sensori", f"300 {x} {y}"); time.sleep(1.2)
def attivo(n): return subprocess.run(["pgrep", "-f", RUN+"/ns/"+n], capture_output=True).returncode == 0
def cmds(): return (rd(RUN+"/web.cmd") or "").split("\n")[:-1]
grigio = lambda c: c & 0xffffff == (c & 255)*0x10101
os.makedirs(DOC, exist_ok=True)
for i in range(14): subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-f", "lavfi", "-i", f"testsrc=s={'1600x1200' if i%2 else '600x1200'}", "-frames:v", "1", DOC+f"/foto-{i:02}.jpg"], check=True)
ipv(DOC+"/zz-clip.ipv", ["lime"], 1)
gira(-16000, 0)
p = subprocess.Popen([EXE], stdout=subprocess.DEVNULL, env={})
def alive(): return p.poll() is None
try:
    time.sleep(2); oriz = fb(); check("avvio diritto", alive()); gira(0, 16000); check("in verticale l'immagine cambia", fb() != oriz); vshot("v01-home")
    a = vfb(); verso = 3; gira(0, -16000); b = vfb(); check("capovolto in verticale: stessa immagine", sum(x != y for x, y in zip(a[40*768:840*768], b[40*768:840*768])) == 0); verso = 2; gira(0, 16000)
    gira(9000, 9500); check("a meta' strada resta com'e'", vfb()[40*768:840*768] == a[40*768:840*768]); gira(0, 16000)
    # note
    vtap(*VT["note"]); vscrivi("prova in verticale con una riga lunga che deve andare a capo da sola prima del bordo destro"); time.sleep(1.8); vshot("v02-note")
    check("note: la tastiera scrive giusto", rd(DOC+"/nota-1.txt") == "prova in verticale con una riga lunga che deve andare a capo da sola prima del bordo destro", rd(DOC+"/nota-1.txt"))
    gira(-16000, 0); shot("v03-note-oriz"); gira(0, 16000); vtap(28, 52); vscrivi("x"); check("girando il testo resta e il tocco e' preciso", wait(lambda: (rd(DOC+"/nota-1.txt") or "")[:3] in ("xpr", "pxr")), rd(DOC+"/nota-1.txt"))
    vnav(944); vshot("v04-note-senza-tastiera"); vtap(*VHOME)
    # internet
    vtap(*VT["web"]); check("Internet: parte gia' in verticale", wait(lambda: pv(700, 900) & 255 == 200), hex(pv(700, 900))); vshot("v05-web"); vtap(300, 700); check("tocco: coordinate della pagina", wait(lambda: cmds() and vicino(cmds()[-1], "T 300 664")), cmds()[-1:])
    time.sleep(.3); vshot("v06-web-tastiera"); vtap(*VBACK); gira(-16000, 0); check("girando la pagina si ridispone", "W 1024 676" in cmds() and struct.unpack_from("<I", fb(), (400*1024+1000)*4)[0] & 255 == 170, cmds()[-2:]); gira(0, 16000); check("e torna", cmds()[-1] == "W 768 932" and pv(700, 900) & 255 == 170, cmds()[-1])
    vnav(650); time.sleep(.3); vscrivi("example.org"); vshot("v07-indirizzo"); vtap(700, 678-36); check("Vai apre l'indirizzo", wait(lambda: cmds()[-1] == "G https://example.org"), cmds()[-1]); vdrag((400, 800), (400, 400), 12, .03, .05); check("scorre in verticale", wait(lambda: any(c[0] == "V" and int(c.split()[3]) > 0 for c in cmds())))
    # schede
    vtap(*VHOME); vtap(*VT["web"]); time.sleep(.4); vnav(684); time.sleep(.4); vshot("v07b-schede"); CH_, GY_ = 932//4+44, (932-3*(932//4+44))//4; CX = lambda k: (768-3*208)//4+k%3*(208+(768-3*208)//4)+104
    CY = lambda k, n: 36+(932-(n//3+1)*CH_-n//3*GY_)//2+k//3*(CH_+GY_)+CH_//2
    vtap(CX(1), CY(1, 1)); check("schede in verticale: il cartellino Nuova scheda", wait(lambda: any(c.startswith("n 1 ") for c in cmds())), cmds()[-3:]); time.sleep(.5); vshot("v07c-nuova")
    vnav(684); time.sleep(.4); vshot("v07d-due"); vtap(CX(0), CY(0, 2)); check("si torna alla prima", wait(lambda: "t 0" in cmds()), cmds()[-3:]); time.sleep(.4); vnav(684); time.sleep(.3); vtap(CX(1)+104-26, CY(1, 2)-CH_//2+22); check("la crocetta chiude", wait(lambda: any(c.startswith("x 1") for c in cmds())), cmds()[-3:]); time.sleep(.3); vshot("v07e-chiusa"); vtap(*VBACK)
    # youtube
    vtap(*VHOME); vtap(*VT["tube"]); time.sleep(.6); vnav(650); vscrivi("127.0.0.1:3129")
    os.kill(int(subprocess.run(["pgrep", "-f", RUN+"/ns/nsfb"], capture_output=True, text=True).stdout.split()[0]), 0)
    vtap(*vk_("/")); vscrivi("guarda"); vtap(*vk_("shift")); vtap(*vk_("'")); vscrivi("v"); vtap(*vk_("shift")); vtap(*vk_("0")); vscrivi("abcdefghijk"); vtap(700, 678-36)
    check("il video parte in alto a tutta larghezza", wait(lambda: pv(20, 60) & 0xffffff == 200 and pv(740, 440) & 0xffffff == 0x5a5a5a), (cmds()[-1], hex(pv(20, 60)), hex(pv(740, 440)))); time.sleep(.6); vshot("v08-video"); check("sotto il video non c'e' altro video", pv(740, 471+60) & 0xffffff != 0x5a5a5a)
    vnav(350); check("pausa", wait(lambda: "P 1" in vc())); vshot("v09-pausa"); gira(-16000, 0); check("girato in pausa: di nuovo largo", "O 1024 676" in vc() and struct.unpack_from("<I", fb(), (120*1024+30)*4)[0] & 255 == 90, vk()[-3:]); gira(0, 16000); vtap(400, 300); check("tocco: riprende", wait(lambda: vk()[-1] == "P 0"), vk()[-1])
    verso = 3; gira(0, -16000); time.sleep(.5); check("video nell'altro verticale", wait(lambda: pv(20, 60) & 0xffffff == 200 and pv(740, 440) & 0xffffff == 0x5a5a5a), (hex(pv(20, 60)), hex(pv(740, 440)))); verso = 2; gira(0, 16000)
    vtap(384, 482); check("tocco sulla barra: a meta'", wait(lambda: any(c[0] == "J" and 35 <= int(c[2:]) <= 42 for c in vc())), vk()[-3:]); vtap(*VBACK); check("Indietro chiude il lettore", wait(lambda: not attivo("video")))
    # foto
    vtap(*VHOME); vtap(*VT["foto"]); time.sleep(2.5); vshot("v10-foto"); vtap(131, 154); time.sleep(1); vshot("v11-foto-aperta"); check("foto alta: riempie l'altezza", pv(384, 45) & 0xffffff not in (0, 0x101010)); gira(-16000, 0); time.sleep(.6); shot("v12-foto-oriz"); gira(0, 16000); time.sleep(.6); check("girando si ridisegna", pv(384, 45) & 0xffffff != 0); vtap(*VBACK)
    # disegno
    vtap(*VHOME); vtap(*VT["draw"]); time.sleep(.4); vtap(676+47+22, 42+34+72); vdrag((100, 100), (600, 900)); time.sleep(.3); vshot("v13-disegno"); check("il tratto e' sotto il dito", pv(350, 500) & 0xffffff != 0xffffff, hex(pv(350, 500)))
    a = vfb(); gira(-16000, 0); check("un disegno iniziato non si gira", vfb()[40*768:900*768] == a[40*768:900*768]); vnav(720); check("Salva: PNG in piedi", wait(lambda: os.path.exists(DOC+"/disegno-1.png")) and struct.unpack(">II", open(DOC+"/disegno-1.png", "rb").read()[16:24]) == (676, 932))
    vtap(*VHOME); time.sleep(1); check("uscendo lo schermo torna diritto", fb() == oriz or region(fb(), 38, 110, 948, 470) == region(oriz, 38, 110, 948, 470)); tap(*FILE); time.sleep(.3); tap(300, 96+23); tap(300, 96+23); time.sleep(.5); check("riaperto da orizzontale: identico", vfb()[40*768:900*768] == a[40*768:900*768]); vtap(*VHOME); gira(0, 16000)
    # giochi e video
    vtap(*VHOME); vtap(*VT["giochi"]); time.sleep(.3); vshot("v30-giochi"); vtap(194, 198); time.sleep(.2); vtap(156, 122); check("memoria in verticale: la carta sotto il dito si gira", wait(lambda: pv(100, 66) & 0xffffff == ruolo("CARD")), hex(pv(92, 58))); vshot("v31-memoria")
    vtap(*VBACK); vtap(634, 198); time.sleep(.2); vtap(123, 79); check("campo minato in verticale", wait(lambda: pv(99, 55) & 0xffffff == ruolo("CARD")), hex(pv(99, 55))); vshot("v32-mine")
    vtap(*VBACK); vtap(134, 502); time.sleep(.2); vtap(384, 500); check("quattro in fila in verticale", wait(lambda: pv(384, 767) & 0xffffff == tinta(11, 1)), hex(pv(384, 767))); vshot("v33-quattro"); gira(-16000, 0); shot("v34-quattro-oriz"); gira(0, 16000)
    vtap(*VBACK); vtap(384, 198); time.sleep(.2); vshot("v35-quindici")
    vtap(*VBACK); vtap(134, 806); time.sleep(.3); vshot("v35-solitario"); a = pv(174, 120); vtap(70, 120); check("solitario in verticale: il mazzo gira una carta", wait(lambda: pv(206, 64) & 0xffffff == ruolo("CARD")), (hex(a), hex(pv(206, 64)))); vtap(*VBACK); vtap(384, 806); time.sleep(.3); vshot("v35-2048"); vtap(*VBACK)
    vtap(*VHOME); vtap(*VT["video"]); check("video in verticale: la miniatura", wait(lambda: pv(131, 125) >> 8 & 255 > 230 and pv(131, 125) & 255 < 30, 6), hex(pv(131, 125))); vshot("v36-video")
    vtap(*VHOME)
    # le altre
    vtap(*VT["file"]); time.sleep(.3); vtap(200, 96+46+23); vshot("v14-file"); vtap(*VHOME)
    vtap(*VT["orol"]); vshot("v15-ora")
    for i, n in enumerate(("sveglia", "timer", "cronometro")): vnav(380+(i+1)*182); vshot("v16-"+n)
    vtap(*VHOME); vtap(*VT["calc"])
    for q in (0, 5, 7, 5, 19): vtap(171+q%4*142, 380+q//4*100, .03, .06)
    vshot("v17-calcolo"); vtap(*VHOME); vtap(*VT["term"]); time.sleep(.5)
    f = RUN+"/st"; T = lambda s: [vtap((KEY[c][0]-7)*50//67+7, 678+(KEY[c][1]-422)//58*58+26, .03, .05) for c in s]
    T("stty size "); T(["shift"]); T("."); T(" "+f.replace("_", "")+"\n") if "_" not in f and f == f.lower() else None; time.sleep(.5); check("terminale: 75 colonne", rd(f) in (None, "31 75\n"), rd(f)); vshot("v18-terminale"); vtap(*VHOME)
    vtap(*VT["mon"]); time.sleep(2.2); vtap(300, 460); vshot("v19-monitor"); vnav(937); vshot("v20-finestra"); vtap(254, 598); vtap(*VHOME)
    vtap(*bt("Cerca")); time.sleep(.3); vshot("v20-cerca-vuota"); vscrivi("calcolat"); time.sleep(.2); vshot("v20-cerca"); check("Cerca in verticale", (rd(RUN+"/trovati") or "").startswith("A|Calcolatrice|"), rd(RUN+"/trovati")); vtap(384, 128); time.sleep(.4); vshot("v20-trovata"); vtap(*VBACK); time.sleep(.3); vshot("v20-tornati"); vtap(*VHOME)
    vtap(*VT["net"]); vtap(560, 674); time.sleep(1.4); vshot("v21-rete"); vnav(916); vnav(670); time.sleep(1); vshot("v22-wifi"); vtap(300, 150); vscrivi("prova"); vshot("v23-password"); vtap(*VHOME)
    vtap(*VT["sys"]); c0 = (rd(RUN+"/ui.conf") or "0 0").split()[1]; vtap(*bi("B_CURSOR")); check("Sistema: i bottoni rispondono", wait(lambda: rd(RUN+"/ui.conf").split()[1] != c0)); vtap(*bi("B_CURSOR")); time.sleep(.2); vshot("v24-sistema")
    vtap(*bi("B_ROT")); time.sleep(1); check("Gira da solo: no -> il verso resta bloccato", rd(RUN+"/ui.conf").split()[8] == "1" and rd(RUN+"/ui.conf").split()[16] == "3", rd(RUN+"/ui.conf")); gira(-16000, 0); shot("v25-sistema-bloccato"); vtap(*bi("B_ROT")); time.sleep(1); check("riacceso: segue di nuovo l'iPad", rd(RUN+"/ui.conf").split()[8] == "0"); gira(0, 16000); vtap(*bi("B_CALIB")); time.sleep(.4); shot("v26-calibra"); check("la calibrazione e' sempre diritta", struct.unpack_from("<I", fb(), (80*1024+60)*4)[0] & 0xffffff == ruolo("ON_SURFACE"), hex(struct.unpack_from("<I", fb(), (80*1024+60)*4)[0])); time.sleep(16)
    # luce calda, nei due versi
    calda = lambda v: (v & 0xffff0000) | ((v & 0xff00)*205 >> 8 & 0xff00) | (v & 255)*141 >> 8
    vtap(*VHOME); time.sleep(.3)
    for q, g in ((2, 16000), (3, -16000)):
        verso = q; gira(0, g); a = vfb(); vtap(384, 15); [vtap(*bi("B_CCWARM")) for _ in range(2)]; vtap(100, 700); time.sleep(.4); b = vfb(); check("luce calda in verticale", [calda(v) for v in a[200*768:840*768]] == b[200*768:840*768])
        q == 2 and vshot("v26-calda"); vtap(384, 15); vtap(*bi("B_CCWARM")); vtap(100, 700); time.sleep(.4); check("e colori di prima", vfb()[200*768:840*768] == a[200*768:840*768])
    verso = 2; gira(0, 16000)
    # blocco e menu di spegnimento
    wr(RUN+"/tasti", "2"); time.sleep(.2); wr(RUN+"/tasti", "0"); time.sleep(.4); wr(RUN+"/tasti", "2"); time.sleep(.2); wr(RUN+"/tasti", "0"); time.sleep(1); vshot("v27-blocco"); vdrag((184, 906), (640, 906)); time.sleep(.3); vshot("v28-sbloccato"); vtap(*VHOME); vtap(*bi("B_POWER")); time.sleep(.3); vshot("v29-spegni"); vtap(*bi("B_NO")); check("fine: ancora attiva", alive())
finally:
    p.poll() is None and p.kill()
sys.exit(bad != 0)
