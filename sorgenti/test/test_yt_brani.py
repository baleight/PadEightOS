#!/usr/bin/env python3
"""test_yt_brani.py PROGRAMMA CARTELLA - prova "yt brani" (AppStorEight/youtube/musica.h), il lato musicale per SpotifEight, contro un server finto che
risponde con la stessa forma di YouTube Music, LRCLIB e SponsorBlock: scaffali, voci, seguito, radio, testi, parti senza musica, copertine, risposte rotte."""
import os, sys, time, threading, http.server, subprocess, select, socket, json, hashlib, mmap, shutil, urllib.parse
P, U = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2]); os.makedirs(U, exist_ok=True); err = 0
def check(n, ok, come=""):
    global err; print("OK " if ok else "ERR", n, "" if ok else come, flush=True); err += not ok
def run(t, cid=None, tipo="", par=None): r = {"text": t}; cid and r.update(navigationEndpoint={"browseEndpoint": {"browseId": cid, **({"params": par} if par else {}), "browseEndpointContextSupportedConfigs": {"browseEndpointContextMusicConfig": {"pageType": "MUSIC_PAGE_TYPE_"+tipo}}}}); return r
def runs(*r): return {"runs": [x if isinstance(x, dict) else {"text": x} for x in r]}
def foto(u): return {"musicThumbnailRenderer": {"thumbnail": {"thumbnails": [{"url": u+"=w60-h60-l90-rj", "width": 60}, {"url": u+"=w226-h226-l90-rj", "width": 226}]}}}
V = lambda k: f"video{k:06d}"; IMG = "https://lh3.googleusercontent.com/copertina"
def riga(k, *sotto, dur=None, img=IMG): r = {"flexColumns": [{"musicResponsiveListItemFlexColumnRenderer": {"text": runs(f"Brano {k}")}}, *[{"musicResponsiveListItemFlexColumnRenderer": {"text": runs(*s)}} for s in sotto]], "playlistItemData": {"videoId": V(k)}, "thumbnail": foto(img), "menu": {"items": [{"musicResponsiveListItemRenderer": {"playlistItemData": {"videoId": V(999)}}}]}}; dur and r.update(fixedColumns=[{"musicResponsiveListItemFixedColumnRenderer": {"text": runs(dur)}}]); return {"musicResponsiveListItemRenderer": r}
def carta(t, cid, tipo, *sotto): return {"musicTwoRowItemRenderer": {"title": runs(t), "subtitle": runs(*sotto), "navigationEndpoint": run("", cid, tipo)["navigationEndpoint"], "thumbnailRenderer": foto(IMG)}}
def lato(t, voci, cid=None): return {"musicCarouselShelfRenderer": {"header": {"musicCarouselShelfBasicHeaderRenderer": {"title": runs(run(t, cid, "PLAYLIST", "par%3D") if cid else t)}}, "contents": voci}}
ART = lambda n, k: run(n, f"UCartista{k}", "ARTIST"); ALB = lambda n, k: run(n, f"MPREb_album{k}", "ALBUM"); PUNTO = " • "
SEGNO = "4qmFsgK" + "Ab_-%3D"*400
RISPOSTE = {
    "FEmusic_home": {"contents": [lato("Scelte rapide", [riga(1, [ART("Le Correnti", 1)], [ALB("Primo", 1)]), riga(2, [ART("Marta", 2), " e ", ART("Soldi", 3)], ["24 Mln riproduzioni"])]), lato("Album per te", [carta("Primo", "MPREb_album1", "ALBUM", "Album", PUNTO, ART("Le Correnti", 1)), carta("Piano", "VLPLx1", "PLAYLIST", "Playlist", PUNTO, "YouTube Music"), carta("Marta", "UCartista2", "ARTIST", "1,2 Mln di iscritti"), carta("Podcast", "MPSPx", "PODCAST_SHOW", "no")], "VLPLaltro")], "continuations": [{"nextContinuationData": {"continuation": SEGNO}}]},
    "FEmusic_moods_and_genres": {"items": [{"gridRenderer": {"header": {"gridHeaderRenderer": {"title": runs("Generi")}}, "items": [{"musicNavigationButtonRenderer": {"buttonText": runs("Rock"), "clickCommand": {"browseEndpoint": {"browseId": "FEmusic_moods_and_genres_category", "params": "ggMPOg1u"}}}}]}}]},
    "MPREb_album1": {"header": {"musicResponsiveHeaderRenderer": {"title": runs("Primo"), "straplineTextOne": runs(ART("Le Correnti", 1)), "subtitle": runs("Album", PUNTO, "2024"), "secondSubtitle": runs("2 brani", PUNTO, "7 minuti"), "thumbnail": foto(IMG), "buttons": [{}, {"musicPlayButtonRenderer": {"playNavigationEndpoint": {"watchPlaylistEndpoint": {"playlistId": "OLAK5uy_x"}}}}]}}, "contents": {"musicShelfRenderer": {"contents": [riga(k, [], dur=f"3:0{k}") for k in (1, 2)]}}},
    "rotto": '{"contents": [{"a": ', "vuoto": {}, "enorme": {"contents": {"musicShelfRenderer": {"contents": [riga(k, [ART("X"*400, 1)]) for k in range(400)]}}},
    "storto": {"contents": {"musicShelfRenderer": {"contents": [{"musicResponsiveListItemRenderer": x} for x in ({}, [], "x", None, 5, {"flexColumns": 3}, {"flexColumns": [], "playlistItemData": {"videoId": "../../../etc"}}, {"playlistItemData": {"videoId": V(1)}, "flexColumns": [{"musicResponsiveListItemFlexColumnRenderer": {"text": runs("a\tb\nc\x01d", "\ud83d\ude00")}}]})]+[riga(3, ["Uno"], img="https://male.it/a b\tc")]}}}}
