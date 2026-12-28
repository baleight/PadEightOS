/* google.h - "nsfb --google PROXY CARTELLA": quello che le app prendono dal tuo account Google, se in AppStorEight lo hai collegato (../desktop/google.h).
 * Il permesso arriva da stdin e resta in memoria. Si parla solo con Google, sempre cifrato, e solo per leggere. Da stdin, una riga per cosa:
 *   I cliente segreto gettone    il permesso (gettone: quello che ne fa avere altri, da un'ora)
 *   T                       un gettone che vale solo per la posta        t SECONDI GETTONE
 *   A dal al fuso 0|1       gli impegni fra due giorni, AAAA-MM-GG (1: senza i compleanni)     CARTELLA/agenda.txt, a N
 *                           giorno TAB dalle TAB alle TAB testo TAB luogo TAB calendario, in ordine; senza ore = tutto il giorno
 *   C                       i contatti                                   CARTELLA/contatti.vcf, c N
 *   Y                       le iscrizioni di YouTube                     CARTELLA/iscrizioni.txt (canale TAB nome TAB immagine), y N
 *   R                       il permesso non serve piu': lo si toglie     r
 * A destra le risposte, sul descrittore 3; se va male "e LETTERA motivo", e "x" quando il permesso non vale piu' (tolto, o scaduto). Dopo testo.h. GPL v2. */
#include <stdarg.h>
#include "json.h"
#define GO_RIGHE 2000
#define GO_CAL 40
#define GO_API "https://www.googleapis.com/"

static CURL *go_c;
static const char *go_dir;
static char go_id[210], go_se[210], go_ri[1010], go_tok[2100], go_err[160];
static long long go_fine;
static struct js_mem go_m;
static char *go_r[GO_RIGHE];
static int go_n;

static void go_di(const char *fmt, ...)
{
	static char b[2400];
	va_list a;
	int n;
	va_start(a, fmt);
	n = vsnprintf(b, sizeof b, fmt, a);
	va_end(a);
	if (n >= (int)sizeof b)
		n = sizeof b - 1;
	if (write(3, b, n) != n)
		exit(0);
}

static long long go_ora(void)	/* secondi che non dipendono dall'orologio: l'ora giusta puo' arrivare dopo */
{
	struct timespec t;
	clock_gettime(CLOCK_MONOTONIC, &t);
	return t.tv_sec;
}

static void go_motivo(long code, struct js *r)
{
	const char *m = js_testo(js_in(r, "error.errors.0.reason"), ""), *d = js_testo(js_in(r, "error.details.0.reason"), ""), *t = js_testo(js_in(r, "error.message"), "");
	const char *s = NULL;
	if (code == 403 && (strstr(m, "NotConfigured") || strstr(d, "SERVICE_DISABLED") || strstr(t, "has not been used in project")))
		s = "Nel tuo progetto Google questa API è spenta: vedi GOOGLE.md, sul PC";
	else if (code == 429 || strstr(m, "ateLimit") || strstr(m, "uota") || strstr(d, "RATE_LIMIT"))
		s = "Google chiede di aspettare: riprovo più tardi";
	else if (code == 403 || code == 401)
		s = "Manca il permesso: scollega l'account e collegalo di nuovo";
	if (s)
		snprintf(go_err, sizeof go_err, "%s", s);
	else
		snprintf(go_err, sizeof go_err, "Google ha risposto con un errore (%ld)", code);
}

static struct js *go_chiedi(const char *url, const char *dati, const char *tok, long *code)	/* dati: si manda; NULL = si legge. La risposta, o NULL se non e' arrivata */
{
	struct js *r;
	js_libera(&go_m);
	tx_n = 0;
	tx_in[0] = 0;
	*code = 0;
	curl_easy_setopt(go_c, CURLOPT_URL, url);
	if (dati)
		curl_easy_setopt(go_c, CURLOPT_COPYPOSTFIELDS, dati);
	else
		curl_easy_setopt(go_c, CURLOPT_HTTPGET, 1L);
	curl_easy_setopt(go_c, CURLOPT_HTTPAUTH, tok ? (long)CURLAUTH_BEARER : 0L);
	curl_easy_setopt(go_c, CURLOPT_XOAUTH2_BEARER, tok);
	if (curl_easy_perform(go_c) != CURLE_OK) {
		snprintf(go_err, sizeof go_err, "Non riesco a collegarmi a Google");
		return NULL;
	}
	curl_easy_getinfo(go_c, CURLINFO_RESPONSE_CODE, code);
	r = tx_n < TX_MAX ? js_leggi(&go_m, tx_in) : NULL;
	if (r == NULL)
		snprintf(go_err, sizeof go_err, "Non capisco la risposta di Google (%ld)", *code);
	return r;
}

