#!/bin/sh
# /init — primo processo utente (PID 1) dell'initramfs per iPad 1
# (iPad1,1 / k48ap / SoC Apple A4 S5L8930).
#
# IMPORTANTE: /dev/console (char 5:1) e' gia' presente nel cpio come nodo
# statico. Il kernel lo apre in console_on_rootfs() PRIMA di eseguire /init
# (init/main.c): solo cosi' i descrittori 0/1/2 di /init nascono collegati
# alla console. Se /dev/console manca, il kernel stampa "unable to open an
# initial console" e /init eredita fd chiusi (echo e la shell restano muti
# anche montando devtmpfs dopo).
#
# La command line del kernel termina con "console=tty0": l'ultimo console=
# vince per /dev/console, quindi la console interattiva e' lo schermo
# dell'iPad (fbcon / simpledrm), mentre ttySAC0 resta console di log.

mount -t proc  none /proc
mount -t sysfs none /sys
mount -t devtmpfs none /dev 2>/dev/null

# devpts serve per il pty di telnetd (rete USB gadget).
mkdir -p /dev/pts
mount -t devpts devpts /dev/pts 2>/dev/null || true
# /dev/ptmx e' necessario per allocare i pty (telnetd/tcpsvd).
[ -c /dev/ptmx ] || busybox mknod /dev/ptmx c 5 2
[ -c /dev/ptmx ] && /bin/busybox chmod 666 /dev/ptmx 2>/dev/null || true

# Rete di sicurezza: se devtmpfs non e' disponibile, i nodi esistono gia'
# nel cpio; li ricreiamo solo se per qualche motivo mancassero.
[ -c /dev/console ] || busybox mknod /dev/console c 5 1
[ -c /dev/null ]    || busybox mknod /dev/null    c 1 3
[ -c /dev/tty ]     || busybox mknod /dev/tty     c 5 0

# Riafferma esplicitamente stdin/stdout/stderr sulla console (tty0).
[ -c /dev/tty0 ] || busybox mknod /dev/tty0 c 4 0
exec </dev/tty0 >/dev/tty0 2>&1
# Il logo subito, mentre il resto si avvia (poi l'interfaccia lo ricopre).
[ -x /bin/ipadui ] && busybox timeout 3 /bin/ipadui logo </dev/null >/dev/null 2>&1

echo
echo "   ========================================"
echo "   iPad 1 (K48AP / S5L8930) - Linux in RAM"
echo "   $(uname -a)"
echo "   ========================================"
echo
echo "[initramfs] cmdline: $(cat /proc/cmdline)"
echo "[initramfs] /dev/tty0 (schermo), log kernel anche su ttySAC0"
echo "[initramfs] digita 'poweroff' per spegnere."
echo

# Dal Wi-Fi non si raggiunge niente di quello che e' riservato al cavo (telnet, audio, condivisione, Pannello): di suo Linux risponde a un
# indirizzo da qualunque parte arrivi il pacchetto. E non si ascolta chi, dalla rete, vuole cambiare le strade o finge di essere un altro.
busybox ip rule add pref 1 iif wlan0 to 192.168.7.0/24 type blackhole; busybox ip rule add pref 2 lookup local && busybox ip rule del pref 0
for i in all default; do
    echo 1 >/proc/sys/net/ipv4/conf/$i/rp_filter; echo 0 >/proc/sys/net/ipv6/conf/$i/accept_redirects
    for k in accept_redirects secure_redirects send_redirects; do echo 0 >/proc/sys/net/ipv4/conf/$i/$k; done
done

# Quello che un programma senza permessi non deve sapere del kernel, ne' chiedergli; e nelle cartelle di tutti non si seguono i file di un altro.
cd /proc/sys; for x in 'kernel/dmesg_restrict 1' 'kernel/kptr_restrict 2' 'kernel/io_uring_disabled 2' 'kernel/perf_event_paranoid 3' 'fs/protected_symlinks 1' 'fs/protected_hardlinks 1' \
    'fs/protected_fifos 2' 'fs/protected_regular 2' 'net/ipv4/icmp_echo_ignore_broadcasts 1' 'net/ipv4/tcp_syncookies 1' 'net/ipv6/conf/all/use_tempaddr 2' 'net/ipv6/conf/default/use_tempaddr 2'; do
    set -- $x; [ -e $1 ] && echo $2 >$1; done; cd /

