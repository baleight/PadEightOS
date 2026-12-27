#!/usr/bin/env python3
"""prova.py - guida nsfb in modalita' ipad dal PC: N(eseguibile, risorse, opzioni)."""
import fcntl, mmap, os, select, struct, subprocess, tempfile, time, zlib
W, H = 1024, 676
class N:
    def __init__(s, exe, res, url="about:blank", opt=(), wrap=()):
        s.dir = tempfile.mkdtemp(prefix="nsipad"); s.shm = s.dir+"/fb"; r, w = os.pipe(); s.st = {}; s.buf = b""; s.dmg = 0
        def pre(): os.dup2(w, 3); os.set_inheritable(3, True)
        env = dict(os.environ, NSIPAD_SHM=s.shm, NETSURFRES=res, HOME=s.dir)
        s.log = open(s.dir+"/log", "wb")
        s.p = subprocess.Popen([*wrap, exe, *opt, "-f", "ipad", "-w", str(W), "-h", str(H), url], stdin=subprocess.PIPE, stdout=s.log, stderr=s.log, env=env, preexec_fn=pre, close_fds=False)
        os.close(w); s.r = r
    def cmd(s, l): s.p.stdin.write((l+"\n").encode()); s.p.stdin.flush()
    def pump(s, t):
        e = time.time()+t
        while (d := e-time.time()) > 0:
            if not select.select([s.r], [], [], d)[0]: return
            b = os.read(s.r, 65536)
            if not b: return
            s.buf += b
            while b"\n" in s.buf:
                l, s.buf = s.buf.split(b"\n", 1); k, _, v = l.decode("utf-8", "replace").partition(" ")
                if k == "D": s.dmg += 1
                else: s.st[k] = v
    def wait(s, f, t=30):
        e = time.time()+t
        while time.time() < e:
            s.pump(.1)
            if f(s.st): return True
            if s.p.poll() is not None: return False
        return False
    def go(s, u, t=40):
        s.st.pop("U", 0); s.st["L"] = "?"; t0 = time.time(); s.cmd("G "+u)
        ok = s.wait(lambda d: d.get("L") == "0", t); s.pump(.7); return ok, round(time.time()-t0, 1)
    def fb(s): return open(s.shm, "rb").read()
    def rss(s): return [l for l in open(f"/proc/{s.p.pid}/status") if l.startswith(("VmRSS", "VmHWM"))]
    def shot(s, f):
        d = s.fb(); o = bytearray()
        for y in range(H):
            l = d[y*W*4:(y+1)*W*4]; row = bytearray(W*3); row[0::3] = l[2::4]; row[1::3] = l[1::4]; row[2::3] = l[0::4]; o += b"\0"+row
        c = lambda t, b: struct.pack(">I", len(b))+t+b+struct.pack(">I", zlib.crc32(t+b))
        open(f, "wb").write(b"\x89PNG\r\n\x1a\n"+c(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))+c(b"IDAT", zlib.compress(bytes(o), 3))+c(b"IEND", b""))
    def quit(s): s.cmd("Q"); return s.p.wait(10)