static int go_rinnova(const char *scopo, char *o, size_t n, long *dura)	/* un gettone nuovo; con scopo, buono solo per quello. -2: il permesso non vale piu' */
{
	static char b[4200];
	char *id = curl_easy_escape(go_c, go_id, 0), *se = curl_easy_escape(go_c, go_se, 0), *ri = curl_easy_escape(go_c, go_ri, 0), *sc = curl_easy_escape(go_c, scopo ? scopo : "", 0);
	const char *t, *e;
	struct js *r;
	long code;
	int k;
	for (k = scopo == NULL; k < 2; k++) {
		snprintf(b, sizeof b, "client_id=%s&client_secret=%s&refresh_token=%s&grant_type=refresh_token%s%s", id, se, ri, k ? "" : "&scope=", k ? "" : sc);
		r = go_chiedi("https://oauth2.googleapis.com/token", b, NULL, &code);
		e = js_testo(js_in(r, "error"), "");
		if (r == NULL || strcmp(e, "invalid_scope"))
			break;	/* se non ne da' uno piu' stretto, vada per quello solito */
	}
	memset(b, 0, sizeof b);
	curl_free(id);
	curl_free(se);
	curl_free(ri);
	curl_free(sc);
	if (r == NULL)
		return -1;
	if (code != 200) {
		if (!strcmp(e, "invalid_grant") || !strcmp(e, "invalid_client") || !strcmp(e, "unauthorized_client"))
			return -2;
		go_motivo(code, r);
		return -1;
	}
	t = js_testo(js_in(r, "access_token"), "");
	*dura = js_num(js_in(r, "expires_in"), 3600);
	if (!t[0] || strlen(t) >= n || t[strspn(t, "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789-._~+/=")] || *dura < 1 || *dura > 86400) {
		snprintf(go_err, sizeof go_err, "Non capisco la risposta di Google");
		return -1;
	}
	strcpy(o, t);
	memset(tx_in, 0, tx_n);
	return 0;
}

static int go_get(const char *url, struct js **r)
{
	long code, d;
	int k, e;
	for (k = 0; k < 2; k++) {
		if (!go_tok[0] || go_ora() >= go_fine) {
			if ((e = go_rinnova(NULL, go_tok, sizeof go_tok, &d)) != 0) {
				go_tok[0] = 0;
				return e;
			}
			go_fine = go_ora() + d - 60;
		}
		*r = go_chiedi(url, NULL, go_tok, &code);
		if (code == 200)
			return *r ? 0 : -1;
		if (code != 401)
			break;
		go_tok[0] = 0;	/* scaduto prima del previsto */
	}
	if (*r)
		go_motivo(code, *r);
	return code == 404 ? -4 : -1;
}

static const char *go_pulito(char *o, size_t n, const char *s)	/* una riga coi soli caratteri che l'iPad sa scrivere */
{
	const unsigned char *p = (const unsigned char *)s, *e = p + strlen(s);
	tx_o = o;
	tx_om = n;
	tx_ol = 0;
	tx_sp = tx_br = tx_lib = 0;
	o[0] = 0;
	while (p < e)
		tx_cp(tx_utf8(&p, e, 0));
	return o;
}

static void go_via(void)
{
	while (go_n)
		free(go_r[--go_n]);
}

static int go_cmp(const void *a, const void *b)
{
	return strcmp(*(char *const *)a, *(char *const *)b);
}

static int go_scrivi(const char *nome, FILE **f)	/* prima col nome ~, poi va al suo posto: chi legge lo trova sempre intero */
{
	char a[300], b[310];
	snprintf(a, sizeof a, "%s/%s", go_dir, nome);
	snprintf(b, sizeof b, "%s~", a);
	if (*f == NULL) {
		*f = fopen(b, "w");
		if (*f)
			return 0;
	} else {
		int male = ferror(*f);
		if (!fclose(*f) && !male && !rename(b, a))
			return 0;
		unlink(b);
	}
	snprintf(go_err, sizeof go_err, "Memoria piena");
	return -1;
}

