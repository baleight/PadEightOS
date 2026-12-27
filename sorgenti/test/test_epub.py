#!/usr/bin/env python3
"""Prova gli EPUB di app/libri/motore.c, compilato per il PC con i controlli di gcc: EPUB scritti qui, buoni, strani e rovinati."""
import io, os, random, subprocess, sys, tempfile, zipfile
QUI = os.path.dirname(os.path.abspath(__file__)); RAD = os.path.dirname(os.path.abspath(os.environ.get("APP") or os.path.dirname(os.path.abspath(__file__))+"/../app")); D = tempfile.mkdtemp(prefix="epub-"); PROG = D+"/epub"; bad = n = 0
def ok(c, s, x=""):
    global bad, n
    n += 1
    if not c: bad += 1; print("ERR ", s, repr(x)[:700], flush=True)
open(D+"/p.c", "w").write('#define _GNU_SOURCE\n#include "app/libri/motore.c"\nint main(int c, char **v) { return c == 3 ? epub_main(v[1], v[2]) : 2; }\n')
subprocess.run(["gcc", "-g", "-O1", "-w", "-fsanitize=address,undefined", "-fno-sanitize-recover=undefined", "-I", RAD, "-I", QUI+"/../browser", "-o", PROG, D+"/p.c", "-lcurl", "-lz"], check=True)
CONT = '<?xml version="1.0"?><container version="1.0" xmlns="urn:oasis:names:tc:opendocument:xmlns:container"><rootfiles><rootfile full-path="%s" media-type="application/oebps-package+xml"/></rootfiles></container>'
def epub(pagine, opf="OEBPS/content.opf", titolo="I promessi sposi &amp; altro", autore="Alessandro Manzoni", extra=(), voci=None, comp=zipfile.ZIP_DEFLATED):
    b = io.BytesIO(); z = zipfile.ZipFile(b, "w", comp); z.writestr("mimetype", "application/epub+zip"); z.writestr("META-INF/container.xml", CONT % opf)
    man = "".join(f'<item id="p{i}" href="{h}" media-type="application/xhtml+xml"/>\n' for i, (h, _, _) in enumerate(pagine)); sp = "".join(f'<itemref idref="p{i}"/>' for i in range(len(pagine)))
    z.writestr(opf, f'<?xml version="1.0"?><package xmlns:dc="http://purl.org/dc/elements/1.1/"><metadata><dc:title id="t">{titolo}</dc:title><dc:creator opf:role="aut">{autore}</dc:creator></metadata><manifest><item id="css" href="s.css"/>{man}</manifest><spine toc="ncx">{voci or sp}</spine></package>')
    for _, nome, t in pagine: z.writestr(nome, t)
    for k, v in extra: z.writestr(k, v)
    z.close(); return b.getvalue()
def leggi(b):
    open(D+"/l.epub", "wb").write(b); r = subprocess.run([PROG, D+"/l.epub", D+"/l.txt"], capture_output=True, text=True, env={"ASAN_OPTIONS": "detect_leaks=0"})
    ok("ERROR: AddressSanitizer" not in r.stderr and "runtime error" not in r.stderr, "senza errori di memoria", r.stderr[-900:])
    return open(D+"/l.txt", encoding="utf-8").read() if os.path.exists(D+"/l.txt") else None
H = lambda c, testa="<title>non si vede</title><style>p { color: red }</style>": f'<?xml version="1.0" encoding="utf-8"?><html xmlns="http://www.w3.org/1999/xhtml"><head>{testa}</head><body>{c}</body></html>'
t = leggi(epub([("testo/cap%201.xhtml", "OEBPS/testo/cap 1.xhtml", H("<h1>Capitolo 1</h1><h1>Il viaggio</h1>\n<p>Quel ramo del lago di Como,\n che volge a <i>mezzogiorno</i>,&#160;tra due catene&nbsp;non interrotte di monti: perch&eacute; &#8220;s&#236;&#x201D;.</p><p>Secondo.<br/>Dopo.</p>")),
    ("testo/../b.html#x", "OEBPS/b.html", H("<h3>Un titolo<br/>minore</h3><ul><li>uno</li><li><p>due</p></li></ul><!-- <p>niente</p> --><script>var a = '<p>no</p>';</script><table><tr><td>a</td><td>b</td></tr></table><p># non un titolo</p><div><div><p>In fondo</p></div></div>"))]))
