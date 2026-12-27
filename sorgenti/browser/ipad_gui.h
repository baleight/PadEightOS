/* Modalita' "ipad" del frontend framebuffer: niente barra ne' cornici, comandi
 * da ipadui su stdin ed eventi sul descrittore 3, una riga ciascuno.
 *   comandi: G url | B | F | R | S | T x y (tocco) | V x y dy | H dx (scorri)
 *            I x y (dito fermo) | i x y (trascina) | e x y (rilascia) | c (toglie la scelta)
 *            n b t x (le schede: vedi schede.h)
 *            K codice (tasto) | Z percento [ax ay mx my] | W w h (misura della pagina) | A (ferma lo scaricamento) | Q
 *   eventi:  D x y w h (vedi ipad.c) | U url | M titolo | L 0/1 (caricamento)
 *            N indietro avanti | C 0/1 x y h (cursore) | P pos max | E testo | W w h (misura cambiata)
 *            X che cosa c'e' sotto il dito: f campo, i estensione collegamento, l collegamento, t testo, n niente
 *            J j z le schede (schede.h): gli altri eventi riguardano solo quella davanti
 *            Y byte del testo scelto, in web.clip | S un file che si scarica (vedi scarica.h)
 * GPL v2, come NetSurf. */
#include <poll.h>
#include <unistd.h>
#include <fcntl.h>
#include <errno.h>

static bool ipad;

/* in questa modalita' molti elementi non esistono */
#define fbtk_set_scroll_position(w, p) do { if (w) (fbtk_set_scroll_position)(w, p); } while (0)
#define fbtk_set_scroll_parameters(w, a, b, c, d) do { if (w) (fbtk_set_scroll_parameters)(w, a, b, c, d); } while (0)
#define fbtk_set_text(w, t) do { if (w) (fbtk_set_text)(w, t); } while (0)
#define fbtk_set_bitmap(w, b) do { if (w) (fbtk_set_bitmap)(w, b); } while (0)

static void ipad_send(const char *type, const char *text)
{
	char b[2100];
	int n, i;
	if (!ipad)
		return;
	n = snprintf(b, sizeof b - 1, "%s %s", type, text ? text : "");
	if (n > (int)sizeof b - 2)
		n = sizeof b - 2;
	for (i = 0; i < n; i++)
		if ((unsigned char)b[i] < 32)
			b[i] = ' ';
	b[n++] = '\n';
	for (i = 0; i < 100 && write(3, b, n) < 0 && errno == EAGAIN; i++)
		usleep(5000);
}
