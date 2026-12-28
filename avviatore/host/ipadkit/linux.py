# SPDX-License-Identifier: GPL-2.0-only
"""The Linux system of this repository (sistema/), made complete for one iPad on this computer.

What sistema/ holds has none of Apple's files. Two pieces of hardware need one each: the touch
controller and the Wi-Fi chip run firmware that iOS loads into them. They are read from the iOS of
the iPad being installed, checked against the known ones of iOS 5.1.1, put into the initramfs, and
stay on this computer and on that iPad."""
import hashlib
import lzma
import os
import plistlib
import re
import shutil
import struct
import subprocess

from . import REPO, payload, usbmux

SISTEMA = os.environ.get("IPAD_SISTEMA") or os.path.join(os.path.dirname(REPO), "sistema")
PARTS = ("zImage", "k48ap.dtb", "initramfs.cpio.xz")
IMAGE_MIB = 64                          # the ext4; the rest of the partition is for archivio.py
TOUCH, WIFI = "/usr/share/firmware/multitouch/iPad.mtprops", "/usr/share/firmware/wifi/4329b1/duo"
TOUCH_NAME = "Z2F13,1"                  # AppleMultitouchSPI's name for the controller of K48, every iPad 1
# iOS 5.1.1 (9B206)
SHA256 = {"touch": "2679e4984678d67972744d9967804fd84d6e1f6e86e962f3aecf88bf89c8daa3",
          "duo.bin": "dcd647633e1b1a032c8ad6446002ec94049e4a93a3231861604e0254113afd4d",
          "duo.txt": "e212e9cf304a3c0fd31d33a7b4a1fc55cc63cc93fdf763df688be03a5a7f055a"}
FILES = ("lib/firmware/zephyr2.bin", "lib/firmware/brcm/brcmfmac4329-sdio.bin",
         "lib/firmware/brcm/brcmfmac4329-sdio.txt")
CONSENT = "etc/memoria.si"              # sorgenti/nand/memoria.c saves on a flash it was never tried on only with this
FORGOTTEN = "etc/senza-codice"          # sorgenti/init.sh removes the unlock code once for each different number in this
# the ARM filter and a 16 MiB dictionary: what the kernel's decoder takes, as sorgenti/build-612.sh
XZ = [{"id": lzma.FILTER_ARM}, {"id": lzma.FILTER_LZMA2, "preset": 9 | lzma.PRESET_EXTREME, "dict_size": 16 << 20,
       "lc": 2, "lp": 2}]


class LinuxError(Exception):
    pass


def sha(data):
    return hashlib.sha256(data).hexdigest()


def version(folder=None):
    with open(os.path.join(folder or SISTEMA, "VERSIONE")) as f:
        return f.read().split()[0]


def parts(folder=None):
    """{name: bytes} of PARTS, checked against SHA256SUMS"""
    folder, out = folder or SISTEMA, {}
    try:
        with open(os.path.join(folder, "SHA256SUMS")) as f:
            want = dict(reversed(l.split()) for l in f if l.strip())
        for name in PARTS:
            with open(os.path.join(folder, name), "rb") as f:
                out[name] = f.read()
            if sha(out[name]) != want.get(name):
                raise LinuxError("%s/%s è rovinato: scarica di nuovo il repository" % (folder, name))
    except OSError as e:
        raise LinuxError("manca una parte di Linux: %s" % e)
    return out


def mac_address(ctx):
    """the Wi-Fi address iOS uses; else one of our own, always the same for the same iPad"""
    said = usbmux.lockdown(ctx.udid, "WiFiAddress")
    text = b"ether " + said.lower().encode() if isinstance(said, str) else \
        ctx.s.run("ifconfig en0 2>/dev/null || /sbin/ifconfig en0 2>/dev/null", check=False).stdout
    m = re.search(rb"ether ((?:[0-9a-f]{1,2}:){5}[0-9a-f]{1,2})", text)
    if m:
        mac = bytes(int(b, 16) for b in m.group(1).split(b":"))
        if any(mac) and not mac[0] & 1:
            return mac, True
    return b"\x02K48" + hashlib.sha256(ctx.udid.encode()).digest()[:2], False


