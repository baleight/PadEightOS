/* testo.h - da una pagina web, o da un altro testo pieno di marcatori, a un testo pulito che i caratteri di ipadui sanno scrivere.
 * "nsfb --testo PROXY INDIRIZZO USCITA" e' il bottone "Leggi" di Internet: il titolo e i capoversi di un articolo. La prima riga e'
 * "OK" o "ERR motivo"; le righe "## " sono sottotitoli. PROXY "-" = diretti. Fuori va solo l'indirizzo chiesto, con un nome di
 * programma generico. Lo includono anche le app (Notizie, Wiki, Libri, Musica, Posta: ../app/ID/motore.c). GPL v2. */
#include "rete.h"
#include <ctype.h>
#include <strings.h>
#include <time.h>

#define TX_MAX (4 << 20)
static char *tx_in;
static size_t tx_n;

static size_t tx_stop; /* se non e' 0, dopo tanti byte si smette di scaricare */

static size_t tx_data(char *p, size_t s, size_t n, void *u)
{
	size_t k = s * n;
	(void)u;
	if (tx_stop && tx_n >= tx_stop)
		return 0;
	if (k > TX_MAX - tx_n)
		k = TX_MAX - tx_n; /* il resto non serve */
	memcpy(tx_in + tx_n, p, k);
	tx_n += k;
	tx_in[tx_n] = 0;
	return s * n;
}

static int tx_get(CURL *c, const char *url)
{
	long code = 0;
	tx_n = 0;
	tx_in[0] = 0;
	curl_easy_setopt(c, CURLOPT_URL, url);
	if (curl_easy_perform(c) != CURLE_OK && !(tx_stop && tx_n >= tx_stop))
		return -1;
	curl_easy_getinfo(c, CURLINFO_RESPONSE_CODE, &code);
	return code == 200 ? 0 : -1;
}

/* ------------------------------------------------------------ testo pulito */
static char *tx_o; /* dove si scrive */
static size_t tx_ol, tx_om;
static int tx_sp; /* c'e' uno spazio in sospeso */
static int tx_br; /* negli articoli <br> va a capo */
static int tx_lib; /* i caratteri dei libri hanno anche virgolette curve, lineette ed euro */

static void tx_raw(const char *s)
{
	size_t l = strlen(s);
	if (tx_sp && tx_ol && tx_o[tx_ol - 1] != '\n' && tx_o[tx_ol - 1] != '\t' && tx_ol < tx_om - 1)
		tx_o[tx_ol++] = ' ';
	tx_sp = 0;
	if (tx_ol + l < tx_om - 1) {
		memcpy(tx_o + tx_ol, s, l);
		tx_ol += l;
	}
	tx_o[tx_ol] = 0;
}