/* ---- gli impegni */
static long go_giorno(const char *s)	/* "AAAA-MM-GG...": giorni dal 1970, o -1 */
{
	struct tm t;
	int i;
	for (i = 0; i < 10; i++)
		if (i == 4 || i == 7 ? s[i] != '-' : !isdigit((unsigned char)s[i]))
			return -1;
	memset(&t, 0, sizeof t);
	t.tm_year = atoi(s) - 1900;
	t.tm_mon = atoi(s + 5) - 1;
	t.tm_mday = atoi(s + 8);
	return t.tm_year < 0 || t.tm_mon < 0 || t.tm_mon > 11 || t.tm_mday < 1 || t.tm_mday > 31 ? -1 : (long)(timegm(&t) / 86400);
}

static void go_riga(long g, const char *da, const char *a, const char *resto)
{
	time_t s = (time_t)g * 86400;
	struct tm t;
	char b[700];
	if (go_n == GO_RIGHE)
		return;
	gmtime_r(&s, &t);
	snprintf(b, sizeof b, "%04d-%02d-%02d\t%.5s\t%.5s\t%s", (t.tm_year + 1900) % 10000, (t.tm_mon + 1) % 100, t.tm_mday % 100, da, a, resto);
	go_r[go_n] = strdup(b);
	go_n += go_r[go_n] != NULL;
}

static int go_ora_ok(const char *s)
{
	return strlen(s) >= 16 && s[10] == 'T' && isdigit((unsigned char)s[11]) && isdigit((unsigned char)s[12]) && s[13] == ':' && isdigit((unsigned char)s[14]) && isdigit((unsigned char)s[15]);
}

static void go_impegno(struct js *e, const char *cal, long dal, long al, int senza)
{
	const char *t = js_testo(js_in(e, "eventType"), ""), *d0 = js_testo(js_in(e, "start.date"), ""), *d1 = js_testo(js_in(e, "end.date"), ""), *s0 = js_testo(js_in(e, "start.dateTime"), ""), *s1 = js_testo(js_in(e, "end.dateTime"), "");
	char x[260], l[140], r[560];
	struct js *a;
	long g, g1;
	if (!strcmp(js_testo(js_in(e, "status"), ""), "cancelled") || !strcmp(t, "workingLocation") || (senza && !strcmp(t, "birthday")))
		return;
	for (a = js_in(e, "attendees.0"); a; a = a->dopo)	/* un invito rifiutato */
		if (js_in(a, "self") && js_in(a, "self")->t == 't' && !strcmp(js_testo(js_in(a, "responseStatus"), ""), "declined"))
			return;
	if (!go_pulito(x, sizeof x, js_testo(js_in(e, "summary"), ""))[0])
		strcpy(x, "(senza titolo)");
	go_pulito(l, sizeof l, js_testo(js_in(e, "location"), ""));
	snprintf(r, sizeof r, "%s\t%s\t%s", x, l, cal);
	if (d0[0]) {
		g = go_giorno(d0);
		g1 = go_giorno(d1);	/* il giorno dopo l'ultimo */
		if (g < 0)
			return;
		if (g1 <= g)
			g1 = g + 1;
		for (g = g < dal ? dal : g; g < g1 && g < al; g++)
			go_riga(g, "", "", r);
		return;
	}
	if (!go_ora_ok(s0) || (g = go_giorno(s0)) < 0)
		return;
	if (!go_ora_ok(s1) || (g1 = go_giorno(s1)) < 0)
		s1 = s0, g1 = g;
	if (g1 == g || (g1 == g + 1 && strncmp(s1 + 11, s0 + 11, 5) <= 0)) {	/* meno di un giorno: sta dove comincia, anche se passa la mezzanotte */
		if (g >= dal && g < al)
			go_riga(g, s0 + 11, s1 == s0 ? "" : s1 + 11, r);
		return;
	}
	if (g >= dal && g < al)
		go_riga(g, s0 + 11, "", r);
	for (g++; g < g1 && g < al; g++)
		if (g >= dal)
			go_riga(g, "", "", r);
	if (g == g1 && g >= dal && g < al && strncmp(s1 + 11, "00:00", 5))
		go_riga(g, "", s1 + 11, r);
}

static size_t go_senza_cal(const char *s)	/* quant'e' lungo quello che viene prima del nome del calendario */
{
	const char *p = strrchr(s, '\t');
	return p ? (size_t)(p - s) : strlen(s);
}