# La gabbia di chi parla con Internet (desktop/gabbia.h): non e' root, e di tutto l'iPad vede solo questa cartella. La /tmp di dentro resta nostra: ci sono
# file suoi, ma non puo' aggiungerne ne' cambiarli con collegamenti.
mkdir -p /tmp /app /gabbia/tmp /gabbia/browser /gabbia/app /gabbia/etc /gabbia/proc /gabbia/dev; : >/gabbia/proc/meminfo; : >/gabbia/dev/null; : >/gabbia/dev/urandom
for d in browser app etc proc/meminfo dev/null dev/urandom; do busybox mount -o bind /$d /gabbia/$d; done
ln -s /gabbia/tmp/scarico /tmp/scarico

# Rete via USB gadget (g_ether, driver dwc2): quando il PHY OTG e il
# controller si registrano compare usb0. Configuriamo 192.168.7.2/24 e
# avviamo telnetd sulla porta 23 (login diretto a /bin/sh; vedi bin/entra).
# Lato host: ip addr add 192.168.7.1/24 dev usb0; telnet 192.168.7.2
(
    i=0
    while [ $i -lt 60 ]; do
        [ -d /sys/class/net/usb0 ] && break
        i=$((i + 1))
        busybox sleep 1
    done
    if [ -d /sys/class/net/usb0 ]; then
        ifconfig usb0 192.168.7.2 netmask 255.255.255.0 up 2>/dev/null || {
            ifconfig usb0 up
            ip addr add 192.168.7.2/24 dev usb0
        }
        # Il PC prende da solo 192.168.7.1, senza router ne' DNS: la sua rete resta com'e'. Solo dal cavo.
        printf '%s\n' 'start 192.168.7.1' 'end 192.168.7.1' 'interface usb0' 'max_leases 1' 'lease_file /tmp/udhcpd.leases' \
            'pidfile /tmp/udhcpd.pid' 'option subnet 255.255.255.0' 'option lease 864000' >/tmp/udhcpd.conf
        busybox touch /tmp/udhcpd.leases; busybox udhcpd -f /tmp/udhcpd.conf </dev/null >/dev/null 2>&1 &
        echo "[initramfs] usb0: $(ifconfig usb0 | busybox tr '\n' ' ')" >/dev/tty0
        echo "[initramfs] ptmx=$(ls -l /dev/ptmx 2>&1) pts=$(mount | busybox grep devpts)" >/dev/tty0
        echo "[initramfs] porta 23 su usb0, host 192.168.7.1/24" >/dev/tty0
        /bin/busybox tcpsvd -v 192.168.7.2 23 /bin/entra
        echo "[initramfs] tcpsvd/telnetd terminato (rc=$?)" >/dev/tty0
    else
        echo "[initramfs] usb0 ASSENTE dopo 60s (USB gadget non registrato)" >/dev/tty0
    fi
) &

# --- Schermo dell'iPad: interfaccia a tocco (ipadui, riserva fbdesk) ---------
# Disegna direttamente su /dev/fb0 (simpledrm 1024x768 XRGB8888) e mette tty0 in
# KD_GRAPHICS: i messaggi di boot restano visibili finche' non parte.

# Memoria compressa (solo kernel 6.12): 96 MB in piu' per il browser.
if [ -e /sys/block/zram0/disksize ]; then
    echo 96M >/sys/block/zram0/disksize && busybox mkswap /dev/zram0 >/dev/null 2>&1 && busybox swapon /dev/zram0
fi

# Attende il framebuffer (simpledrm/fbcon) fino a ~15s.
i=0
while [ $i -lt 15 ]; do
    [ -e /dev/fb0 ] && break
    i=$((i + 1))
    busybox sleep 1
done

# --- Touchscreen multitouch (Zephyr2 su SPI1) ------------------------------
# Il daemon touchd alimenta e avvia il controller touch (LDO10 3.0V, upload
# firmware, report-mode), legge i frame EB e scrive in /tmp/touch.dat 7 int32 (e altri 4 per il secondo dito)
# LE (x,y,down,pressioni,x0,y0,xor); fbdesk lo legge per cursore e tap. Log in
# /tmp/touchd.log (avvio precedente: touchd.log.1). Riavvio: busybox pkill
# touchd. Per fermarlo e usare mtprobe: touch /tmp/touch.off. Un solo
# processo possiede SPI1. Gira in background come figlio di PID 1 (persistente),
# con respawn: touchd esce da solo se il controller non parte o
# smette di rispondere, e il nuovo avvio lo resetta.
mkdir -p /tmp
if [ -x /bin/touchd ] && [ -f /lib/firmware/zephyr2.bin ]; then
    echo "[initramfs] avvio daemon touch (touchd) -> /tmp/touch.dat" >/dev/tty0
    (
        while :; do
            if [ ! -e /tmp/touch.off ]; then
                [ -f /tmp/touchd.log ] && busybox mv /tmp/touchd.log /tmp/touchd.log.1
                # -g 5: senza pausa i frame arrivano slittati e il touch si blocca
                /bin/touchd -g 5 /lib/firmware/zephyr2.bin >/tmp/touchd.log 2>&1
                echo "touchd uscito (rc=$?)" >>/tmp/touchd.log
            fi
            busybox sleep 3
        done
    ) &
