#!/usr/bin/env python3
"""applica.py CARTELLA - aggiunge la modalita' "ipad" ai sorgenti di netsurf-all 3.11, o ricopia i nostri file che sono cambiati."""
import os, shutil, sys
T = sys.argv[1]; H = os.path.dirname(os.path.abspath(__file__))
def ed(p, rs):
    p = os.path.join(T, p); s = open(p).read()
    for a, b in rs:
        assert s.count(a) == 1, (p, s.count(a), a)
        s = s.replace(a, b)
    open(p, "w").write(s)
FB = "netsurf/frontends/framebuffer/"
MODIFICATO = os.path.exists(os.path.join(T, FB, "ipad_gui.h"))       # se le modifiche ci sono gia', si ricopia solo cio' che e' cambiato
FILE = [("ipad.c", "libnsfb/src/surface/")] + [(f, FB) for f in ("ipad_gui.h", "ipad_run.h", "rete.h", "testo.h", "app.h", "negozio.h", "google.h", "json.h", "chiave.h", "tieni.h", "scarica.h", "schede.h", "../desktop/carica.h")]
for f, d in FILE:
    d = os.path.join(T, d, os.path.basename(f)); f = os.path.join(H, f)
    if not (os.path.exists(d) and open(d, "rb").read() == open(f, "rb").read()): shutil.copy(f, d)
# NetSurf scrive dentro di se' chi l'ha compilato, dove e quando: qui no, cosi' da chiunque lo compili escono gli stessi byte
p = os.path.join(T, "netsurf/tools/git-testament.pl"); s = open(p).read()
for a, b in (("getpwuid($<);", '("ipad", "", 0, 0, "", "", "Linux per iPad 1");'), ("$ENV{HOSTNAME};", '"pc";'), ("my $qroot = $root;", 'my $qroot = "netsurf/";'), ("= localtime();", "= gmtime(1703721600);")):
    assert a in s or b in s, a; s = s.replace(a, b)
if s != open(p).read(): open(p, "w").write(s)
# le pagine d'errore dicono che cosa fare quando manca il PC, che cerca i video di YouTube e a Wi-Fi spento da' Internet
def agg(p, rs):                                 # come ed(), ma si puo' rifare
    p = os.path.join(T, p); s = v = open(p, encoding="utf-8").read()
    for a, b in rs:
        assert (a in s) != (b in s) or b in s, (p, a); s = s if b in s else s.replace(a, b)
    if s != v: open(p, "w", encoding="utf-8").write(s)
Q = "netsurf/content/fetchers/about/query"
agg(Q + ".c", [('#include "utils/messages.h"\n', '#include "utils/messages.h"\n#include "utils/nsoption.h"\n#include <stdio.h>\n#include <stdlib.h>\n#include <string.h>\n'),
 ('/* exported interface documented in about/query.h */\nnserror\nget_query_description(', """/* ipad: il servizio di YouTube sul PC (servizi/tubo.py) */
static bool ipad_tube(struct nsurl *url)
{
	return strncmp(nsurl_access(url), "http://192.168.7.1:3129", 23) == 0;
}

/* ipad: il titolo della pagina d'errore */
const char *ipad_query_title(struct nsurl *url, const char *key)
{
	return ipad_tube(url) ? "YouTube ha bisogno del PC" : nsoption_bool(http_proxy) ? "Internet non risponde" : messages_get(key);
}

/* ipad: che cosa fare; NULL se il PC non c'entra */
static char *ipad_description(struct nsurl *url, const char *host)
{
	char b[600];

	if (ipad_tube(url))
		snprintf(b, sizeof b, "La ricerca e i video li prepara il PC, che adesso non risponde. Collega il cavo e, sul PC, avvia "
			 "<b>servizi.sh</b> nella cartella di Linux per iPad; poi tocca Ricarica.");
	else if (nsoption_bool(http_proxy))
		snprintf(b, sizeof b, "Non riesco ad arrivare a %s. Il Wi-Fi è spento, quindi Internet passa dal PC: accendi il Wi-Fi "
			 "dall'app Rete, oppure collega il cavo e, sul PC, avvia <b>servizi.sh</b> nella cartella di Linux per iPad.", host);
	else
		return NULL;
	return strdup(b);
}

/* ipad: il perche' dell'errore. curl lo dice in inglese; se si e' gia' detto che cosa fare non serve */
const char *ipad_query_reason(struct nsurl *url, const char *reason)
{
	static const char *const t[][2] = {
		{"resolve", "Questo indirizzo non esiste, oppure in questo momento manca Internet."},
		{"connect to server", "Il sito non risponde."}, {"imeout", "Il sito ci mette troppo a rispondere."}, {"timed out", "Il sito ci mette troppo a rispondere."},
		{"certificate", "Il sito non riesce a dimostrare chi è."}, {"SSL", "Il collegamento protetto non riesce."}, {"TLS", "Il collegamento protetto non riesce."},
		{"empty", "Il sito ha risposto con una pagina vuota."}, {"receiving", "Il collegamento è caduto."}, {"sending", "Il collegamento è caduto."}, {"nsupported protocol", "Questo tipo di indirizzo qui non si apre."}};
	unsigned i;

	if (ipad_tube(url) || nsoption_bool(http_proxy))
		return "";
	for (i = 0; i < sizeof t / sizeof t[0]; i++)
		if (strstr(reason, t[i][0]))
			return t[i][1];
	return reason;
}

/* exported interface documented in about/query.h */
nserror
get_query_description("""),
 ("\t/* obtain the description with the url substituted */\n\tstr = messages_get_buff(key, url_s);\n", "\t/* obtain the description with the url substituted */\n\tstr = ipad_description(url, url_s);\n\tif (str == NULL)\n\t\tstr = messages_get_buff(key, url_s);\n")])