/* un carattere, ridotto a quelli che i caratteri di ipadui sanno disegnare */
static void tx_cp(unsigned cp)
{
	static const char *const ext = "AaAaAaCcCcCcCcDdDdEeEeEeEeEeGgGgGgGgHhHhIiIiIiIiIiIiJjKkkLlLlLlLlLlNnNnNnnNnOoOoOo"; /* da U+0100 */
	char o[8];

	if (cp == ' ' || cp == '\t' || cp == '\n' || cp == '\r' || cp == 0xa0 || cp == 0x2009 || cp == 0x200a || cp == 0x202f || cp == 0x2003 || cp == 0x2002) {
		tx_sp = 1;
		return;
	}
	if (cp < 32 || (cp >= 0x7f && cp < 0xa0) || cp == 0xad || (cp >= 0x200b && cp <= 0x200f) || cp == 0xfeff)
		return;
	if (tx_lib && (cp == 0x2013 || cp == 0x2014 || cp == 0x2018 || cp == 0x2019 || cp == 0x201c || cp == 0x201d || cp == 0x201e || cp == 0x20ac || cp == 0x152 || cp == 0x153)) {
		if (cp < 0x800) {
			o[0] = 0xc0 | cp >> 6;
			o[1] = 0x80 | (cp & 63);
			o[2] = 0;
		} else {
			o[0] = 0xe0 | cp >> 12;
			o[1] = 0x80 | (cp >> 6 & 63);
			o[2] = 0x80 | (cp & 63);
			o[3] = 0;
		}
		tx_raw(o);
		return;
	}
	if (cp == 0x2018 || cp == 0x2019 || cp == 0x201a || cp == 0x02bc || cp == 0x2032)
		cp = '\'';
	else if (cp == 0x201c || cp == 0x201d || cp == 0x201e || cp == 0x2033)
		cp = '"';
	else if (cp >= 0x2010 && cp <= 0x2015)
		cp = '-';
	else if (cp == 0x2212)
		cp = '-';
	else if (cp == 0x2026) {
		tx_raw("\xe2\x80\xa6");
		return;
	} else if (cp == 0x20ac) {
		tx_raw("EUR");
		return;
	} else if (cp == 0x2022 || cp == 0x2023 || cp == 0x25cf) {
		tx_raw("\xe2\x80\xa2");
		return;
	} else if (cp == 0x152) {
		tx_raw("OE");
		return;
	} else if (cp == 0x153) {
		tx_raw("oe");
		return;
	} else if (cp >= 0x100 && cp < 0x100 + 84) {
		o[0] = ext[cp - 0x100];
		o[1] = 0;
		tx_raw(o);
		return;
	} else if (cp >= 0x154 && cp < 0x180) {
		static const char *const e2 = "RrRrRrSsSsSsSsTtTtTtUuUuUuUuUuUuWwYyYZzZzZzs";
		o[0] = e2[cp - 0x154];
		o[1] = 0;
		tx_raw(o);
		return;
	} else if (cp == 0x218 || cp == 0x219) {
		tx_raw(cp & 1 ? "s" : "S");
		return;
	} else if (cp == 0x21a || cp == 0x21b) {
		tx_raw(cp & 1 ? "t" : "T");
		return;
	}
	if (cp < 127) {
		o[0] = cp;
		o[1] = 0;
	} else if (cp < 256) {
		o[0] = 0xc0 | cp >> 6;
		o[1] = 0x80 | (cp & 63);
		o[2] = 0;
	} else
		return; /* altri alfabeti, simboli, faccine: si tralasciano */
	tx_raw(o);
}

static unsigned tx_utf8(const unsigned char **s, const unsigned char *end, int latin1)
{
	const unsigned char *p = *s;
	unsigned c = *p++;

	if (c >= 0x80 && latin1) {
		static const unsigned short w[32] = {0x20ac, 0, 0x201a, 0, 0x201e, 0x2026, 0, 0, 0, 0, 0x160, 0x2039, 0x152, 0, 0x17d, 0,
			0, 0x2018, 0x2019, 0x201c, 0x201d, 0x2022, 0x2013, 0x2014, 0, 0, 0x161, 0x203a, 0x153, 0, 0x17e, 0x178};
		if (c < 0xa0)
			c = w[c - 0x80];
	} else if (c >= 0xf0 && end - p >= 3) {
		c = (c & 7) << 18 | (p[0] & 63) << 12 | (p[1] & 63) << 6 | (p[2] & 63);
		p += 3;
	} else if (c >= 0xe0 && end - p >= 2) {
		c = (c & 15) << 12 | (p[0] & 63) << 6 | (p[1] & 63);
		p += 2;
	} else if (c >= 0xc0 && end - p >= 1) {
		c = (c & 31) << 6 | (p[0] & 63);
		p += 1;
	}
	*s = p;
	return c;
}

static const struct { const char *n; unsigned cp; } tx_ent[] = {
	{"amp", '&'}, {"lt", '<'}, {"gt", '>'}, {"quot", '"'}, {"apos", '\''}, {"nbsp", 0xa0}, {"agrave", 0xe0}, {"egrave", 0xe8},
	{"eacute", 0xe9}, {"igrave", 0xec}, {"ograve", 0xf2}, {"ugrave", 0xf9}, {"Agrave", 0xc0}, {"Egrave", 0xc8}, {"Eacute", 0xc9},
	{"aacute", 0xe1}, {"iacute", 0xed}, {"oacute", 0xf3}, {"uacute", 0xfa}, {"acirc", 0xe2}, {"ecirc", 0xea}, {"icirc", 0xee},
	{"ocirc", 0xf4}, {"ucirc", 0xfb}, {"auml", 0xe4}, {"euml", 0xeb}, {"iuml", 0xef}, {"ouml", 0xf6}, {"uuml", 0xfc},
	{"ccedil", 0xe7}, {"ntilde", 0xf1}, {"szlig", 0xdf}, {"rsquo", 0x2019}, {"lsquo", 0x2018}, {"ldquo", 0x201c},
	{"rdquo", 0x201d}, {"bdquo", 0x201e}, {"sbquo", 0x201a}, {"laquo", 0xab}, {"raquo", 0xbb}, {"hellip", 0x2026},
	{"ndash", 0x2013}, {"mdash", 0x2014}, {"deg", 0xb0}, {"euro", 0x20ac}, {"middot", 0xb7}, {"bull", 0x2022},
	{"times", 0xd7}, {"frac12", 0xbd}, {"sup2", 0xb2}, {"sup3", 0xb3}, {"copy", 0xa9}, {"reg", 0xae}, {"trade", 0x2122},
};

