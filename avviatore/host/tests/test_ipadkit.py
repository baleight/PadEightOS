# SPDX-License-Identifier: GPL-2.0-only
"""Host tests of ipadkit's pure parts: the GPT parser on tables made here, the flash check against
the known chips, the device descriptions, and the Linux made complete for one iPad (with stand-ins
for Apple's firmware)."""
import hashlib
import lzma
import os
import plistlib
import shutil
import socket
import struct
import subprocess
import sys
import tempfile
import threading
import unittest
import uuid
import zlib

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
from ipadkit import device, flash, gpt, linux, parts, payload, session, steps, usbmux  # noqa: E402


def make_gpt(parts, last_usable=3888585, S=4096):
    """sectors 0..5 of a disk with PARTS [(name, first, last)], as LwVM presents it"""
    entries = bytearray(128 * 128)
    for i, (name, first, last) in enumerate(parts):
        e = uuid.UUID("48465300-0000-11aa-aa11-00306543ecac").bytes_le + uuid.uuid4().bytes_le
        e += struct.pack("<QQQ", first, last, 0) + name.encode("utf-16-le").ljust(72, b"\0")
        entries[i * 128:(i + 1) * 128] = e
    h = bytearray(92)
    h[:8] = b"EFI PART"
    struct.pack_into("<IIII", h, 8, 0x10000, 92, 0, 0)
    struct.pack_into("<QQQQ", h, 24, 1, last_usable + 1, 6, last_usable)
    h[56:72] = uuid.uuid4().bytes_le
    struct.pack_into("<QIII", h, 72, 2, 128, 128, zlib.crc32(bytes(entries)))
    struct.pack_into("<I", h, 16, zlib.crc32(bytes(h)))
    disk = bytearray(6 * S)
    disk[S:S + 92] = h
    disk[2 * S:2 * S + len(entries)] = entries
    return bytes(disk)


class Gpt(unittest.TestCase):
    TABLE = [("System", 6, 271817), ("Data", 271818, 3626441), ("Linux", 3626442, 3888585)]

    def test_parse(self):
        for S, mib in ((4096, 1024), (8192, 2048)):
            t = gpt.parse(make_gpt(self.TABLE, S=S), S)
            self.assertEqual([p["name"] for p in t["partitions"]], ["System", "Data", "Linux"])
            self.assertEqual(t["partitions"][2]["first"], 3626442)
            self.assertEqual(t["last_usable"], 3888585)
            self.assertIn("Linux      %d MiB" % mib, "\n".join(gpt.describe(t)))

    def test_damaged(self):
        for S in (4096, 8192):
            raw = bytearray(make_gpt([("System", 6, 271817)], S=S))
            raw[2 * S + 40] ^= 1                    # an entry byte: the entries' CRC fails
            with self.assertRaises(gpt.GptError):
                gpt.parse(bytes(raw), S)
            with self.assertRaises(gpt.GptError):
                gpt.parse(b"\0" * (6 * S), S)

    def test_other_sector(self):
        with self.assertRaises(gpt.GptError):
            gpt.parse(make_gpt(self.TABLE, S=8192), 4096)
        with self.assertRaises(gpt.GptError):
            gpt.parse(make_gpt(self.TABLE, S=4096), 8192)


class Systems(unittest.TestCase):
    def test_startable(self):
        text = ("3  can start  Nerves           Partition 3 (Nerves), its own launcher\n"
                "4  cannot     Debian           Debian (partition 4): no /boot/payload.bin\n"
                "5  can start  My system        Partition 5 (Linux)\nlast started: 3\n")
        self.assertEqual(steps.startable(text), [(3, "Nerves"), (5, "My system")])
        self.assertEqual(steps.startable("no partition holds an ext4 file system\n"), [])


