#!/usr/bin/env python3
"""proxy.py - porta l'iPad su Internet passando dal PC (HTTP e CONNECT).

Ascolta solo sul cavo USB (192.168.7.1:3128) e accetta solo l'iPad. L'HTTPS
passa cifrato (anche la posta, porte 993, 143, 465 e 587): qui si vedono i nomi dei siti, non i contenuti. Niente log.
Uso: proxy.py [indirizzo [porta [client]]]"""
import asyncio, ipaddress, socket, sys, urllib.parse
ADDR = sys.argv[1] if len(sys.argv) > 1 else "192.168.7.1"
PORT = int(sys.argv[2]) if len(sys.argv) > 2 else 3128
CLIENT = sys.argv[3] if len(sys.argv) > 3 else "192.168.7.2"
LOCAL_OK = ADDR.startswith("127.")              # solo per le prove

async def pipe(r, w):
    try:
        while (b := await r.read(65536)): w.write(b); await w.drain()
    except (OSError, asyncio.IncompleteReadError): pass
    finally:
        try: w.write_eof()
        except (OSError, RuntimeError, NotImplementedError): pass

async def connect(host, port):
    """Solo Internet: la rete di casa e il PC stesso restano fuori."""
    err = OSError("nome non trovato")
    for fam, _, _, _, sa in await asyncio.get_running_loop().getaddrinfo(host, port, type=socket.SOCK_STREAM):
        if not LOCAL_OK and not ipaddress.ip_address(sa[0].split("%")[0]).is_global:
            err = PermissionError("indirizzo locale"); continue
        try: return await asyncio.wait_for(asyncio.open_connection(sa[0], port, family=fam), 10)
        except (OSError, asyncio.TimeoutError) as e: err = e
    raise err

async def serve(r, w):
    uw = None
    try:
        if w.get_extra_info("peername")[0] != CLIENT: return
        head = await asyncio.wait_for(r.readuntil(b"\r\n\r\n"), 30)
        lines = head.decode("latin-1").split("\r\n"); method, target, ver = lines[0].split(" ")
        try:
            if method == "CONNECT":
                host, _, port = target.rpartition(":"); port = int(port)
                if port not in (443, 8443, 993, 143, 465, 587) and not LOCAL_OK: raise PermissionError("porta")
                ur, uw = await connect(host.strip("[]"), port); w.write(b"HTTP/1.1 200 OK\r\n\r\n")
            else:
                u = urllib.parse.urlsplit(target)
                if u.scheme != "http" or not u.hostname: raise PermissionError("schema")
                ur, uw = await connect(u.hostname, u.port or 80)
                keep = [l for l in lines[1:-2] if l.split(":")[0].lower() not in ("proxy-connection", "connection", "keep-alive", "proxy-authorization")]
                path = urllib.parse.urlunsplit(("", "", u.path or "/", u.query, ""))
                uw.write("\r\n".join([f"{method} {path} {ver}", *keep, "Connection: close", "", ""]).encode("latin-1"))
        except (OSError, ValueError, asyncio.TimeoutError) as e:
            m = f"Il PC non riesce a raggiungere il sito ({type(e).__name__}).".encode()
            w.write(b"HTTP/1.1 502 Bad Gateway\r\nContent-Type: text/plain; charset=utf-8\r\nConnection: close\r\nContent-Length: %d\r\n\r\n" % len(m)+m); await w.drain(); return
        await asyncio.gather(pipe(r, uw), pipe(ur, w))
    except (OSError, ValueError, asyncio.IncompleteReadError, asyncio.LimitOverrunError, asyncio.TimeoutError): pass
    finally:
        for x in (uw, w):
            if x: x.close()

async def main():
    s = await asyncio.start_server(serve, ADDR, PORT, limit=131072)
    print(f"proxy su {ADDR}:{PORT} per {CLIENT}", flush=True)
    async with s: await s.serve_forever()
try: asyncio.run(main())
except KeyboardInterrupt: pass
