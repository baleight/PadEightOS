#!/usr/bin/env python3
"""google_finto.py - un Google finto per le prove: la pagina del consenso, i gettoni (con PKCE), Calendar, People e le iscrizioni di YouTube, con un certificato fatto
sul momento. Le forme delle risposte sono quelle dei documenti di Google; non esce da questo PC. Chi prova ci manda i collegamenti: CONNECT_TO di curl
(GOOGLE_PROVA), --host-resolver-rules di Chrome. Da solo: google_finto.py CARTELLA [INDIRIZZO PORTA] resta acceso, e serve all'iPad vero."""
import base64, hashlib, http.server, json, os, secrets, ssl, subprocess, sys, threading, time, urllib.parse as U
NOMI = ["accounts.google.com", "oauth2.googleapis.com", "www.googleapis.com", "people.googleapis.com"]
CLIENTE, SEGRETO = "1234567890-prova.apps.googleusercontent.com", "GOCSPX-prova_di_segreto-1"
CAL, PER, YOU, GMA = "https://www.googleapis.com/auth/calendar.readonly", "https://www.googleapis.com/auth/contacts.readonly", "https://www.googleapis.com/auth/youtube.readonly", "https://mail.google.com/"

def certificato(d):
    """(chiave, certificato, impronta della chiave per --ignore-certificate-errors-spki-list)"""
    k, c = d+"/google.key", d+"/google.pem"
    if not os.path.exists(c):
        subprocess.run(["openssl", "req", "-x509", "-newkey", "rsa:2048", "-nodes", "-keyout", k, "-out", c, "-days", "30", "-subj", "/CN=Google finto", "-addext", "subjectAltName="+",".join("DNS:"+n for n in NOMI)], check=True, stderr=subprocess.DEVNULL)
    p = subprocess.run(["openssl", "x509", "-in", c, "-pubkey", "-noout"], capture_output=True, check=True).stdout; der = subprocess.run(["openssl", "pkey", "-pubin", "-outform", "der"], input=p, capture_output=True, check=True).stdout
    return k, c, base64.b64encode(hashlib.sha256(der).digest()).decode()
def b64(b): return base64.urlsafe_b64encode(b).rstrip(b"=").decode()

class Google(http.server.ThreadingHTTPServer):
    daemon_threads = True
    def __init__(s, d, ip="127.0.0.2", porta=0):
        s.key, s.ca, s.spki = certificato(d); super().__init__((ip, porta), Risposte); s.ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER); s.ctx.load_cert_chain(s.ca, s.key); s.ip, s.porta = s.server_address
        s.codici, s.rinnovi, s.gettoni, s.viste, s.guasti = {}, {}, {}, [], {}; s.pagine = {}; s.dura, s.togli, s.stretto, s.chi = 3600, set(), True, "mario.rossi@example.com"        # togli: i permessi che la persona non da'; stretto: un rinnovo puo' chiederne meno
        s.calendari = [{"id": s.chi, "summary": "Mario", "primary": True, "selected": True}, {"id": "famiglia@group.calendar.google.com", "summary": "Famiglia", "selected": True}, {"id": "spento#x@group.v.calendar.google.com", "summary": "Spento"}]
        s.impegni = {}; s.persone = []; s.canali = []; threading.Thread(target=s.serve_forever, daemon=True).start()
    def get_request(s): k, a = s.socket.accept(); k.settimeout(20); return s.ctx.wrap_socket(k, server_side=True, do_handshake_on_connect=False), a
    def handle_error(s, *a): pass
    def rinnovo(s, scopi=(GMA, CAL, PER, YOU)): r = "1//"+secrets.token_urlsafe(40); s.rinnovi[r] = set(scopi); return r          # come se il consenso ci fosse gia' stato
    def gettone(s, scopi): a = "ya29."+secrets.token_urlsafe(60); s.gettoni[a] = (set(scopi), time.monotonic()+s.dura); return a
    def valido(s, a, scopo): g = s.gettoni.get(a); return 401 if not g or g[1] < time.monotonic() else 200 if scopo in g[0] else 403
    def mondo(s):                               # un account di prova con un po' di tutto
        import datetime as D
        o = D.date.today(); g = lambda n: (o+D.timedelta(n)).isoformat(); t = lambda n, h: f"{g(n)}T{h}:00+01:00"
        s.impegni = {s.chi: [{"id": "a", "status": "confirmed", "summary": "Dentista", "location": "Via Roma 1, Modena", "start": {"dateTime": t(0, "23:15")}, "end": {"dateTime": t(0, "23:45")}}, {"id": "b", "status": "confirmed", "summary": "Riunione con Però & C.", "start": {"dateTime": t(1, "09:00")}, "end": {"dateTime": t(1, "10:30")}},
                             {"id": "c", "status": "cancelled"}, {"id": "d", "status": "confirmed", "start": {"dateTime": t(2, "18:00")}, "end": {"dateTime": t(2, "19:00")}}],
                     "famiglia@group.calendar.google.com": [{"id": "e", "status": "confirmed", "summary": "Vacanza", "start": {"date": g(3)}, "end": {"date": g(6)}}, {"id": "f", "status": "confirmed", "summary": "Turno di notte", "start": {"dateTime": t(4, "22:00")}, "end": {"dateTime": t(5, "06:00")}}]}
        s.persone = [{"names": [{"displayName": "Anna Bianchi", "familyName": "Bianchi", "givenName": "Anna"}], "emailAddresses": [{"value": "anna@example.org", "type": "home"}, {"value": "a.bianchi@example.com", "type": "work"}], "phoneNumbers": [{"value": "333 123 4567", "canonicalForm": "+393331234567", "type": "mobile"}],
                      "birthdays": [{"date": {"year": 1985, "month": 3, "day": 7}}], "addresses": [{"streetAddress": "Via Emilia, 10", "city": "Modena", "postalCode": "41121", "region": "MO", "country": "Italia", "type": "home"}], "organizations": [{"name": "Bianchi & figli"}], "biographies": [{"value": "Amica; di scuola\nseconda riga"}]},
                     {"names": [{"displayName": "Però Così", "givenName": "Però", "familyName": "Così"}], "phoneNumbers": [{"value": "059 111222", "type": "work"}], "birthdays": [{"date": {"month": 2, "day": 29}}]}, {"emailAddresses": [{"value": "solo.posta@example.net"}]}, {}]
        s.canali = [("UC"+hashlib.md5(str(i).encode()).hexdigest()[:22], f"Canale di prova {i}") for i in range(70)]