class Flash(unittest.TestCase):
    """iOS's IOFlashStorageDevice, as ipad-ioreg prints it, of made-up iPads with the known chips"""

    def text(self, chip, enables, **other):
        v = {"ppn-device": "false", "toggle-device": "false", "device-readid": chip.id, "vendor-type": chip.vendor,
             "#ce": enables, "#ce-blocks": chip.blocks, "#block-pages": chip.pages, "#page-bytes": chip.page,
             "#spare-bytes": chip.spare, "logical-page-size": chip.page, "extra": 1}
        v.update({k.replace("_", "-") if not k.startswith("n_") else "#" + k[2:].replace("_", "-"): x
                  for k, x in other.items()})
        return "".join("%s=%s\n" % kv for kv in v.items() if kv[1] is not None)

    def test_known(self):
        d = device.load("ipad1_1")
        chips = flash.chips(d)
        self.assertGreater(len(chips), 5)
        for chip in chips:
            self.assertIn(chip.page, (4096, 8192))
            for enables in chip.enables:
                found, why = flash.check(self.text(chip, enables), d)
                self.assertIsNone(why)
                self.assertEqual((found.sector, found.enables, found.tested), (chip.page, enables, chip.tested))
        self.assertTrue(any(c.tested for c in chips) and any(not c.tested for c in chips))
        self.assertTrue(all(c.tested for c in chips if c.saves))

    def test_unknown(self):
        d = device.load("ipad1_1")
        chip = flash.chips(d)[0]
        e = chip.enables[0]
        for what, other in (("chip sconosciuto", {"device_readid": 1}), ("chip sconosciuto", {"device_readid": None}),
                            ("#ce-blocks", {"n_ce_blocks": chip.blocks + 1}), ("#block-pages", {"n_block_pages": 7}),
                            ("vendor-type", {"vendor_type": 1}), ("logical-page-size", {"logical_page_size": 512}),
                            ("toggle-device", {"toggle_device": "true"}), ("ppn-device", {"ppn_device": None})):
            found, why = flash.check(self.text(chip, e, **other), d)
            self.assertIsNone(found)
            self.assertIn(what, why)
        found, why = flash.check(self.text(chip, 3), d)
        self.assertIsNone(found)
        self.assertIn("#ce", why)
        self.assertEqual(flash.check("", d)[0], None)


class Size(unittest.TestCase):
    def test_usual(self):
        # a 64 GB iPad, one of 16 GB, one almost full, and one with little space
        self.assertEqual(steps.usual_size(256, 40000, 16, 59518), 8192)
        self.assertEqual(steps.usual_size(256, 9000, 16, 13104), 3264)
        self.assertEqual(steps.usual_size(256, 512, 64, 13104), 512)
        self.assertEqual(steps.usual_size(256, 300, 16, 800), 256)
        for data in range(2000, 60000, 777):
            for hi in range(256, 9000, 513):
                mib = steps.usual_size(256, hi, 32, data)
                self.assertTrue(256 <= mib <= hi and (mib - 256) % 32 == 0)


class Shell:
    """what linux.firmware asks the iPad, answered from FILES {path: bytes}"""

    def __init__(self, files, ifconfig=b""):
        self.files, self.ifconfig = files, ifconfig

    def run(self, command, check=True):
        if command.startswith("ifconfig"):
            return subprocess.CompletedProcess(command, 0, self.ifconfig, b"")
        data = self.files.get(command.split()[-1])
        return subprocess.CompletedProcess(command, 0 if data else 1, data or b"", b"")


class Ctx:
    udid = "0" * 40

    def __init__(self, *a, **kw):
        self.s = Shell(*a, **kw)