else
    echo "[initramfs] touch: /bin/touchd o /lib/firmware/zephyr2.bin assente -> cursore disabilitato" >/dev/tty0
fi

# Rende disponibili tutti gli applet di busybox col loro nome (per il terminale).
# I file gia' presenti non si toccano; esclusi quelli per la memoria flash.
(
    mkdir -p /usr/bin
    for a in $(busybox --list); do
        case $a in nand*|ubi*|flash*) continue ;; esac
        [ -e /bin/$a ] || [ -e /sbin/$a ] || [ -e /usr/bin/$a ] || busybox ln -s /bin/busybox /usr/bin/$a
    done
) 2>/dev/null &

# Documenti e impostazioni: dalla memoria interna alla RAM (circa mezzo secondo), poi una guardia li salva in secondo
# piano quando cambiano. Solo kernel 6.12 e una memoria su cui si e' provato (nand/memoria.c): altrove restano in RAM.
if [ -x /bin/memo ]; then
    /bin/memo carica </dev/null >/dev/null 2>&1 && /bin/memo guardia </dev/null >/dev/null 2>&1 &
    i=0; while [ ! -e /tmp/memoria.fatto ] && [ $i -lt 8 ]; do i=$((i + 1)); busybox sleep 1; done
fi
# Dimenticato il codice che sblocca l'iPad (desktop/codice.h): "installa --togli-codice" mette in questo Linux un numero a caso. Vale una volta
# sola, perche' il numero resta fra le impostazioni: un codice scelto dopo non si tocca.
if [ -s /etc/senza-codice ] && [ "$(busybox cat /etc/senza-codice)" != "$(busybox cat /tmp/senza-codice 2>/dev/null)" ]; then
    busybox rm -f /tmp/codice; busybox cp /etc/senza-codice /tmp/senza-codice
fi

# Solo kernel 6.12: ora dal PMU (non serve il PC), guardia dell'USB, audio, Wi-Fi gia' configurato.
case $(uname -r) in 6.12.*)
    busybox timeout 10 /bin/ora >/tmp/ora.log 2>&1
    /bin/usb-guardia </dev/null >/dev/null 2>&1 &
    # i file grandi nella memoria interna (archivio.py dal PC), in sola lettura su /archivio: l'indice si legge in circa 6 s
    [ -x /bin/archivio ] && /bin/archivio /archivio </dev/null >/tmp/archivio.log 2>&1 &
    if [ -x /bin/suono ]; then
        ( n=0; while [ $n -lt 5 ]; do n=$((n + 1)); /bin/suono servizio >>/tmp/suono.log 2>&1; busybox sleep 2; done; echo errore >/tmp/suono.stato ) </dev/null &
    fi
    if busybox grep -q '^network=' /tmp/wpa.conf 2>/dev/null && [ ! -e /tmp/wifi.off ]; then
        ( busybox sleep 3; /bin/wifi collega ) </dev/null >/tmp/wifi.avvio 2>&1 &
    fi ;;
esac

# ui-run avvia ipadui e la riavvia se esce; se proprio non parte, ripiega su fbdesk.
if [ -x /bin/ui-run ] && [ -e /dev/fb0 ]; then
    echo "[initramfs] avvio interfaccia a tocco su /dev/fb0" >/dev/tty0
    while :; do
        /bin/ui-run
        busybox sleep 2
    done
else
    # Fallback: nessun framebuffer o fbdesk assente -> shell sullo schermo.
    # `setsid -c` fa setsid() + ioctl(TIOCSCTTY) su fd 0 (= /dev/tty0) per
    # dare alla shell un controlling tty (job control, ^C). Il ciclo mantiene
    # vivo PID 1 anche se la shell termina.
    echo "[initramfs] fb0/fbdesk assente: shell interattiva su schermo" >/dev/tty0
    while :; do
        busybox setsid -c /bin/sh </dev/tty0 >/dev/tty0 2>&1
        echo "[initramfs] shell terminata; nuova shell tra 1 secondo..." >/dev/tty0
        busybox sleep 1
    done
fi
