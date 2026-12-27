# SPDX-License-Identifier: GPL-2.0-only
"""The partition table as ipad-partition reports it, and what every change to it needs on
this computer's side: a backup of the table before each write, and checks that a partition
is not in use."""
import datetime
import shlex

from . import gpt, ui

TOOLS = "/var/root/.ipad-bootloader"
DISK = "/dev/rdisk0s1"
PROTECTED = ("System", "Data")
# ipad-partition's exit statuses after a write was attempted
WRITE_STATUS = {13: "la tabella non è stata scritta", 15: "la tabella non è stata scritta",
                17: "rifiutato, niente di scritto", 14: "la scrittura della tabella si è fermata a metà"}


class Partition:
    def __init__(self, line):
        n, self.name, first, last, mib = line.split(" ", 4)
        self.n, self.first, self.last, self.mib = int(n), int(first), int(last), int(mib)
        self.device = "%ss%d" % (DISK, self.n)
        self.fs, self.label = "", ""

    @property
    def contents(self):
        if self.n <= 2:
            return "iOS"
        return {"ext": "ext4 '%s'" % self.label if self.label != "-" else "ext4 senza nome",
                "hfs": "HFS", "empty": "niente (zeri)"}.get(self.fs, "dati sconosciuti")


class Table:
    """ipad-partition status, parsed. OUT is _run's dict."""

    def __init__(self, out):
        self.out = out
        self.partitions = [Partition(l) for l in out.get("partition", [])]
        for line in out.get("fs", []):
            n, kind, label = (line.split(" ", 2) + ["-"])[:3]
            p = self.number(int(n))
            if p:
                p.fs, p.label = kind, label
        self.free = [tuple(int(x) for x in l.split()) for l in out.get("free", [])]

    def one(self, key, default=""):
        return self.out.get(key, [default])[-1]

    def number(self, n):
        return next((p for p in self.partitions if p.n == n), None)

    def named(self, name):
        return next((p for p in self.partitions if p.name == name), None)

    @property
    def pending(self):
        return self.one("pending") == "yes"

    def describe(self):
        lines = ["%-3s %-14s %9s  %s" % ("n.", "nome", "MB", "contenuto")]
        for p in self.partitions:
            lines.append("%-3d %-14s %9d  %s%s" % (p.n, p.name, p.mib, p.contents,
                                                  "  (non si cambia mai)" if p.name == "System" else ""))
        for first, last, mib in self.free:
            lines.append("%-3s %-14s %9d  settori %d-%d" % ("-", "(libero)", mib, first, last))
        lines.append("spazio di iOS: %s MB, %s liberi" % (self.one("data_fs_mib"), self.one("data_free_mib")))
        return lines


def tool(ctx):
    return ctx.s.push(ctx.dev.prebuilt("ipad-partition"), TOOLS)


def run(ctx, path, args):
    """ipad-partition's "key=value" lines as a dict (lists for repeated keys), its exit status"""
    p = ctx.s.run("%s %s" % (path, args), check=False, timeout=900)
    out = {}
    for line in p.stdout.decode(errors="replace").splitlines():
        if "=" in line:
            k, v = line.split("=", 1)
            out.setdefault(k, []).append(v)
    return out, p.returncode


def status(ctx, path):
    """the Table; stops when ipad-partition cannot read it"""
    out, code = run(ctx, path, "status")
    if code and "partition" not in out:
        ui.stop("la tabella delle partizioni non si può usare: %s" % out.get("error", ["stato %d" % code])[-1])
    return Table(out)


def backup(ctx):
    """the partition table sectors and the LwVM header saved on this computer before a write;
    their file names. Stops when they cannot be read whole and valid."""
    raw = ctx.s.run("dd if=%s bs=%d count=40 2>/dev/null" % (DISK, ctx.flash.sector)).stdout
    try:
        gpt.parse(raw, ctx.flash.sector)
    except gpt.GptError as e:
        ui.stop("la tabella delle partizioni non è come me l'aspetto (%s): non ho cambiato niente" % e)
    lwvm = ctx.s.run("dd if=/dev/rdisk0 bs=65536 count=1 2>/dev/null", check=False).stdout
    if len(lwvm) != 65536:
        ui.stop("non riesco a leggere l'inizio di /dev/rdisk0: non ho cambiato niente")
    stamp = datetime.datetime.now().strftime("%Y%m%d-%H%M%S")
    names = ["gpt-%s.bin" % stamp, "lwvm-%s.bin" % stamp]
    for name, data in zip(names, (raw, lwvm)):
        with open(ctx.state.file(name), "wb") as f:
            f.write(data)
    ui.ok("copia della tabella di adesso su questo PC: %s" % ", ".join(ctx.state.file(n) for n in names))
    return names


def in_use(ctx, p):
    """why partition P cannot be changed now, or None: mounted, or open by a process"""
    block = "/dev/disk0s1s%d" % p.n
    mounts = ctx.s.run("mount", check=False).stdout.decode(errors="replace")
    for line in mounts.splitlines():
        if line.split(" ", 1)[0] in (block, p.device):
            return "è in uso (%s)" % line.strip()
    held = ctx.s.run("lsof %s %s 2>/dev/null" % (shlex.quote(block), shlex.quote(p.device)),
                     check=False).stdout.decode(errors="replace").strip().splitlines()[1:]
    if held:
        return "la sta usando un programma: %s" % held[0]
    return None
