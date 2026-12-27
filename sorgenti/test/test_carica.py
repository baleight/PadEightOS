#!/usr/bin/env python3
"""Prova sul PC la ricarica di usb-guardia con un busybox finto: orologio, cavo, PC, caricatore e GPIO simulati.

Uso: test_carica.py rootfs-overlay/bin/usb-guardia"""
import os, subprocess, sys, tempfile
SCRIPT = os.path.abspath(sys.argv[1]); N = "86100000.usb"; bad = 0
def check(name, ok, extra=""):
    global bad; bad += not ok; print("OK  " if ok else "ERR ", name, extra if not ok else "", flush=True)

# sleep fa avanzare il tempo e rifa' il "mondo"; i2cset e devmem annotano il limite che ne risulta.
FINTO = r"""#!/bin/sh
R=$RADICE; a=$1; shift
limite() {
    read -r reg <$R/reg; read -r g <$R/gpio
    case $reg in 0x22) l=500 ;; 0x82) l=1000 ;; 0x02) l=100 ;; *) l=0 ;; esac
    [ $g != 0x00000213 ] || l=$(((l * 5 + 2) / 3))    # la formula del driver di iOS: 500 -> 834
}
nota() { limite; read -r t <$R/t; read -r v h <$R/w; echo "$t $l $v $h" >>$R/limiti; }
case $a in
sleep)  read -r t <$R/t; t=$((t + $1)); echo $t >$R/t; echo "$t.00 0.00" >$R/proc/uptime
        limite; . $R/mondo; echo "$v $h" >$R/w
        if [ $h = 1 ]; then echo configured; else echo "not attached"; fi >$R/sys/class/udc/86100000.usb/state
        [ $t -lt $FINE ] || kill $PPID ;;
devmem) case $1 in
        0x86100808) read -r f <$R/frame; read -r v h <$R/w; [ $h = 0 ] || f=$((f + 256)); echo $f >$R/frame; echo $f ;;
        0xbfa0025c) if [ $# -le 2 ]; then cat $R/gpio; else printf '0x%08X\n' $3 >$R/gpio; echo "$3" >>$R/gpio-scritture; nota; fi ;;
        esac ;;
i2cget) read -r v h <$R/w; if [ $v = 1 ]; then echo 0x81; else echo 0x01; fi ;;
i2cset) [ "$2 $3 $4" = "0 0x09 0x00" ] || { echo "scrittura inattesa: $*" >>$R/errori; exit 1; }
        echo $5 >$R/reg; nota ;;
cat)    cat "$@" ;;
cut)    cut "$@" ;;
ifconfig) ;;
*)      echo "applet inatteso: $a" >>$R/errori ;;
esac
"""

def prova(mondo, fine, gpio="0x00000212", i2c=True, conf="0 0 1 1 1432 1 17 1 0 0 10 1681 1 ", bat=None):
    R = tempfile.mkdtemp()
    for d in ("bin", "dev", "proc", "tmp", "sys/bus/platform/drivers/dwc2/" + N, "sys/class/udc/" + N): os.makedirs(f"{R}/{d}")
    def w(p, s): open(f"{R}/{p}", "w").write(s)
    w("bin/busybox", FINTO); os.chmod(R + "/bin/busybox", 0o755)
    w("mondo", mondo); w("t", "20\n"); w("proc/uptime", "20.00 0.00\n"); w("w", "0 0\n"); w("frame", "0\n")
    w("reg", "0x02\n"); w("gpio", gpio + "\n"); w("tmp/ui.conf", conf); w("sys/class/udc/%s/state" % N, "not attached\n")
    if i2c: w("dev/i2c-0", "")
    if bat:
        os.makedirs(R+"/sys/class/power_supply/battery")
        for k, v in zip(("capacity", "status", "voltage_now", "temp"), bat): w("sys/class/power_supply/battery/"+k, v+"\n")
    subprocess.run(["bash", "--posix", SCRIPT, "30"], env={"PATH": R + "/bin:/usr/bin:/bin", "RADICE": R, "FINE": str(fine)}, capture_output=True, timeout=300)
    rd = lambda p: open(f"{R}/{p}").read() if os.path.exists(f"{R}/{p}") else ""
    return [tuple(map(int, l.split())) for l in rd("limiti").split("\n")[:-1]], rd

