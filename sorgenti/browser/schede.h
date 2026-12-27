/* Le schede di Internet: una finestra di NetSurf per scheda, tutte in questo processo. Si vede solo quella davanti; le altre
 * finiscono di caricare senza disegnare. Il numero di una scheda (0-7) lo sceglie ipadui e vale finche' resta aperta.
 *   comandi: n N url (nuova, davanti) | b N url (nuova, dietro) | t N (passa davanti) | x N [M] (chiude N; davanti va M, o l'ultima vista)
 *   eventi:  J davanti N N N... (tutte, in ordine di apertura) | j N 0/1 url titolo (sta caricando, dove, che pagina e')
 *            (0/1 e' -1 se il browser non l'ha aperta, o l'ha chiusa da solo: poi arriva J)
 *            z percento (ingrandimento di quella passata davanti: prima arrivano i suoi U, M e L, poi N, P e C)
 * Incluso da gui.c, prima di gui_window_create(). GPL v2, come NetSurf. */
#define TAB_MAX 8

static struct ipad_tab {
	struct gui_window *gw;
	char url[1000];			/* come nella barra dell'indirizzo */
	unsigned seen;			/* quando e' passata davanti */
	bool load, news, stale;		/* carica; c'e' da dirlo a ipadui; lo schermo ha cambiato misura mentre era dietro */
} tab[TAB_MAX];
static int tab_ord[TAB_MAX], tab_n, tab_on = -1;
static int tab_new;			/* il numero della prossima */
static bool tab_behind;			/* che nasce dietro */
static unsigned tab_clock;
static char state_old[3][64];		/* vedi ipad_state() */
static int zoom_due, zoom_x, zoom_y;	/* dopo un Z con punto: 1 da ridisporre, 2 da scorrere, 3 da annunciare */

#define TAB_GW (tab[tab_on].gw)

static void gui_window_remove_caret(struct gui_window *g);
static void ipad_hold_clear(struct gui_window *gw);
static unsigned long long dl_free(void);

static int tab_find(const struct gui_window *g)
{
	int i;
	for (i = 0; i < TAB_MAX; i++)
		if (g != NULL && tab[i].gw == g)
			return i;
	return -1;
}

static void tab_list(void)
{
	char s[64];
	int i, n = snprintf(s, sizeof s, "%d", tab_on);
	for (i = 0; i < tab_n; i++)
		n += snprintf(s + n, sizeof s - n, " %d", tab_ord[i]);
	ipad_send("J", s);
}

static void tab_gone(int i)
{
	char s[24];
	snprintf(s, sizeof s, "%d -1", i);
	ipad_send("j", s);
}

static const char *tab_name(int i)
{
	const char *t = browser_window_get_title(tab[i].gw->bw);
	return t != NULL ? t : "";
}

static void tab_tell(void)		/* a ogni giro: le schede che sono cambiate */
{
	char s[2000];
	int i;
	for (i = 0; i < TAB_MAX; i++)
		if (tab[i].gw != NULL && tab[i].news) {
			tab[i].news = false;
			snprintf(s, sizeof s, "%d %d %s %s", i, tab[i].load, tab[i].url[0] ? tab[i].url : "about:blank", tab_name(i));
			ipad_send("j", s);
		}
}

static void tab_url(struct gui_window *g, const char *u)
{
	int i = tab_find(g);
	if (i < 0)
		return;
	snprintf(tab[i].url, sizeof tab[i].url, "%s", u);
	tab[i].news = true;
	if (i == tab_on)
		ipad_send("U", u);
}
static void tab_title(struct gui_window *g, const char *t)
{
	int i = tab_find(g);
	if (i < 0)
		return;
	tab[i].news = true;
	if (i == tab_on)
		ipad_send("M", t);
}
static void tab_load(struct gui_window *g, bool on)
{
	int i = tab_find(g);
	if (i < 0)
		return;
	tab[i].load = on;
	tab[i].news = true;
	if (i == tab_on)
		ipad_send("L", on ? "1" : "0");
}

static void tab_swap(int i)		/* i va al posto di quella davanti */
{
	if (tab_on >= 0) {
		ipad_hold_clear(TAB_GW);
		gui_window_remove_caret(TAB_GW);
		fbtk_set_mapping(TAB_GW->window, false);
	}
	tab_on = i;
	tab[i].seen = ++tab_clock;
	zoom_due = 0;
	memset(state_old, 0, sizeof state_old);
	tab_list();
}