def nvram(text, mac):
    """duo.txt with the iPad's address, which iOS gives the chip some other way"""
    if re.search(rb"^macaddr=", text, re.M):
        return text
    return text.rstrip(b"\r\n") + b"\nmacaddr=" + b":".join(b"%02x" % b for b in mac) + b"\n"


def firmware(ctx):
    """({name in the initramfs: bytes}, whether the Wi-Fi address is iOS's own), read from the iPad"""
    def read(path):
        p = ctx.s.run("cat %s" % path, check=False)
        if p.returncode or not p.stdout:
            raise LinuxError("su questo iPad manca %s" % path)
        return p.stdout
    try:
        touch = plistlib.loads(read(TOUCH))[TOUCH_NAME]["Constructed Firmware"]
    except (KeyError, ValueError, plistlib.InvalidFileException):
        raise LinuxError("%s non contiene il firmware del touch" % TOUCH)
    chip, text = read(WIFI + ".bin"), read(WIFI + ".txt")
    for name, data in (("touch", touch), ("duo.bin", chip), ("duo.txt", text)):
        if sha(data) != SHA256[name]:
            raise LinuxError("il firmware %s di questo iPad non è quello di iOS 5.1.1" % name)
    mac, own = mac_address(ctx)
    return dict(zip(FILES, (touch, chip, nvram(text, mac)))), own


def _header(ino, mode, nlink, size, name):
    return b"070701" + b"".join(b"%08X" % x for x in (ino, mode, 0, 0, nlink, 0, size, 0, 0, 0, 0, len(name), 0)) + name


def _pad(data):
    return data + bytes(-len(data) % 4)


def add(cpio, files):
    """the newc archive CPIO with FILES, and the directories they need, before its end"""
    end, names = 0, set()
    while True:
        if cpio[end:end + 6] != b"070701":
            raise LinuxError("l'initramfs non è un archivio cpio")
        size, length = int(cpio[end + 54:end + 62], 16), int(cpio[end + 94:end + 102], 16)
        name = cpio[end + 110:end + 110 + length - 1].decode()
        if name == "TRAILER!!!":
            break
        names.add(name)
        data = (end + 110 + length + 3) & ~3
        end = (data + size + 3) & ~3
    out, ino = bytearray(cpio[:end]), len(names) + 1
    for path, data in files.items():
        if path in names:
            raise LinuxError("l'initramfs contiene già %s" % path)
        folders = path.split("/")[:-1]
        for i in range(1, len(folders) + 1):
            folder = "/".join(folders[:i])
            if folder not in names:
                out += _pad(_header(ino, 0o40755, 2, 0, folder.encode() + b"\0"))
                names.add(folder)
                ino += 1
        out += _pad(_header(ino, 0o100644, 1, len(data), path.encode() + b"\0"))
        out += _pad(data)
        names.add(path)
        ino += 1
    return bytes(out) + _pad(_header(0, 0, 1, 0, b"TRAILER!!!\0"))


def image(out, files, folder=None, label="Linux"):
    """OUT: the ext4 image of the system with FILES in it; its payload's size"""
    if not shutil.which("mke2fs"):
        raise LinuxError("manca mke2fs: installa il pacchetto e2fsprogs")
    p = parts(folder)
    cpio = add(lzma.decompress(p["initramfs.cpio.xz"]), files)
    xz = lzma.compress(cpio, format=lzma.FORMAT_XZ, check=lzma.CHECK_CRC32, filters=XZ)
    try:
        data = payload.build(p["zImage"], p["k48ap.dtb"], xz)
    except payload.PayloadError as e:
        raise LinuxError(str(e))
    root = out + ".d"
    shutil.rmtree(root, ignore_errors=True)
    os.makedirs(os.path.join(root, "boot"))
    with open(os.path.join(root, "boot", "payload.bin"), "wb") as f:
        f.write(data)
    if os.path.exists(out):
        os.remove(out)
    try:
        r = subprocess.run(["mke2fs", "-q", "-t", "ext4", "-b", "4096", "-O", "^has_journal", "-E", "root_owner=0:0",
                            "-L", label, "-d", root, out, "%dM" % IMAGE_MIB], stdout=subprocess.PIPE,
                           stderr=subprocess.STDOUT)
        if r.returncode:
            raise LinuxError("mke2fs: %s" % r.stdout.decode(errors="replace").strip())
    finally:
        shutil.rmtree(root, ignore_errors=True)
    return len(data)
