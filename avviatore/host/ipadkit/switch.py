# SPDX-License-Identifier: GPL-2.0-only
"""The iPad from Linux to iOS and back, over the cable and without touching it. Linux answers telnet on
192.168.7.2, only on USB (sorgenti/init.sh); what it restarts into is iOS, whose countdown is stopped as
ipad-hold does."""
import argparse
import socket
import time

from . import state, steps, ui, usbmux

LINUX = ("192.168.7.2", 23)
HOLD_S = 240                    # from the restart to the countdown: about a minute


def on_usb():
    """the devices in iOS on USB; [] also when usbmuxd is not running"""
    try:
        return usbmux.devices()
    except (usbmux.MuxError, OSError):
        return []


def linux_answers():
    """a connection to the shell of the iPad's Linux, or None"""
    try:
        return socket.create_connection(LINUX, timeout=5)
    except OSError:
        return None


def hold(end):
    """True once an iPad's countdown was stopped, before the time END"""
    while time.time() < end:
        for d in on_usb():
            try:
                s = usbmux.connect(steps.HOLD_PORT, d["udid"])
            except (usbmux.MuxError, OSError):
                continue
            try:
                s.settimeout(5)
                if s.recv(256):
                    return True
            except OSError:
                pass
            finally:
                s.close()
        time.sleep(0.2)
    return False


def leave_linux():
    """from Linux to iOS, documents saved first. False when no Linux answers"""
    s = linux_answers()
    if not s:
        return False
    time.sleep(0.7)
    s.settimeout(0.5)
    try:
        if b"ACCESSO SPENTO" in s.recv(4096):
            ui.stop("sull'iPad l'accesso dal PC è spento: accendilo in Rete, poi ripeti il comando.\n"
                    "Se non puoi, per esempio perché hai dimenticato il codice: tieni premuti Accensione e Home per 10 secondi,\n"
                    "riaccendi l'iPad e premi Home durante il conto alla rovescia. Resta in iOS, e il comando funziona")
    except OSError:                 # nothing said yet: a slow shell
        pass
    ui.info("Sull'iPad c'è Linux: salvo i documenti e lo riavvio in iOS. Ci vuole circa un minuto.")
    s.settimeout(5)
    s.sendall(b"/bin/busybox sync; [ -x /bin/memo ] && /bin/memo salva; /bin/busybox reboot -f\n")
    # the connection stays open, for the shell to finish, but its end never arrives: the network goes away with the iPad
    held = hold(time.time() + HOLD_S)
    s.close()
    if not held:
        ui.stop("iOS non si è fatto vivo in %d minuti: guarda lo schermo dell'iPad e ripeti il comando" % (HOLD_S // 60))
    ui.ok("l'iPad è in iOS")
    return True


def to_ios(image=None):
    """the steps.Context of an iPad set up by ./installa, in iOS and logged in, from either system"""
    if not on_usb() and not leave_linux():
        ui.stop(usbmux.NOT_RUNNING)
    udid = steps.one_ipad()
    ctx = steps.Context(udid, state.State(udid), argparse.Namespace(image=image, ipsw=None))
    ctx.s.batch = True
    for _ in range(40):                 # sshd starts a little after the countdown
        if ctx.s.run("true", check=False, timeout=30).returncode == 0:
            break
        time.sleep(2)
    steps.attach(ctx)
    return ctx


def to_linux(ctx):
    ctx.s.run("sync; (sleep 1; reboot) >/dev/null 2>&1 &", check=False)
    ui.ok("riavvio: fra circa un minuto c'è Linux")
