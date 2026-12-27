#!/usr/bin/env python3
"""ora.py - regola l'orologio dell'iPad con l'ora del PC, via telnet.

Linux sull'iPad non conosce i fusi: si imposta l'ora locale come se fosse UTC,
cosi' lo schermo mostra quella giusta. Nell'orologio del PMU va invece l'ora UTC
(/bin/ora salva), come la scrive iOS: cosi' resta anche dopo i riavvii."""
import calendar, socket, sys, time
try:
    s = socket.create_connection(("192.168.7.2", 23), timeout=5)
except OSError as e:
    sys.exit(f"iPad non raggiungibile: {e}")
s.settimeout(1); time.sleep(.7)
s.sendall(b"/bin/busybox date -u -s @%d >/dev/null && echo ORA_$((40+2)); /bin/ora salva %d >/dev/null && echo PMU_$((40+2)); echo FINE_$((40+2))\n"
          % (calendar.timegm(time.localtime()), time.time()))
b = b""; end = time.time() + 8
while b"FINE_42" not in b and time.time() < end:
    try:
        d = s.recv(4096)
        if not d: break
        b += d
    except socket.timeout: pass
    except ConnectionError: break
if b"ORA_42" not in b: print("ora NON regolata" + (": sull'iPad, in Rete, l'accesso dal PC e' spento" if b"ACCESSO SPENTO" in b else ""))
else: print("ora dell'iPad regolata" + ("" if b"PMU_42" in b else " (non salvata nel suo orologio: al riavvio si perde)"))
sys.exit(b"ORA_42" not in b)
