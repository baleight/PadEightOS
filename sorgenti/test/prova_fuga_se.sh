#!/usr/bin/env bash
# prova_fuga_se.sh - compila se con fuga_prova.h, lo porta sull'iPad acceso (dal cavo), lo lancia e lo toglie: da dentro la gabbia di SendEight si prova a uscirne
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")/.."; W="$(mktemp -d)"; trap 'rm -rf "$W"' EXIT
O="$W/se" EXTRA=-DFUGA SISTEMA="$PWD" sh ../AppStorEight/sendeight/build.sh >/dev/null
python3 -I - "$W/se" <<'P'
import hashlib, socket, sys, time
IP = "192.168.7.2"; dati = open(sys.argv[1], "rb").read(); P = "/tmp/se-fuga"; B = "/bin/busybox"
def ipad(cmd, attesa=30):
    s = socket.create_connection((IP, 23), timeout=5); s.settimeout(.5); time.sleep(.4); b = b""; fine = time.time()+attesa; s.sendall(("echo INI''ZIO; "+cmd+"; echo FI''NE\n").encode())
    while b"FINE\r\n" not in b and time.time() < fine:
        try: d = s.recv(65536)
        except socket.timeout: continue
        if not d: break
        b += d
    s.close(); return b.replace(b"\r\n", b"\n").decode("utf-8", "replace").split("INIZIO\n", 1)[-1].split("FINE\n")[0]
ipad(f"({B} nc -l -s {IP} -p 5556 >{P}) </dev/null 2>/dev/null & true"); time.sleep(.5)
with socket.create_connection((IP, 5556), 5) as s: s.sendall(dati)
time.sleep(1); r = "la copia non e' riuscita\n"
try:
    if hashlib.md5(dati).hexdigest() in ipad(f"{B} md5sum {P}"): r = ipad(f"{B} chmod 755 {P}; {P} prova /tmp/se-fuga.d /tmp/se-fuga.k /documenti /archivio 3>&1 </dev/null")
finally: ipad(f"{B} rm -rf {P} /gabbia/tmp/se-fuga.d /tmp/se-fuga.k")
print(r, end=""); sys.exit(0 if "da qui non si esce" in r else 1)
P