LRC = [{"duration": 240, "syncedLyrics": "[00:01.50] versione sbagliata", "plainLyrics": "x"}, {"duration": 201, "syncedLyrics": "[00:01.50] Cammino piano\n[00:04.00]\n[01:02.25] fino a te\nsenza tempo\n[99999:00.00] mai", "plainLyrics": "Cammino piano"}]
class Finto:
    def __init__(s):
        s.chiesti, s.guasto, s.attesa = [], 0, 0; q = s
        class R(http.server.BaseHTTPRequestHandler):
            protocol_version = "HTTP/1.1"
            def log_message(s, *a): pass
            def manda(s, b, tipo="application/json"): b = b if isinstance(b, bytes) else (b if isinstance(b, str) else json.dumps(b)).encode(); time.sleep(q.attesa); s.send_response(q.guasto or 200); s.send_header("Content-Type", tipo); s.send_header("Content-Length", str(len(b))); s.end_headers(); s.wfile.write(b)
            def do_POST(s):
                c = json.loads(s.rfile.read(int(s.headers["Content-Length"]))); m = s.path.split("?")[0].split("/")[-1]; q.chiesti.append((m, c, dict(s.headers)))
                if "continuation" in c: return s.manda({"continuationContents": {"sectionListContinuation": {"contents": [lato("Ancora", [riga(9, ["Uno"])])]}}} if c["continuation"] == SEGNO else {})
                if m == "browse": return s.manda(RISPOSTE.get(c["browseId"], {}))
                if m == "search": return s.manda({"contents": [{"musicCardShelfRenderer": {"title": runs(ART("Marta", 2)), "subtitle": runs("Artista", PUNTO, "2 Mln"), "thumbnail": foto(IMG), "contents": [riga(4, ["24 Mln riproduzioni"], dur="4:10")]}}, {"musicShelfRenderer": {"title": runs("Brani"), "contents": [riga(5, ["Brano", PUNTO, ART("Marta", 2), PUNTO, ALB("Primo", 1), PUNTO, "3:33"])]}}]})
                if m == "next": return s.manda({"contents": {"playlistPanelRenderer": {"contents": [{"playlistPanelVideoRenderer": {"videoId": V(k), "title": runs(f"Brano {k}"), "longBylineText": runs(ART("Marta", 2), PUNTO, ALB("Primo", 1), PUNTO, "2024"), "lengthText": runs("3:21"), "thumbnail": {"thumbnails": [{"url": f"https://i.ytimg.com/vi/{V(k)}/sddefault.jpg?sqp=x", "width": 400}]}}} for k in range(1, 26)]}}})
                s.manda({})
            def do_GET(s):
                q.chiesti.append(("GET", s.path, dict(s.headers))); p = urllib.parse.urlsplit(s.path)
                if p.path == "/api/search": return s.manda(LRC if "Sotto" in urllib.parse.unquote(p.query) else [])
                if p.path.startswith("/api/skipSegments/"): return s.manda([{"videoID": "altrovideo1", "segments": [{"segment": [0, 99], "actionType": "skip"}]}, {"videoID": V(1), "segments": [{"segment": [0, 12.5], "actionType": "skip"}, {"segment": [100, 100.4], "actionType": "skip"}, {"segment": [150, 160], "actionType": "mute"}]}])
                if p.path.startswith("/foto"): return s.manda(open(U+"/"+p.path[1:].split("=")[0], "rb").read(), "image/jpeg")
                s.manda([])
        s.srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), R); s.srv.daemon_threads = True; s.srv.handle_error = lambda *a: None; threading.Thread(target=s.srv.serve_forever, daemon=True).start(); s.base = f"http://127.0.0.1:{s.srv.server_port}"
