/* Dito tenuto fermo sulla pagina (comandi I, i, e, c di ipadui): sotto c'e' un campo, un'immagine, un collegamento o un testo.
 * Il testo si sceglie a parole intere e finisce in web.clip; l'immagine in web.img, accanto al file dello schermo.
 * Incluso da ipad_run.h. GPL v2, come NetSurf. */
#include <ctype.h>
#include <limits.h>
#include <zlib.h>
#include "netsurf/content.h"
#include "content/hlcache.h"
#include "content/content.h"
#include "desktop/gui_internal.h"
#include "desktop/scrollbar.h"
#include "desktop/selection.h"
#include "netsurf/layout.h"
#include "html/box.h"
#include "html/font.h"
#include "html/private.h"

static unsigned hold_a, hold_b;		/* la parola da cui si e' partiti */
static int hold_c0, hold_c1;		/* la sua colonna */
static html_content *hold_in;		/* la pagina in cui si sta scegliendo */

static bool hold_save(const char *name, const void *d, size_t n)
{
	const char *p = getenv("NSIPAD_SHM"), *s = p ? strrchr(p, '/') : NULL;
	char f[300];
	FILE *o;
	bool ok;

	snprintf(f, sizeof f, "%.*s/%s", s ? (int)(s - p) : 4, s ? p : "/tmp", name);
	if ((o = fopen(f, "wb")) == NULL)
		return false;
	ok = fwrite(d, 1, n, o) == n;
	return fclose(o) == 0 && ok;
}

static uint8_t *hold_chunk(uint8_t *o, const char *type, const uint8_t *d, uint32_t n)
{
	uint32_t c;
	int i;
	for (i = 0; i < 4; i++)
		o[i] = n >> (24 - 8 * i);
	memcpy(o + 4, type, 4);
	if (n)
		memcpy(o + 8, d, n);
	c = crc32(0, o + 4, n + 4);
	for (i = 0; i < 4; i++)
		o[8 + n + i] = c >> (24 - 8 * i);
	return o + 12 + n;
}

static bool hold_png(struct bitmap *bm)	/* GIF e altri formati: si salva quello che si vede */
{
	int w = 0, h = 0, stride = 0, x, y;
	enum nsfb_format_e fmt = NSFB_FMT_ANY;
	uint8_t *p = NULL, *raw, *z, *o, *e, ih[13] = {0};
	uLongf zl;
	bool ok = false;

	nsfb_get_geometry((nsfb_t *)bm, &w, &h, &fmt);
	nsfb_get_buffer((nsfb_t *)bm, &p, &stride);
	if (p == NULL || w < 1 || h < 1 || w > 4096 || h > 4096 || w * h > 4 << 20)
		return false;
	zl = compressBound((w * 3 + 1) * h);
	raw = malloc((w * 3 + 1) * h);
	z = malloc(zl);
	o = malloc(zl + 100);
	if (raw != NULL && z != NULL && o != NULL) {
		for (y = 0, e = raw; y < h; y++)
			for (*e++ = 0, x = 0; x < w; x++) {
				const uint8_t *c = p + y * stride + x * 4;
				int a = fmt == NSFB_FMT_ABGR8888 ? c[3] : 255, i;
				for (i = 0; i < 3; i++)
					*e++ = (c[i] * a + 255 * (255 - a)) / 255;
			}
		if (compress2(z, &zl, raw, e - raw, 3) == Z_OK) {
			for (x = 0; x < 4; x++) {
				ih[x] = w >> (24 - 8 * x);
				ih[4 + x] = h >> (24 - 8 * x);
			}
			ih[8] = 8;
			ih[9] = 2;
			memcpy(o, "\x89PNG\r\n\x1a\n", 8);
			e = hold_chunk(o + 8, "IHDR", ih, 13);
			e = hold_chunk(e, "IDAT", z, zl);
			e = hold_chunk(e, "IEND", NULL, 0);
			ok = hold_save("web.img", o, e - o);
		}
	}
	free(raw);
	free(z);
	free(o);
	return ok;
}

static const char *hold_image(struct hlcache_handle *h)	/* la salva; torna l'estensione, o NULL */
{
	size_t n = 0;
	const uint8_t *d = content_get_source_data(h, &n);
	struct bitmap *bm;

	if (content_get_width(h) < 24 || content_get_height(h) < 24)
		return NULL;		/* segnalini e puntini */
	if (d != NULL && n > 8 && n <= 8 << 20) {
		if (d[0] == 0xff && d[1] == 0xd8)
			return hold_save("web.img", d, n) ? "jpg" : NULL;
		if (memcmp(d, "\x89PNG", 4) == 0)
			return hold_save("web.img", d, n) ? "png" : NULL;
	}
	bm = content_get_bitmap(h);
	return bm != NULL && hold_png(bm) ? "png" : NULL;
}

