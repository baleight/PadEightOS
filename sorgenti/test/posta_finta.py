#!/usr/bin/env python3
"""posta_finta.py - un server di posta finto (IMAP e SMTP, col TLS) per provare la Posta (Geary) sul PC. Non esce da localhost.
Usato da test_posta_pc.py; le caselle sono in memoria. Risponde come Dovecot; con "stile" si imitano altri server. "gettoni": quelli che accetta al posto
della password (XOAUTH2, come Gmail: https://developers.google.com/workspace/gmail/imap/xoauth2-protocol)."""
import base64, email, email.policy, email.utils, os, re, socket, ssl, subprocess, threading, time

def certificato(d):
    """una CA e un certificato per localhost"""
    k, c = d + "/chiave.pem", d + "/cert.pem"
    if not os.path.exists(c):
        subprocess.run(["openssl", "req", "-x509", "-newkey", "rsa:2048", "-nodes", "-keyout", k, "-out", c, "-days", "30", "-subj", "/CN=localhost",
                        "-addext", "subjectAltName=DNS:localhost,IP:127.0.0.1"], check=True, stderr=subprocess.DEVNULL)
    return k, c

def q(s):
    if s is None: return b"NIL"
    b = s if isinstance(s, bytes) else str(s).encode("utf-8", "surrogateescape")
    if any(x > 126 or x < 32 for x in b): return b"{%d}\r\n%s" % (len(b), b)
    return b'"' + b.replace(b"\\", b"\\\\").replace(b'"', b'\\"') + b'"'

def chiaro(raw):
    """tutto il testo di un messaggio, decodificato, per la ricerca"""
    m = email.message_from_bytes(raw, policy=email.policy.default); r = [str(v) for v in m.values()]
    for p in m.walk():
        if p.get_content_maintype() == "text":
            try: r.append(p.get_content())
            except (LookupError, KeyError): pass
    return "\n".join(r).lower()

class Parte:
    """una parte MIME: intestazioni e corpo grezzi, come stanno nel messaggio"""
    def __init__(s, raw):
        i = raw.find(b"\r\n\r\n")
        if raw.startswith(b"\r\n"): s.head, s.body = b"\r\n", raw[2:]
        elif i < 0: s.head, s.body = raw, b""
        else: s.head, s.body = raw[:i+4], raw[i+4:]
        m = email.message_from_bytes(s.head, policy=email.policy.compat32); s.m = m
        s.type, s.sub = m.get_content_maintype(), m.get_content_subtype(); s.parts = []
        if s.type == "multipart":
            b = ("--" + m.get_boundary()).encode(); seg = re.split(rb"(?:^|\r\n)" + re.escape(b) + rb"(?:--)?[ \t]*(?:\r\n|$)", s.body)
            s.parts = [Parte(x) for x in seg[1:-1]]
        elif s.type == "message": s.parts = [Parte(s.body)]
    def par(s, h):
        """parametri grezzi (senza decodificare RFC 2231), come li manda un server"""
        v = s.m.get(h)
        if not v: return b"NIL"
        v = re.sub(r"\r?\n[ \t]+", " ", v); r = []
        for a, b in re.findall(r';\s*([^=;\s]+)\s*=\s*("(?:[^"\\]|\\.)*"|[^;]*)', v):
            b = b.strip()
            if b.startswith('"'): b = re.sub(r"\\(.)", r"\1", b[1:-1])
            r += [q(a), q(b)]
        return b"(" + b" ".join(r) + b")" if r else b"NIL"
    def struct(s, ext=True):
        if s.type == "multipart":
            r = b"".join(p.struct(ext) for p in s.parts) + b" " + q(s.sub)
            if ext: r += b" " + s.par("content-type") + b" NIL NIL NIL"
            return b"(" + r + b")"
        ct = s.par("content-type")
        if s.m.get("content-type") is None: ct = b'("charset" "us-ascii")'
        r = [q(s.type), q(s.sub), ct, q(s.m.get("content-id")), q(s.m.get("content-description")), q((s.m.get("content-transfer-encoding") or "7bit").strip()), b"%d" % len(s.body)]
        if s.type == "message": r += [b'("d" "s" NIL NIL NIL NIL NIL NIL NIL NIL)', s.parts[0].struct(ext), b"%d" % s.body.count(b"\n")]
        elif s.type == "text": r.append(b"%d" % s.body.count(b"\n"))
        if ext:
            d = s.m.get("content-disposition"); r += [b"NIL", b"(" + q(d.split(";")[0].strip()) + b" " + s.par("content-disposition") + b")" if d else b"NIL", b"NIL", b"NIL"]
        return b"(" + b" ".join(r) + b")"
    def sec(s, n):
        """il corpo della sezione "1.2" """
        p = s
        for k in n.split("."):
            k = int(k)
            if p.type == "message": p = p.parts[0]
            if p.type == "multipart": p = p.parts[k-1] if k <= len(p.parts) else None
            elif k != 1: return b""
            if p is None: return b""
        return p.body

