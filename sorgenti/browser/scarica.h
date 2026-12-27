/* I file che il browser non sa mostrare (PDF, zip, musica...): si scaricano nella cartella scarico, accanto al file dello schermo.
 * Uno alla volta. Evento, a ogni passo:  S stato totale fatto nome  (stato 0 in corso, 1 finito, -1 fallito col motivo al posto del
 * nome; KB, totale 0 se il sito non lo dice). Comando A: annulla. Incluso da ipad_run.h. GPL v2, come NetSurf. */
#include <dirent.h>
#include <sys/stat.h>
#include "netsurf/download.h"
#include "desktop/download.h"

#define DL_MAX (64ull << 20)

struct gui_download_window {
	struct download_context *ctx;
	FILE *f;
	char path[700];
	unsigned long long got, tot, seen;	/* seen: a quanto si era all'ultimo evento */
	const char *bad;			/* perche' non va: si chiude appena si torna al ciclo principale */
};
static struct gui_download_window *dl_now;

static void dl_say(int state, unsigned long long tot, unsigned long long got, const char *name)
{
	char b[900];
	snprintf(b, sizeof b, "%d %llu %llu %s", state, (tot + 1023) / 1024, got / 1024, name);
	ipad_send("S", b);
}

static unsigned long long dl_free(void)		/* la cartella e' in RAM: quanta se ne puo' ancora usare */
{
	char l[128];
	unsigned long long k = 0;
	FILE *f = fopen("/proc/meminfo", "r");
	if (f == NULL)
		return DL_MAX;
	while (fgets(l, sizeof l, f) != NULL)
		if (sscanf(l, "MemAvailable: %llu", &k) == 1)
			break;
	fclose(f);
	k <<= 10;
	return k > (24 << 20) ? k - (24 << 20) : 0;
}

static bool dl_type(const char *mime, const char *type, const char *ext, char *name, size_t max)
{
	size_t n = strlen(name), e = strlen(ext);
	if (strcasecmp(mime, type) != 0)
		return false;
	if ((n <= e || strcasecmp(name + n - e, ext) != 0) && n + e < max)
		strcat(name, ext);
	return true;
}

static bool dl_utf8(const char *s)
{
	int k = 0;
	for (; *s != 0; s++) {
		unsigned char c = *s;
		if (k > 0) {
			if ((c & 0xC0) != 0x80)
				return false;
			k--;
		} else if (c >= 0x80) {
			k = c >= 0xC2 && c < 0xE0 ? 1 : c >= 0xE0 && c < 0xF0 ? 2 : c >= 0xF0 && c < 0xF5 ? 3 : -1;
			if (k < 0)
				return false;
		}
	}
	return k == 0;
}

/* un nome che va bene come file: senza percentuali, barre e punti in testa, al massimo 90 byte senza spezzare una lettera */
static void dl_name(char *o, size_t max, const char *s, const char *mime)
{
	size_t n = 0;
	unsigned x;
	const char *p;
	char dot[12] = "";

	for (p = s; *p != 0 && n < max - 20; p++) {
		unsigned char c = *p;
		if (c == '%' && isxdigit((unsigned char)p[1]) && isxdigit((unsigned char)p[2]) && sscanf(p + 1, "%2x", &x) == 1) {
			c = x;
			p += 2;
		}
		if (c < 32 || c == 127 || c == '/' || c == '\\')
			c = ' ';
		if (n == 0 && (c == '.' || c == ' '))
			continue;
		o[n++] = c;
	}
	while (n > 0 && o[n - 1] == ' ')
		n--;
	o[n] = 0;
	if (!dl_utf8(o))			/* solo le lettere sicure */
		for (n = 0; o[n] != 0; n++)
			if ((unsigned char)o[n] > 126)
				o[n] = '_';
	if (n > 90) {
		const char *d = strrchr(o, '.');
		if (d != NULL && strlen(d) < sizeof dot)
			strcpy(dot, d);
		for (n = 90 - strlen(dot); n > 0 && (o[n] & 0xC0) == 0x80; n--)
			;
		strcpy(o + n, dot);
	}
	if (o[0] == 0)
		strcpy(o, "scaricato");
	if (mime != NULL && !dl_type(mime, "application/pdf", ".pdf", o, max) && !dl_type(mime, "application/epub+zip", ".epub", o, max))
		(void)(dl_type(mime, "text/vcard", ".vcf", o, max) || dl_type(mime, "text/x-vcard", ".vcf", o, max) || dl_type(mime, "text/calendar", ".ics", o, max) ||
		       dl_type(mime, "audio/mpeg", ".mp3", o, max) || dl_type(mime, "application/zip", ".zip", o, max));
}