agg(Q + ".h", [("nserror get_query_description(", "const char *ipad_query_title(struct nsurl *url, const char *key);\nconst char *ipad_query_reason(struct nsurl *url, const char *reason);\n\nnserror get_query_description(")])
for n, k in (("_timeout.c", "TimeoutTitle"), ("_fetcherror.c", "FetchErrorTitle")): agg(Q + n, [(f'\ttitle = messages_get("{k}");\n', f'\ttitle = ipad_query_title(siteurl, "{k}");\n\treason = ipad_query_reason(siteurl, reason);\n')])
# il PC o risponde subito o non c'e': non lo si aspetta mezzo minuto
a = "\tSETOPT(CURLOPT_URL, nsurl_access(f->url));\n"; agg("netsurf/content/fetchers/curl.c", [(a, a + "\tSETOPT(CURLOPT_CONNECTTIMEOUT, strncmp(nsurl_access(f->url), \"http://192.168.7.1:\", 19) == 0 ? 5L :	/* ipad */\n\t       (long)nsoption_uint(curl_fetch_timeout));\n")])
# due immagini fatte apposta per fare danni: un BMP con misure enormi, che con 32 bit fanno un numero piccolo, scriveva fuori dalla sua memoria; un SVG
# puo' chiedere di mettere dentro di se' un file dell'iPad, e qui non se ne legge nessuno
a = "        /* create our bitmap */\n"
agg("libnsbmp/src/libnsbmp.c", [(a, "        if ((uint64_t)bmp->width * bmp->height > (16u << 20)) {        /* ipad */\n                free(bmp->colour_table);\n                bmp->colour_table = NULL;\n                return BMP_DATA_ERROR;\n        }\n\n" + a)])
agg("libdom/bindings/xml/expat_xmlparser.c", [('\tfh = fopen(system_id, "r");\n', "\tfh = NULL;	/* ipad */\n")])
def google():                                   # "nsfb --google": vedi google.h
    agg(FB + "gui.c", [('#include "framebuffer/negozio.h"\n', '#include "framebuffer/negozio.h"\n#include "framebuffer/google.h"\n'),
     ("                return negozio_main(argc - 2, argv + 2);\n", "                return negozio_main(argc - 2, argv + 2);\n        if (argc == 4 && strcmp(argv[1], \"--google\") == 0)\n                return google_main(argv[2], argv[3]);\n")])
if MODIFICATO: google(); sys.exit()
ed("netsurf/content/handlers/html/redraw.c", [("pstyle_fill_hback.fill_colour = fstyle->foreground;", "pstyle_fill_hback.fill_colour = 0xffd0b0;	/* ipad: azzurro, come nelle Note */"),
 ("fstyle_hback.foreground = colour_to_bw_furthest(\n\t\t\t\tpstyle_fill_hback.fill_colour);", "fstyle_hback.foreground = 0x202020;")])
ed("netsurf/desktop/browser_window.c", [("\t\t    bw->history != NULL &&\n\t\t    bw->history->current != NULL) {\n\t\t\tbrowser_window_history_update(bw, bw->current_content);\n\t\t}\n\t\treturn true;",
  "\t\t    bw->history != NULL &&\n\t\t    bw->history->current != NULL &&\n\t\t    nsurl_compare(bw->history->current->page.url,	/* ipad: mentre arriva pagina#punto la voce e' ancora quella di prima */\n\t\t\t\t  hlcache_handle_get_url(bw->current_content), NSURL_COMPLETE)) {\n\t\t\tbrowser_window_history_update(bw, bw->current_content);\n\t\t}\n\t\treturn true;")])