def make_dtb():
    """/chosen with the two placeholders an initramfs needs, as a device tree blob"""
    names = b"linux,initrd-start\0linux,initrd-end\0"
    prop = lambda off: struct.pack(">IIII", payload.FDT_PROP, 4, off, 0)
    tree = (struct.pack(">II", payload.FDT_BEGIN_NODE, 0) + struct.pack(">I", payload.FDT_BEGIN_NODE) + b"chosen\0\0" +
            prop(0) + prop(names.index(b"linux,initrd-end")) +
            struct.pack(">III", payload.FDT_END_NODE, payload.FDT_END_NODE, payload.FDT_END))
    head = 40 + 16
    return struct.pack(">10I", payload.FDT_MAGIC, head + len(tree) + len(names), head, head + len(tree), 40, 17, 16, 0,
                       len(names), len(tree)) + bytes(16) + tree + names


class Linux(unittest.TestCase):
    """a small system in the place of sistema/, and files of ours in the place of Apple's"""
    TOUCH, CHIP, TEXT = b"touch" * 99, b"chip" * 500, b"boardtype=0x4e4\nboardrev=0x1\n\n"
    IFCONFIG = (b"en0: flags=8863<UP> mtu 1500\n\tinet6 fe80::1 prefixlen 64\n\tether 7c:6d:62:1:2a:ff \n"
                b"\tmedia: autoselect\n")

    def setUp(self):
        self.dir = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.dir)
        self.saved = dict(linux.SHA256)
        self.addCleanup(linux.SHA256.update, self.saved)
        linux.SHA256.update({"touch": linux.sha(self.TOUCH), "duo.bin": linux.sha(self.CHIP),
                             "duo.txt": linux.sha(self.TEXT)})
        props = {linux.TOUCH_NAME: {"Constructed Firmware": self.TOUCH}, "Z2F9,1": {"Constructed Firmware": b"no"}}
        self.files = {linux.TOUCH: plistlib.dumps(props, fmt=plistlib.FMT_BINARY), linux.WIFI + ".bin": self.CHIP,
                      linux.WIFI + ".txt": self.TEXT}
        # the system: an initramfs with a program, a folder and a device node
        cpio = b"".join(linux._pad(linux._header(i, m, 1, len(d), n)) + linux._pad(d) for i, m, n, d in (
            (1, 0o40755, b"bin\0", b""), (2, 0o100755, b"bin/program\0", b"#!/bin/sh\n"), (3, 0o40755, b"lib\0", b""),
            (0, 0, b"TRAILER!!!\0", b"")))
        z = bytearray(8192)
        struct.pack_into("<I", z, 0x24, 0x016F2818)
        self.system = {"zImage": bytes(z), "k48ap.dtb": make_dtb(),
                       "initramfs.cpio.xz": lzma.compress(cpio)}
        for name, data in self.system.items():
            with open(os.path.join(self.dir, name), "wb") as f:
                f.write(data)
        with open(os.path.join(self.dir, "SHA256SUMS"), "w") as f:
            f.writelines("%s  %s\n" % (linux.sha(d), n) for n, d in self.system.items())
        with open(os.path.join(self.dir, "VERSIONE"), "w") as f:
            f.write("16 (27 dicembre 2026)\n")

    def read(self, path):
        with open(path, "rb") as f:
            return f.read()

    def test_firmware(self):
        got, own = linux.firmware(Ctx(self.files, self.IFCONFIG))
        self.assertTrue(own)
        self.assertEqual([got[n] for n in linux.FILES[:2]], [self.TOUCH, self.CHIP])
        self.assertEqual(got[linux.FILES[2]], b"boardtype=0x4e4\nboardrev=0x1\nmacaddr=7c:6d:62:01:2a:ff\n")

    def test_no_address(self):
        a, own = linux.firmware(Ctx(self.files))
        b, _ = linux.firmware(Ctx(self.files, b"en0: no such interface\n"))
        zero, _ = linux.firmware(Ctx(self.files, b"\tether 0:0:0:0:0:0\n"))
        self.assertFalse(own)
        self.assertEqual(a, b)
        self.assertEqual(a, zero)
        self.assertRegex(a[linux.FILES[2]], rb"\nmacaddr=02:4b:34:38:[0-9a-f]{2}:[0-9a-f]{2}\n$")

    def test_lockdown(self):
        def ipad(answer):
            a, b = socket.socketpair()

            def run():
                n = struct.unpack(">I", b.recv(4, socket.MSG_WAITALL))[0]
                asked.append(plistlib.loads(b.recv(n, socket.MSG_WAITALL)))
                b.sendall(answer[:3])
                b.sendall(answer[3:])
                b.close()
            threading.Thread(target=run, daemon=True).start()
            return lambda port, udid: a

        def said(d):
            body = plistlib.dumps(d)
            return struct.pack(">I", len(body)) + body
        asked, real = [], usbmux.connect
        self.addCleanup(setattr, usbmux, "connect", real)
        usbmux.connect = ipad(said({"Key": "WiFiAddress", "Value": "7C:6D:62:01:2A:FF"}))
        mac, own = linux.mac_address(Ctx({}))
        self.assertEqual((mac, own), (bytes.fromhex("7c6d62012aff"), True))
        self.assertEqual((asked[0]["Request"], asked[0]["Key"]), ("GetValue", "WiFiAddress"))
        for answer in (said({"Error": "GetProhibited"}), said({"Value": "none"}), said([1]), struct.pack(">I", 9) + b"x", b""):
            usbmux.connect = ipad(answer or b"\0\0\0")
            self.assertFalse(linux.mac_address(Ctx({}))[1])

    def test_other_firmware(self):
        for path in self.files:
            for data in (None, b"x", self.files[path] + b"x"):
                with self.assertRaises(linux.LinuxError):
                    linux.firmware(Ctx(dict(self.files, **{path: data})))

    def test_damaged_system(self):
        self.assertEqual(linux.version(self.dir), "16")
        self.assertEqual(linux.parts(self.dir), self.system)
        with open(os.path.join(self.dir, "zImage"), "ab") as f:
            f.write(b"x")
        with self.assertRaises(linux.LinuxError):
            linux.parts(self.dir)
        os.remove(os.path.join(self.dir, "zImage"))
        with self.assertRaises(linux.LinuxError):
            linux.parts(self.dir)

    @unittest.skipUnless(all(shutil.which(p) for p in ("mke2fs", "debugfs", "cpio")), "needs mke2fs, debugfs and cpio")
    def test_image(self):
        files, _ = linux.firmware(Ctx(self.files, self.IFCONFIG))
        out = os.path.join(self.dir, "linux.ext4")
        size = linux.image(out, files, self.dir)
        self.assertEqual(os.path.getsize(out), linux.IMAGE_MIB << 20)
        self.assertEqual(sorted(os.listdir(self.dir)), sorted(list(self.system) + ["SHA256SUMS", "VERSIONE", "linux.ext4"]))
        back = os.path.join(self.dir, "payload.bin")
        subprocess.run(["debugfs", "-R", "dump /boot/payload.bin " + back, out], check=True, stderr=subprocess.DEVNULL)
        data = self.read(back)
        self.assertEqual(len(data), size)
        at = payload.TRAMPOLINE_SIZE
        magic, start, length, _ = struct.unpack_from("<4sIII", data, payload.IRD1_OFF)
        self.assertEqual((magic, start + length), (b"IRD1", size))
        self.assertEqual(data[at:at + 8192], self.system["zImage"])
        dtb = bytearray(self.system["k48ap.dtb"])
        payload.set_initrd(dtb, payload.INITRD_PHYS, payload.INITRD_PHYS + length)
        self.assertEqual(data[at + 8192:at + 8192 + len(dtb)], dtb)
        initrd = data[start:]
        # cpio itself unpacks what the installer put together
        root = os.path.join(self.dir, "root")
        os.mkdir(root)
        subprocess.run(["cpio", "-idm", "--quiet"], cwd=root, input=lzma.decompress(initrd), check=True)
        self.assertEqual(self.read(os.path.join(root, "bin", "program")), b"#!/bin/sh\n")
        for name, want in files.items():
            self.assertEqual(self.read(os.path.join(root, name)), want)
        with self.assertRaises(linux.LinuxError):
            linux.add(lzma.decompress(initrd), files)       # they are in it already


