/* app.h - "nsfb --app ID ...": la parte per Internet di un'app. E' un modulo a parte (/app/ID/motore.mod, da ../app/ID/motore.c)
 * caricato nel browser, cosi' usa la sua curl e i suoi certificati senza portarsi dietro una copia di 4 MB. Quello che puo' chiedere
 * e' in nomi.c. Il modulo offre "int motore(int argc, char **argv)", con quello che segue ID. GPL v2. */
#include <elf.h>
#include <sys/mman.h>
#include "framebuffer/carica.h"
#include "framebuffer/nomi.h"

static void *app_find(const char *n)
{
	int a = 0, b = nomi_n - 1, i, c;
	while (a <= b) {
		i = (a + b) / 2;
		c = strcmp(n, nomi[i].n);
		if (c == 0)
			return (void *)nomi[i].p;
		if (c < 0)
			b = i - 1;
		else
			a = i + 1;
	}
	return NULL;
}

static int app_main(const char *id, int argc, char **argv)
{
	static struct elfmod m;
	const char *dir = getenv("APPDIR"); /* solo per le prove dal PC */
	char p[300];
	int (*f)(int, char **);

	snprintf(p, sizeof p, "%s/%s/motore.mod", dir ? dir : "/app", id);
	if (em_load(&m, p) || em_link(&m, app_find, 0) || (f = (int (*)(int, char **))em_sym(&m, "motore")) == NULL) {
		fprintf(stderr, "%s: %s\n", p, em_err);
		return 3;
	}
	return f(argc, argv);
}