static html_content *hold_html(struct browser_window *bw)
{
	struct hlcache_handle *h = browser_window_has_content(bw) ? browser_window_get_content(bw) : NULL;
	if (h == NULL || content_get_type(h) != CONTENT_HTML)
		return NULL;
	return (html_content *)hlcache_handle_get_content(h);
}

/* Il testo piu' vicino al dito: prima la riga alla sua altezza, dentro la colonna da cui si e' partiti. La scelta di NetSurf
 * (box_pick_text_box) nelle pagine a colonne, o con figure a lato, saltava all'inizio della pagina. I testi che non si vedono
 * (menu chiusi, scritte per chi usa la voce) non contano. */
struct hold_near {
	int x, y;		/* il dito, nella pagina */
	int c0, c1;		/* la colonna di partenza (c1 0 = qualsiasi) */
	long best;
	struct box *b;
	int bx, b0, b1;
};
static bool hold_clip(const struct box *c, int x, int y, struct rect *r)	/* cio' che si vede dentro c; no = niente */
{
	css_computed_clip_rect cr;

	if (c->style == NULL)
		return true;
	if (css_computed_overflow_x(c->style) != CSS_OVERFLOW_VISIBLE) {
		r->x0 = max(r->x0, x);
		r->x1 = min(r->x1, x + c->padding[LEFT] + c->width + c->padding[RIGHT]);
	}
	if (css_computed_overflow_y(c->style) != CSS_OVERFLOW_VISIBLE) {
		r->y0 = max(r->y0, y);
		r->y1 = min(r->y1, y + c->padding[TOP] + c->height + c->padding[BOTTOM]);
	}
	if (css_computed_position(c->style) == CSS_POSITION_ABSOLUTE && css_computed_clip(c->style, &cr) == CSS_CLIP_RECT)
		return false;
	return r->x1 - r->x0 > 3 && r->y1 - r->y0 > 3;
}
static void hold_walk(struct box *box, int bx, int by, int fx, int fy, int c0, int c1, struct rect clip, struct hold_near *n)
{
	struct box *c;

	if (box->type == BOX_INLINE_CONTAINER) {
		c0 = bx;
		c1 = bx + box->width;
	}
	for (c = box->children; c != NULL; c = c->next) {
		bool fl = c->type == BOX_FLOAT_LEFT || c->type == BOX_FLOAT_RIGHT;
		int x = (fl ? fx : bx) + c->x, y = (fl ? fy : by) + c->y, w = c->width + c->space, h = c->height;
		struct rect r = clip;

		if (c->text == NULL && !hold_clip(c, x, y, &r))
			continue;
		x -= scrollbar_get_offset(c->scroll_x);
		y -= scrollbar_get_offset(c->scroll_y);
		if (c->text != NULL && c->length != 0 && c->object == NULL && x < r.x1 && x + w > r.x0 && y < r.y1 && y + h > r.y0
				&& (c->style == NULL || css_computed_visibility(c->style) == CSS_VISIBILITY_VISIBLE)) {
			long dx = n->x < x ? x - n->x : n->x >= x + w ? n->x - x - w + 1 : 0;
			long dy = n->y < y ? y - n->y : n->y >= y + h ? n->y - y - h + 1 : 0;
			long cost = dy * 4096 + dx;
			if (cost != 0 && n->c1 != 0 && (c1 <= n->c0 || c0 >= n->c1))
				cost += 1L << 28;
			if (cost < n->best) {
				n->best = cost;
				n->b = c;
				n->bx = x;
				n->b0 = c0;
				n->b1 = c1;
			}
		}
		hold_walk(c, x, y, c->float_children ? x : fx, c->float_children ? y : fy, c0, c1, r, n);
	}
}
static bool hold_pick(html_content *h, int x, int y, struct hold_near *n, unsigned *at)
{
	struct rect all = { -100000, -100000, INT_MAX / 2, INT_MAX / 2 };
	plot_font_style_t fs;
	size_t i = 0;
	int px;

	n->x = x;
	n->y = y;
	n->b = NULL;
	n->best = LONG_MAX;
	if (h->layout == NULL)
		return false;
	hold_walk(h->layout, h->layout->x, h->layout->y, h->layout->x, h->layout->y, 0, 0, all, n);
	if (n->b == NULL)
		return false;
	font_plot_style_from_css(&h->unit_len_ctx, n->b->style, &fs);
	if (guit->layout->position(&fs, n->b->text, n->b->length, x > n->bx ? x - n->bx : 0, &i, &px) != NSERROR_OK)
		return false;
	*at = n->b->byte_offset + min(i, n->b->length);
	return true;
}
static bool hold_wc(const struct box *b, unsigned at)	/* il byte e' di una parola */
{
	unsigned char c = at >= b->byte_offset && at < b->byte_offset + b->length ? b->text[at - b->byte_offset] : 0;
	return c >= 128 || isalnum(c);
}