static void tx_nl(void);

/* Aggiunge il testo fra s ed end: via i marcatori e i CDATA, le entita' diventano caratteri, gli spazi si compattano. */
static void tx_text(const char *s, const char *end, int latin1)
{
	const unsigned char *p = (const unsigned char *)s, *e = (const unsigned char *)end;

	while (p < e) {
		if (*p == '<') {
			if (e - p > 9 && !memcmp(p, "<![CDATA[", 9)) {
				p += 9;
				continue;
			}
			if (e - p > 1 && (isalpha(p[1]) || p[1] == '/' || p[1] == '!')) {
				if (tx_br && e - p > 3 && !strncasecmp((const char *)p, "<br", 3) && tx_ol && tx_o[tx_ol - 1] != '\n')
					tx_nl();
				else if (e - p > 3 && (!strncasecmp((const char *)p, "<br", 3) || !strncasecmp((const char *)p, "</p", 3) || !strncasecmp((const char *)p, "<p", 2) || !strncasecmp((const char *)p, "</li", 4)))
					tx_sp = 1;
				while (p < e && *p != '>')
					p++;
				if (p < e)
					p++;
				continue;
			}
		}
		if (*p == ']' && e - p >= 3 && !memcmp(p, "]]>", 3)) {
			p += 3;
			continue;
		}
		if (*p == '&') {
			const unsigned char *q = p + 1;
			unsigned cp = 0;
			int l = 0;
			while (q + l < e && l < 10 && q[l] != ';' && (isalnum(q[l]) || q[l] == '#'))
				l++;
			if (q + l < e && q[l] == ';' && l) {
				if (q[0] == '#')
					cp = q[1] == 'x' || q[1] == 'X' ? strtoul((const char *)q + 2, NULL, 16) : strtoul((const char *)q + 1, NULL, 10);
				else {
					size_t i;
					for (i = 0; i < sizeof tx_ent / sizeof tx_ent[0]; i++)
						if (strlen(tx_ent[i].n) == (size_t)l && !memcmp(tx_ent[i].n, q, l)) {
							cp = tx_ent[i].cp;
							break;
						}
				}
				if (cp) {
					if (cp >= 0x80 && cp < 0xa0) {	/* &#146; e simili: e' Windows-1252 */
						unsigned char b = cp;
						const unsigned char *bp = &b;
						cp = tx_utf8(&bp, &b + 1, 1);
					}
					tx_cp(cp);
					p = q + l + 1;
					continue;
				}
			}
		}
		tx_cp(tx_utf8(&p, e, latin1));
	}
}

static void tx_nl(void)
{
	while (tx_ol && (tx_o[tx_ol - 1] == ' '))
		tx_ol--;
	if (tx_ol < tx_om - 1)
		tx_o[tx_ol++] = '\n';
	tx_o[tx_ol] = 0;
	tx_sp = 0;
}

static void tx_tab(void)
{
	if (tx_ol < tx_om - 1)
		tx_o[tx_ol++] = '\t';
	tx_o[tx_ol] = 0;
	tx_sp = 0;
}

/* Un elemento "<tag ...>contenuto</tag>" a partire da p, entro e: torna l'inizio del contenuto e mette in *fine quello
 * che segue l'ultimo carattere. */
static const char *tx_tag(const char *p, const char *e, const char *tag, const char **fine)
{
	size_t l = strlen(tag);
	const char *a, *b;

	for (a = p; a && a < e; a++) {
		a = memchr(a, '<', e - a);
		if (!a)
			return NULL;
		if (e - a > (long)l + 1 && !strncasecmp(a + 1, tag, l) && (a[l + 1] == '>' || a[l + 1] == ' ' || a[l + 1] == '/' || a[l + 1] == '\n'))
			break;
	}
	if (!a || a >= e)
		return NULL;
	b = memchr(a, '>', e - a);
	if (!b)
		return NULL;
	if (b[-1] == '/') {	/* <link href="..." /> */
		*fine = b + 1;
		return a;
	}
	b++;
	for (a = b; a < e; a++) {
		a = memchr(a, '<', e - a);
		if (!a)
			break;
		if (e - a > (long)l + 2 && a[1] == '/' && !strncasecmp(a + 2, tag, l)) {
			*fine = a;
			return b;
		}
	}
	*fine = b;
	return b;
}