static int go_pagine(const char *base, void (*f)(struct js *, void *), const char *dove, void *d)	/* chiama f su ogni voce di ogni pagina */
{
	static char url[8000], seg[1800];
	char *q;
	struct js *r, *v;
	int i, e;
	seg[0] = 0;
	for (i = 0; i < 40; i++) {
		q = curl_easy_escape(go_c, seg, 0);
		snprintf(url, sizeof url, "%s%s%s", base, seg[0] ? "&pageToken=" : "", seg[0] ? q : "");
		curl_free(q);
		if ((e = go_get(url, &r)) != 0)
			return e;
		for (v = js_in(r, dove), v = v ? v->figlio : NULL; v; v = v->dopo)
			f(v, d);
		snprintf(seg, sizeof seg, "%s", js_testo(js_in(r, "nextPageToken"), ""));
		if (!seg[0])
			break;
	}
	return 0;
}

static struct { char id[260], nome[80]; } go_k[GO_CAL];
static int go_kn;
static void go_calendario(struct js *v, void *d)
{
	const char *id = js_testo(js_in(v, "id"), "");
	(void)d;
	if (go_kn < GO_CAL && id[0] && strlen(id) < sizeof go_k[0].id && js_in(v, "selected") && js_in(v, "selected")->t == 't') {
		strcpy(go_k[go_kn].id, id);
		go_pulito(go_k[go_kn++].nome, sizeof go_k[0].nome, js_testo(js_in(v, "summaryOverride"), js_testo(js_in(v, "summary"), "")));
	}
}
struct go_ev { const char *nome; long dal, al; int senza; };
static void go_evento(struct js *v, void *d)
{
	struct go_ev *e = d;
	go_impegno(v, e->nome, e->dal, e->al, e->senza);
}

static int go_agenda(const char *dal, const char *al, const char *fuso, int senza)
{
	struct go_ev v = {NULL, go_giorno(dal), go_giorno(al), senza};
	static char url[1600];
	char *q, *z;
	FILE *f = NULL;
	int i, e, n = 0;
	if (v.dal < 0 || v.al <= v.dal || strlen(fuso) > 60)
		return -1;
	go_via();
	go_kn = 0;
	if ((e = go_pagine(GO_API "calendar/v3/users/me/calendarList?maxResults=250&fields=nextPageToken,items(id,summary,summaryOverride,selected)", go_calendario, "items", NULL)) != 0)
		return e;
	for (i = 0; i < go_kn; i++) {
		q = curl_easy_escape(go_c, go_k[i].id, 0);
		z = curl_easy_escape(go_c, fuso, 0);
		snprintf(url, sizeof url, GO_API "calendar/v3/calendars/%s/events?singleEvents=true&orderBy=startTime&maxResults=500&maxAttendees=1&timeZone=%s&timeMin=%.10sT00:00:00Z&timeMax=%.10sT00:00:00Z"
			"&fields=nextPageToken,items(status,eventType,summary,location,start(date,dateTime),end(date,dateTime),attendees(self,responseStatus))", q, z, dal, al);
		curl_free(q);
		curl_free(z);
		v.nome = go_k[i].nome;
		if ((e = go_pagine(url, go_evento, "items", &v)) != 0 && e != -4)	/* -4: un calendario che non c'e' piu' */
			return e;
	}
	qsort(go_r, go_n, sizeof go_r[0], go_cmp);
	if (go_scrivi("agenda.txt", &f))
		return -1;
	for (i = 0; i < go_n; i++) {
		size_t k = go_senza_cal(go_r[i]);
		if (i && k == go_senza_cal(go_r[i - 1]) && !memcmp(go_r[i], go_r[i - 1], k))
			continue;	/* lo stesso impegno in due calendari */
		fprintf(f, "%s\n", go_r[i]);
		n++;
	}
	go_via();
	if (go_scrivi("agenda.txt", &f))
		return -1;
	go_di("a %d\n", n);
	return 0;
}

/* ---- i contatti */
static void go_vc(FILE *f, const char *k, const char *v)	/* una riga di vCard, se c'e' qualcosa da scrivere */
{
	char b[600];
	if (!go_pulito(b, sizeof b, v)[0])
		return;
	fputs(k, f);
	for (v = b; *v; v++) {
		if (strchr(",;\\", *v))
			fputc('\\', f);
		fputc(*v, f);
	}
	fputc('\n', f);
}

