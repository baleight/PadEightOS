# SPDX-License-Identifier: GPL-2.0-only
"""The flash of the iPad, from what iOS reports in its IOFlashStorageDevice entry, checked
against the known chips (devices/<device>/flash_profile.h holds the table, which the iOS-side
programs check too, with ios/lib/flash_check.c: the same rules as here)."""
import re


class Chip:
    def __init__(self, name, numbers):
        self.name = name
        self.id, self.vendor, self.blocks, self.pages, self.page, self.spare = numbers[:6]
        self.enables = [n for n in numbers[6:9] if n]
        self.tested, self.saves = numbers[9] > 0, numbers[9] > 1


class Found:
    """one of the known chips, how many of them this iPad has, and the sector of its disk"""

    def __init__(self, chip, enables):
        self.chip, self.enables, self.sector = chip, enables, chip.page
        self.tested, self.saves = chip.tested, chip.saves

    def __str__(self):
        return "%d x %s, settori da %d KB" % (self.enables, self.chip.name, self.sector >> 10)


def chips(device):
    with open(device.path("flash_profile.h")) as f:
        text = f.read()
    return [Chip(name, [int(n, 0) for n in re.findall(r"0x[0-9a-f]+|\d+", rest)])
            for name, rest in re.findall(r'^    \{"([^"]+)",\s*(0x.*)\},?$', text, re.M)]


def check(have, device):
    """(Found, None) when HAVE, iOS's "key=value" text, is one of the known flashes in a layout
    an iPad of this kind has; else (None, why)."""
    values = dict(l.split("=", 1) for l in have.splitlines() if "=" in l)

    def number(key):
        v = values.get(key, "")
        return int(v) if v.isdigit() else None

    for key in ("ppn-device", "toggle-device"):
        if values.get(key) != "false":
            return None, "%s: %s" % (key, values.get(key, "manca"))
    chip = next((c for c in chips(device) if c.id == number("device-readid")), None)
    if not chip:
        n = number("device-readid")
        return None, "chip sconosciuto (device-readid %s)" % ("mancante" if n is None else "0x%08x" % n)
    for key, want in (("vendor-type", chip.vendor), ("#ce-blocks", chip.blocks), ("#block-pages", chip.pages),
                      ("#page-bytes", chip.page), ("#spare-bytes", chip.spare), ("logical-page-size", chip.page)):
        if number(key) != want:
            return None, "%s: %s: %s invece di %d" % (chip.name, key, values.get(key, "manca"), want)
    if number("#ce") not in chip.enables:
        return None, "%s: #ce: %s, mai visto in un iPad 1" % (chip.name, values.get("#ce", "manca"))
    return Found(chip, number("#ce")), None