/* Come tx_text, ma per l'HTML scritto con le entita' ("&lt;p&gt;"): prima si decodificano i marcatori. */
static void tx_html(const char *s, const char *end, int latin1)
{
	static char t[32768];
	static const struct { const char *a; char c; } m[] = {{"&lt;", '<'}, {"&gt;", '>'}, {"&quot;", '"'}, {"&#39;", '\''}, {"&amp;", '&'}};
	const char *p = s;
	size_t l = 0, i;

	while (p + 4 <= end && memcmp(p, "&lt;", 4))
		p++;
	if (p + 4 > end) {
		tx_text(s, end, latin1);
		return;
	}
	for (p = s; p < end && l < sizeof t - 1;) {
		for (i = 0; i < sizeof m / sizeof m[0]; i++) {
			size_t k = strlen(m[i].a);
			if ((size_t)(end - p) >= k && !memcmp(p, m[i].a, k))
				break;
		}
		if (i < sizeof m / sizeof m[0]) {
			t[l++] = m[i].c;
			p += strlen(m[i].a);
		} else
			t[l++] = *p++;
	}
	tx_text(t, t + l, latin1);
}

/* ------------------------------------------------------------ notiziari (RSS e Atom) */
static int tx_dst(time_t t) /* ora legale europea: dall'ultima domenica di marzo a quella di ottobre, all'una UTC */
{
	struct tm g;
	int y, m, d, last;
	gmtime_r(&t, &g);
	y = g.tm_year + 1900;
	m = g.tm_mon + 1;
	d = g.tm_mday;
	if (m < 3 || m > 10)
		return 0;
	if (m > 3 && m < 10)
		return 1;
	/* ultima domenica: 31 meno il giorno della settimana del 31 */
	{
		static const int off[] = {0, 3, 2, 5, 0, 3, 5, 1, 4, 6, 2, 4};
		int yy = m < 3 ? y - 1 : y;
		int w31 = (yy + yy / 4 - yy / 100 + yy / 400 + off[m - 1] + 31) % 7;
		last = 31 - w31;
	}
	if (m == 3)
		return d > last || (d == last && g.tm_hour >= 1);
	return d < last || (d == last && g.tm_hour < 1);
}

static int tx_year; /* con l'anno al posto dell'ora */
/* "Fri, 25 Dec 2026 23:45:03 +0100" o "2026-12-25T23:45:03+01:00" -> "25/12 23:45" (ora italiana) */
static void tx_when(const char *s, const char *e, char *o, size_t n)
{
	static const char *const mm[2] = {"janfebmaraprmayjunjulaugsepoctnovdec", "genfebmaraprmaggiulugagosetottnovdic"};
	char b[64];
	size_t l = e - s < 63 ? e - s : 63;
	int y = 0, mo = 0, d = 0, h = 0, mi = 0, se = 0, tz = 0, k = 0;
	char mon[4] = "", zone[8] = "";
	const char *p;

	o[0] = 0;
	memcpy(b, s, l);
	b[l] = 0;
	p = strstr(b, "CDATA[") ? strstr(b, "CDATA[") + 6 : b;
	while (*p == ' ' || *p == '\n')
		p++;
	if (isdigit((unsigned char)p[0]) && p[4] == '-') {	/* ISO */
		if (sscanf(p, "%d-%d-%dT%d:%d:%d%n", &y, &mo, &d, &h, &mi, &se, &k) < 5)
			return;
		if (k) {
			const char *z = p + k;
			while (*z == '.' || isdigit((unsigned char)*z))
				z++;
			snprintf(zone, sizeof zone, "%s", z);
		}
	} else {
		const char *c = strchr(p, ',');
		p = c ? c + 1 : p;
		if (sscanf(p, " %d %3s %d %d:%d:%d %7s", &d, mon, &y, &h, &mi, &se, zone) < 5)
			return;
		{
			int i, j;
			for (i = 0; i < 3; i++)
				mon[i] = tolower((unsigned char)mon[i]);
			for (mo = 0, i = 0; i < 2 && !mo; i++)
				for (j = 0; j < 12; j++)
					if (!strncmp(mm[i] + 3 * j, mon, 3))
						mo = j + 1;
			if (!mo)
				return;
		}
		if (y < 100)
			y += 2000;
	}
	if (zone[0] == '+' || zone[0] == '-') {
		int zh = (zone[1] - '0') * 10 + (zone[2] - '0'), zm = zone[3] == ':' ? atoi(zone + 4) : atoi(zone + 3);
		tz = (zone[0] == '-' ? -1 : 1) * (zh * 3600 + zm * 60);
	}
	{
		struct tm t = {0};
		time_t u;
		t.tm_year = y - 1900;
		t.tm_mon = mo - 1;
		t.tm_mday = d;
		t.tm_hour = h;
		t.tm_min = mi;
		t.tm_sec = se;
		u = timegm(&t) - tz;
		u += tx_dst(u) ? 7200 : 3600;
		gmtime_r(&u, &t);
		if (tx_year)
			snprintf(o, n, "%02d/%02d/%d", t.tm_mday, t.tm_mon + 1, t.tm_year + 1900);
		else
			snprintf(o, n, "%02d/%02d %02d:%02d", t.tm_mday, t.tm_mon + 1, t.tm_hour, t.tm_min);
	}
}