static const char *go_tipo(struct js *v)
{
	const char *t = js_testo(js_in(v, "type"), "");
	return strcasestr(t, "fax") ? ";TYPE=FAX" : strcasestr(t, "mobile") ? ";TYPE=CELL" : strcasestr(t, "work") ? ";TYPE=WORK" : strcasestr(t, "home") ? ";TYPE=HOME" : "";
}

static int go_pn;
static void go_persona(struct js *p, void *d)
{
	static const char *const ad[] = {"streetAddress", "city", "region", "postalCode", "country"};
	FILE *f = d;
	struct js *v, *g;
	char k[60], b[260], t[200];
	int i, l;
	if (!js_in(p, "names.0") && !js_in(p, "emailAddresses.0") && !js_in(p, "phoneNumbers.0") && !js_in(p, "organizations.0"))
		return;
	fputs("BEGIN:VCARD\n", f);
	go_pn++;
	go_pulito(t, sizeof t, js_testo(js_in(p, "names.0.familyName"), ""));
	go_pulito(b, sizeof b, js_testo(js_in(p, "names.0.givenName"), ""));
	if (t[0] || b[0]) {
		for (i = 0, fputs("N:", f); i < 2; i++) {
			const char *s;
			for (s = i ? b : t; *s; s++) {
				if (strchr(",;\\", *s))
					fputc('\\', f);
				fputc(*s, f);
			}
			fputs(i ? ";;;\n" : ";", f);
		}
	}
	go_vc(f, "FN:", js_testo(js_in(p, "names.0.displayName"), ""));
	go_vc(f, "ORG:", js_testo(js_in(p, "organizations.0.name"), ""));
	go_vc(f, "TITLE:", js_testo(js_in(p, "organizations.0.title"), ""));
	for (i = 0, v = js_in(p, "phoneNumbers.0"); v && i < 8; v = v->dopo, i++) {
		snprintf(k, sizeof k, "TEL%s:", go_tipo(v));
		go_vc(f, k, js_testo(js_in(v, "value"), ""));
	}
	for (i = 0, v = js_in(p, "emailAddresses.0"); v && i < 8; v = v->dopo, i++) {
		snprintf(k, sizeof k, "EMAIL%s:", go_tipo(v));
		go_vc(f, k, js_testo(js_in(v, "value"), ""));
	}
	for (i = 0, v = js_in(p, "addresses.0"); v && i < 3; v = v->dopo, i++) {
		fprintf(f, "ADR%s:;", go_tipo(v));
		for (l = 0; l < 5; l++) {
			const char *s = go_pulito(b, sizeof b, js_testo(js_in(v, ad[l]), ""));
			for (fputc(';', f); *s; s++) {
				if (strchr(",;\\", *s))
					fputc('\\', f);
				fputc(*s, f);
			}
		}
		fputc('\n', f);
	}
	for (v = js_in(p, "birthdays.0"); v; v = v->dopo)
		if ((g = js_in(v, "date")) && js_num(js_in(g, "month"), 0) > 0 && js_num(js_in(g, "month"), 0) < 13 && js_num(js_in(g, "day"), 0) > 0 && js_num(js_in(g, "day"), 0) < 32) {
			int a = js_num(js_in(g, "year"), 0);
			if (a > 1600 && a < 10000)
				fprintf(f, "BDAY:%04d-", a);
			else
				fputs("BDAY:--", f);
			fprintf(f, "%02d-%02d\n", (int)js_num(js_in(g, "month"), 1), (int)js_num(js_in(g, "day"), 1));
			break;
		}
	go_vc(f, "NOTE:", js_testo(js_in(p, "biographies.0.value"), ""));
	fputs("END:VCARD\n", f);
}

static int go_contatti(void)
{
	FILE *f = NULL;
	int e;
	go_pn = 0;
	if (go_scrivi("contatti.vcf", &f))
		return -1;
	e = go_pagine("https://people.googleapis.com/v1/people/me/connections?pageSize=500&sources=READ_SOURCE_TYPE_CONTACT&personFields=names,emailAddresses,phoneNumbers,addresses,birthdays,organizations,biographies"
		"&fields=nextPageToken,connections(names(displayName,familyName,givenName),emailAddresses(value,type),phoneNumbers(value,type),addresses(streetAddress,city,region,postalCode,country,type),birthdays(date),organizations(name,title),biographies(value))",
		go_persona, "connections", f);
	if (e) {
		fclose(f);
		return e;
	}
	if (go_scrivi("contatti.vcf", &f))
		return -1;
	go_di("c %d\n", go_pn);
	return 0;
}

