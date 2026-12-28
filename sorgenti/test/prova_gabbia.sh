#!/usr/bin/env bash
# prova_gabbia.sh - compila prova_gabbia.c, lo porta sull'iPad acceso (dal cavo), lo lancia e lo toglie: da dentro ogni gabbia si prova a uscirne
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")/.."; S="$PWD"; . ./percorsi.sh; W="$(mktemp -d)"; trap 'rm -rf "$W"' EXIT
arm-none-eabi-gcc -Os -march=armv7-a -marm -Wl,-z,noexecstack -fno-stack-protector -ffreestanding -nostdlib -I"$NOLIBC" -include nolibc.h -w -I"$KHDR/include" -o "$W/prova_gabbia" test/prova_gabbia.c \
    "$(arm-none-eabi-gcc -mcpu=cortex-a8 -print-libgcc-file-name)"
[ "${1:-}" = compila ] && { ls -la "$W/prova_gabbia"; exit; }
python3 -I - "$W/prova_gabbia" <<'E'
import hashlib, socket, sys, time
IP = "192.168.7.2"; dati = open(sys.argv[1], "rb").read(); P = "/app/prova/prova_gabbia"
def ipad(cmd, attesa=40):                       # un comando sull'iPad, col telnet del cavo: torna quello che ha scritto
    s = socket.create_connection((IP, 23), timeout=5); s.settimeout(.5); time.sleep(.4); b = b""; fine = time.time()+attesa
    s.sendall(("echo INI''ZIO; "+cmd+"; echo FI''NE\n").encode())
    while b"FINE\r\n" not in b and time.time() < fine:
        try: d = s.recv(65536)
        except socket.timeout: continue
        if not d: break
        b += d
    s.close(); b = b.replace(b"\r\n", b"\n").decode("utf-8", "replace")
    if "INIZIO\n" not in b: sys.exit("L'iPad non risponde ai comandi: "+b[-200:])
    return b.split("INIZIO\n", 1)[1].split("FINE\n")[0]
ipad(f"/bin/busybox mkdir -p /app/prova; (/bin/busybox nc -l -s {IP} -p 5555 >{P}) </dev/null 2>/dev/null & true"); time.sleep(.5)
with socket.create_connection((IP, 5555), 5) as s: s.sendall(dati)
time.sleep(.5)
if hashlib.md5(dati).hexdigest() not in ipad("/bin/busybox md5sum "+P): sys.exit("La copia sull'iPad non e' riuscita")
r = ipad(f"/bin/busybox chmod 755 {P}; {P} >/tmp/gabbia.out 2>&1; /bin/busybox grep -v '^ok ' /tmp/gabbia.out; /bin/busybox rm -r /app/prova /tmp/gabbia.out"); print(r, end="")
sys.exit(0 if "tutte le gabbie tengono" in r else 1)
E