static int tx_latin1(void) /* la codifica dichiarata */
{
	const char *p = strstr(tx_in, "encoding=\"");
	if (p && p - tx_in < 200)
		return !strncasecmp(p + 10, "iso-8859", 8) || !strncasecmp(p + 10, "windows-125", 11);
	p = strstr(tx_in, "charset=");
	if (p) {
		p += 8;
		if (*p == '"' || *p == '\'')
			p++;
		return !strncasecmp(p, "iso-8859", 8) || !strncasecmp(p, "windows-125", 11);
	}
	return 0;
}

static void tx_flush(const char *s, size_t l, int markup)
{
	const unsigned char *p = (const unsigned char *)s, *e = p + l;
	if (markup)
		tx_text(s, s + l, 0);
	else
		while (p < e)
			tx_cp(tx_utf8(&p, e, 0));
}

/* Una stringa JSON che comincia dalle virgolette in p, ripulita in coda all'uscita. markup: contiene marcatori HTML.
 * Con keep_nl ogni "\n" chiude un capoverso. */
static void tx_json(const char *p, int keep_nl, int markup)
{
	static char chunk[4096];
	size_t l = 0;

	if (*p != '"')
		return;
	for (p++; *p && *p != '"'; p++) {
		unsigned cp;
		if (l > sizeof chunk - 512 && *p == ' ') { /* si svuota fra due parole */
			tx_flush(chunk, l, markup);
			l = 0;
		} else if (l >= sizeof chunk - 8 && (*p & 0xc0) != 0x80) {
			tx_flush(chunk, l, markup);
			l = 0;
		}
		if (l >= sizeof chunk - 1)
			l = 0;
		if (*p != '\\') {
			chunk[l++] = *p;
			continue;
		}
		p++;
		if (*p == 'n') {
			tx_flush(chunk, l, markup);
			l = 0;
			if (keep_nl) {
				if (tx_ol && tx_o[tx_ol - 1] != '\n')
					tx_nl();
			} else
				tx_sp = 1;
		} else if (*p == 't' || *p == 'r')
			chunk[l++] = ' ';
		else if (*p == 'u' && p[1] && p[2] && p[3] && p[4]) {
			char h[5] = {0};
			memcpy(h, p + 1, 4);
			cp = strtoul(h, NULL, 16);
			p += 4;
			if (cp >= 0xd800 && cp < 0xdc00 && p[1] == '\\' && p[2] == 'u' && p[3] && p[4] && p[5] && p[6]) {
				memcpy(h, p + 3, 4);
				cp = 0x10000 + ((cp - 0xd800) << 10) + (strtoul(h, NULL, 16) - 0xdc00);
				p += 6;
			}
			tx_flush(chunk, l, markup);
			l = 0;
			tx_cp(cp);
		} else if (*p)
			chunk[l++] = *p;
		else
			break;
	}
	tx_flush(chunk, l, markup);
}

