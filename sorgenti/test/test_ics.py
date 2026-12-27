#!/usr/bin/env python3
"""Prova gli inviti .ics (desktop/ics.h) aperti da File, e l'elenco delle pagine viste di recente in Internet. Stessi strumenti e argomenti di test_ipadui.py."""
import os
_s = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "test_ipadui.py"), encoding="utf-8").read()
exec(compile(_s[:_s.index("p = subprocess.Popen([EXE]")], "test_ipadui.py", "exec"))
import datetime as dt
shutil.rmtree(DOC, ignore_errors=True); os.makedirs(DOC); oggi = dt.date.today(); fra = lambda n: oggi+dt.timedelta(days=n); D = lambda d: d.strftime("%Y%m%d")
ev = lambda *r: "BEGIN:VEVENT\r\nUID:x\r\n"+"".join(x+"\r\n" for x in r)+"BEGIN:VALARM\r\nTRIGGER:-PT15M\r\nDESCRIPTION:no\r\nSUMMARY:sveglia\r\nEND:VALARM\r\nEND:VEVENT\r\n"
cal = lambda *e, metodo="REQUEST": "BEGIN:VCALENDAR\r\nVERSION:2.0\r\nMETHOD:"+metodo+"\r\nBEGIN:VTIMEZONE\r\nTZID:Europe/Rome\r\nBEGIN:STANDARD\r\nDTSTART:19701025T030000\r\nEND:STANDARD\r\nEND:VTIMEZONE\r\n"+"".join(e)+"END:VCALENDAR\r\n"
luglio = dt.date(oggi.year+1, 7, 1); gennaio = dt.date(oggi.year+1, 1, 20); sett = fra(-20)
FILE_ = [
    ("a.ics", cal(ev(f"DTSTART;TZID=Europe/Rome:{D(fra(3))}T153000", f"DTEND;TZID=Europe/Rome:{D(fra(3))}T170000", "SUMMARY:Riunione\\, con pi\r\n ù persone", "LOCATION:Sala A\\nprimo piano"))),
    ("b.ics", cal(ev(f"DTSTART:{D(gennaio)}T120000Z", "SUMMARY:Inverno"), ev(f"DTSTART:{D(luglio)}T120000Z", "SUMMARY:Estate"), ev(f"DTSTART;TZID=America/New_York:{D(luglio)}T090000", "SUMMARY:Lontano"), ev(f"DTSTART;TZID=Europe/London:{D(luglio)}T090000", "SUMMARY:Londra"), ev(f'DTSTART;TZID="(UTC+01:00) Amsterdam, Berlin, Rome":{D(luglio)}T100000', "SUMMARY:Outlook"))),
    ("c.ics", cal(ev(f"DTSTART;VALUE=DATE:{D(fra(10))}", f"DTEND;VALUE=DATE:{D(fra(14))}", "SUMMARY:Ferie"), ev(f"DTSTART;VALUE=DATE:{D(fra(11))}", f"DTEND;VALUE=DATE:{D(fra(12))}", "SUMMARY:Un giorno"), ev(f"DTSTART:{D(sett)}T100000", "RRULE:FREQ=WEEKLY;INTERVAL=1", "SUMMARY:Corso"), ev(f"DTSTART:{D(sett)}T100000", "RRULE:FREQ=WEEKLY;COUNT=2", "SUMMARY:Finito"), ev(f"DTSTART:{D(fra(-3))}T100000", "SUMMARY:Passato"), ev(f"DTSTART;VALUE=DATE:19800101", "RRULE:FREQ=YEARLY", "SUMMARY:Capodanno"))),
    ("d.ics", cal(ev(f"DTSTART:{D(fra(5))}T100000Z", "SUMMARY:"+"città "*40), ev("DTSTART:stasera", "SUMMARY:Senza data"), ev(f"DTSTART:{D(fra(6))}T080000", "LOCATION:Senza titolo"))),
    ("e.ics", cal(ev(f"DTSTART;TZID=Europe/Rome:{D(fra(3))}T153000", f"DTEND;TZID=Europe/Rome:{D(fra(3))}T170000", "SUMMARY:Riunione\\, con più persone", "LOCATION:Sala A\\nprimo piano"), metodo="CANCEL")),
    ("f.ics", cal(ev("DTSTART:20200101T100000", "SUMMARY:Vecchio"))), ("g.ics", "niente\n"), ("h.ics", ""), ("i.ics", "BEGIN:VEVENT\nDTSTART:"+"9"*5000+"\nEND:VEVENT\nEND:VEVENT\nBEGIN:VEVENT\n"+"BEGIN:X\n"*300)]
