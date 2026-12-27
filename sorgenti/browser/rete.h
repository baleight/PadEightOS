/* rete.h - il poco che serve a chi scarica qualcosa: lo usano "Leggi" (testo.h) e le parti per Internet delle app
 * (../app/ID/motore.c), che girano dentro il browser per usare la sua curl e i suoi certificati: vedi app.h. GPL v2, come NetSurf. */
#ifndef IPAD_RETE_H
#define IPAD_RETE_H
#include <curl/curl.h>
#include <errno.h>
#include <fcntl.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>
#pragma GCC diagnostic ignored "-Wunused-function"

/* Al risveglio dell'iPad il Wi-Fi si ricollega in un secondo o due, a volte in otto (bin/wifi riprendi):
 * chi ha bisogno della rete proprio allora aspetta, invece di fallire. */
static void ipad_wait_net(void)
{
	int i;
	for (i = 0; i < 130 && access("/tmp/wifi.pausa", F_OK) == 0; i++)
		usleep(100000);
}

static char mt_buf[65536];
static size_t mt_len;

static size_t mt_data(char *p, size_t s, size_t n, void *u)
{
	size_t k = s * n;
	(void)u;
	if (k >= sizeof mt_buf - mt_len)
		k = sizeof mt_buf - 1 - mt_len;
	memcpy(mt_buf + mt_len, p, k);
	mt_len += k;
	mt_buf[mt_len] = 0;
	return s * n;
}

static int mt_get(CURL *c, const char *url)
{
	long code = 0;
	mt_len = 0;
	mt_buf[0] = 0;
	curl_easy_setopt(c, CURLOPT_URL, url);
	if (curl_easy_perform(c) != CURLE_OK)
		return -1;
	curl_easy_getinfo(c, CURLINFO_RESPONSE_CODE, &code);
	return code == 200 ? 0 : -1;
}

/* subito dopo "key": dentro p */
static const char *mt_key(const char *p, const char *key)
{
	char k[64];
	snprintf(k, sizeof k, "\"%s\":", key);
	p = p ? strstr(p, k) : NULL;
	return p ? p + strlen(k) : NULL;
}

/* una stringa JSON (il servizio manda UTF-8) */
static const char *mt_str(const char *p, char *o, size_t n)
{
	size_t l = 0;
	o[0] = 0;
	if (p == NULL || *p != '"')
		return p;
	for (p++; *p && *p != '"'; p++) {
		if (*p == '\\' && p[1])
			p++;
		if (l < n - 1 && (unsigned char)*p >= 32)
			o[l++] = *p;
	}
	o[l] = 0;
	return *p ? p + 1 : p;
}

static int mt_x10(const char *p)
{
	double v = p ? atof(p) : 0; /* null -> 0 */
	return (int)(v * 10 + (v < 0 ? -0.5 : 0.5));
}

/* l'elemento i di un elenco: dopo la i-esima virgola */
static const char *mt_item(const char *p, int i)
{
	if (p == NULL || *p != '[')
		return NULL;
	for (p++; i > 0; i--) {
		while (*p && *p != ',' && *p != ']')
			p++;
		if (*p != ',')
			return NULL;
		p++;
	}
	return *p == ']' ? NULL : p;
}

static int mt_fail(const char *out, const char *why)	/* why NULL: e' andata bene */
{
	FILE *f = fopen(out, "w");
	if (f) {
		fprintf(f, why ? "ERR %s\n" : "OK\nfatto\n", why);
		fclose(f);
	}
	return why != NULL;
}
#endif