/* ------------------------------------------------------------ articoli */
/* cancella (con spazi) gli elementi che non sono testo dell'articolo */
static void tx_drop(const char *tag)
{
	char *p = tx_in, *end = tx_in + tx_n, open[24], close[24];
	size_t lo, lc;

	snprintf(open, sizeof open, "<%s", tag);
	snprintf(close, sizeof close, "</%s", tag);
	lo = strlen(open);
	lc = strlen(close);
	while (p < end && (p = memchr(p, '<', end - p)) != NULL) {
		char *q;
		int depth = 1;
		if (end - p <= (long)lo || strncasecmp(p, open, lo) || !(p[lo] == '>' || p[lo] == ' ' || p[lo] == '\n' || p[lo] == '\t' || p[lo] == '/')) {
			p++;
			continue;
		}
		q = p + lo;
		while (q < end && depth) {
			q = memchr(q, '<', end - q);
			if (!q) {
				q = end;
				break;
			}
			if (end - q > (long)lc && !strncasecmp(q, close, lc) && (q[lc] == '>' || q[lc] == ' ' || q[lc] == '\n'))
				depth--;
			else if (strcmp(tag, "script") && strcmp(tag, "style") && end - q > (long)lo && !strncasecmp(q, open, lo) && (q[lo] == '>' || q[lo] == ' '))
				depth++;
			q++;
		}
		while (q < end && *q != '>')
			q++;
		if (q < end)
			q++;
		memset(p, ' ', q - p);
		p = q;
	}
}

static void tx_comments(void)
{
	char *p = tx_in, *q;
	while ((p = strstr(p, "<!--")) != NULL) {
		q = strstr(p + 4, "-->");
		q = q ? q + 3 : tx_in + tx_n;
		memset(p, ' ', q - p);
		p = q;
	}
}

/* i numerini delle note, come [1] in Wikipedia: al loro posto un elemento vuoto, che non lascia spazi nel testo */
static void tx_refs(void)
{
	char *p = tx_in, *a, *q;
	while ((p = strstr(p, "<sup")) != NULL) {
		a = strchr(p, '>');
		q = a ? strstr(a, "</sup>") : NULL;
		if (!q)
			break;
		if (memmem(p, a - p, "reference", 9)) {
			memset(p + 2, ' ', q + 5 - (p + 2));
			p[1] = 'i';
			p = q;
		} else
			p = a;
	}
}

/* lunghezza del testo dei <p> fra a e b */
static size_t tx_weight(const char *a, const char *b);

/* Il contenitore col testo dell'articolo, riconosciuto dal nome della classe: torna il suo peso. */
static size_t tx_named(const char **best, const char **best_end)
{
	static const char *const cls[] = {"article-body", "articleBody", "news-txt", "entry-content", "article__body", "story-body", "article-content", "post-content", "article_body", "body-content", "content-text", "c-article-body"};
	size_t bw = 0;
	const char *p = tx_in, *end = tx_in + tx_n;
	int i;

	for (i = 0; i < (int)(sizeof cls / sizeof cls[0]); i++) {
		for (p = tx_in; (p = strstr(p, cls[i])) != NULL; p++) {
			const char *lt = p, *a, *fine;
			char tag[12] = {0};
			int n = 0, depth = 1;
			while (lt > tx_in && *lt != '<' && *lt != '>')
				lt--;
			if (*lt != '<' || !strstr(lt, "class=") || strstr(lt, "class=") > p)
				continue; /* non e' dentro l'attributo class di un elemento */
			while (n < 10 && isalpha((unsigned char)lt[1 + n])) {
				tag[n] = lt[1 + n];
				n++;
			}
			if (!n || !strcmp(tag, "p"))
				continue;
			a = strchr(p, '>');
			if (!a)
				continue;
			a++;
			for (fine = a; fine < end && depth; fine++) {
				if (*fine != '<')
					continue;
				if (fine[1] == '/' && !strncasecmp(fine + 2, tag, n) && !isalnum((unsigned char)fine[2 + n]))
					depth--;
				else if (!strncasecmp(fine + 1, tag, n) && !isalnum((unsigned char)fine[1 + n]))
					depth++;
			}
			{
				size_t w = tx_weight(a, fine);
				if (w > bw) {
					bw = w;
					*best = a;
					*best_end = fine;
				}
			}
		}
	}
	return bw;
}

static size_t tx_weight(const char *a, const char *b)
{
	size_t w = 0;
	const char *c, *fine;
	while ((c = tx_tag(a, b, "p", &fine)) != NULL) {
		w += fine - c;
		a = fine;
	}
	return w;
}

