#!/usr/bin/env python3
"""documenti.py - copia di sicurezza dei Documenti dell'iPad (note, disegni, foto, libri scaricati, agenda), col cavo USB.

  python3 -I documenti.py                      copia tutto in copie-documenti/AAAA-MM-GG_HH-MM, solo se e' cambiato qualcosa
  python3 -I documenti.py --elenco             le copie fatte finora
  python3 -I documenti.py --rimetti COPIA [file...]     rimette sull'iPad i file di una copia (tutti, o solo quelli indicati)
  python3 -I documenti.py --togli-codice       hai dimenticato il codice che sblocca l'iPad: lo toglie (se "Accesso dal PC" e' spento: ./installa --togli-codice)

Copiando non cambia niente sull'iPad. Prima di rimettere si fa una copia di quello che c'e', e si chiede conferma."""
import base64, hashlib, io, os, re, shlex, shutil, socket, sys, tarfile, tempfile, time
IP, PORTA, QUI = "192.168.7.2", 5557, os.path.dirname(os.path.abspath(__file__))
COPIE, ELENCO = os.path.join(QUI, "copie-documenti"), "elenco.md5"
def sh(cmd, attesa=20):                         # esegue un comando via telnet e restituisce la sua uscita (byte)
    try: s = socket.create_connection((IP, 23), timeout=5)
    except OSError: sys.exit("L'iPad non risponde: serve Linux acceso e il cavo USB collegato.")
    s.settimeout(.5); time.sleep(.4); b = bytearray(); fine = time.time()+attesa
    s.sendall(("echo INI''ZIO; "+cmd+"; echo FI''NE\n").encode("utf-8", "surrogateescape"))      # tutto in una riga: l'eco resta prima di INIZIO
    while b"FINE\r\n" not in b[-400:] and time.time() < fine:
        try:
            d = s.recv(1 << 18)
            if not d: break
            b += d; fine = time.time()+attesa if len(d) > 1000 else fine
        except socket.timeout: pass
        except ConnectionError: break
    s.close(); b = bytes(b)
    if b"ACCESSO SPENTO" in b: sys.exit("Sull'iPad l'accesso dal PC e' spento: accendilo in Rete, poi riprova.")
    if b"INIZIO\r\n" not in b or b"FINE\r\n" not in b: sys.exit("L'iPad non ha risposto in tempo: riprova.")
    b = b[b.index(b"INIZIO\r\n")+8:]; b = b[:b.rindex(b"FINE\r\n")]
    return b.replace(b"\r\n", b"\n")
def md5(p):
    with open(p, "rb") as f: return hashlib.file_digest(f, "md5").hexdigest()
def sull_ipad():                                # {nome: md5} dei file che ci sono ora
    r = sh("cd /documenti && /bin/busybox find . -type f ! -name '*~' | while read -r f; do /bin/busybox md5sum \"$f\"; done")
    return {m[1].decode("utf-8", "surrogateescape"): m[0].decode() for m in re.findall(rb"^([0-9a-f]{32})  \./(.+)$", r, re.M)}
def le_copie(): return sorted(d for d in os.listdir(COPIE) if os.path.isfile(os.path.join(COPIE, d, ELENCO))) if os.path.isdir(COPIE) else []
def leggi(copia):
    with open(os.path.join(COPIE, copia, ELENCO), encoding="utf-8", errors="surrogateescape") as f: return {l[34:].rstrip("\n"): l[:32] for l in f if len(l) > 34}
def copia():
    ora = sull_ipad(); c = le_copie()
    if not ora: print("Nei Documenti dell'iPad non c'e' niente."); return None
    gia = next((x for x in reversed(c) if leggi(x) == ora), None)
    if gia: print(f"Niente di nuovo: e' gia' tutto nella copia {gia}."); return gia
    dati = base64.b64decode(re.sub(rb"[^A-Za-z0-9+/=]", b"", sh("/bin/busybox tar c -C /documenti . 2>/dev/null | /bin/busybox gzip -1 | /bin/busybox base64", 60)))
    os.makedirs(COPIE, mode=0o700, exist_ok=True); tmp = tempfile.mkdtemp(prefix=".in-corso-", dir=COPIE)
    try:
        with tarfile.open(fileobj=io.BytesIO(dati), mode="r:gz") as t: t.extractall(tmp, filter="data")
        for r, _, ff in os.walk(tmp):
            for f in ff:
                if f.endswith("~"): os.remove(os.path.join(r, f))
        male = [n for n, h in ora.items() if not os.path.isfile(os.path.join(tmp, n)) or md5(os.path.join(tmp, n)) != h]
        if male: sys.exit("La copia non torna (forse un file e' cambiato proprio adesso), riprova: "+", ".join(male[:5]))
        with open(os.path.join(tmp, ELENCO), "w", encoding="utf-8", errors="surrogateescape") as f: f.writelines(f"{h}  {n}\n" for n, h in sorted(ora.items()))
        nome = time.strftime("%Y-%m-%d_%H-%M"); k = 1
        while os.path.exists(os.path.join(COPIE, nome)): k += 1; nome = time.strftime("%Y-%m-%d_%H-%M")+f"_{k}"
        os.rename(tmp, os.path.join(COPIE, nome))
    except (tarfile.TarError, OSError, EOFError) as e: sys.exit(f"Copia non riuscita: {e}")
    finally: shutil.rmtree(tmp, ignore_errors=True)
    print(f"Copiati {len(ora)} file ({sum(os.path.getsize(os.path.join(COPIE, nome, n)) for n in ora)//1024} KB) in {os.path.join(COPIE, nome)}"); return nome
