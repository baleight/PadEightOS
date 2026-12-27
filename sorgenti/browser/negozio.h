/* negozio.h - "nsfb --negozio PROXY ...": quello che AppStorEight (../desktop/store.h) prende da Internet.
 *   catalogo BASE CARTELLA SERIE USCITA    scarica BASE/catalogo e controlla la firma, nella sua ultima riga (Ed25519, chiave.h); poi le
 *          icone, un PNG solo, se non sono quelle che ci sono gia'. In CARTELLA: "catalogo" e "icone" (pixel ARGB, una sotto l'altra).
 *          SERIE e' il numero dell'ultimo catalogo visto: uno piu' vecchio si rifiuta, perche' potrebbe riproporre un difetto gia' corretto
 *   prendi INDIRIZZO PESO SHA256 FILE USCITA    scarica un pacchetto; sul descrittore 3 "p PERCENTO"; e' buono solo se il peso e l'impronta
 *          sono quelli del catalogo firmato
 * USCITA: "OK" o "ERR motivo". PROXY "-" = diretti. Cosi' non importa da dove arrivano i file: vale solo quello che ha firmato chi ha
 * la chiave privata. Dopo testo.h. GPL v2, come NetSurf. */
#include <openssl/evp.h>
#include <png.h>
#include <sys/stat.h>
#include "chiave.h"

#define NG_PESO (32 << 20)	/* un pacchetto piu' grande non ci sta comunque */

static int ng_hex(const unsigned char *d, unsigned n, const char *hex)
{
	char h[3];
	unsigned i;
	if (strlen(hex) != n * 2)
		return 0;
	for (i = 0; i < n; i++) {
		snprintf(h, sizeof h, "%02x", d[i]);
		if (memcmp(h, hex + i * 2, 2))
			return 0;
	}
	return 1;
}

static int ng_sha(const void *p, size_t n, const char *hex)
{
	unsigned char d[EVP_MAX_MD_SIZE];
	unsigned l = 0;
	return EVP_Digest(p, n, d, &l, EVP_sha256(), NULL) && ng_hex(d, l, hex);
}

static int ng_firma(const unsigned char *p, size_t n, const char *b64)	/* 1 = l'ha scritto davvero chi ha la chiave privata */
{
	unsigned char s[100];
	char t[100];
	int k = strspn(b64, "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/="), r = 0;
	EVP_PKEY *key;
	EVP_MD_CTX *m;

	if (k != 88)	/* 64 byte */
		return 0;
	memcpy(t, b64, k);
	t[k] = 0;
	if (EVP_DecodeBlock(s, (unsigned char *)t, k) != 66)
		return 0;
	key = EVP_PKEY_new_raw_public_key(EVP_PKEY_ED25519, NULL, ng_key, sizeof ng_key);
	m = EVP_MD_CTX_new();
	if (key && m && EVP_DigestVerifyInit(m, NULL, NULL, NULL, key) == 1)
		r = EVP_DigestVerify(m, s, 64, p, n) == 1;
	EVP_MD_CTX_free(m);
	EVP_PKEY_free(key);
	return r;
}

static int ng_scrivi(const char *dir, const char *name, const void *p, size_t n)
{
	char a[300], b[310];
	FILE *f;
	size_t k;

	snprintf(a, sizeof a, "%s/%s", dir, name);
	snprintf(b, sizeof b, "%s~", a);
	f = fopen(b, "w");
	if (f == NULL)
		return -1;
	k = fwrite(p, 1, n, f);
	if (fclose(f) || k != n) {
		unlink(b);
		return -1;
	}
	return rename(b, a);
}

static void ng_icone(CURL *c, const char *base, const char *dir, const char *cat)	/* riga "icone FILE PESO SHA256" */
{
	const char *p = strstr(cat, "\nicone ");
	char file[100], sha[80], url[600], a[300], old[100] = "";
	unsigned long len;
	png_image im;
	unsigned char *px;
	FILE *f;

	if (p == NULL || sscanf(p + 7, "%99s %lu %79s", file, &len, sha) != 3 || strstr(file, ".."))
		return;
	snprintf(a, sizeof a, "%s/icone.sha", dir);
	f = fopen(a, "r");
	if (f != NULL) {
		if (fgets(old, sizeof old, f) == NULL)
			old[0] = 0;
		fclose(f);
	}
	if (!strcmp(old, sha))
		return;
	snprintf(url, sizeof url, "%s/%s", base, file);
	if (tx_get(c, url) || tx_n != len || !ng_sha(tx_in, tx_n, sha))
		return;
	memset(&im, 0, sizeof im);
	im.version = PNG_IMAGE_VERSION;
	if (!png_image_begin_read_from_memory(&im, tx_in, tx_n))
		return;
	im.format = PNG_FORMAT_BGRA;
	if (im.width <= 256 && im.height <= 16384 && (px = malloc(PNG_IMAGE_SIZE(im))) != NULL) {
		if (png_image_finish_read(&im, NULL, px, 0, NULL) && !ng_scrivi(dir, "icone", px, PNG_IMAGE_SIZE(im)))
			ng_scrivi(dir, "icone.sha", sha, strlen(sha));
		free(px);
	}
	png_image_free(&im);
}