class Devices(unittest.TestCase):
    def test_supported(self):
        ds = device.supported()
        self.assertTrue(ds)
        for d in ds:
            for f in ("device.h", "flash_profile.h", "build-ios.sh", "disable.list", "ipad-bootloader.conf",
                      "bootchain/derive.py", "bootchain/expected.txt", "debian/preinst"):
                self.assertTrue(os.path.isfile(d.path(f)), (d.key, f))
            with open(d.path("device.h")) as f:
                h = f.read()
            self.assertIn('#define DEVICE_NAME "%s"' % d.model, h)
            self.assertIn('#define DEVICE_BUILD "%s"' % d.build, h)
            self.assertIn('#define DEVICE_IOS "%s"' % d.ios, h)
            self.assertTrue(d.conf["ipsw_url"].endswith("/" + d.conf["ipsw_name"]))
            self.assertEqual(len(d.conf["ipsw_sha1"]), 40)
            self.assertTrue(d.loader_files and d.apple_files)
        self.assertEqual(device.match("iPad1,1", "9B206").key, "ipad1_1")
        self.assertIsNone(device.match("iPad1,1", "8J2"))
        self.assertIsNone(device.match("iPad2,1", "9B206"))


class Parts(unittest.TestCase):
    STATUS = ("pending=no\npartition=1 System 6 271615 1061\npartition=2 Data 271616 3626441 13104\n"
              "partition=3 Nerves 3626442 3888585 1024\npartition=4 Debian 3888586 4019657 512\n"
              "fs=3 unknown -\nfs=4 ext My Debian\nchunk_mib=16\nfree=4019658 4023999 16\n"
              "data_fs_mib=13104\n")

    def table(self, text):
        out = {}
        for line in text.splitlines():
            k, v = line.split("=", 1)
            out.setdefault(k, []).append(v)
        return parts.Table(out)

    def test_status(self):
        t = self.table(self.STATUS)
        self.assertEqual([p.name for p in t.partitions], ["System", "Data", "Nerves", "Debian"])
        self.assertEqual(t.named("Debian").device, "/dev/rdisk0s1s4")
        self.assertEqual(t.named("Debian").label, "My Debian")
        self.assertEqual(t.named("Debian").contents, "ext4 'My Debian'")
        self.assertEqual(t.number(3).contents, "dati sconosciuti")
        self.assertEqual(t.free, [(4019658, 4023999, 16)])
        self.assertFalse(t.pending)
        self.assertIsNone(t.named("Linux"))
        self.assertEqual(len(t.describe()), 1 + 4 + 1 + 1)

    def test_pending(self):
        self.assertTrue(self.table(self.STATUS.replace("pending=no", "pending=yes")).pending)



class Stream(unittest.TestCase):
    """a file sent to a command, with a local shell in the place of ssh"""

    def stream(self, command, size):
        s = session.Session("0" * 40, os.devnull)
        s._ssh = lambda: ["sh", "-c"]
        seen = []
        with tempfile.NamedTemporaryFile() as f:
            f.write(b"x" * size)
            f.flush()
            r = s.stream(command, f.name, lambda sent, total: seen.append((sent, total)))
        os.rmdir(s._dir)
        return r, seen

    def test_all_of_it_arrives(self):
        r, seen = self.stream("wc -c", 3 << 20)
        self.assertEqual((r.returncode, int(r.stdout)), (0, 3 << 20))
        self.assertEqual(seen[-1], (3 << 20, 3 << 20))

    def test_command_that_stops_reading(self):
        r, _ = self.stream("echo full; exit 1", 3 << 20)
        self.assertEqual((r.returncode, r.stdout), (1, b"full\n"))


if __name__ == "__main__":
    unittest.main()