class Casella:
    def __init__(s, name, flags=""): s.name, s.flags, s.msgs, s.next = name, flags, [], 1
    def add(s, raw, flags=(), when=None):
        raw = raw.replace(b"\r\n", b"\n").replace(b"\n", b"\r\n")
        s.msgs.append({"uid": s.next, "raw": raw, "flags": set(flags), "when": when or "26-Dec-2026 10:11:12 +0100"}); s.next += 1; return s.next - 1

class Server:
    def __init__(s, d, user="prova@localhost", pw="segreta", stile="dovecot"):
        s.user, s.pw, s.stile, s.log, s.spediti, s.cade, s.lento, s.gettoni, s.offerti = user, pw, stile, [], [], 0, 0, set(), []
        s.box = [Casella("INBOX"), Casella("Sent", "\\Sent"), Casella("Drafts", "\\Drafts"), Casella("Trash", "\\Trash"), Casella("Spam", "\\Junk"), Casella("Lavoro"), Casella("Attivit&AOA-")]
        k, c = certificato(d); s.ctx = ssl.create_default_context(ssl.Purpose.CLIENT_AUTH); s.ctx.load_cert_chain(c, k); s.ca = c; s.ports = {}
    def avvia(s, base):
        """base+993 IMAP col TLS, base+143 IMAP con STARTTLS, base+465 e base+587 lo stesso per SMTP"""
        for p, f, t in ((993, s.imap, 1), (143, s.imap, 0), (465, s.smtp, 1), (587, s.smtp, 0)):
            l = socket.create_server(("127.0.0.1", base + p)); threading.Thread(target=s.ascolta, args=(l, f, t), daemon=True).start()
    def ascolta(s, l, f, t):
        while True:
            c, _ = l.accept(); threading.Thread(target=s.uno, args=(c, f, t), daemon=True).start()
    def uno(s, c, f, t):
        try:
            c.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
            if t: c = s.ctx.wrap_socket(c, server_side=True)
            f(c, bool(t))
        except (OSError, ValueError): pass
        finally: c.close()
    def google(s, b):
        """la richiesta di XOAUTH2: 0 se va bene, senno' il perche' come lo manda Gmail"""
        m = re.fullmatch(rb"user=([^\x01]*)\x01auth=Bearer ([^\x01]*)\x01\x01", base64.b64decode(b)); s.offerti.append(m and m.group(2).decode())
        return 0 if m and m.group(1).decode() == s.user and m.group(2).decode() in s.gettoni else base64.b64encode(b'{"status":"400","schemes":"Bearer","scope":"https://mail.google.com/"}')
    def b(s, n): return next((b for b in s.box if b.name == n or (n.upper() == "INBOX" and b.name == "INBOX")), None)

    # ---------------------------------------------------------- IMAP
    def imap(s, c, tls):
        f = c.makefile("rb"); auth = False; sel = None; S = lambda b: c.sendall(b)
        def cap():
            r = "IMAP4rev1 SASL-IR LITERAL+ ID ENABLE IDLE"
            if not tls: r += " STARTTLS LOGINDISABLED"
            elif s.stile == "gmail": r += " AUTH=XOAUTH2 AUTH=PLAIN AUTH=PLAIN-CLIENTTOKEN AUTH=OAUTHBEARER"
            elif s.stile != "vecchio": r += " AUTH=PLAIN AUTH=LOGIN"
            if auth and s.stile == "dovecot": r += " UIDPLUS MOVE SPECIAL-USE"
            return r
        S(f"* OK [CAPABILITY {cap()}] Pronto.\r\n".encode())
        def riga():
            """un comando coi suoi blocchi"""
            o = b""
            while True:
                l = f.readline()
                if not l: return None
                m = re.search(rb"\{(\d+)(\+?)\}\r\n$", l); o += l
                if not m: return o[:-2]
                if not m.group(2): S(b"+ OK\r\n")
                o += f.read(int(m.group(1)))
        def toks(b):
            r = []; i = 0
            while i < len(b):
                if b[i:i+1] == b" ": i += 1
                elif b[i:i+1] == b'"':
                    j = i + 1; v = b""
                    while b[j:j+1] != b'"':
                        if b[j:j+1] == b"\\": j += 1
                        v += b[j:j+1]; j += 1
                    r.append(v); i = j + 1
                elif b[i:i+1] == b"{":
                    j = b.index(b"\r\n", i); n = int(b[i+1:j-1].rstrip(b"+")); r.append(b[j+2:j+2+n]); i = j + 2 + n
                elif b[i:i+1] == b"(":
                    d = 0; j = i
                    while True:
                        if b[j:j+1] == b"(": d += 1
                        if b[j:j+1] == b")": d -= 1
                        j += 1
                        if not d: break
                    r.append(b[i:j]); i = j
                else:
                    j = i
                    while j < len(b) and b[j:j+1] != b" ": j += 1
                    r.append(b[i:j]); i = j
            return r
        def scelti(st, uid):
            o = []
            for p in st.decode().split(","):
                a, _, z = p.partition(":"); top = max((m["uid"] if uid else i + 1 for i, m in enumerate(sel.msgs)), default=0)
                a = top if a == "*" else int(a); z = a if not z else top if z == "*" else int(z); a, z = min(a, z), max(a, z)
                o += [(i + 1, m) for i, m in enumerate(sel.msgs) if a <= (m["uid"] if uid else i + 1) <= z and (i + 1, m) not in o]
            return o
        def fetch(n, m, what, uid):
            P = Parte(m["raw"]); r = []; w = what.decode().upper()
            if w.startswith("("): w = w[1:-1]
            items = re.findall(r"[A-Z0-9.]+(?:\[[^\]]*\])?(?:<\d+\.\d+>)?", w)
            if uid and "UID" not in items: items.insert(0, "UID")
            for it in items:
                if it == "UID": r.append(b"UID %d" % m["uid"])
                elif it == "FLAGS": r.append(b"FLAGS (" + " ".join(sorted(m["flags"])).encode() + b")")
                elif it == "INTERNALDATE": r.append(b'INTERNALDATE "' + m["when"].encode() + b'"')
                elif it == "RFC822.SIZE": r.append(b"RFC822.SIZE %d" % len(m["raw"]))
                elif it == "BODYSTRUCTURE": r.append(b"BODYSTRUCTURE " + P.struct())
                elif it == "ENVELOPE":
                    ind = lambda h: b"(" + b"".join(b"(%s NIL %s %s)" % (q(n) if n else b"NIL", q(x.partition("@")[0]), q(x.partition("@")[2])) for n, x in email.utils.getaddresses(P.m.get_all(h))) + b")" if P.m.get(h) else b"NIL"
                    r.append(b"ENVELOPE (" + b" ".join([q(P.m.get("date")), q(P.m.get("subject"))] + [ind(h) for h in ("from", "from", "from", "to", "cc", "bcc")] + [q(P.m.get("in-reply-to")), q(P.m.get("message-id"))]) + b")")
                elif it in ("RFC822", "RFC822.HEADER", "RFC822.TEXT"):
                    d = {"RFC822": m["raw"], "RFC822.HEADER": P.head, "RFC822.TEXT": P.body}[it]; r.append(it.encode() + b" {%d}\r\n%s" % (len(d), d))
                else:
                    x = re.match(r"BODY(?:\.PEEK)?\[([^\]]*)\](?:<(\d+)\.(\d+)>)?$", it); se = x.group(1)
                    if se.startswith("HEADER.FIELDS"):
                        ns = se[se.index("(")+1:-1].lower().split(); d = b""
                        for h in re.findall(rb"[^\r\n]+\r\n(?:[ \t][^\r\n]*\r\n)*", P.head):
                            if h.split(b":")[0].decode("latin-1").lower() in ns: d += h
                        d += b"\r\n"
                    elif se in ("", "HEADER", "TEXT"): d = {"": m["raw"], "HEADER": P.head, "TEXT": P.body}[se]
                    else: d = P.sec(se)
                    lab = f"BODY[{se}]"
                    if x.group(2) is not None: a = int(x.group(2)); d = d[a:a+int(x.group(3))]; lab += f"<{a}>"
                    if ".PEEK" not in it: m["flags"].add("\\Seen")
                    r.append(lab.encode() + b" " + (b"{%d}\r\n%s" % (len(d), d) if d or s.stile == "dovecot" else b'""'))
            S(b"* %d FETCH (" % n + b" ".join(r) + b")\r\n")
        while (l := riga()) is not None:
            if s.lento: time.sleep(s.lento)
            tag, _, rest = l.partition(b" "); t = toks(rest)
            if not t: continue
            cmd = t[0].upper().decode(); uid = cmd == "UID"; a = t[1:]
            if uid: cmd = a[0].upper().decode(); a = a[1:]
            s.log.append(("UID " if uid else "") + cmd + " " + b" ".join(a).decode("utf-8", "replace") if cmd not in ("AUTHENTICATE", "LOGIN") else cmd)
            if s.cade and cmd not in ("AUTHENTICATE", "LOGIN", "CAPABILITY"):
                s.cade -= 1; c.close(); return
            ok = lambda x="fatto": S(tag + b" OK " + x.encode() + b"\r\n"); no = lambda x="no": S(tag + b" NO " + x.encode() + b"\r\n")
            if cmd == "CAPABILITY": S(f"* CAPABILITY {cap()}\r\n".encode()); ok()
            elif cmd == "NOOP": ok()
            elif cmd == "LOGOUT": S(b"* BYE ciao\r\n"); ok(); return
            elif cmd == "STARTTLS" and not tls:
                ok(); c = s.ctx.wrap_socket(c, server_side=True); f = c.makefile("rb"); tls = True; S = lambda b, c=c: c.sendall(b)
            elif not tls: no("[PRIVACYREQUIRED] prima STARTTLS")
            elif cmd == "AUTHENTICATE" and a[0].upper() == b"XOAUTH2" and s.stile == "gmail":
                if len(a) < 2: S(b"+ \r\n"); a.append(f.readline().strip())
                no_ = s.google(a[1]); auth = not no_
                if auth: S(tag + f" OK [CAPABILITY {cap()}] Success\r\n".encode())
                else: S(b"+ " + no_ + b"\r\n"); f.readline(); no("[AUTHENTICATIONFAILED] Invalid credentials (Failure)")
            elif cmd == "AUTHENTICATE":
                if a[0].upper() != b"PLAIN" or s.stile == "vecchio": no("meccanismo sconosciuto"); continue
                if len(a) < 2: S(b"+ \r\n"); a.append(f.readline().strip())
                u = base64.b64decode(a[1]).split(b"\0"); auth = [x.decode() for x in u[1:]] == [s.user, s.pw]
                if auth: S(tag + f" OK [CAPABILITY {cap()}] Logged in\r\n".encode())
                else: no("[ALERT] Application-specific password required: https://support.google.com/accounts/answer/185833 (Failure)" if s.stile == "gmail" else "[AUTHENTICATIONFAILED] Authentication failed.")
            elif cmd == "LOGIN":
                auth = [x.decode() for x in a] == [s.user, s.pw]; ok() if auth else no("[AUTHENTICATIONFAILED] LOGIN failed")
            elif not auth: no("prima l'accesso")
            elif cmd == "LIST":
                mo = a[1].decode() if len(a) > 1 else "*"; va = lambda n: re.fullmatch(re.escape(mo).replace(r"\*", ".*").replace("%", "[^/]*"), n, re.I if mo.upper() == "INBOX" else 0)
                if mo == "": S(b'* LIST (\\Noselect) "/" ""\r\n')
                if va("[Vari]"): S(b'* LIST (\\Noselect \\HasChildren) "/" "[Vari]"\r\n')
                for b in s.box:
                    if not va(b.name): continue
                    n = b.name.encode(); sp = b.flags if s.stile != "vecchio" else ""
                    S(f"* LIST (\\HasNoChildren{' ' + sp if sp else ''}) \"/\" ".encode() + (n if b.name == "INBOX" else b"{%d}\r\n%s" % (len(n), n) if b.name == "Lavoro" else b'"' + n + b'"') + b"\r\n")
                ok()
            elif cmd == "CREATE": s.box.append(Casella(a[0].decode())); ok()
            elif cmd in ("SUBSCRIBE", "ID", "ENABLE", "CHECK", "CLOSE", "UNSELECT"):
                if cmd in ("CLOSE", "UNSELECT"): sel = None
                ok()
            elif cmd == "NAMESPACE": S(b'* NAMESPACE (("" "/")) NIL NIL\r\n'); ok()
            elif cmd == "STATUS":
                b = s.b(a[0].decode())
                if not b: no("[NONEXISTENT] non c'e'"); continue
                v = {"MESSAGES": len(b.msgs), "RECENT": 0, "UIDNEXT": b.next, "UIDVALIDITY": 1, "UNSEEN": sum("\\Seen" not in m["flags"] for m in b.msgs)}
                S(b"* STATUS " + q(b.name) + b" (" + " ".join(f"{k} {v[k]}" for k in a[1].decode().strip("()").upper().split() if k in v).encode() + b")\r\n"); ok()
            elif cmd == "IDLE":
                S(b"+ aspetto\r\n"); n0 = len(sel.msgs) if sel else 0; c.settimeout(.2); fine = b""
                while not fine.upper().startswith(b"DONE"):
                    try: x = c.recv(64); fine += x
                    except (TimeoutError, ssl.SSLWantReadError): x = None
                    if x == b"": return
                    if sel and len(sel.msgs) != n0: n0 = len(sel.msgs); S(b"* %d EXISTS\r\n" % n0)
                c.settimeout(None); ok()
            elif cmd in ("SELECT", "EXAMINE"):
                sel = s.b(a[0].decode())
                if not sel: no("[NONEXISTENT] non c'e'"); continue
                S(b"* FLAGS (\\Answered \\Flagged \\Deleted \\Seen \\Draft)\r\n* %d EXISTS\r\n* 0 RECENT\r\n* OK [UIDVALIDITY 1] ok\r\n* OK [UIDNEXT %d] prossimo\r\n" % (len(sel.msgs), sel.next)); ok("[READ-WRITE] aperta")
            elif sel is None and cmd != "APPEND": no("nessuna cartella")
            elif cmd == "FETCH":
                for n, m in scelti(a[0], uid): fetch(n, m, b" ".join(a[1:]), uid)
                ok()
            elif cmd == "STORE":
                fl = set(a[2].decode().strip("()").split())
                for n, m in scelti(a[0], uid):
                    m["flags"] = m["flags"] | fl if a[1][:1] == b"+" else m["flags"] - fl if a[1][:1] == b"-" else fl
                    if b"SILENT" not in a[1].upper(): S(b"* %d FETCH (FLAGS (%s))\r\n" % (n, " ".join(m["flags"]).encode()))
                ok()
            elif cmd in ("COPY", "MOVE"):
                d = s.b(a[1].decode())
                if not d or (cmd == "MOVE" and s.stile != "dovecot"): no("[TRYCREATE] non si puo'") if not d else S(tag + b" BAD comando sconosciuto\r\n"); continue
                w = scelti(a[0], uid)
                for n, m in w: d.add(m["raw"], m["flags"], m["when"])
                if cmd == "MOVE":
                    for n, m in reversed(w): sel.msgs.remove(m); S(b"* %d EXPUNGE\r\n" % n)
                ok()
            elif cmd == "EXPUNGE":
                w = [m for m in sel.msgs if "\\Deleted" in m["flags"] and (not uid or m["uid"] in [x["uid"] for _, x in scelti(a[0], True)])]
                for m in w: S(b"* %d EXPUNGE\r\n" % (sel.msgs.index(m) + 1)); sel.msgs.remove(m)
                ok()
            elif cmd == "SEARCH":
                if a[0].upper() == b"CHARSET":
                    if s.stile == "vecchio": no("[BADCHARSET] boh"); continue
                    a = a[2:]
                if a[0].upper() == b"UNSEEN": r = [m for m in sel.msgs if "\\Seen" not in m["flags"] and "\\Deleted" not in m["flags"]]
                elif a[0].upper() in (b"SINCE", b"ALL"): r = sel.msgs[:]      # la data non si guarda
                elif a[0].upper() == b"DELETED": r = [m for m in sel.msgs if "\\Deleted" in m["flags"]]
                else: r = [m for m in sel.msgs if a[1].decode().lower() in chiaro(m["raw"])]
                S(b"* SEARCH" + b"".join(b" %d" % m["uid"] for m in r) + b"\r\n"); ok()
            elif cmd == "APPEND":
                d = s.b(a[0].decode())
                if not d: no("[TRYCREATE] non c'e'"); continue
                d.add(a[-1], set(a[1].decode().strip("()").split()) if a[1].startswith(b"(") else ()); ok()
            else: S(tag + b" BAD comando sconosciuto\r\n")

    # ---------------------------------------------------------- SMTP
    def smtp(s, c, tls):
        f = c.makefile("rb"); S = lambda b: c.sendall(b); auth = False; fr = None; to = []
        S(b"220 localhost pronto\r\n")
        while (l := f.readline()):
            l = l.rstrip(b"\r\n"); cmd = l.split(b" ")[0].upper().decode(); s.log.append("SMTP " + (l.decode("utf-8", "replace") if cmd != "AUTH" else "AUTH"))
            if cmd in ("EHLO", "HELO"): S(b"250-localhost\r\n250-8BITMIME\r\n" + ((b"250-AUTH LOGIN PLAIN XOAUTH2 PLAIN-CLIENTTOKEN OAUTHBEARER XOAUTH\r\n" if s.stile == "gmail" else b"250-AUTH PLAIN LOGIN\r\n") if tls else b"250-STARTTLS\r\n") + b"250 SIZE 20000000\r\n")
            elif cmd == "STARTTLS" and not tls: S(b"220 ok\r\n"); c = s.ctx.wrap_socket(c, server_side=True); f = c.makefile("rb"); tls = True; S = lambda b, c=c: c.sendall(b)
            elif cmd == "NOOP": S(b"250 ok\r\n")
            elif cmd == "QUIT": S(b"221 ciao\r\n"); return
            elif not tls: S(b"530 prima STARTTLS\r\n")
            elif cmd == "AUTH":
                p = l.split(b" ")
                if p[1].upper() == b"XOAUTH2" and s.stile == "gmail":
                    if len(p) < 3: S(b"334 \r\n"); p.append(f.readline().strip())
                    no_ = s.google(p[2]); auth = not no_
                    if auth: S(b"235 2.7.0 Accepted\r\n")
                    else: S(b"334 " + no_ + b"\r\n"); f.readline(); S(b"535-5.7.8 Username and Password not accepted.\r\n535 5.7.8 https://support.google.com/mail/?p=BadCredentials\r\n")
                    continue
                if p[1].upper() != b"PLAIN": S(b"504 no\r\n"); continue
                if len(p) < 3: S(b"334 \r\n"); p.append(f.readline().strip())
                auth = [x.decode() for x in base64.b64decode(p[2]).split(b"\0")[1:]] == [s.user, s.pw]; S(b"235 ok\r\n" if auth else b"535 5.7.8 Authentication failed\r\n")
            elif not auth: S(b"530 5.7.0 prima l'accesso\r\n")
            elif cmd == "MAIL": fr = re.search(rb"<(.*?)>", l).group(1).decode(); to = []; S(b"250 ok\r\n")
            elif cmd == "RCPT":
                r = re.search(rb"<(.*?)>", l).group(1).decode()
                if r.startswith("nessuno@"): S(b"550 5.1.1 <" + r.encode() + b">: Recipient address rejected: User unknown\r\n"); continue
                to.append(r); S(b"250 ok\r\n")
            elif cmd == "DATA":
                S(b"354 avanti\r\n"); d = []
                while (l := f.readline()) not in (b".\r\n", b""): d.append(l[1:] if l.startswith(b".") else l)
                s.spediti.append((fr, to, b"".join(d))); S(b"250 2.0.0 preso\r\n")
            elif cmd == "RSET": S(b"250 ok\r\n")
            else: S(b"500 eh?\r\n")