static bool tab_add(struct gui_window *gw)	/* NetSurf ha aperto una finestra; no: resta dietro */
{
	int i = tab_new;

	memset(&tab[i], 0, sizeof tab[i]);
	tab[i].gw = gw;
	tab_ord[tab_n++] = i;
	if (tab_behind && tab_on >= 0) {
		tab_list();
		return false;
	}
	tab_swap(i);
	return true;
}

static void tab_show(int i)
{
	struct browser_widget_s *w;
	char s[12];

	if (i != tab_on)
		tab_swap(i);
	w = fbtk_get_userpw(TAB_GW->browser);
	w->scrollx += w->panx;		/* se si e' spostata mentre era dietro, non c'e' niente da copiare: si ridisegna */
	w->scrolly += w->pany;
	w->panx = w->pany = 0;
	w->pan_required = false;
	fbtk_set_mapping(TAB_GW->window, true);
	fb_queue_redraw(TAB_GW->browser, 0, 0, fbtk_get_width(TAB_GW->browser), fbtk_get_height(TAB_GW->browser));
	if (tab[i].stale) {
		tab[i].stale = false;
		browser_window_schedule_reformat(TAB_GW->bw);
	}
	if (browser_window_refresh_url_bar(TAB_GW->bw) != NSERROR_OK)	/* manda U */
		ipad_send("U", tab[i].url);
	ipad_send("M", tab_name(i));
	ipad_send("L", tab[i].load ? "1" : "0");
	snprintf(s, sizeof s, "%d", (int)(browser_window_get_scale(TAB_GW->bw) * 100 + 0.5f));
	ipad_send("z", s);
}

static void tab_open(int i, const char *u, bool behind)
{
	nserror err;
	nsurl *url;

	if (i < 0 || i >= TAB_MAX || tab[i].gw != NULL) {
		tab_list();
		return;
	}
	if (dl_free() < (12 << 20)) {
		ipad_send("E", "Memoria quasi piena: chiudi una scheda");
		tab_gone(i);
		tab_list();
		return;
	}
	if ((err = nsurl_create(u, &url)) == NSERROR_OK) {
		tab_new = i;
		tab_behind = behind;
		err = browser_window_create(BW_CREATE_HISTORY, url, NULL, NULL, NULL);
		nsurl_unref(url);
	}
	if (err != NSERROR_OK) {
		ipad_send("E", messages_get_errorcode(err));
		tab_gone(i);
		tab_list();
	} else if (i == tab_on) {
		ipad_send("z", "100");
	}
}

static void tab_close(int i, int to)
{
	int k;

	if (i < 0 || i >= TAB_MAX || tab[i].gw == NULL || tab_n < 2) {
		tab_list();
		return;
	}
	if (i == tab_on) {
		if (to < 0 || to >= TAB_MAX || to == i || tab[to].gw == NULL)
			for (k = 0, to = -1; k < tab_n; k++)
				if (tab_ord[k] != i && (to < 0 || tab[tab_ord[k]].seen >= tab[to].seen))
					to = tab_ord[k];
		tab_show(to);
	}
	browser_window_destroy(tab[i].gw->bw);	/* chiama tab_del() */
	tab_list();
}

static void tab_void(void *p)		/* era solo per un file che si scarica: resterebbe bianca */
{
	int i = tab_find(p);
	if (i >= 0 && tab_n > 1 && !browser_window_has_content(tab[i].gw->bw)) {
		tab_gone(i);
		tab_close(i, -1);
	}
}

static void tab_del(struct gui_window *gw)	/* NetSurf sta chiudendo la finestra */
{
	int i = tab_find(gw), k;

	framebuffer_schedule(-1, tab_void, gw);
	if (i < 0)
		return;
	for (k = 0; k < tab_n && tab_ord[k] != i; k++)
		;
	for (tab_n--; k < tab_n; k++)
		tab_ord[k] = tab_ord[k + 1];
	tab[i].gw = NULL;
	if (i == tab_on)
		tab_on = -1;
}

static void tab_end(void)
{
	while (tab_n > 0)
		browser_window_destroy(tab[tab_ord[tab_n - 1]].gw->bw);
}