class Brani:
    def __init__(s, base): s.p = subprocess.Popen(["sh", "-c", 'exec "$0" brani 3>&1 1>&2', P], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=open(U+"/err", "a"), env={**os.environ, "YT_SERVER": base, "YT_MINI": U+"/mini", "ASAN_OPTIONS": "detect_leaks=0"}); s.b = b""; s.n = 0
    def di(s, c): s.p.stdin.write(c.encode()+b"\n"); s.p.stdin.flush()
    def fai(s, c, t=10):                        # il comando con # al posto del numero: le righe fino alla fine
        s.n += 1; s.di(c.replace("#", str(s.n))); r, fine = [], time.time()+t
        while time.time() < fine:
            while b"\n" in s.b:
                l, s.b = s.b.split(b"\n", 1); r.append(l.decode())
                if r[-1].startswith((f"f {s.n}", f"e {s.n}", "m ", "q ")): return r
            if select.select([s.p.stdout], [], [], .1)[0]:
                d = os.read(s.p.stdout.fileno(), 65536)
                if not d: return r+["(chiuso)"]
                s.b += d
        return r+["(niente)"]
def voci(r): return [l.split("\t")[1:] for l in r if l.startswith("v ")]
def scaf(r): return [l.split("\t")[1:] for l in r if l.startswith("h ")]