for n, t in FILE_: open(DOC+"/"+n, "w", encoding="utf-8", newline="").write(t)
def agenda(): return (rd(DOC+"/agenda.txt") or "").splitlines()
def apri(i): tap(*HOME); tap(*FILE); time.sleep(.3); nomi = sorted(x for x in os.listdir(DOC) if x[0] != "."); k = nomi.index(FILE_[i][0]); tap(*riga_file(k)); time.sleep(.15); tap(*riga_file(k)); time.sleep(.5); return agenda()
riga = lambda d, r: f"{d.isoformat()} {r}"
p = subprocess.Popen([EXE], stdout=subprocess.DEVNULL, env={})
def alive(): return p.poll() is None
try:
    time.sleep(.8); a = apri(0); shot("i01-invito"); fondo = lambda: len(set(struct.unpack("<%dI" % (340*24), region(fb(), 664, 630, 340, 24)))); check("il testo per intero, in fondo", fondo() > 8, fondo()); R1 = riga(fra(3), "15:30 Riunione, con più persone (fino alle 17:00), Sala A primo piano"); check("un invito finisce in Agenda", a == [R1], a); a = apri(0); shot("i02-gia"); check("una volta sola", a == [R1], a)
    a = apri(1); shot("i03-fusi"); check("i fusi", all(x in a for x in (riga(gennaio, "13:00 Inverno"), riga(luglio, "14:00 Estate"), riga(luglio, "09:00 Lontano (ora di New York)"), riga(luglio, "10:00 Londra"), riga(luglio, "10:00 Outlook"))) and len(a) == 6, a)
    a = apri(2); shot("i04-giorni"); u = fra(13); check("giorni interi", riga(fra(10), f"Ferie (fino al {u.day}/{u.month})") in a and riga(fra(11), "Un giorno") in a, a); check("quello che si ripete: la prossima volta", riga(fra(1), "10:00 Corso") in a and riga(dt.date(oggi.year+1, 1, 1), "Capodanno") in a, a); check("quelli passati no", not any("Finito" in x or "Passato" in x for x in a), a)
    a = apri(3); shot("i05-lungo"); l = [x for x in a if "città città" in x]; check("un titolo lungo si accorcia senza rompere le lettere", len(l) == 1 and "\ufffd" not in l[0] and len(l[0].encode()) <= 17+89, l); check("senza titolo", riga(fra(6), "08:00 Impegno, Senza titolo") in a and not any("Senza data" in x for x in a), a)
    n = len(a); a = apri(4); shot("i06-annullato"); check("annullato: si toglie", R1 not in a and len(a) == n-1, a)
    for i in (5, 6, 7, 8): b = apri(i); check("niente da aggiungere "+FILE_[i][0], b == a and alive(), b)
    shot("i07-niente"); os.remove(DOC+"/agenda.txt"); open(DOC+"/tanti.ics", "w", newline="").write(cal(*[ev(f"DTSTART:{D(fra(1+i%50))}T{i%24:02}0000", f"SUMMARY:Numero {i}") for i in range(450)])); FILE_.append(("tanti.ics", "")); a = apri(9); shot("i08-tanti"); check("al massimo 400", len(a) == 400 and alive(), len(a))
    # ---- le serie: ogni regola contro un conto fatto giorno per giorno
    import calendar, random; random.seed(3); GG = ["MO", "TU", "WE", "TH", "FR", "SA", "SU"]
    def serie(inizio, f, iv=1, giorni=(), pos=0, md=0, quante=0, fine=None, tolti=()):     # la prima volta da oggi in poi (gli impegni sono alle 23:59)
        k = 0; lun = inizio-dt.timedelta(days=inizio.weekday()); d = inizio
        for _ in range(20000):
            ok = False; mesi = (d.year-inizio.year)*12+d.month-inizio.month; ultimo = calendar.monthrange(d.year, d.month)[1]
            if f == "DAILY": ok = (d-inizio).days % iv == 0 and (not giorni or d.weekday() in giorni)
            elif f == "WEEKLY": ok = ((d-lun).days//7) % iv == 0 and d.weekday() in (giorni or (inizio.weekday(),))
            elif mesi % (iv*(12 if f == "YEARLY" else 1)) == 0:
                if giorni: v = [x for x in range(1, ultimo+1) if dt.date(d.year, d.month, x).weekday() in giorni]; q = pos or 1; ok = len(v) >= abs(q) and d.day == v[q-1 if q > 0 else q]
                else: q = md or inizio.day; ok = d.day == (q if q > 0 else ultimo+1+q)
            if ok:
                k += 1
                if (quante and k > quante) or (fine and d > fine): return None
                if d >= oggi and d not in tolti: return d
            d += dt.timedelta(days=1)
    casi = []
    for i in range(60):
        f = random.choice(["DAILY", "WEEKLY", "WEEKLY", "MONTHLY", "MONTHLY", "YEARLY"]); s = fra(-random.choice([0, 3, 10, 40, 200, 900])); k = {"iv": random.choice([1, 1, 1, 2, 3])}; reg = "FREQ="+f+(f";INTERVAL={k['iv']}" if k["iv"] > 1 else "")
        if f in ("DAILY", "WEEKLY") and random.random() < .7: k["giorni"] = tuple(sorted(random.sample(range(7), random.choice([1, 2, 5])))); reg += ";BYDAY="+",".join(GG[g] for g in k["giorni"])
        elif f in ("MONTHLY", "YEARLY") and random.random() < .7:
            if random.random() < .6:
                k["pos"] = random.choice([1, 2, 3, 4, 5, -1, -2]); k["giorni"] = (random.randrange(7),)
                if random.random() < .5: reg += f";BYDAY={k['pos']}{GG[k['giorni'][0]]}"
                else: k["giorni"] = random.choice([k["giorni"], (0, 1, 2, 3, 4)]); reg += ";BYDAY="+",".join(GG[g] for g in k["giorni"])+f";BYSETPOS={k['pos']}"
            else: k["md"] = random.choice([1, 15, 29, 30, 31, -1]); reg += f";BYMONTHDAY={k['md']}"
        if random.random() < .25: k["quante"] = random.randrange(1, 60); reg += f";COUNT={k['quante']}"
        elif random.random() < .25: k["fine"] = fra(random.randrange(-60, 200)); reg += ";UNTIL="+D(k["fine"])+"T235900"
        a_ = serie(s, f, **k)
        if a_ and random.random() < .3: k["tolti"] = (a_,); a_ = serie(s, f, **k)
        casi.append((s, reg, k.get("tolti", ()), a_))
    os.remove(DOC+"/agenda.txt"); open(DOC+"/a-serie.ics", "w", newline="").write(cal(*[ev(f"DTSTART;TZID=Europe/Rome:{D(s)}T235900", "RRULE:"+reg, *([f"EXDATE;TZID=Europe/Rome:{D(x[0])}T235900,20010101T235900"] if x else []), f"SUMMARY:Serie {i}") for i, (s, reg, x, a_) in enumerate(casi)]))
    FILE_.append(("a-serie.ics", "")); a = {x.split(" ")[3]: x[:10] for x in apri(10)}; shot("i09-serie"); ko = [(i, str(c[0]), c[1], [str(x) for x in c[2]], str(c[3]), a.get(str(i))) for i, c in enumerate(casi) if a.get(str(i)) != (str(c[3]) if c[3] else None)]
    check(f"60 serie, {sum(c[3] is not None for c in casi)} ancora in corso: la data giusta", not ko and len(a) > 20, ko[:6])
    # ---- le pagine viste di recente (browser finto: ogni pagina ha per titolo "Pagina ..." o l'indirizzo)
    tap(*HOME); tap(*WEB); time.sleep(1.2)
    for k in range(3): tap(602, 740); time.sleep(.2); scrivi(f"sito{k}.it\n"); time.sleep(.7)
    tap(857, 740); time.sleep(.5); h = rd(RUN+"/inizio.html") or ""; check("pagina iniziale: viste di recente, l'ultima in cima", "Viste di recente" in h and h.index("sito2.it") < h.index("sito1.it") < h.index("sito0.it"), h[-900:]); check("ancora viva", alive())
    # ---- a schermo spento il browser e' fermo (SIGSTOP): se l'interfaccia muore in quel momento non deve restare li' per sempre
    import signal; ns = lambda: [int(x) for x in subprocess.run(["pgrep", "-f", RUN+"/ns/nsfb"], capture_output=True, text=True).stdout.split()]; v = ns(); [os.kill(x, signal.SIGSTOP) for x in v]; time.sleep(.2); p.kill(); p.wait(); check("il browser fermo muore con l'interfaccia", v and wait(lambda: not ns(), 3), (v, ns()))
finally:
    p.kill(); p.wait(); subprocess.run(["pkill", "-f", RUN+"/"])
print("ERRORI:", bad); sys.exit(bad != 0)
