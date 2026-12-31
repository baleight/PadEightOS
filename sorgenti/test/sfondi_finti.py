"""sfondi_finti.py CARTELLA PORTA - il sito delle immagini, finto: thumb-NOME.png e NOME.jpg da poche figure fatte con ffmpeg. In CARTELLA/sfondi.chieste quello che si
chiede; CARTELLA/sfondi.modo: vuoto = tutto bene, "no" = 404, "rotto" = un file che non e' un'immagine, "tronco" = meta' file, "lento" = dopo due secondi."""
import http.server, os, subprocess, sys, time, zlib
D, P = sys.argv[1], int(sys.argv[2]); T = D+"/sfondi.fig"; os.makedirs(T, exist_ok=True)
for i in range(6):
    g = f"testsrc2=s=1920x1038:r=1,hue=h={i*60},noise=alls=70:all_seed=7"; subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-f", "lavfi", "-i", g, "-frames:v", "1", "-q:v", "3", f"{T}/{i}.jpg"], check=True); subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", f"{T}/{i}.jpg", "-vf", "scale=300:162", f"{T}/{i}.png"], check=True)
class H(http.server.BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    def log_message(s, *a): pass
    def do_GET(s):
        n = s.path.rsplit("/", 1)[1]; m = open(D+"/sfondi.modo").read().strip() if os.path.exists(D+"/sfondi.modo") else ""; open(D+"/sfondi.chieste", "a").write(f"{n}|{s.headers.get('User-Agent')}\n")
        if m == "lento": time.sleep(2)
        b = open(f"{T}/{zlib.crc32(n.rsplit('.', 1)[0].replace('thumb-', '').encode()) % 6}.{n[-3:]}", "rb").read(); c = 200
        if m == "no": b, c = b"niente", 404
        if m == "rotto": b = b"<html>pagina di errore</html>"*20
        if m == "tronco": b = b[:len(b)//2]
        s.send_response(c); s.send_header("Content-Length", str(len(b))); s.end_headers(); s.wfile.write(b)
h = http.server.ThreadingHTTPServer(("127.0.0.1", P), H); open(D+"/sfondi.pronto", "w").close(); h.serve_forever()