if os.path.exists(U+"/err"): os.remove(U+"/err")
T = Finto(); s = Brani(T.base)
r = s.fai("H #"); v = voci(r); check("la pagina iniziale: due scaffali", [h[0] for h in scaf(r)] == ["Scelte rapide", "Album per te"], scaf(r)); check("Altro, coi suoi parametri", scaf(r)[1][1:] == ["VLPLaltro", "par%3D"] and scaf(r)[0][1:] == ["", ""], scaf(r))
m, c, h = T.chiesti[-1]; check("si presenta come YouTube Music, e non dice altro", c["context"]["client"]["clientName"] == "WEB_REMIX" and set(h) <= {"Host", "Accept", "Accept-Encoding", "Content-Type", "Content-Length", "Origin", "User-Agent", "X-Youtube-Client-Name", "X-Youtube-Client-Version", "X-YouTube-Client-Name", "X-YouTube-Client-Version"}, (c, h))
check("un brano: titolo, artista, album, coi loro numeri", v[0][:7] == ["B", V(1), "Brano 1", "Le Correnti", "UCartista1", "Primo", "MPREb_album1"] and v[0][9] == IMG, v[0]); check("due artisti insieme; le riproduzioni non sono un artista", v[1][3] == "Marta e Soldi" and v[1][8] == "24 Mln riproduzioni", v[1])
check("album, playlist e artista; un podcast no", [(x[0], x[1]) for x in v[2:]] == [("A", "MPREb_album1"), ("P", "VLPLx1"), ("R", "UCartista2")], v[2:]); check("quello che sta nei menu non conta", V(999) not in str(v)); k = next(l for l in r if l.startswith("k ")); check("il segno del seguito, intero", k == f"k {s.n} b {SEGNO}", k[:60]); check("quante", r[-1] == f"f {s.n} 5", r[-1])
r = s.fai("A # b "+SEGNO); check("il seguito", [x[2] for x in voci(r)] == ["Brano 9"] and scaf(r)[0][0] == "Ancora" and T.chiesti[-1][0] == "browse", r)
r = s.fai("G #"); check("i generi", voci(r)[0][:3] == ["G", "FEmusic_moods_and_genres_category", "Rock"] and voci(r)[0][10] == "ggMPOg1u", r)
r = s.fai("B # MPREb_album1"); c = next(l for l in r if l.startswith("c ")).split("\t"); check("la testata di un album", c[1] == "Primo" and c[2].startswith("Le Correnti") and "2024" in c[2] and c[3].startswith("2 brani") and c[5] == "RDAMPLOLAK5uy_x", c); check("i suoi brani, con la durata", [x[7] for x in voci(r)] == ["3:01", "3:02"], voci(r))
r = s.fai("B # FEx ggMP%3D"); check("una pagina coi parametri", T.chiesti[-1][1]["params"] == "ggMP%3D" and T.chiesti[-1][1]["browseId"] == "FEx", T.chiesti[-1][1])
r = s.fai('C # b sotto "la" piog\\gia'); check("la ricerca passa intera, coi suoi segni", T.chiesti[-1][1]["query"] == 'sotto "la" piog\\gia' and T.chiesti[-1][1]["params"].startswith("EgWKAQII"), T.chiesti[-1][1]); v = voci(r); check("il migliore, e i suoi brani presi da lui", v[0][0] == "R" and v[1][3] == "Marta" and v[1][4] == "UCartista2" and v[1][7] == "4:10", v); check("un risultato: artista, album e durata al loro posto", v[2][3:8] == ["Marta", "UCartista2", "Primo", "MPREb_album1", "3:33"], v[2])
r = s.fai("C # t alba"); check("Tutto: senza filtro", "params" not in T.chiesti[-1][1])
r = s.fai("R # "+V(1)); check("la radio di un brano", T.chiesti[-1][0] == "next" and T.chiesti[-1][1]["playlistId"] == "RDAMVM"+V(1) and len(voci(r)) == 25 and voci(r)[0][7] == "3:21", (T.chiesti[-1][1], voci(r)[:1])); check("copertina del video: si ricava dal suo numero", voci(r)[0][9] == "")
r = s.fai("R # - RDEMx"); check("la radio di un artista", T.chiesti[-1][1]["playlistId"] == "RDEMx" and "videoId" not in T.chiesti[-1][1]); n = len(T.chiesti); r = s.fai("R # corto"); check("un numero sbagliato non si chiede nemmeno", r == [f"f {s.n} 0"] and len(T.chiesti) == n, r)
r = s.fai("T # 200\tMarta\tSotto la pioggia (Official Video)"); q = urllib.parse.parse_qs(urllib.parse.urlsplit(T.chiesti[-1][1]).query); check("il testo: a LRCLIB solo artista e titolo, senza (Official Video)", q == {"artist_name": ["Marta"], "track_name": ["Sotto la pioggia"]}, q); check("quello della durata giusta, coi tempi", r[:-1] == [f"t {s.n}\t1500\tCammino piano", f"t {s.n}\t4000\t", f"t {s.n}\t62250\tfino a te"], r)
r = s.fai("T # 200\tNessuno\tNiente"); check("un testo che non c'e'", r == [f"f {s.n} 0"], r)
r = s.fai("S # "+V(1)); h = hashlib.sha256(V(1).encode()).hexdigest(); check("a SponsorBlock solo quattro lettere dell'impronta", T.chiesti[-1][1].startswith("/api/skipSegments/"+h[:4]+"?") and V(1) not in T.chiesti[-1][1], T.chiesti[-1][1]); check("solo le parti di questo video, da saltare, piu' lunghe di un secondo", r[:-1] == [f"s {s.n} 0 12500"], r)
# ---- le copertine
if shutil.which("magick") or shutil.which("convert"):
    im = shutil.which("magick") or shutil.which("convert"); subprocess.run([im, "-size", "300x300", "canvas:#c03020", "jpg:"+U+"/foto1"]); subprocess.run([im, "-size", "480x360", "canvas:black", "-fill", "#2060c0", "-draw", "rectangle 0,45 479,314", "jpg:"+U+"/foto2"])
    vicino = lambda a, b: all(abs((a >> k & 255)-(b >> k & 255)) < 12 for k in (0, 8, 16)); r = s.fai(f"M 3 71 176 176 {T.base}/foto1"); f = open(U+"/mini", "rb"); m_ = mmap.mmap(f.fileno(), 0, prot=mmap.PROT_READ); px = lambda o: int.from_bytes(m_[o*4:o*4+4], "little") & 0xffffff
    check("una copertina nella sua casella", r == ["m 3 71"] and vicino(px(3*176*176), 0xc03020) and vicino(px(4*176*176-1), 0xc03020) and px(4*176*176) == 0, (r, hex(px(3*176*176))))
    r = s.fai(f"M 48 72 448 448 {T.base}/foto2"); g = 48*176*176; check("quella grande, presa da un video: senza le fasce nere", r == ["m 48 72"] and all(vicino(px(g+y*448+x), 0x2060c0) for y in (0, 224, 447) for x in (0, 447)), (r, [hex(px(g+y*448+200)) for y in (0, 20, 224, 447)]))