static void dl_end(struct gui_download_window *d, const char *why)	/* why NULL: tutto bene */
{
	bool ok = why == NULL;

	if (d->f != NULL && fclose(d->f) != 0 && ok) {
		ok = false;
		why = "Memoria piena";
	}
	d->f = NULL;
	if (!ok)
		unlink(d->path);
	dl_say(ok ? 1 : -1, d->tot, d->got, ok ? strrchr(d->path, '/') + 1 : why);
	if (dl_now == d)
		dl_now = NULL;
	download_context_destroy(d->ctx);
	free(d);
}

static struct gui_download_window *dl_create(struct download_context *ctx, struct gui_window *parent)
{
	const char *p = getenv("NSIPAD_SHM"), *s = p ? strrchr(p, '/') : NULL, *mime = download_context_get_mime_type(ctx);
	unsigned long long tot = download_context_get_total_length(ctx);
	struct gui_download_window *d;
	char dir[300], name[256], old[600];
	struct dirent *e;
	DIR *dd;

	if (!ipad)
		return NULL;
	framebuffer_schedule(0, tab_void, parent);
	if (dl_now != NULL) {
		ipad_send("E", "Sto già scaricando un altro file");
		return NULL;
	}
	if (tot > DL_MAX || tot > dl_free()) {
		dl_say(-1, tot, 0, tot > DL_MAX ? "Il file è troppo grande: al massimo 64 MB" : "Non c'è abbastanza memoria per questo file");
		return NULL;
	}
	if ((d = calloc(1, sizeof *d)) == NULL)
		return NULL;
	snprintf(dir, sizeof dir, "%.*s/scarico", s ? (int)(s - p) : 4, s ? p : "/tmp");
	mkdir(dir, 0700);
	if ((dd = opendir(dir)) != NULL) {		/* resta solo l'ultimo */
		while ((e = readdir(dd)) != NULL)
			if (strcmp(e->d_name, ".") != 0 && strcmp(e->d_name, "..") != 0) {
				snprintf(old, sizeof old, "%s/%s", dir, e->d_name);
				unlink(old);
			}
		closedir(dd);
	}
	dl_name(name, sizeof name, download_context_get_filename(ctx), mime);
	snprintf(d->path, sizeof d->path, "%s/%s", dir, name);
	d->ctx = ctx;
	d->tot = tot;
	if ((d->f = fopen(d->path, "wb")) == NULL) {
		free(d);
		dl_say(-1, tot, 0, "Non si può scrivere il file");
		return NULL;
	}
	dl_now = d;
	dl_say(0, tot, 0, name);
	return d;
}

static void dl_late(void *p)
{
	struct gui_download_window *d = p;
	if (d == dl_now)
		dl_end(d, d->bad);
}

static nserror dl_data(struct gui_download_window *d, const char *data, unsigned int size)
{
	const char *why = NULL;

	if (d->bad != NULL)
		return NSERROR_SAVE_FAILED;
	d->got += size;
	if (d->got > DL_MAX)
		why = "Il file è troppo grande: al massimo 64 MB";
	else if (fwrite(data, 1, size, d->f) != size)
		why = "Memoria piena";
	else if (d->got - d->seen > (d->tot > 0 ? d->tot / 50 : 65536) || d->got == d->tot) {
		if (d->got >> 21 != d->seen >> 21 && dl_free() < (4 << 20))
			why = "Non c'è abbastanza memoria per questo file";
		d->seen = d->got;
		dl_say(0, d->tot, d->got, strrchr(d->path, '/') + 1);
	}
	if (why == NULL)
		return NSERROR_OK;
	d->bad = why;			/* chi chiama ferma il trasferimento e usa ancora d->ctx: si chiude dopo */
	framebuffer_schedule(0, dl_late, d);
	return NSERROR_SAVE_FAILED;
}

static void dl_error(struct gui_download_window *d, const char *msg)
{
	if (d->bad != NULL)
		return;
	dl_end(d, msg != NULL && *msg != 0 ? msg : "La connessione è caduta");
}

static void dl_done(struct gui_download_window *d)
{
	if (d->bad != NULL)
		return;
	dl_end(d, d->tot > 0 && d->got < d->tot ? "Il file è arrivato incompleto" : NULL);
}

static void dl_stop(void)
{
	if (dl_now != NULL && dl_now->bad == NULL) {
		download_context_abort(dl_now->ctx);
		dl_end(dl_now, "Annullato");
	}
}

static struct gui_download_table ipad_download_table = { dl_create, dl_data, dl_error, dl_done };
