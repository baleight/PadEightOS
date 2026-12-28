# SPDX-License-Identifier: GPL-2.0-only
"""The installer's steps. Each one checks first and reports what it found; anything that
changes the iPad is described, asked for and verified after. Nothing is written to the
iPad without a yes, except the small read-only tools the checks run, copied to
/var/root/.ipad-bootloader. What it prints is in Italian."""
import datetime
import hashlib
import json
import os
import re
import secrets
import shlex
import subprocess
import sys
import time
import urllib.request

from . import REPO, device, flash, gpt, ipsw, linux, parts, session, ui, usbmux

TOOLS = "/var/root/.ipad-bootloader"
ALPINE = "/smx7MYTQIi2M"        # the DES hash of "alpine", the jailbreak's root password
MIN_BATTERY = 50
USUAL_MIB = 8192                 # the size proposed for the Linux partition, if a quarter of Data is not less


class Context:
    def __init__(self, udid, state, args):
        self.udid = udid
        self.state = state
        self.args = args
        self.s = session.Session(udid, state.file("known_hosts"))
        self.facts = {}
        self.dev = None                 # the device.Device, once step 1 knows it
        self.flash = None               # the flash.Found, with it


def _kv(text):
    return dict(l.split("=", 1) for l in text.splitlines() if "=" in l)


def _sh(ctx, command, **kw):
    return ctx.s.text(command, **kw).strip()


HOLD_PORT = 6150                # devices/*/device.h: ipad-bootloader's countdown answers there


def restart(ctx, why):
    """iOS restarted and back over USB SSH. An ipad-bootloader already installed is held in
    iOS (as ipad-hold does), so that it does not start Linux."""
    autoboot = ctx.s.run("grep -qx 'enabled=yes' /etc/ipad-bootloader.conf", check=False).returncode == 0
    ui.info("Riavvio l'iPad (%s): ci vuole circa un minuto." % why)
    ctx.s.run("sync; (sleep 1; reboot) >/dev/null 2>&1 &", check=False)
    ctx.s.close()
    end = time.time() + 300
    if autoboot:
        # The countdown lasts seconds and SSH attempts take longer: hold first, then log in.
        # The running daemon answers the hold port too, so wait for iOS to leave USB.
        gone = time.time() + 60
        while time.time() < gone and _on_usb(ctx):
            time.sleep(0.5)
        while time.time() < end and not _hold(ctx):
            time.sleep(0.2)
        if time.time() >= end:
            ui.stop("il conto alla rovescia dell'iPad non ha risposto in cinque minuti: forse è partito Linux. "
                    "Riportalo in iOS (./ipad-ferma, poi riavvialo) e ripeti il comando")
        ui.ok("conto alla rovescia fermato: l'iPad resta in iOS")
    else:
        time.sleep(20)
    while time.time() < end:
        if ctx.s.run("true", check=False, timeout=20).returncode == 0:
            ui.ok("l'iPad è tornato")
            return
        time.sleep(2)
    ui.stop("l'iPad non è tornato sul cavo in cinque minuti: riavvialo a mano e ripeti il comando")


def _on_usb(ctx):
    try:
        return any(d["udid"] == ctx.udid for d in usbmux.devices())
    except (usbmux.MuxError, OSError):
        return False


def _hold(ctx):
    """True once ipad-bootloader's countdown answers on HOLD_PORT (which stops it)"""
    try:
        s = usbmux.connect(HOLD_PORT, ctx.udid)
    except (usbmux.MuxError, OSError):
        return False
    try:
        s.settimeout(5)
        return bool(s.recv(256))
    except OSError:
        return False
    finally:
        s.close()


def _one(out, key, default=""):
    return out.get(key, [default])[-1]


def battery(ctx, ioreg):
    """stops below MIN_BATTERY % unless on external power"""
    found = _kv(_sh(ctx, "%s IOPMPowerSource" % ioreg, check=False))
    try:
        level = int(found["CurrentCapacity"]) * 100 // max(1, int(found["MaxCapacity"]))
    except (KeyError, ValueError):
        level = None
    external = found.get("ExternalConnected") == "true"
    ctx.facts.update(battery=level, charging=external)
    if level is None:
        ui.warn("non riesco a leggere la carica della batteria")
    elif level < MIN_BATTERY and not external:
        ui.stop("la batteria è al %d%%: caricala almeno al %d%%, o tieni l'iPad attaccato al caricatore" % (level, MIN_BATTERY))
    else:
        ui.ok("batteria al %s%%%s" % (level, ", in carica" if external else ""))