def a(log, t):                                  # il limite in vigore all'istante t
    l = 100
    for q in log:
        if q[0] <= t: l = q[1]
    return l

VELOCE = 'echo "0 0 1 1 1432 1 17 1 0 0 10 1681 2 " >$R/tmp/ui.conf'
NORMALE = 'echo "0 0 1 1 1432 1 17 1 0 0 10 1681 1 " >$R/tmp/ui.conf'
log, rd = prova(f"""
if   [ $t -lt 60 ];  then v=1 h=1                       # avvio col PC
elif [ $t -lt 90 ];  then v=1 h=1; {VELOCE}
elif [ $t -lt 120 ]; then v=1 h=1; {NORMALE}
elif [ $t -lt 220 ]; then v=1 h=0                       # PC sospeso
elif [ $t -lt 250 ]; then v=0 h=0                       # staccato
elif [ $t -lt 330 ]; then v=1 h=0                       # alimentatore a muro
else v=0 h=0; fi
""", 360)
check("avvio col PC: subito 500 mA", a(log, 30) == 500, log[:4])
check("carica veloce: 835 mA", a(log, 75) == 834, a(log, 75))
check("di nuovo normale: 500 mA", a(log, 105) == 500, a(log, 105))
check("PC sospeso: resta un PC", all(a(log, t) == 500 for t in range(120, 220, 3)), [a(log, t) for t in range(120, 220, 9)])
check("alimentatore: prima 500, dopo 40 s 1000 mA", a(log, 280) == 500 and a(log, 310) == 1000, (a(log, 280), a(log, 310), log[-6:]))
check("staccato: torna a 500 mA", a(log, 350) == 500, a(log, 350))
check("mai oltre 1000 mA, e oltre 500 solo se richiesto", max(q[1] for q in log) == 1000 and all(q[1] <= 834 for q in log if q[3] == 1), max(q[1] for q in log))
check("stato scritto per l'interfaccia", rd("tmp/carica.stato") == "batteria 500\n", rd("tmp/carica.stato"))
check("solo scritture attese", rd("errori") == "", rd("errori"))
passi = rd("tmp/carica.log")
check("registro dei cambi", all(k in passi for k in ("pc 500", "pc 835", "alimentatore 1000", "batteria 500")), passi)

# fonte debole: ogni volta che il limite supera 500 la tensione cade
log, rd = prova("""
if   [ $t -lt 200 ]; then h=0; if [ $l -gt 500 ]; then v=0; else v=1; fi
elif [ $t -lt 300 ]; then v=0 h=0
else v=1 h=1; fi
""", 340, conf="0 0 1 1 1432 1 17 1 0 0 10 1681 2 ")
alzate = [q[0] for i, q in enumerate(log) if q[1] > 500 and (i == 0 or log[i - 1][1] <= 500) and q[0] < 200]
check("fonte debole: un solo tentativo, poi 500 mA", len(alzate) == 1 and a(log, 190) == 500, (alzate, a(log, 190)))
check("staccata a lungo, poi un PC: di nuovo veloce", a(log, 330) == 834, a(log, 330))

log, rd = prova("v=1 h=1", 60, gpio="0x00000A30")
check("GPIO non configurato come uscita: non si tocca", rd("gpio-scritture") == "" and a(log, 50) == 500, rd("gpio-scritture"))
log, rd = prova("v=1 h=1", 62, bat=("77", "Not charging", "3987000", "-12")); b = rd("tmp/batteria").split()
check("batteria letta per l'interfaccia", b[1:] == ["77", "Not", "3987000", "-12"] and 45 <= int(b[0]) <= 62, b)
log, rd = prova("v=1 h=1", 60, i2c=False); check("senza batteria nessun file", rd("tmp/batteria") == "", rd("tmp/batteria"))
check("kernel senza I2C: non fa nulla", log == [] and rd("tmp/carica.stato") == "", log)
log, rd = prova("v=1 h=1", 60, conf="")
check("senza impostazioni: 500 mA", a(log, 50) == 500 and rd("tmp/carica.stato") == "pc 500\n", (a(log, 50), rd("tmp/carica.stato")))
sys.exit(bad != 0)
