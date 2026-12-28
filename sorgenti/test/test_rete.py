#!/usr/bin/env python3
"""test_rete.py - dal Wi-Fi non si entra: le regole di init.sh, la guardia della porta 23 (bin/entra) e gli indirizzi rifiutati da bin/wifi. Due reti
finte dentro uno spazio dei nomi: "usb0" col PC, "wlan0" con un vicino di casa. Senza root; il busybox e' quello dell'iPad (test/busybox.sh)."""
import os, re, shutil, subprocess, sys, tempfile
QUI = os.path.dirname(os.path.abspath(__file__)); S = os.path.dirname(QUI); bad = 0
def check(name, ok, extra=""):
    global bad; bad += not ok; print("OK  " if ok else "ERR ", name, extra if not ok else "", flush=True)
if os.environ.get("DENTRO") != "1":             # uno spazio nostro: rete, file e processi
    os.execvpe("unshare", ["unshare", "-r", "-n", "-m", "-p", "-f", "--mount-proc", "--kill-child", sys.executable, "-I", os.path.abspath(__file__)], {**os.environ, "DENTRO": "1"})
BB = subprocess.run(["sh", QUI+"/busybox.sh"], capture_output=True, text=True, check=True).stdout.strip(); W = tempfile.mkdtemp(); T = W+"/tmp"; os.makedirs(T); os.makedirs(W+"/bin")
def sh(c, **k): return subprocess.run(["sh", "-c", c], capture_output=True, text=True, timeout=60, **k)
def bb(*a): return subprocess.run([BB, *a], capture_output=True, text=True, timeout=30)
try:
    r = sh("""set -e; ip link set lo up; ip link add usb0 type veth peer name pc; ip link add wlan0 type veth peer name vicino
        for n in PC VI; do unshare -n sleep 600 >/dev/null 2>&1 </dev/null & echo $! >$W/$n; done; sleep .5
        ip link set pc netns $(cat $W/PC); ip link set vicino netns $(cat $W/VI)
        ip addr add 192.168.7.2/24 dev usb0; ip addr add 192.168.1.40/24 dev wlan0; ip link set usb0 up; ip link set wlan0 up
        nsenter -t $(cat $W/PC) -n sh -c 'ip link set lo up; ip addr add 192.168.7.1/24 dev pc; ip link set pc up'
        nsenter -t $(cat $W/VI) -n sh -c 'ip link set lo up; ip addr add 192.168.1.50/24 dev vicino; ip link set vicino up; ip route add 192.168.7.2/32 via 192.168.1.40'""", env={**os.environ, "W": W})
    check("le due reti finte", r.returncode == 0, r.stderr)
    PC, VI = open(W+"/PC").read().strip(), open(W+"/VI").read().strip()
    srv = subprocess.Popen([sys.executable, "-I", "-c", "import socket,threading\ns=socket.create_server(('0.0.0.0',2323))\nwhile 1:\n c,a=s.accept(); c.sendall(b'ciao'); c.close()"])
    def prova(chi, dove, da=""): r = subprocess.run(["nsenter", "-t", chi, "-n", sys.executable, "-I", "-c", f"import socket\nfor i in range(20):\n try: s=socket.create_connection(('{dove}',2323),timeout=1{da}); print(s.recv(9).decode()); break\n except ConnectionRefusedError: import time; time.sleep(.1)\n except OSError as e: print(type(e).__name__); break"], capture_output=True, text=True); return r.stdout.strip()
    check("dal cavo si arriva", prova(PC, "192.168.7.2") == "ciao"); check("e senza regole anche dal Wi-Fi: e' cosi' che fa Linux", prova(VI, "192.168.7.2") == "ciao")
    # ---- le regole di init.sh, le sue righe vere (col comando ip del PC: quello dell'iPad dentro qemu non parla col kernel; sull'iPad e' provato a mano)
    s = open(S+"/init.sh", encoding="utf-8").read(); a = s.index("busybox ip rule add pref 1"); r = sh("busybox() { \"$@\"; }\n"+s[a:s.index("\n\n", a)], env={**os.environ, "BB": BB}); check("le regole di init.sh vanno", r.returncode == 0 and not r.stderr, r.stderr)
    check("dal Wi-Fi all'indirizzo del cavo: niente", prova(VI, "192.168.7.2") in ("TimeoutError", "timeout", "OSError"), prova(VI, "192.168.7.2")); check("al suo indirizzo sul Wi-Fi si'", prova(VI, "192.168.1.40") == "ciao"); check("e dal cavo come prima", prova(PC, "192.168.7.2") == "ciao")
    sh(f"nsenter -t {VI} -n ip addr add 192.168.7.1/32 dev vicino"); check("neanche fingendosi il PC", prova(VI, "192.168.1.40", ", source_address=('192.168.7.1',0)") != "ciao"); v = open("/proc/sys/net/ipv4/conf/all/accept_redirects").read().strip(); check("e nessuno cambia le strade", v == "0", v)
    # ---- la guardia della porta 23
    e = open(S+"/rootfs-overlay/bin/entra", encoding="utf-8").read(); e = e.replace("/bin/busybox telnetd -i -l /bin/sh", "echo ENTRATO").replace("exec echo", "echo").replace("/bin/busybox", BB); open(W+"/entra", "w").write(e); open(T+"/memoria.fatto", "w"); open(T+"/ui.conf", "w").write("0 "*27+"1 \n")
    def entra(da): return subprocess.run([BB, "sh", W+"/entra"], capture_output=True, text=True, env={"TCPREMOTEADDR": da, "T": T}, timeout=60).stdout
    check("il PC entra", "ENTRATO" in entra("192.168.7.1:50000"), entra("192.168.7.1:50000")); check("un vicino no", entra("192.168.1.50:50000") == ""); check("l'iPad stesso no: un programma non si fa dare la shell", entra("192.168.7.2:50000") == "")
    sh("ip addr add 192.168.7.129/25 dev wlan0"); check("chi risponde dal Wi-Fi con un indirizzo del cavo no", entra("192.168.7.130:50000") == ""); sh("ip addr del 192.168.7.129/25 dev wlan0"); open(T+"/ui.conf", "w").write("0 "*27+"2 \n"); check("con l'accesso spento nessuno", "ENTRATO" not in entra("192.168.7.1:50000"))
    # ---- gli indirizzi che da' il Wi-Fi
    os.symlink(BB, W+"/bin/busybox"); w = open(S+"/rootfs-overlay/bin/wifi", encoding="utf-8").read().replace("PATH=/bin:/sbin:/usr/bin:/usr/sbin", f"PATH={W}/bin:$PATH").replace("/etc/resolv.conf", W+"/resolv.conf"); open(W+"/wifi", "w").write(w)
    def dhcp(ip): return subprocess.run([BB, "sh", W+"/wifi", "bound"], capture_output=True, text=True, env={"PATH": os.environ["PATH"], "RADICE": W, "interface": "wlan0", "ip": ip, "subnet": "255.255.255.0", "router": "", "dns": "9.9.9.9"}, timeout=60)
    dhcp("192.168.1.77"); a = sh("ip -4 addr show wlan0").stdout; check("un indirizzo normale si prende", "192.168.1.77/24" in a and not os.path.exists(T+"/wifi.cavo"), a)
    dhcp("192.168.7.55"); a = sh("ip -4 addr show wlan0").stdout; check("uno del cavo si rifiuta", "192.168.7.55" not in a and os.path.exists(T+"/wifi.cavo"), a); srv.kill()
finally:
    shutil.rmtree(W, True)
print("ERRORI:", bad); sys.exit(bad != 0)