def known_flash(ctx, ioreg):
    """the iPad's flash; stops, with nothing written, when it is not one of the known ones"""
    found, why = flash.check(_sh(ctx, "%s IOFlashStorageDevice" % ioreg), ctx.dev)
    if why:
        ui.stop("non conosco la memoria di questo iPad (%s).\nMi fermo qui: non ho scritto niente." % why)
    ctx.flash = found
    ctx.facts["flash"] = str(found)
    return found


def attach(ctx, launcher=True):
    """for the tools run after ./install (./flash, ./partition): key login, a supported
    device, its flash, ipad-bootloader installed (when LAUNCHER), the battery. The ipad-ioreg
    path."""
    if not usbmux.available():
        ui.stop(usbmux.NOT_RUNNING)
    ctx.s.batch = True
    if ctx.s.run("true", check=False).returncode:
        ui.stop("questo PC non può ancora entrare nell'iPad: lancia prima ./installa")
    model, build = _sh(ctx, "sysctl -n hw.machine kern.osversion").split()
    ctx.dev = identify(model, build)
    ioreg = ctx.s.push(ctx.dev.prebuilt("ipad-ioreg"), TOOLS)
    known_flash(ctx, ioreg)
    if launcher and ctx.s.run("test -x /usr/libexec/ipad-bootloader-helper", check=False).returncode:
        ui.stop("su questo iPad manca l'avviatore: lancia ./installa")
    ui.ok("%s (%s) con iOS %s, %s" % (ctx.dev.name, model, ctx.dev.ios, ctx.flash))
    battery(ctx, ioreg)
    return ioreg


def one_ipad():
    """the UDID of the one iPad on USB (IPAD_UDID picks one of several)"""
    if not usbmux.available():
        ui.stop(usbmux.NOT_RUNNING)
    found = [d for d in usbmux.devices() if not os.environ.get("IPAD_UDID") or d["udid"] == os.environ["IPAD_UDID"]]
    if len(found) != 1:
        ui.stop("collega un solo iPad, acceso in iOS (tasto Home durante il conto alla rovescia, o ./ipad-ferma); "
                "se sono di più, scegli con IPAD_UDID")
    return found[0]["udid"]


# ---- step 1: connect and check ----------------------------------------------------------


def identify(model, build):
    """the device.Device for this model and iOS build; stops when none is supported"""
    dev = device.match(model, build)
    if not dev:
        ui.stop("questo è un %s con la versione %s di iOS; serve %s" % (model, build, device.describe_supported()))
    return dev