class Risposte(http.server.BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"; timeout = 20
    def log_message(s, *a): pass
    def di(s, code, b, tipo="application/json; charset=UTF-8", **h):
        b = json.dumps(b, indent=2, ensure_ascii=False).encode() if isinstance(b, (dict, list)) else b.encode(); s.send_response(code); s.send_header("Content-Type", tipo); s.send_header("Content-Length", str(len(b)))
        for k, v in h.items(): s.send_header(k, v)
        s.end_headers(); s.wfile.write(b)
    def no(s, code, motivo, testo): s.di(code, {"error": {"code": code, "message": testo, "errors": [{"message": testo, "domain": "global", "reason": motivo}], "status": {401: "UNAUTHENTICATED", 403: "PERMISSION_DENIED", 429: "RESOURCE_EXHAUSTED"}.get(code, "UNKNOWN")}})
    def do_POST(s):
        g = s.server; n = int(s.headers.get("Content-Length", 0)); q = dict(U.parse_qsl(s.rfile.read(n).decode())); via = U.urlsplit(s.path).path; g.viste.append(("POST", s.headers["Host"], via, q))
        if via in g.guasti: return s.no(*g.guasti[via])
        if (s.headers["Host"], via) == ("oauth2.googleapis.com", "/revoke"):
            c = q.get("token") in g.rinnovi or q.get("token") in g.gettoni
            if c: g.gettoni.clear(); g.rinnovi.clear()         # il caso peggiore: con un gettone se ne va tutto il permesso
            return s.di(200, {}) if c else s.di(400, {"error": "invalid_token", "error_description": "Token expired or revoked"})
        if (s.headers["Host"], via) != ("oauth2.googleapis.com", "/token"): return s.di(404, "no", "text/html")
        if (q.get("client_id"), q.get("client_secret")) != (CLIENTE, SEGRETO): return s.di(401, {"error": "invalid_client", "error_description": "The OAuth client was not found."})
        if q.get("grant_type") == "refresh_token":
            c = g.rinnovi.get(q.get("refresh_token"))
            if c is None: return s.di(400, {"error": "invalid_grant", "error_description": "Token has been expired or revoked."})
            v = set(q["scope"].split()) if "scope" in q else c
            if not v <= c or (v != c and not g.stretto): return s.di(400, {"error": "invalid_scope", "error_description": "Some requested scopes cannot be granted."})
            return s.di(200, {"access_token": g.gettone(v), "expires_in": g.dura-1, "scope": " ".join(sorted(v)), "token_type": "Bearer"})
        c = g.codici.pop(q.get("code"), None)
        if q.get("grant_type") != "authorization_code" or not c: return s.di(400, {"error": "invalid_grant", "error_description": "Malformed auth code."})
        if c["redirect_uri"] != q.get("redirect_uri"): return s.di(400, {"error": "redirect_uri_mismatch", "error_description": "Bad Request"})
        if b64(hashlib.sha256(q.get("code_verifier", "").encode()).digest()) != c["code_challenge"]: return s.di(400, {"error": "invalid_grant", "error_description": "Invalid code verifier."})
        v = set(c["scope"].split())-g.togli; chi = ".".join(b64(json.dumps(x).encode()) for x in ({"alg": "RS256"}, {"iss": "https://accounts.google.com", "aud": CLIENTE, "email": g.chi, "email_verified": True}))+".firma"
        s.di(200, {"access_token": g.gettone(v), "expires_in": g.dura-1, "refresh_token": g.rinnovo(v), "scope": " ".join(sorted(v)), "token_type": "Bearer", "id_token": chi})
    def do_GET(s):
        g = s.server; u = U.urlsplit(s.path); q = dict(U.parse_qsl(u.query)); h, via = s.headers["Host"], U.unquote(u.path); g.viste.append(("GET", h, via, q))
        if via in g.guasti: return s.no(*g.guasti[via])
        if h == "accounts.google.com":
            if via in g.pagine: return s.di(200, g.pagine[via], "text/html; charset=utf-8")
            if via == "/o/oauth2/v2/auth":
                manca = [k for k in ("client_id", "redirect_uri", "response_type", "scope", "code_challenge", "state") if not q.get(k)]
                if manca or q["client_id"] != CLIENTE or not q["redirect_uri"].startswith("http://127.0.0.1:") or q.get("code_challenge_method") != "S256": return s.di(400, f"<title>Errore 400</title>manca {manca}", "text/html")
                si = U.urlencode(q); return s.di(200, f"<!doctype html><meta charset=utf-8><title>Accedi - Account Google</title><body style='font:24px sans-serif'><h1>PadEight vuole usare il tuo account</h1><p>{q['scope']}<p><a id=si href='/si?{si}' style='position:absolute;left:100px;top:400px;width:300px;height:80px;background:#0b57d0;color:#fff'>Consenti</a><a href='/no?{si}' style='position:absolute;left:500px;top:400px;width:300px;height:80px;background:#ddd'>Annulla</a>", "text/html; charset=utf-8")
            if via in ("/si", "/no"):
                if via == "/no": r = {"error": "access_denied", "state": q["state"]}
                else: c = "4/0A"+secrets.token_urlsafe(50); g.codici[c] = q; r = {"state": q["state"], "iss": "https://accounts.google.com", "code": c, "scope": q["scope"], "authuser": "0", "prompt": "consent"}
                return s.di(302, "", "text/html", Location=q["redirect_uri"]+"?"+U.urlencode(r))
            return s.di(404, "<title>Google finto</title>", "text/html")
        a = s.headers.get("Authorization", ""); a = a[7:] if a.startswith("Bearer ") else ""
        def puo(scopo):
            v = g.valido(a, scopo)
            if v == 401: s.no(401, "authError", "Invalid Credentials")
            if v == 403: s.no(403, "insufficientPermissions", "Request had insufficient authentication scopes.")
            return v == 200
        def pagina(v, n): i = int(q.get("pageToken") or 0); return v[i:i+n], ({"nextPageToken": str(i+n)} if i+n < len(v) else {})
        if h == "www.googleapis.com" and via == "/calendar/v3/users/me/calendarList": v, d = pagina(g.calendari, 2); return puo(CAL) and s.di(200, {"items": v, **d})
        if h == "www.googleapis.com" and via.startswith("/calendar/v3/calendars/") and via.endswith("/events"):
            if not puo(CAL): return
            c = via[23:-7]
            if c not in [x["id"] for x in g.calendari]: return s.no(404, "notFound", "Not Found")
            v = [e for e in g.impegni.get(c, []) if e["status"] != "cancelled" or q.get("showDeleted") == "true"]
            if q.get("singleEvents") != "true": return s.no(400, "badRequest", "singleEvents")
            v, d = pagina(v, min(int(q.get("maxResults", 250)), getattr(g, "per_pagina", 250))); return s.di(200, {"items": v, "timeZone": q.get("timeZone", "UTC"), **d})
        if h == "people.googleapis.com" and via == "/v1/people/me/connections": v, d = pagina(g.persone, 3); return puo(PER) and s.di(200, {"connections": v, "totalPeople": len(g.persone), **d} if v else {})
        if h == "www.googleapis.com" and via == "/youtube/v3/subscriptions":
            v, d = pagina(g.canali, min(50, int(q.get("maxResults", 5)))); return puo(YOU) and s.di(200, {"kind": "youtube#SubscriptionListResponse", "items": [{"snippet": {"title": t, "resourceId": {"kind": "youtube#channel", "channelId": c}, "thumbnails": {"default": {"url": f"https://yt3.ggpht.com/{c}=s88-c"}, "medium": {"url": f"https://yt3.ggpht.com/{c}=s240-c"}}}} for c, t in v], **d})
        s.di(404, "no", "text/html")

if __name__ == "__main__":
    os.makedirs(sys.argv[1], exist_ok=True); g = Google(sys.argv[1], *(sys.argv[2], int(sys.argv[3])) if len(sys.argv) > 3 else ()); g.mondo(); print(g.ip, g.porta, g.ca, g.rinnovo(), flush=True)
    while True: time.sleep(5); print(len(g.viste), "richieste", g.viste[-1][:3] if g.viste else "", flush=True)