static int ng_catalogo(const char *proxy, const char *base, const char *dir, const char *serie, const char *out)
{
	char url[600], *cat, *f;
	const char *p;
	size_t n;
	CURL *c = tx_open(proxy);

	if (c == NULL)
		return mt_fail(out, "Errore interno");
	curl_easy_setopt(c, CURLOPT_USERAGENT, "AppStorEight/1.0");
	snprintf(url, sizeof url, "%s/catalogo", base);
	if (tx_get(c, url))
		return mt_fail(out, "Non riesco a collegarmi ad AppStorEight");
	cat = malloc(tx_n + 1);
	if (cat == NULL)
		return mt_fail(out, "Memoria insufficiente");
	memcpy(cat, tx_in, tx_n + 1);
	f = strstr(cat, "\nfirma ");	/* la firma copre tutto quello che viene prima */
	n = f == NULL ? 0 : f + 1 - cat;
	if (f == NULL || strlen(cat) != tx_n || !ng_firma((unsigned char *)cat, n, f + 7))
		return mt_fail(out, "Il catalogo non ha la firma giusta: non lo uso");
	f[1] = 0;
	p = strstr(cat, "\nserie ");
	if (strncmp(cat, "AppStorEight 1\n", 15) || p == NULL)
		return mt_fail(out, "Serve una versione più nuova del sistema");
	if (atol(p + 7) < atol(serie))
		return mt_fail(out, "È arrivato un catalogo vecchio: riprova più tardi");
	mkdir(dir, 0700);
	ng_icone(c, base, dir, cat);
	if (ng_scrivi(dir, "catalogo", cat, n))
		return mt_fail(out, "Memoria piena");
	return mt_fail(out, NULL);
}

static struct {
	FILE *f;
	EVP_MD_CTX *m;
	unsigned long n, len;
	int pc;
} ng;

static size_t ng_data(char *p, size_t s, size_t n, void *u)
{
	char b[16];
	int pc;
	(void)u;
	n *= s;
	if (ng.n + n > ng.len || fwrite(p, 1, n, ng.f) != n)
		return 0;
	EVP_DigestUpdate(ng.m, p, n);
	ng.n += n;
	pc = ng.n * 100 / ng.len;
	if (pc != ng.pc) {
		ng.pc = pc;
		snprintf(b, sizeof b, "p %d\n", pc);
		if (write(3, b, strlen(b)) < 0)
			return n;	/* lo dira' la prossima volta */
	}
	return n;
}

static int ng_prendi(const char *proxy, const char *url, const char *len, const char *sha, const char *file, const char *out)
{
	unsigned char d[EVP_MAX_MD_SIZE];
	unsigned l = 0;
	long code = 0;
	int r;
	CURL *c = tx_open(proxy);

	ng.len = strtoul(len, NULL, 10);
	ng.m = EVP_MD_CTX_new();
	if (c == NULL || ng.m == NULL || !EVP_DigestInit_ex(ng.m, EVP_sha256(), NULL) || ng.len == 0 || ng.len > NG_PESO)
		return mt_fail(out, "Errore interno");
	ng.f = fopen(file, "w");
	if (ng.f == NULL)
		return mt_fail(out, "Memoria piena");
	curl_easy_setopt(c, CURLOPT_USERAGENT, "AppStorEight/1.0");
	curl_easy_setopt(c, CURLOPT_URL, url);
	curl_easy_setopt(c, CURLOPT_WRITEFUNCTION, ng_data);
	curl_easy_setopt(c, CURLOPT_ACCEPT_ENCODING, NULL);
	curl_easy_setopt(c, CURLOPT_FAILONERROR, 1L);
	curl_easy_setopt(c, CURLOPT_TIMEOUT, 0L);	/* la rete puo' essere lenta: conta che continui ad arrivare qualcosa */
	curl_easy_setopt(c, CURLOPT_LOW_SPEED_LIMIT, 200L);
	curl_easy_setopt(c, CURLOPT_LOW_SPEED_TIME, 30L);
	r = curl_easy_perform(c);
	curl_easy_getinfo(c, CURLINFO_RESPONSE_CODE, &code);
	if (fclose(ng.f) && r == CURLE_OK)
		r = CURLE_WRITE_ERROR;
	if (r == CURLE_OK && ng.n == ng.len && EVP_DigestFinal_ex(ng.m, d, &l) && ng_hex(d, l, sha))
		return mt_fail(out, NULL);
	unlink(file);
	return mt_fail(out, r == CURLE_WRITE_ERROR && ng.n < ng.len && ng.n + CURL_MAX_WRITE_SIZE < ng.len ? "Memoria piena" :
		r == CURLE_OK || r == CURLE_WRITE_ERROR ? "Il file arrivato non è quello giusto: non lo installo" :
		code == 404 ? "Questo file non c'è più: tocca Ricarica" : "Il collegamento si è interrotto");
}

static int negozio_main(int argc, char **argv)
{
	if (argc == 6 && !strcmp(argv[1], "catalogo"))
		return ng_catalogo(argv[0], argv[2], argv[3], argv[4], argv[5]);
	if (argc == 7 && !strcmp(argv[1], "prendi"))
		return ng_prendi(argv[0], argv[2], argv[3], argv[4], argv[5], argv[6]);
	return 2;
}