def connect(ctx):
    s = ctx.s
    session.ensure_key()
    try:
        banner = usbmux.connect(22, ctx.udid)
        banner.settimeout(10)
        first = banner.recv(64)
        banner.close()
    except (usbmux.MuxError, OSError) as e:
        ui.stop("sull'iPad non risponde SSH (%s). Installa OpenSSH da Cydia." % e)
    if not first.startswith(b"SSH-"):
        ui.stop("sulla porta 22 dell'iPad non c'è SSH")
    ui.ok("SSH risponde dal cavo: %s" % first.decode(errors="replace").strip())
    s.batch = True
    if s.run("true", check=False).returncode != 0:
        s.batch = False
        ui.warn("l'iPad non conosce ancora questo PC: ssh chiede la password di root")
        ui.info("(dopo il jailbreak è alpine; la chiede una volta sola)")
        if s.run("true", check=False, timeout=300).returncode != 0:
            ui.stop("non sono riuscito a entrare nell'iPad come root")

    model, build = _sh(ctx, "sysctl -n hw.machine kern.osversion").split()
    ctx.facts.update(model=model, build=build)
    ctx.dev = identify(model, build)
    ui.ok("%s (%s) con iOS %s (%s)" % (ctx.dev.name, model, ctx.dev.ios, build))
    missing = [t for t in ("dpkg", "openssl", "dd", "df") if s.run("command -v %s" % t, check=False).returncode]
    if missing:
        ui.stop("sull'iPad manca %s: installa da Cydia il pacchetto con quel nome" % ", ".join(missing))

    ioreg = s.push(ctx.dev.prebuilt("ipad-ioreg"), TOOLS)
    found = known_flash(ctx, ioreg)
    ui.ok("memoria riconosciuta: %s" % found)
    if not found.tested:
        ui.warn("nessuno ha ancora installato Linux su un iPad con questa memoria: sarebbe il primo.\n"
                "        L'installazione scrive attraverso iOS, come sugli altri, e si ferma se qualcosa non torna")

    battery(ctx, ioreg)

    df = _sh(ctx, "df -k /private/var").splitlines()[-1].split()
    data_free = int(df[3]) >> 10
    ctx.facts["data_free_mb"] = data_free
    ui.ok("spazio libero in iOS: %d MB" % data_free)

    # changes this step offers, each checked first
    key = open(session.KEY + ".pub").read().strip()
    keyed = s.run("grep -qF %s /var/root/.ssh/authorized_keys" % shlex.quote(key.split()[1]),
                  check=False).returncode == 0
    if keyed:
        ui.ok("questo PC entra senza password")
    elif ui.ask("Vuoi che questo PC entri nell'iPad con una sua chiave, senza password?", True):
        s.run("mkdir -p /var/root/.ssh && chmod 700 /var/root/.ssh && cat >> /var/root/.ssh/authorized_keys && "
              "chmod 600 /var/root/.ssh/authorized_keys", data=(key + "\n").encode())
        s.close()
        s.batch = True
        if s.run("true", check=False).returncode != 0:
            ui.stop("ho aggiunto la chiave ma l'iPad non la accetta")
        ui.ok("questo PC entra senza password")

    if s.run("test -f /etc/ssh/ssh_host_ed25519_key", check=False).returncode == 0:
        ui.ok("SSH ha una chiave moderna")
    else:
        ui.warn("SSH ha solo chiavi vecchie, che i programmi di oggi rifiutano")
        if ui.ask("Aggiungo una chiave moderna (ed25519)? La configurazione viene controllata prima di usarla", True):
            conf = "/etc/ssh/sshd_config"
            s.run("ssh-keygen -q -t ed25519 -N '' -f /etc/ssh/ssh_host_ed25519_key && "
                  "{ echo 'HostKey /etc/ssh/ssh_host_ed25519_key'; cat %s; } > %s.new && sshd -t -f %s.new && "
                  "{ [ -f %s.ipad-bootloader ] || cp -p %s %s.ipad-bootloader; } && chmod 644 %s.new && "
                  "mv %s.new %s" % ((conf,) * 9))
            # learned over the session its RSA key authenticated: later logins see this one
            pub = s.run("cat /etc/ssh/ssh_host_ed25519_key.pub").stdout.decode().split()[:2]
            with open(s.known_hosts, "a") as f:
                f.write("ipad-%s %s\n" % (ctx.udid, " ".join(pub)))
            ui.ok("chiave aggiunta (l'originale resta in sshd_config.ipad-bootloader)")

    hashed = (re.findall(r"^root:([^:]*):", _sh(ctx, "cat /etc/master.passwd", check=False), re.M) or [""])[0]
    if hashed == ALPINE:
        ui.warn("la password di root è ancora alpine, che conoscono tutti")
        if ui.ask("La cambio adesso (ne chiede una nuova)?", True):
            if s.interactive("passwd root") != 0:
                ui.warn("la password non è cambiata")
            else:
                ui.ok("password di root cambiata")
    else:
        ui.ok("la password di root non è quella predefinita")


# ---- step 2: recovery data ---------------------------------------------------------------