static int tx_art(FILE *f)
{
	static const char *const drop[] = {"script", "style", "noscript", "template", "svg", "iframe", "nav", "footer", "aside", "form", "figure", "button", "select"};
	static char out[262144], title[400];
	const char *end = tx_in + tx_n, *a, *fine, *best = NULL, *best_end = NULL, *p;
	int latin = tx_latin1(), i;
	size_t bw = 0, body_len;
	char *ld = NULL, *m;

	/* il titolo */
	tx_o = title;
	tx_om = sizeof title;
	tx_ol = 0;
	tx_sp = 0;
	title[0] = 0;
	m = strstr(tx_in, "property=\"og:title\"");
	if (m) {
		char *lt = m;
		while (lt > tx_in && *lt != '<')
			lt--;
		m = strstr(lt, "content=\"");
		if (m) {
			char *q = strchr(m + 9, '"');
			if (q)
				tx_text(m + 9, q, latin);
		}
	}
	if (!tx_ol && (a = tx_tag(tx_in, end, "title", &fine)) != NULL)
		tx_text(a, fine, latin);

	/* il testo intero nei dati per i motori di ricerca, se c'e' */
	m = strstr(tx_in, "\"articleBody\"");
	if (m) {
		m += 13;
		while (*m == ' ' || *m == ':' || *m == '\n')
			m++;
		if (*m == '"')
			ld = m;
	}
	{
		size_t n = 0;
		char *copy = NULL;
		if (ld) {
			char *q = ld + 1;
			while (*q && !(*q == '"' && q[-1] != '\\'))
				q++;
			n = q - ld + 1;
			copy = malloc(n + 1);
			if (copy) {
				memcpy(copy, ld, n);
				copy[n] = 0;
			}
			ld = copy;
		}
	}
	tx_comments();
	tx_refs();
	for (i = 0; i < (int)(sizeof drop / sizeof drop[0]); i++)
		tx_drop(drop[i]);
	bw = tx_named(&best, &best_end); /* fra il contenitore riconosciuto e gli <article>, il piu' ricco */
	for (p = tx_in; (a = tx_tag(p, end, "article", &fine)) != NULL; p = fine) {
		size_t w = tx_weight(a, fine);
		if (w > bw) {
			bw = w;
			best = a;
			best_end = fine;
		}
	}
	if (bw < 300) {
		best = (a = tx_tag(tx_in, end, "body", &fine)) ? a : tx_in;
		best_end = a ? fine : end;
	}

	tx_o = out;
	tx_om = sizeof out;
	tx_ol = 0;
	tx_sp = 0;
	out[0] = 0;
	tx_br = 1;
	for (p = best; p < best_end; ) {
		const char *t = memchr(p, '<', best_end - p), *tag = NULL, *c;
		size_t at;
		if (!t)
			break;
		if (best_end - t > 3 && (t[1] == 'p' || t[1] == 'P') && (t[2] == '>' || t[2] == ' ' || t[2] == '\n'))
			tag = "p";
		else if (best_end - t > 3 && (t[1] == 'h' || t[1] == 'H') && (t[2] == '2' || t[2] == '3'))
			tag = t[2] == '2' ? "h2" : "h3";
		else if (best_end - t > 4 && !strncasecmp(t + 1, "li", 2) && (t[3] == '>' || t[3] == ' '))
			tag = "li";
		if (!tag || !(c = tx_tag(t, best_end, tag, &fine))) {
			p = t + 1;
			continue;
		}
		at = tx_ol;
		if (tag[0] == 'h')
			tx_raw("## ");
		else if (tag[0] == 'l')
			tx_raw("\xe2\x80\xa2 ");
		tx_sp = 0;
		tx_text(c, fine, latin);
		if (tag[0] == 'h') {	/* un titolo sta su una riga sola */
			size_t r, w = at + 2;
			for (r = w; r < tx_ol; r++) {
				char ch = tx_o[r] == '\n' ? ' ' : tx_o[r];
				if (ch != ' ' || tx_o[w - 1] != ' ')
					tx_o[w++] = ch;
			}
			if (w < tx_ol)
				tx_ol = w;
			tx_o[tx_ol] = 0;
		}
		{
			size_t len = tx_ol - at;
			int keep = tag[0] == 'h' ? len > 6 && len < 200 : tag[0] == 'l' ? len > 50 : len > 30 || (len > 1 && strchr(".!?:\"", tx_o[tx_ol - 1]));
			if (!keep) {
				tx_ol = at;
				tx_o[tx_ol] = 0;
				tx_sp = 0;
			} else
				tx_nl();
		}
		p = fine > t ? fine : t + 1;
	}
	tx_br = 0;
	body_len = tx_ol;
	if (ld) {	/* quello dei dati, se e' piu' lungo */
		static char full[262144];
		tx_o = full;
		tx_om = sizeof full;
		tx_ol = 0;
		tx_sp = 0;
		full[0] = 0;
		tx_json(ld, 1, 1);
		tx_nl();
		free(ld);
		if (tx_ol > body_len + 200) {
			fprintf(f, "OK\n%s\n%s", title, full);
			return 0;
		}
	}
	if (body_len < 2)
		return -1;
	fprintf(f, "OK\n%s\n%s", title, out);
	return 0;
}