def manda(p, n):
    with open(p, "rb") as f: dati = f.read()
    d = "/documenti/"+n; t = d+"~"; q, qt = shlex.quote(d), shlex.quote(t)
    sh(f"/bin/busybox mkdir -p {shlex.quote(os.path.dirname(d))}; (/bin/busybox nc -l -s {IP} -p {PORTA} >{qt}) </dev/null >/dev/null 2>&1 & true", 8); time.sleep(.3)
    s = socket.create_connection((IP, PORTA), 5); s.sendall(dati); s.shutdown(socket.SHUT_WR); s.settimeout(10)
    try: s.recv(1)
    except OSError: pass
    s.close()
    return b"ARRIVATO2" in sh(f"[ \"$(/bin/busybox md5sum <{qt} | /bin/busybox cut -c1-32)\" = {hashlib.md5(dati).hexdigest()} ] && /bin/busybox mv {qt} {q} && echo ARRIVATO$((1+1)) || /bin/busybox rm -f {qt}")
def rimetti(quale, solo, si):
    quale = os.path.basename(os.path.normpath(quale))
    if quale not in le_copie(): sys.exit(f"Non trovo la copia {quale!r}. Quelle che ci sono: "+(", ".join(le_copie()) or "nessuna"))
    c = {n: md5(p) for n, p in ((n, os.path.join(COPIE, quale, n)) for n in leggi(quale)) if os.path.isfile(p)}      # i file come sono adesso sul PC
    via = [n for n in solo if n not in c]
    if via: sys.exit("Nella copia non ci sono: "+", ".join(via))
    ora = sull_ipad(); da = [n for n in sorted(solo or c) if ora.get(n) != c[n]]
    if not da: print("Sull'iPad ci sono gia', uguali."); return
    sopra = [n for n in da if n in ora]; print("Da rimettere: "+", ".join(da)); print("Prendono il posto di una versione diversa: "+", ".join(sopra) if sopra else "Nessun file viene sostituito.")
    if not si and input("Continuo? [s/N] ").strip().lower() not in ("s", "si", "sì"): print("Lasciato tutto com'e'."); return
    if ora: copia()
    male = [n for n in da if not manda(os.path.join(COPIE, quale, n), n)]
    sh("[ -x /bin/memo ] && /bin/memo salva >/dev/null 2>&1", 60)         # subito nella memoria interna
    print(f"File rimessi: {len(da)-len(male)}."+(" NON rimessi: "+", ".join(male) if male else " Se una nota o un disegno era aperto, riaprilo.")); sys.exit(bool(male))
def main():
    a = sys.argv[1:]
    if not a: sys.exit(copia() is None)
    if a == ["--elenco"]:
        for c in le_copie(): print(f"{c}   {len(leggi(c))} file")
        if not le_copie(): print("Nessuna copia: python3 -I documenti.py")
    elif a == ["--togli-codice"]:
        r = sh("cd /tmp; [ -e codice ] && /bin/busybox rm -f codice && { [ ! -x /bin/memo ] || /bin/memo salva >/dev/null 2>&1; echo TOLTO$((1+1)); } || echo NIENTE$((1+1))", 60)
        print("Tolto: ora per sbloccare basta scorrere." if b"TOLTO2" in r else "Sull'iPad non c'e' un codice.")
    elif a[0] == "--rimetti" and len(a) > 1: si = "--si" in a; a = [x for x in a[1:] if x != "--si"]; rimetti(a[0], a[1:], si)
    else: sys.exit(__doc__)
if __name__ == "__main__": main()