def recovery(ctx):
    s = ctx.s
    stamp = datetime.datetime.now().strftime("%Y%m%d-%H%M%S")
    sector = ctx.flash.sector
    raw = s.run("dd if=/dev/rdisk0s1 bs=%d count=40 2>/dev/null" % sector).stdout
    try:
        table = gpt.parse(raw, sector)
    except gpt.GptError as e:
        ui.stop("la tabella delle partizioni non è come me l'aspetto (%s): non ho scritto niente" % e)
    ctx.facts["gpt"] = table
    ui.ok("partizioni di adesso:")
    ui.info("\n".join(gpt.describe(table)))
    lwvm = s.run("dd if=/dev/rdisk0 bs=8192 count=1 2>/dev/null", check=False).stdout
    if len(lwvm) != 8192:
        ui.warn("non riesco a leggere l'inizio di /dev/rdisk0")
    files = {"gpt-%s.bin" % stamp: raw, "lwvm-%s.bin" % stamp: lwvm,
             "facts-%s.json" % stamp: json.dumps(ctx.facts, indent=2, default=str).encode()}
    for name, data in files.items():
        if data:
            with open(ctx.state.file(name), "wb") as f:
                f.write(data)
    ui.ok("copie di sicurezza su questo PC, in %s:" % ctx.state.dir)
    ui.info("\n".join(n for n, d in files.items() if d))

    try:
        dev = ctx.dev
        with urllib.request.urlopen("https://api.ipsw.me/v4/device/%s?type=ipsw" % dev.model, timeout=20) as r:
            firmwares = json.load(r).get("firmwares", [])
        signed = [f for f in firmwares if f.get("buildid") == dev.build and f.get("signed")]
        if signed:
            ui.ok("Apple firma ancora iOS %s: con iTunes si può sempre tornare all'iPad originale" % dev.ios)
        else:
            ui.warn("Apple non firma più iOS %s: con iTunes non si potrebbe tornare a questa versione" % dev.ios)
    except (OSError, ValueError) as e:
        ui.warn("non riesco a sapere se Apple firma ancora iOS %s (%s)" % (ctx.dev.ios, e))

    ui.info("I passi seguenti cambiano la memoria dell'iPad. Se qualcosa va storto si torna indietro\n"
            "ripristinando iOS %s con iTunes, che cancella tutto: salva prima quello che ti serve." % ctx.dev.ios)
    if not ctx.state.get("backup_confirmed"):
        if not ui.ask("Hai già una copia di quello che ti serve (o non c'è niente da tenere)?"):
            ui.stop("fai la copia, poi rilancia ./installa: riprende da qui")
        ctx.state.set("backup_confirmed", True)


# ---- step 3: Apple's boot files -----------------------------------------------------------


def apple_files(ctx):
    out = ctx.state.file("apple")
    want = ipsw.expected(ctx.dev)

    def present():
        for path, (size, digest) in want.items():
            p = os.path.join(out, path.lstrip("/"))
            if not os.path.isfile(p) or os.path.getsize(p) != size or \
                    hashlib.sha256(open(p, "rb").read()).hexdigest() != digest:
                return False
        return True

    if present():
        ui.ok("file di avvio di Apple pronti e controllati (%s)" % ", ".join(ctx.dev.apple_files))
        return
    image = ipsw.find(ctx.dev, ctx.args.ipsw)
    if image:
        ui.ok("iOS di Apple già scaricato: %s" % image)
    else:
        ui.info("Per avviare Linux servono due file di avvio di Apple, che si ricavano da iOS %s: lo scarico\n"
                "dal sito di Apple (%d MB). Resta su questo PC, in %s." % (ctx.dev.ios, ipsw.size_mb(ctx.dev),
                                                                           ipsw.CACHE))
        if not ui.ask("Lo scarico adesso?", True):
            ui.stop("se ce l'hai già indicalo con ./installa --ipsw FILE")
        try:
            image = ipsw.download(ctx.dev)
        except (OSError, RuntimeError) as e:
            ui.stop("lo scaricamento non è riuscito (%s): rilancia ./installa, riprende da dove era arrivato" % e)
        ui.ok("scaricato e controllato: %s" % image)
    why = ipsw.derive(ctx.dev, image, out)
    expected = "devices/%s/bootchain/expected.txt" % ctx.dev.key
    if why or not present():
        ui.stop("non riesco a ricavare i file di avvio: %s" % (why or "non corrispondono a " + expected))
    ui.ok("file di avvio pronti e controllati")


# ---- step 4: the Linux partition -----------------------------------------------------------


def apply(ctx, tool, args, what):
    """ipad-partition ARGS --yes after a backup of the table; stops with what happened when it
    fails"""
    names = parts.backup(ctx)
    done, code = parts.run(ctx, tool, args + " --yes")
    if code:
        ui.bad("%s: non riuscito (%s): %s" % (what, parts.WRITE_STATUS.get(code, "stato %d" % code),
                                              _one(done, "error")))
        if _one(done, "resized"):
            ui.warn("lo spazio di iOS è già stato ridotto: ./partizioni grow-data glielo restituisce")
        if code == 14:
            ui.warn("la tabella di prima è in %s (%s)" % (ctx.state.dir, ", ".join(names)))
        ui.stop("./partizioni list mostra la tabella com'è adesso")
    return done