/* la stringa JSON in p com'e' (solo gli escape), senza ritocchi: e' la chiave con cui richiedere la voce */
static void tx_key(const char *p)
{
	if (p == NULL || *p != '"')
		return;
	for (p++; *p && *p != '"'; p++) {
		char c[4] = {*p, 0};
		if (*p == '\\' && p[1] == 'u' && p[2] && p[3] && p[4] && p[5]) {
			char h[5] = {p[2], p[3], p[4], p[5], 0};
			unsigned cp = strtoul(h, NULL, 16);
			if (cp < 0x80)
				c[0] = cp;
			else if (cp < 0x800) {
				c[0] = 0xc0 | cp >> 6;
				c[1] = 0x80 | (cp & 63);
			} else {
				c[0] = 0xe0 | cp >> 12;
				c[1] = 0x80 | (cp >> 6 & 63);
				c[2] = 0x80 | (cp & 63);
			}
			p += 5;
		} else if (*p == '\\' && p[1])
			c[0] = *++p;
		if ((unsigned char)c[0] >= 32)
			tx_raw(c);
	}
}

/* ------------------------------------------------------------ dall'indirizzo al file */
static const char *tx_net = "Non riesco a collegarmi", *tx_why = "Risposta non capita"; /* che cosa dire se va male */

static CURL *tx_open(const char *proxy)
{
	CURL *c;

	tx_in = malloc(TX_MAX + 1);
	curl_global_init(CURL_GLOBAL_DEFAULT);
	c = curl_easy_init();
	if (c == NULL || tx_in == NULL)
		return NULL;
	curl_easy_setopt(c, CURLOPT_PROXY, strcmp(proxy, "-") ? proxy : "");
	curl_easy_setopt(c, CURLOPT_WRITEFUNCTION, tx_data);
	curl_easy_setopt(c, CURLOPT_USERAGENT, "Mozilla/5.0 (compatible; ipad1-linux-lettore/1.0)");
	curl_easy_setopt(c, CURLOPT_ACCEPT_ENCODING, "");
	curl_easy_setopt(c, CURLOPT_FOLLOWLOCATION, 1L);
	curl_easy_setopt(c, CURLOPT_MAXREDIRS, 6L);
	curl_easy_setopt(c, CURLOPT_CONNECTTIMEOUT, 10L);
	curl_easy_setopt(c, CURLOPT_TIMEOUT, 30L);
	curl_easy_setopt(c, CURLOPT_NOSIGNAL, 1L);
	if (getenv("METEO_CA")) /* solo per le prove dal PC */
		curl_easy_setopt(c, CURLOPT_CAINFO, getenv("METEO_CA"));
	return c;
}

/* scarica url e fa scrivere a fn quello che ne ricava; OUT compare solo quando e' completo */
static int tx_make(CURL *c, const char *url, const char *out, int (*fn)(FILE *))
{
	char tmp[600];
	FILE *f;
	int r;

	if (c == NULL)
		return mt_fail(out, "Errore interno");
	if (tx_get(c, url))
		return mt_fail(out, tx_net);
	snprintf(tmp, sizeof tmp, "%s~", out);
	f = fopen(tmp, "w");
	if (f == NULL)
		return 1;
	r = fn(f);
	fclose(f);
	if (r) {
		unlink(tmp);
		return mt_fail(out, tx_why);
	}
	return rename(tmp, out) ? 1 : 0;
}

static int testo_main(const char *proxy, const char *url, const char *out)
{
	CURL *c = tx_open(proxy);

	tx_why = "Questa pagina non si legge qui";
	return tx_make(c, url, out, tx_art);
}