ed("libnsfb/src/surface/Makefile", [(":= surface.c ram.c", ":= surface.c ram.c ipad.c")])
ed(FB + "gui.c", [
 ('#include "framebuffer/local_history.h"\n', '#include "framebuffer/local_history.h"\n#include "framebuffer/rete.h"\n#include "framebuffer/ipad_gui.h"\n#include "framebuffer/testo.h"\n#include "framebuffer/app.h"\n#include "framebuffer/negozio.h"\n'),
 ("        ret = netsurf_register(&framebuffer_table);\n", "        if (argc > 3 && strcmp(argv[1], \"--app\") == 0)\n                return app_main(argv[2], argc - 3, argv + 3);\n        ipad_wait_net();\n        if (argc == 5 && strcmp(argv[1], \"--testo\") == 0)\n                return testo_main(argv[2], argv[3], argv[4]);\n        if (argc > 3 && strcmp(argv[1], \"--negozio\") == 0)\n                return negozio_main(argc - 2, argv + 2);\n\n        ret = netsurf_register(&framebuffer_table);\n"),
 ("static void framebuffer_run(void)\n{\n", "static void ipad_run(void);\nstatic void framebuffer_run(void)\n{\n\tif (ipad) { ipad_run(); return; }\n"),
 ("\tgw->window = fbtk_create_window(fbtk, 0, 0, 0, 0, 0);\n\n\tstatusbar", "\tgw->window = fbtk_create_window(fbtk, 0, 0, 0, 0, 0);\n\tif (ipad) {\n\t\tcreate_browser_widget(gw, 0, 0);\n\t\treturn;\n\t}\n\n\tstatusbar"),
 ("static struct gui_window *\ngui_window_create(", "#include \"framebuffer/schede.h\"\n\nstatic struct gui_window *\ngui_window_create("),
 ("\tfbtk_set_mapping(gw->window, true);\n", "\tif (!ipad || tab_add(gw))\n\t\tfbtk_set_mapping(gw->window, true);\n"),
 ("\tgui_window_remove_from_window_list(gw);\n\n\tfbtk_destroy_widget", "\ttab_del(gw);\n\tgui_window_remove_from_window_list(gw);\n\n\tfbtk_destroy_widget"),
 ("\t*sx = bwidget->scrollx;\n\t*sy = bwidget->scrolly;\n", "\t*sx = bwidget->scrollx + bwidget->panx;	/* anche se non si e' ancora spostata: senno' pagina#punto resta in cima */\n\t*sy = bwidget->scrolly + bwidget->pany;\n"),
 ("\t/* set new pos */\n", "\tif (ipad && tab_find(g) != tab_on)\n\t\treturn;\n\n\t/* set new pos */\n"),
 ("\t\tframebuffer_run();\n\n\t\tbrowser_window_destroy(bw);\n", "\t\tframebuffer_run();\n\n\t\tif (ipad)\n\t\t\ttab_end();\n\t\telse\n\t\t\tbrowser_window_destroy(bw);\n"),
 ("\tfbtk_set_text(g->url, nsurl_access(url));\n", "\tfbtk_set_text(g->url, nsurl_access(url));\n\ttab_url(g, nsurl_access(url));\n"),
 ("static void\nthrobber_advance(void *pw)\n", "static void\ngui_window_set_title(struct gui_window *g, const char *title)\n{\n\ttab_title(g, title);\n}\n\n#include \"framebuffer/ipad_run.h\"\n\nstatic void\nthrobber_advance(void *pw)\n"),
 ("\tg->throbber_index = 0;\n\tframebuffer_schedule(100, throbber_advance, g);\n}", "\tif (ipad) { tab_load(g, true); return; }\n\tg->throbber_index = 0;\n\tframebuffer_schedule(100, throbber_advance, g);\n}"),
 ("\tgw->throbber_index = -1;\n", "\tif (ipad) { tab_load(gw, false); return; }\n\tgw->throbber_index = -1;\n"),
 ("\t.set_url = gui_window_set_url,\n", "\t.set_title = gui_window_set_title,\n\t.set_url = gui_window_set_url,\n"),
 ('NSLOG(netsurf, INFO, "%s %s", warning, detail);\n', 'NSLOG(netsurf, INFO, "%s %s", warning, detail);\n\tipad_send("E", detail && *detail ? detail : warning);\n'),
 ("\t\t.layout = framebuffer_layout_table,\n", "\t\t.layout = framebuffer_layout_table,\n\t\t.download = &ipad_download_table,\n"),
 ("\tnsfb = framebuffer_initialise(fename,", "\tipad = strcmp(fename, \"ipad\") == 0;\n\tnsfb = framebuffer_initialise(fename,"),
])
google()