def usual_size(lo, hi, chunk, data):
    """the size to propose: USUAL_MIB or a quarter of iOS's space, whichever is less, in whole chunks"""
    mib = min(USUAL_MIB, data // 4, hi)
    return max(lo, lo + (mib - lo) // chunk * chunk)


def linux_partition(ctx):
    tool = parts.tool(ctx)
    t = parts.status(ctx, tool)
    linux = t.named("Linux")
    if linux:
        ui.ok("la partizione Linux c'è già: %d MB" % linux.mib)
        ctx.state.set("linux_device", linux.device)
        return
    if t.pending:
        restart(ctx, "iOS deve ancora vedere le partizioni nuove")
        return linux_partition(ctx)
    others = [p for p in t.partitions if p.n > 2]
    if others and not ctx.args.image:
        ui.ok("accanto a iOS c'è già:")
        ui.info("\n".join("%s, %d MiB, %s" % (p.name, p.mib, p.device) for p in others))
        if ui.ask("Uso quello che c'è, senza aggiungere una partizione Linux?", True):
            return
    if _one(t.out, "error"):
        ui.stop("la tabella delle partizioni non si può cambiare: %s" % _one(t.out, "error"))
    lo, hi, chunk = int(t.one("min_mib")), int(t.one("max_mib")), int(t.one("chunk_mib"))
    ui.ok("iOS ha %s MB, %s liberi; gliene restano sempre almeno %s" %
          (t.one("data_mib"), t.one("data_free_mib"), t.one("reserve_mib")))
    if hi < lo:
        ui.stop("non c'è abbastanza posto per Linux: servono almeno %d MB, lasciandone %s a iOS. "
                "Cancella qualcosa da iOS e rilancia" % (lo, t.one("reserve_mib")))
    ui.info("Lo spazio per Linux si prende in fondo a quello di iOS, che tiene tutti i suoi file:\n"
            "da %d a %d MB, a passi di %d. A Linux ne bastano 256; il resto è per musica, foto e video\n"
            "copiati dal PC (archivio.py)." % (lo, hi, chunk))
    mib = ui.ask_number("Quanti MB per Linux?", lo, hi, chunk, usual_size(lo, hi, chunk, int(t.one("data_mib"))))
    if mib is None:
        ui.stop("non hai indicato quanto spazio usare")
    plan, code = parts.run(ctx, tool, "add Linux %d" % mib)
    if code:
        ui.stop("una partizione da %d MB non è possibile: %s" % (mib, _one(plan, "error", "stato %d" % code)))
    before, after = _one(plan, "plan_data_mib").split()
    ui.ok("calcolato e controllato, non ho ancora scritto niente:")
    ui.info("iOS     da %s a %s MB (i suoi file restano, cede solo spazio libero)\n"
            "Linux   %d MB, nuova" % (before, after, mib))
    if not ui.ask("Faccio posto a Linux adesso?"):
        ui.stop("non ho cambiato niente; rilancia ./installa quando vuoi")
    apply(ctx, tool, "add Linux %d" % mib, "la partizione per Linux")
    ui.ok("partizioni scritte e rilette: sono giuste")
    restart(ctx, "iOS deve vedere la partizione nuova")
    linux = parts.status(ctx, tool).named("Linux")
    if not linux or linux.mib != mib:
        ui.stop("dopo il riavvio la partizione Linux non è come previsto")
    ctx.state.set("linux_device", linux.device)
    ui.ok("la partizione Linux c'è: %d MB" % mib)


# ---- step 5: the launcher -----------------------------------------------------------------

def _version():
    return open(os.path.join(REPO, "VERSION")).read().strip()


def launcher(ctx):
    deb = ctx.state.file("%s_%s.deb" % (ctx.dev.package, _version()))
    p = subprocess.run([sys.executable, "-I", os.path.join(REPO, "scripts", "make-package.py"), _version(),
                        ctx.dev.key, ctx.state.file("apple"), deb],
                       stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    if p.returncode:
        ui.stop("non riesco a preparare il pacchetto dell'avviatore: %s" % p.stdout.decode(errors="replace").strip())
    digest = hashlib.sha256(open(deb, "rb").read()).hexdigest()
    installed = _sh(ctx, "dpkg-query -W -f '${Version}' %s 2>/dev/null" % ctx.dev.package, check=False)
    same = ctx.state.get("package_sha256") == digest and installed == _version()
    others = _sh(ctx, "dpkg-query -W -f '${Package} ' %s 2>/dev/null" % " ".join(ctx.dev.other_launchers),
                 check=False) if ctx.dev.other_launchers else ""
    if others:
        ui.ok("c'è già un altro avviatore (%s): questo passerà da quello" % others.strip())
    if same:
        ui.ok("l'avviatore c'è già (versione %s)" % installed)
    else:
        ui.info("Il pacchetto contiene il programma che da iOS avvia Linux, coi file del passo 3.\n"
                "Per ora non cambia l'accensione: fino all'ultimo passo iOS parte come prima.")
        if not ui.ask("Installo l'avviatore (versione %s) sull'iPad?" % _version(), True):
            ui.stop("non ho installato niente")
        remote = ctx.s.push(deb, TOOLS)
        r = ctx.s.run("dpkg -i --force-confold %s </dev/null 2>&1; status=$?; rm -f %s; exit $status" % (remote, remote), check=False,
                      timeout=600)
        if r.returncode:
            ui.stop("dpkg non è riuscito:\n%s" % r.stdout.decode(errors="replace")[-2000:])
        ctx.state.set("package_sha256", digest)
        ui.ok("installato")
    r = ctx.s.run("/usr/libexec/ipad-bootloader-helper check", check=False)
    out = r.stdout.decode(errors="replace").strip()
    if r.returncode == 78:
        ui.ok("l'avviatore funziona; manca Linux, che arriva col prossimo passo")
    elif r.returncode == 0:
        ui.ok("l'avviatore funziona e trova Linux")
    else:
        ui.stop("l'avviatore non va (stato %d): %s" % (r.returncode, out))


# ---- step 6: the Linux system -------------------------------------------------------------

EXT4_MAGIC_AT = 1024 + 56


def _image_check(path, partition_mib, sector, name="Linux"):
    """None when PATH looks like an ext4 image that fits; else why not"""
    size = os.path.getsize(path)
    with open(path, "rb") as f:
        f.seek(EXT4_MAGIC_AT)
        magic = f.read(2)
    if magic != b"\x53\xef":
        return "non è un'immagine ext4"
    if size % sector:
        return "non è fatta di settori interi da %d KB" % (sector >> 10)
    if size > partition_mib << 20:
        return "è di %d MB, più grande della partizione %s, che ne ha %d" % (size >> 20, name, partition_mib)
    return None


def write_system(ctx, image=None, ask=True, name="Linux"):
    """the ext4 image IMAGE (or --image) into the partition NAME, read back and checked; used by
    ./flash too"""
    image = image or ctx.args.image
    t = parts.status(ctx, parts.tool(ctx))
    p = t.named(name)
    if not p:
        ui.stop("non c'è una partizione %s (ci sono: %s)" % (name, ", ".join(q.name for q in t.partitions)))
    if p.n <= 2:
        ui.stop("%s è di iOS: Linux va in una partizione sua" % name)
    if t.pending:
        ui.stop("iOS deve ancora vedere le partizioni nuove: riavvia l'iPad e ripeti")
    device, mib = p.device, p.mib
    helper = "/usr/libexec/ipad-bootloader-helper check %d" % p.n
    have = ctx.s.run(helper, check=False).returncode == 0
    if not image:
        if have:
            ui.ok("nella partizione %s c'è un Linux che si può avviare" % name)
            return
        ui.stop("manca l'immagine di Linux da scrivere")
    why = _image_check(image, mib, ctx.flash.sector, name)
    if why:
        ui.stop("%s non può andare nella partizione %s: %s" % (image, name, why))
    why = parts.in_use(ctx, p)
    if why:
        ui.stop("la partizione %s non si può scrivere: %s" % (name, why))
    size = os.path.getsize(image)
    h = hashlib.sha256()
    with open(image, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    digest = h.hexdigest()
    ui.ok("immagine pronta: %d MB, per la partizione %s da %d MB" % (size >> 20, name, mib))
    if have or p.fs not in ("empty", ""):
        ui.warn("la partizione contiene già %s: viene sostituito. I documenti e le app non si toccano" %
                ("un Linux" if have else p.contents))
    if ask and not ui.ask("La scrivo adesso nella partizione %s?" % name, True):
        ui.stop("non ho scritto niente")

    def progress(sent, total):
        if sys.stdout.isatty():
            print("\r        %d di %d MB" % (sent >> 20, total >> 20), end="", flush=True)
    r = ctx.s.stream("dd ibs=65536 obs=1048576 of=%s 2>&1" % device, image, progress)
    if sys.stdout.isatty():
        print()
    if r.returncode:
        ui.stop("la scrittura non è riuscita: %s" % r.stdout.decode(errors="replace").strip())
    # a raw device reads only in whole sectors, and the image is that
    block = 1 << 20 if size % (1 << 20) == 0 else ctx.flash.sector
    back = _sh(ctx, "dd if=%s bs=%d count=%d 2>/dev/null | openssl dgst -sha256" %
               (device, block, size // block)).split()[-1]
    if back != digest:
        ui.stop("riletta, la partizione è diversa dall'immagine: ripeti il comando")
    ui.ok("scritta, riletta e uguale (SHA-256 %s...)" % digest[:16])
    r = ctx.s.run(helper, check=False)
    if r.returncode:
        ui.stop("l'avviatore non ci trova un Linux da avviare (stato %d): %s\n"
                "Nell'immagine serve /boot/payload.bin (avviatore/docs/IMAGES.md)." %
                (r.returncode, r.stdout.decode(errors="replace").strip()))
    ui.ok("l'avviatore lo trova e può avviarlo")
    ctx.state.set("system_sha256", digest)


def startable(text):
    """[(partition number, title)] of the systems "ipad-boot systems" says can start"""
    return [(int(m.group(1)), m.group(2).strip())
            for m in re.finditer(r"^(\d+)  can start  (.{16})", text, re.M)]


def saving(ctx):
    """whether Linux may save its documents in this iPad's flash: asked once, when nobody has tried it yet"""
    if ctx.flash.saves:
        return True
    yes = ctx.state.get("saving")
    if yes is None:
        ui.warn("su questa memoria nessuno ha ancora provato a far salvare a Linux app e documenti")
        ui.info("Linux li scrive in blocchi di riserva che iOS non usa: prima controlla che siano davvero liberi, poi\n"
                "rilegge tutto. Se dici di no, app e documenti restano solo finché l'iPad è acceso.")
        yes = ui.ask("Vuoi che Linux li salvi lo stesso?")
        ctx.state.set("saving", yes)
    return yes


def our_linux(ctx, ask=True):
    """the Linux of sistema/, made complete with the firmware of this iPad, into the Linux partition;
    skipped when it is already the one written there from this computer"""
    try:
        new = linux.version()
        files, own = linux.firmware(ctx)
        save = saving(ctx)
        if getattr(ctx.args, "togli_codice", False):
            files[linux.FORGOTTEN] = b"%s\n" % secrets.token_hex(8).encode()
        want = "%s %s%s" % (new, linux.sha(b"".join([*linux.parts().values(), *files.values()])), "" if save else " solo RAM")
        helper = "/usr/libexec/ipad-bootloader-helper check %d" % parts.status(ctx, parts.tool(ctx)).named("Linux").n
        if ctx.state.get("linux") == want and ctx.s.run(helper, check=False).returncode == 0:
            ui.ok("Linux %s c'è già" % new)
            return
        ui.ok("firmware del touch e del Wi-Fi presi dall'iOS di questo iPad e controllati")
        if not own:
            ui.warn("non riesco a leggere l'indirizzo Wi-Fi di questo iPad: Linux ne userà uno inventato, sempre lo stesso")
        if not ctx.flash.saves and save:
            files[linux.CONSENT] = b"si\n"
        out = ctx.state.file("linux.ext4")
        size = linux.image(out, files)
        ui.ok("Linux %s preparato per questo iPad (si avvia da %.1f MB)" % (new, size / 1e6))
    except linux.LinuxError as e:
        ui.stop(str(e))
    write_system(ctx, out, ask=ask)
    os.remove(out)
    ctx.state.set("linux", want)


def linux_system(ctx):
    if parts.status(ctx, parts.tool(ctx)).named("Linux"):
        ctx.state.set("system", None)
        return write_system(ctx) if ctx.args.image else our_linux(ctx)
    text = _sh(ctx, "ipad-boot systems", check=False)
    found = startable(text)
    if not found:
        ui.stop("nessuna partizione contiene un sistema da avviare:\n%s" % text)
    for n, title in found:
        ui.ok("%s, nella partizione %d, si può avviare" % (title, n))
    ctx.state.set("system", found[0][0])
    ctx.state.set("system_sha256", "partition %d: %s" % found[0])


# ---- step 7: trial boot -------------------------------------------------------------------


def _gone_from_usb(ctx):
    try:
        return all(d["udid"] != ctx.udid for d in usbmux.devices())
    except usbmux.MuxError:
        return True


def trial_boot(ctx):
    if ctx.state.get("trial_ok") == ctx.state.get("system_sha256"):
        ui.ok("questo Linux è già partito una volta su questo iPad")
        return
    if "enabled=yes" in _sh(ctx, "ipad-boot status", check=False):
        ui.ok("non serve: questo iPad avvia già Linux da solo (se non parte tre volte di fila, resta in iOS)")
        return
    ui.info("Adesso Linux parte da iOS una volta sola, per prova: lo schermo si spegne, poi compare Linux.\n"
            "Per tornare in iOS: Sistema, Spegni o riavvia, Riavvia. Se non risponde, tieni premuti\n"
            "insieme Home e il tasto di accensione per 10 secondi.")
    if not ui.ask("Avvio Linux?", True):
        ui.stop("non l'ho avviato; rilancia ./installa quando vuoi")
    n = ctx.state.get("system")
    r = ctx.s.run("ipad-boot boot %d" % n if n else "/usr/libexec/ipad-bootloader-helper boot", check=False)
    if r.returncode:
        ui.stop("l'avviatore non è riuscito ad avviare Linux (stato %d): %s" %
                (r.returncode, r.stdout.decode(errors="replace").strip()))
    ctx.s.close()
    end = time.time() + 180
    while time.time() < end and not _gone_from_usb(ctx):
        time.sleep(2)
    if not _gone_from_usb(ctx):
        ui.stop("dopo tre minuti iOS non ha ancora lasciato il posto a Linux: sull'iPad guarda "
                "/var/log/ipad-bootloader-helper.log")
    ui.ok("iOS ha lasciato il posto a Linux")
    if not ui.ask("Sull'iPad è comparsa la Home di Linux? Rispondi dopo averla vista", True):
        ui.stop("Linux non è partito: tieni premuti Home e accensione per 10 secondi per tornare in iOS.\n"
                "L'accensione dell'iPad non è cambiata")
    ui.info("Prova il touch, poi riavvia l'iPad: Sistema, Spegni o riavvia, Riavvia.\n"
            "Aspetto che torni iOS...")
    end = time.time() + 900
    while time.time() < end:
        if not _gone_from_usb(ctx) and ctx.s.run("true", check=False, timeout=20).returncode == 0:
            break
        time.sleep(3)
    else:
        ui.stop("iOS non è tornato in 15 minuti; quando c'è rilancia ./installa")
    ui.ok("iOS è tornato")
    ctx.state.set("trial_ok", ctx.state.get("system_sha256"))


# ---- step 8: bootloader mode --------------------------------------------------------------


def bootloader_mode(ctx):
    status = _sh(ctx, "ipad-boot status", check=False)
    if "enabled=yes" in status:
        ui.ok("all'accensione parte Linux")
        return offer_restart(ctx)
    ui.info("Dal prossimo riavvio l'iPad mostra un conto alla rovescia di 5 secondi e poi avvia Linux.\n"
            "Per fermarsi prima: tasto Home durante il conto, o ./ipad-ferma dal PC. Da lì ./ipad-ssh apre\n"
            "un terminale su iOS, e ./ipad-ssh ipad-boot disable rimette la Home di iOS com'era.")
    if not ui.ask("Faccio partire Linux all'accensione?"):
        ui.stop("non ho cambiato l'accensione; rilancia ./installa quando vuoi")
    r = ctx.s.run("ipad-boot enable", check=False, timeout=300)
    if r.returncode:
        ui.stop("ipad-boot enable non è riuscito: %s" % r.stdout.decode(errors="replace").strip())
    if "enabled=yes" not in _sh(ctx, "ipad-boot status", check=False):
        ui.stop("l'avvio automatico non risulta attivo")
    ui.ok("all'accensione parte Linux")
    offer_restart(ctx)


def offer_restart(ctx):
    if ui.ask("Riavvio l'iPad in Linux?", True):
        ui.info("Riavvio: fra circa un minuto compare il conto alla rovescia, poi Linux.")
        ctx.s.run("sync; (sleep 1; reboot) >/dev/null 2>&1 &", check=False)


STEPS = [("collego e controllo l'iPad", connect),
         ("copie di sicurezza", recovery),
         ("file di avvio di Apple", apple_files),
         ("posto per Linux", linux_partition),
         ("avviatore", launcher),
         ("Linux", linux_system),
         ("primo avvio di prova", trial_boot),
         ("avvio automatico", bootloader_mode)]
LATER = []