for c in ("M 49 1 176 176 http://x/", "M 48 1 176 176 http://x/", "M 0 1 177 176 http://x/", "M -1 1 176 176 http://x/", "M 0 1 176 176 niente"): r = s.fai(c, 3); check("casella o misura sbagliata: "+c[:15], r[-1][:2] == "q ", r)
# ---- risposte che non vanno
for k in ("rotto", "vuoto"): r = s.fai("B # "+k); check("risposta "+k, r[-1][:2] in ("e ", "f ") and not voci(r), r)
r = s.fai("B # enorme"); check("non piu' di duecento voci, coi nomi accorciati", len(voci(r)) == 200 and max(len(x[3]) for x in voci(r)) <= 110, len(voci(r))); r = s.fai("B # storto"); check("voci storte: si saltano", [x[1] for x in voci(r)] == [V(1), V(3)] and all(len(x) == 11 and all(ord(q) > 31 for q in "".join(x)) for x in voci(r)), voci(r)); check("un indirizzo di immagine storto non passa", voci(r)[1][9] == "", voci(r))
for c in ("", "B", "B #", "C #", "C # x", "T #", "T # 5", "T # a\tb", "A #", "A # x", "R #", "S #", "M", "M 0", "U #", "\t", "I # x", "P # y", "@ 1 2", "B # "+"x"*6000, "C # t "+'"'*3000): s.di(c.replace("#", "9000"))
r = s.fai("G #"); r = r if "Rock" in str(r) else r+s.fai("G #"); time.sleep(.3); r += s.fai("G #"); check("comandi senza senso: risponde ancora", any("Rock" in l for l in r), r[-2:]); T.guasto = 500; r = s.fai("H #"); check("YouTube che risponde male: si dice", r[-1].startswith("e "), r); T.guasto = 0
T.attesa = .5; s.di("H 7001"); s.di("X 7001"); r = s.fai("G #"); T.attesa = 0; check("lasciar perdere una richiesta", not any("7001" in l for l in r), r[:3]); s.di("Q"); check("si chiude", s.p.wait(3) == 0, s.p.returncode); T.srv.shutdown(); T.srv.server_close()
k = socket.socket(); k.bind(("127.0.0.1", 0)); s = Brani(f"http://127.0.0.1:{k.getsockname()[1]}"); r = s.fai("H #"); check("senza rete lo dice", r[-1] == f"e {s.n} Internet non risponde", r); s.p.stdin.close(); check("e si chiude quando l'app se ne va", s.p.wait(3) == 0, s.p.returncode)
e = open(U+"/err").read(); check("nessun errore di memoria", "ERROR" not in e and "runtime error" not in e, e[-800:])
print("ERRORI:", err); sys.exit(err > 0)
