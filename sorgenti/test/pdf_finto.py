"""pdf_finto.py - scrive piccoli PDF per le prove, senza librerie: una pagina e' un colore pieno con del testo sopra."""
import zlib

def pdf(pagine, indice=(), titolo="Prova", rotto=False):
    """pagine: [{"testo": [(x, y, misura, riga)], "colore": (r, g, b) o None, "area": (x, y, w, h), "link": [(x0, y0, x1, y1, pagina o url)], "misura": (w, h)}]
    indice: [(livello, titolo, pagina)]. Le coordinate partono dall'angolo in basso a sinistra, in punti."""
    ob = []; n = len(pagine)
    def nuovo(b): ob.append(b if isinstance(b, bytes) else b.encode("latin-1")); return len(ob)
    # 1 catalogo, 2 pagine, 3 carattere; poi per ogni pagina: pagina, contenuto, annotazioni
    ob += [b"", b"", b"<</Type/Font/Subtype/Type1/BaseFont/Helvetica/Encoding/WinAnsiEncoding>>"]
    base = 4; pag = [base+i*2 for i in range(n)]; an = {}
    for i, p in enumerate(pagine):
        w, h = p.get("misura", (595, 842)); c = ""
        if p.get("colore"): r, g, b = p["colore"]; x, y, aw, ah = p.get("area", (0, 0, w, h)); c += f"{r/255:.4f} {g/255:.4f} {b/255:.4f} rg {x} {y} {aw} {ah} re f 0 0 0 rg\n"
        for x, y, m, riga in p.get("testo", ()): c += f"BT /F1 {m} Tf {x} {y} Td ({riga.replace(chr(92), chr(92)*2).replace('(', chr(92)+'(').replace(')', chr(92)+')')}) Tj ET\n"
        z = zlib.compress(c.encode("cp1252"))
        nuovo("@%d" % i); nuovo(b"<</Length %d/Filter/FlateDecode>>stream\n" % len(z)+z+b"\nendstream")
    for i, p in enumerate(pagine):
        w, h = p.get("misura", (595, 842)); a = []
        for x0, y0, x1, y1, dove in p.get("link", ()):
            az = f"/Dest[{pag[dove]} 0 R/Fit]" if isinstance(dove, int) else f"/A<</S/URI/URI({dove})>>"
            a.append(nuovo(f"<</Type/Annot/Subtype/Link/Rect[{x0} {y0} {x1} {y1}]/Border[0 0 0]{az}>>"))
        ann = "/Annots["+" ".join(f"{k} 0 R" for k in a)+"]" if a else ""
        ob[pag[i]-1] = f"<</Type/Page/Parent 2 0 R/MediaBox[0 0 {w} {h}]/Resources<</Font<</F1 3 0 R>>>>/Contents {pag[i]+1} 0 R{ann}>>".encode()
    ob[1] = f"<</Type/Pages/Count {n}/Kids[{' '.join(f'{k} 0 R' for k in pag)}]>>".encode(); out = ""
    if indice:
        rad = len(ob)+1; ob.append(b""); el = []                      # (livello, id, titolo, pagina)
        for l, t, p in indice: ob.append(b""); el.append((l, len(ob), t, p))
        def figli(a, b, liv): return [k for k in range(a, b) if el[k][0] == liv]
        def scrivi(a, b, liv, padre):
            f = figli(a, b, liv)
            for j, k in enumerate(f):
                fine = f[j+1] if j+1 < len(f) else b; s = figli(k+1, fine, liv+1); x = f"/First {el[s[0]][1]} 0 R/Last {el[s[-1]][1]} 0 R/Count {len(s)}" if s else ""
                pv = f"/Prev {el[f[j-1]][1]} 0 R" if j else ""; nx = f"/Next {el[f[j+1]][1]} 0 R" if j+1 < len(f) else ""
                t = b"\xfe\xff"+el[k][2].encode("utf-16-be"); t = t.hex()
                ob[el[k][1]-1] = f"<</Title<{t}>/Parent {padre} 0 R/Dest[{pag[el[k][3]]} 0 R/Fit]{pv}{nx}{x}>>".encode(); scrivi(k+1, fine, liv+1, el[k][1])
            return f
        f = scrivi(0, len(el), 0, rad); ob[rad-1] = f"<</Type/Outlines/First {el[f[0]][1]} 0 R/Last {el[f[-1]][1]} 0 R/Count {len(f)}>>".encode(); out = f"/Outlines {rad} 0 R"
    ob[0] = f"<</Type/Catalog/Pages 2 0 R{out}>>".encode()
    b = b"%PDF-1.4\n%\xe2\xe3\xcf\xd3\n"; po = []
    for i, o in enumerate(ob): po.append(len(b)); b += b"%d 0 obj\n" % (i+1)+o+b"\nendobj\n"
    x = len(b); b += b"xref\n0 %d\n0000000000 65535 f \n" % (len(ob)+1)+b"".join(b"%010d 00000 n \n" % p for p in po)+b"trailer<</Size %d/Root 1 0 R>>\nstartxref\n%d\n%%%%EOF\n" % (len(ob)+1, x)
    return b[:len(b)//3] if rotto else b

def protetto(password=b"segreta"):
    """un PDF vuoto con la cifratura RC4 a 40 bit (V1 R2): basta per vedere che cosa succede con la password"""
    import hashlib, struct
    pad = bytes.fromhex("28BF4E5E4E758A4164004E56FFFA01082E2E00B6D0683E802F0CA9FE6453697A")
    def rc4(k, d):
        s = list(range(256)); j = 0; o = bytearray()
        for i in range(256): j = (j+s[i]+k[i % len(k)]) & 255; s[i], s[j] = s[j], s[i]
        i = j = 0
        for c in d: i = (i+1) & 255; j = (j+s[i]) & 255; s[i], s[j] = s[j], s[i]; o.append(c ^ s[(s[i]+s[j]) & 255])
        return bytes(o)
    u = (password+pad)[:32]; idd = b"0123456789abcdef"; O = rc4(hashlib.md5(u).digest()[:5], u); P = -4
    k = hashlib.md5(u+O+struct.pack("<i", P)+idd).digest()[:5]; U = rc4(k, pad); b = pdf([{"testo": [(50, 700, 20, "Segreto")]}])
    e = f"<</Filter/Standard/V 1/R 2/O<{O.hex()}>/U<{U.hex()}>/P {P}>>/ID[<{idd.hex()}><{idd.hex()}>]".encode()
    return b.replace(b"/Root 1 0 R>>", b"/Root 1 0 R/Encrypt "+e+b">>")