/* ---- le iscrizioni di YouTube */
static void go_canale(struct js *v, void *d)
{
	const char *id = js_testo(js_in(v, "snippet.resourceId.channelId"), ""), *im = js_testo(js_in(v, "snippet.thumbnails.medium.url"), js_testo(js_in(v, "snippet.thumbnails.default.url"), ""));
	char t[140];
	if (strlen(id) != 24 || id[strspn(id, "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789-_")] || !go_pulito(t, sizeof t, js_testo(js_in(v, "snippet.title"), ""))[0])
		return;
	if (strncmp(im, "https://", 8) || strlen(im) > 170 || strpbrk(im, " \t\n\"<>\\"))
		im = "";
	fprintf(d, "%s\t%s\t%s\n", id, t, im);
	go_pn++;
}

static int go_canali(void)
{
	FILE *f = NULL;
	int e;
	go_pn = 0;
	if (go_scrivi("iscrizioni.txt", &f))
		return -1;
	if ((e = go_pagine(GO_API "youtube/v3/subscriptions?part=snippet&mine=true&maxResults=50&order=relevance&fields=nextPageToken,items(snippet(title,resourceId(channelId),thumbnails(default(url),medium(url))))", go_canale, "items", f)) != 0) {
		fclose(f);
		return e;
	}
	if (go_scrivi("iscrizioni.txt", &f))
		return -1;
	go_di("y %d\n", go_pn);
	return 0;
}

static int go_ritira(void)
{
	static char b[3300];
	char *q = curl_easy_escape(go_c, go_ri, 0);
	long code;
	struct js *r;
	snprintf(b, sizeof b, "token=%s", q);
	curl_free(q);
	r = go_chiedi("https://oauth2.googleapis.com/revoke", b, NULL, &code);
	if (code != 200 && strcmp(js_testo(js_in(r, "error"), ""), "invalid_token")) {	/* gia' tolto: va bene lo stesso */
		if (r)
			go_motivo(code, r);
		return -1;
	}
	go_di("r\n");
	return 0;
}

static int google_main(const char *proxy, const char *dir)
{
	static char l[1600], posta[2100];
	const char *p = getenv("GOOGLE_PROVA");	/* solo per le prove: INDIRIZZO:PORTA di un Google finto */
	struct curl_slist *a = NULL;
	char x[4][80];
	int n, e;
	long d;
	go_dir = dir;
	go_c = tx_open(proxy);
	if (go_c == NULL)
		return 1;
	curl_easy_setopt(go_c, CURLOPT_USERAGENT, "PadEightOS (gzip)");
	curl_easy_setopt(go_c, CURLOPT_FOLLOWLOCATION, 0L);
	curl_easy_setopt(go_c, CURLOPT_PROTOCOLS_STR, "https");
	if (p) {
		snprintf(l, sizeof l, "::%s", p);
		a = curl_slist_append(a, l);
		curl_easy_setopt(go_c, CURLOPT_CONNECT_TO, a);
	}
	while (fgets(l, sizeof l, stdin)) {
		n = strlen(l);
		if (!n || l[n - 1] != '\n')
			return 2;
		l[n - 1] = 0;
		e = 0;
		go_err[0] = 0;
		if (l[0] == 'I') {
			go_tok[0] = 0;
			if (sscanf(l, "I %200s %200s %1000s", go_id, go_se, go_ri) != 3)
				return 2;
			memset(l, 0, sizeof l);
			continue;
		}
		if (!go_ri[0])
			return 2;
		ipad_wait_net();
		switch (l[0]) {
		case 'T':
			if ((e = go_rinnova("https://mail.google.com/", posta, sizeof posta, &d)) == 0)
				go_di("t %ld %s\n", d, posta);
			break;
		case 'A':
			if (sscanf(l, "A %79s %79s %79s %79s", x[0], x[1], x[2], x[3]) == 4)
				e = go_agenda(x[0], x[1], x[2], x[3][0] == '1');
			break;
		case 'C': e = go_contatti(); break;
		case 'Y': e = go_canali(); break;
		case 'R': e = go_ritira(); break;
		default: continue;
		}
		if (e == -2)
			go_di("x\n");
		else if (e)
			go_di("e %c %s\n", l[0], go_err[0] ? go_err : "Non riuscito");
	}
	return 0;
}