static void ipad_hold(struct gui_window *gw, int x, int y)
{
	struct browser_widget_s *w = fbtk_get_userpw(gw->browser);
	struct browser_window *bw = gw->bw;
	struct browser_window_features f;
	html_content *h = hold_html(bw);
	const char *link = "", *ext;
	char s[2048];
	struct hold_near n = { 0 };
	unsigned at;

	x += w->scrollx;
	y += w->scrolly;
	memset(&f, 0, sizeof f);
	if (browser_window_get_features(bw, x, y, &f) != NSERROR_OK)
		memset(&f, 0, sizeof f);
	if (f.form_features == CTX_FORM_TEXT) {
		ipad_send("X", "f");
		return;
	}
	if (f.link != NULL)
		link = nsurl_access(f.link);
	if (f.object != NULL && content_get_type(f.object) == CONTENT_IMAGE && (ext = hold_image(f.object)) != NULL) {
		snprintf(s, sizeof s, "i %s %s", ext, link);
		ipad_send("X", s);
		return;
	}
	if (*link) {
		snprintf(s, sizeof s, "l %s", link);
		ipad_send("X", s);
		return;
	}
	hold_c1 = 0;
	hold_in = NULL;
	if (h == NULL || h->sel == NULL || !hold_pick(h, x, y, &n, &at) || n.best >= 12 * 4096 || n.best % 4096 >= 16) {
		ipad_send("X", "n");
		return;
	}
	if (n.b->href != NULL) {	/* il dito era appena fuori dal collegamento */
		snprintf(s, sizeof s, "l %s", nsurl_access(n.b->href));
		ipad_send("X", s);
		return;
	}
	if (!hold_wc(n.b, at) && hold_wc(n.b, at - 1))
		at--;
	hold_a = hold_b = min(at, n.b->byte_offset + n.b->length - 1);
	while (hold_wc(n.b, hold_a) && hold_wc(n.b, hold_a - 1))
		hold_a--;
	do
		hold_b++;
	while (hold_wc(n.b, hold_b - 1) && hold_wc(n.b, hold_b));
	hold_c0 = n.b0;
	hold_c1 = n.b1;
	hold_in = h;
	selection_set_position(h->sel, hold_a, hold_b);
	ipad_send("X", "t");
}

static size_t hold_tidy(char *t)	/* spazi fissi e segni invisibili: nelle note darebbero fastidio */
{
	unsigned char *i = (unsigned char *)t, *o = i;

	while (*i <= ' ' && *i != 0)
		i++;
	while (*i != 0) {
		if (i[0] == 0xc2 && (i[1] == 0xa0 || i[1] == 0xad)) {
			if (i[1] == 0xa0)
				*o++ = ' ';
			i += 2;
		} else if (i[0] == 0xe2 && i[1] == 0x80 && i[2] >= 0x8b && i[2] <= 0x8f) {
			i += 3;
		} else {
			*o++ = *i++;
		}
	}
	while (o > (unsigned char *)t && o[-1] <= ' ')
		o--;
	*o = 0;
	return o - (unsigned char *)t;
}

static void ipad_hold_move(struct gui_window *gw, int x, int y, bool end)
{
	struct browser_widget_s *w = fbtk_get_userpw(gw->browser);
	html_content *h = hold_html(gw->bw);
	struct hold_near n = { .c0 = hold_c0, .c1 = hold_c1 };
	unsigned at, a = hold_a, b = hold_b;
	char *t, s[24];
	size_t l = 0;

	if (h == NULL || h != hold_in || h->sel == NULL) {	/* la pagina e' cambiata */
		if (end)
			ipad_send("Y", "0");
		return;
	}
	if (hold_pick(h, x + w->scrollx, y + w->scrolly, &n, &at)) {
		if (at < hold_a)
			for (a = at; hold_wc(n.b, a) && hold_wc(n.b, a - 1); )
				a--;
		else if (at > hold_b)
			for (b = at; hold_wc(n.b, b - 1) && hold_wc(n.b, b); )
				b++;
	}
	selection_set_position(h->sel, a, b);
	if (!end)
		return;
	hold_in = NULL;
	if ((t = selection_get_copy(h->sel)) != NULL) {
		l = hold_tidy(t);
		if (l != 0 && !hold_save("web.clip", t, l))
			l = 0;
		free(t);
	}
	snprintf(s, sizeof s, "%zu", l);
	ipad_send("Y", s);
}

static void ipad_hold_clear(struct gui_window *gw)
{
	html_content *h = hold_html(gw->bw);
	if (h != NULL && h->sel != NULL)
		selection_clear(h->sel, true);
	hold_in = NULL;
}