ok(t == "OK\n# I promessi sposi & altro\nAlessandro Manzoni\n# Capitolo 1 - Il viaggio\nQuel ramo del lago di Como, che volge a mezzogiorno, tra due catene non interrotte di monti: perché “sì”.\nSecondo.\nDopo.\n## Un titolo minore\n• uno\n• due\na b\n # non un titolo\nIn fondo\n", "un libro", t)
ok(leggi(epub([("a.html", "a.html", H("<p>"+"Testo in cima. "*20+"</p>"))], opf="c.opf")).count("Testo in cima.") == 20, "tutto nella cartella principale")
ok(leggi(epub([("a.html", "X/a.html", H("<p>"+"Senza compressione. "*20+"</p>"))], opf="X/c.opf", comp=zipfile.ZIP_STORED)).count("Senza") == 20, "senza compressione")
ok("città però" in leggi(epub([("a.html", "X/a.html", '<?xml version="1.0" encoding="iso-8859-1"?><html><body><p>citt\u00e0 per\u00f2 e poi altre parole per arrivare in fondo</p></body></html>'.encode("latin-1"))], opf="X/c.opf")), "ISO-8859-1")
t = leggi(epub([("A.HTML", "x/a.html", H("<p>Maiuscole diverse nel nome del file, succede davvero.</p>")), ("manca.html", "x/altro.html", H("<p>non c'e'</p>"))], opf="x/c.opf")); ok("Maiuscole diverse" in t and "non c'e'" not in t, "nome con altre maiuscole; pagina che manca", t)
t = leggi(epub([("a.html", "x/a.html", H("<p>Prima</p>")), ("b.html", "x/b.html", H("<p>Seconda, che pero' va letta per prima.</p>"))], opf="x/c.opf", voci='<opf:itemref idref="p1"/><opf:itemref idref="p0"/><opf:itemref idref="zz"/>')); ok(t.index("Seconda") < t.index("Prima\n"), "l'ordine e' quello dell'indice", t)
t = leggi(epub([("a.html", "x/a.html", H("<p>"+"parola "*900000+"</p>"))], opf="x/c.opf")); ok(t.startswith("OK\n") and 3 << 20 < len(t) <= (4 << 20) + 8, "piu' lungo di quanto ne tiene il lettore", len(t))
ok(leggi(epub([("a.html", "x/a.html", os.urandom(4000))], opf="x/c.opf", extra=[("META-INF/encryption.xml", "<e/>")]))[:4] in ("OK\n#", "ERR "), "spazzatura")
t = leggi(epub([("a.html", "x/a.html", b"")], opf="x/c.opf", titolo="", autore="", extra=[("META-INF/encryption.xml", "<e/>")])); ok(t == "ERR Questo libro è protetto: si legge solo con l'app di chi l'ha venduto\n", "protetto", t)
for b in (b"", b"PK", b"x"*100, zipfile and epub([])[:200], b"PK\5\6"+bytes(18)): ok((leggi(b) or "").startswith("ERR "), "non e' un EPUB", b[:20])
b = io.BytesIO(); z = zipfile.ZipFile(b, "w"); z.writestr("a.txt", "ciao"); z.close(); ok(leggi(b.getvalue()).startswith("ERR "), "uno zip qualunque")
random.seed(5); buono = epub([(f"c{i}.html", f"O/c{i}.html", H(f"<h2>Cap {i}</h2>"+"<p>Una riga &egrave; qui.</p>"*30)) for i in range(5)], opf="O/c.opf"); stor = epub([(f"c{i}.html", f"O/c{i}.html", H(f"<h2>Cap {i}</h2>"+"<p>Una riga &egrave; <b>qui</b>.</p>"*30)) for i in range(5)], opf="O/c.opf", comp=zipfile.ZIP_STORED)
for g in range(300):
    b = bytearray(random.choice([buono, stor]))
    for _ in range(random.randrange(1, 30)): b[random.randrange(len(b)) if random.random() < .5 else random.randrange(max(0, len(b)-900), len(b))] = random.randrange(256)
    if random.random() < .2: b = b[:random.randrange(len(b))]
    t = leggi(bytes(b)); ok(t is None or t.startswith(("OK\n", "ERR ")), "rovinato", t)
r = subprocess.run([PROG, D+"/manca.epub", D+"/l.txt"], env={"ASAN_OPTIONS": "detect_leaks=0"}); ok(r.returncode == 1 and open(D+"/l.txt").read().startswith("ERR "), "non c'e'")
print(f"{n-bad} controlli superati, {bad} errori"); sys.exit(bad > 0)
