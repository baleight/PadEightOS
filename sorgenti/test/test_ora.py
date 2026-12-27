#!/usr/bin/env python3
"""Prova /bin/ora sul PC con un busybox finto: registri del PMU in un file, `date -s` solo annotato.

Uso: test_ora.py <script ora>"""
import json, os, subprocess, sys, tempfile
ORA = os.path.abspath(sys.argv[1]); D = tempfile.mkdtemp(); REG, DATE = D+"/reg.json", D+"/date"
with open(D+"/busybox", "w") as f:
    f.write(f"""#!{sys.executable} -I
import json, os, subprocess, sys
a = sys.argv[1:]; R = json.load(open({REG!r}))
if a[0] == "i2cget": print("0x%02x" % R.get(str(int(a[4], 0)), 0))
elif a[0] == "i2cset":
    if not os.path.exists({D!r}+"/rotto"): R[str(int(a[4], 0))] = int(a[5], 0)
    R.setdefault("scritti", []).append(int(a[4], 0)); json.dump(R, open({REG!r}, "w"))
elif a[0] == "date" and "-s" in a: open({DATE!r}, "w").write(a[a.index("-s")+1])
else: sys.exit(subprocess.run(a).returncode)
""")
os.chmod(D+"/busybox", 0o755)
bad = 0
def check(name, ok, extra=""):
    global bad; bad += not ok; print("OK  " if ok else "ERR ", name, extra if not ok else "", flush=True)
def regs(contatore, scarto):
    r = {str(0x4c+i): contatore >> 8*i & 255 for i in range(4)}; r.update({str(0x84+i): scarto >> 8*i & 255 for i in range(4)})
    json.dump(r, open(REG, "w"))
def le(base): R = json.load(open(REG)); return sum(R.get(str(base+i), 0) << 8*i for i in range(4))
def ora(*a):
    if os.path.exists(DATE): os.remove(DATE)
    return subprocess.run(["sh", ORA, *a], env={"PATH": D+":/usr/bin:/bin", "I2C": "/dev/null"}, capture_output=True, text=True, timeout=20)
def data(): return open(DATE).read() if os.path.exists(DATE) else None
INV, EST = 1798211053, 1782900000                        # 25 dicembre 2026 e 1 luglio 2026, UTC
regs(38662, 0); p = ora()
check("contatore ripartito da zero: l'ora non viene toccata", p.returncode != 0 and data() is None and "non plausibile" in p.stdout, (p, data()))
p = ora("salva", str(INV))
check("salva: scarto = ora - contatore", p.returncode == 0 and le(0x84) == INV-38662, (p, le(0x84)))
check("salva: scrive solo 0x84-0x87", json.load(open(REG))["scritti"] == [0x84, 0x85, 0x86, 0x87] and le(0x4c) == 38662, json.load(open(REG)))
check("salva non tocca l'ora di Linux", data() is None, data())
p = ora(); check("poi all'avvio l'ora torna, in ora solare", p.returncode == 0 and data() == f"@{INV+3600}", (p, data()))
regs(500, EST-500); p = ora(); check("d'estate in ora legale", data() == f"@{EST+7200}", (p, data()))
for v in ("", "abc", "12", "-5", "99999999999", "1798211053; reboot"):
    regs(38662, 7); p = ora("salva", v)
    check(f"rifiuta {v!r}", p.returncode != 0 and le(0x84) == 7 and "scritti" not in json.load(open(REG)), (p, le(0x84)))
regs(38662, 7); open(D+"/rotto", "w").close(); p = ora("salva", str(INV)); check("scrittura che non resta: errore", p.returncode != 0, p)
sys.exit(bad != 0)
