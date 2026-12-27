/* Ciclo della modalita' "ipad": incluso da gui.c dopo le funzioni che usa. */
static void widget_scroll_y(struct gui_window *gw, int y, bool abs);
#include "desktop/browser_private.h"
#include "framebuffer/tieni.h"
#include "framebuffer/scarica.h"

static void ipad_state(struct gui_window *gw)	/* manda solo cio' che cambia */
{
	struct browser_widget_s *w = fbtk_get_userpw(gw->browser);
	char s[3][64];
	int cw = 0, ch = 0, x = 0, y = 0, h = 0, i;
	bool c = fbtk_get_caret(gw->browser, &x, &y, &h);

	browser_window_get_extents(gw->bw, true, &cw, &ch);
	snprintf(s[0], 64, "%d %d", browser_window_back_available(gw->bw),
		 browser_window_forward_available(gw->bw));
	snprintf(s[1], 64, "%d %d", w->scrolly, max(0, ch - fbtk_get_height(gw->browser)));
	if (c)
		snprintf(s[2], 64, "1 %d %d %d", x - w->scrollx, y - w->scrolly, h);
	else
		snprintf(s[2], 64, "0 0 0 0");
	for (i = 0; i < 3; i++)
		if (strcmp(s[i], state_old[i])) {
			strcpy(state_old[i], s[i]);
			ipad_send(i == 0 ? "N" : i == 1 ? "P" : "C", s[i]);
		}
}

static void ipad_command(struct gui_window *gw, char *l)
{
	struct browser_widget_s *w = fbtk_get_userpw(gw->browser);
	struct browser_window *bw = gw->bw;
	int x = 0, y = 0, d = 0;
	char *s;

	switch (l[0]) {
	case 'n': case 'b': case 't': case 'x':		/* schede: numero, e poi l'indirizzo o quella che va davanti */
		x = strtol(l + 1, &s, 10);
		if (s == l + 1) x = -1;
		if (l[0] == 't') { if (x >= 0 && x < TAB_MAX && tab[x].gw != NULL) tab_show(x); else tab_list(); }
		else if (l[0] == 'x') tab_close(x, *s == ' ' ? atoi(s) : -1);
		else if (*s == ' ') { ipad_wait_net(); tab_open(x, s + 1, l[0] == 'b'); }
		break;
	case 'G': if (l[1] == ' ') { ipad_wait_net(); fb_url_enter(bw, l + 2); } break;
	case 'B': if (browser_window_back_available(bw)) browser_window_history_back(bw, false); break;
	case 'F': if (browser_window_forward_available(bw)) browser_window_history_forward(bw, false); break;
	case 'R':
		ipad_wait_net();
		if (bw->internal_nav && bw->loading_parameters.url != NULL) {	/* c'e' una pagina d'errore: si riprova l'indirizzo chiesto, non lei */
			struct nsurl *u = nsurl_ref(bw->loading_parameters.url);
			browser_window_navigate(bw, u, NULL, BW_NAVIGATE_HISTORY, NULL, NULL, NULL);
			nsurl_unref(u);
		} else
			browser_window_reload(bw, true);
		break;
	case 'S': browser_window_stop(bw); break;
	case 'A': dl_stop(); break;
	case 'T':
		if (sscanf(l + 1, "%d %d", &x, &y) != 2) break;
		x += w->scrollx; y += w->scrolly;
		browser_window_mouse_track(bw, 0, x, y);
		browser_window_mouse_click(bw, BROWSER_MOUSE_PRESS_1, x, y);
		browser_window_mouse_click(bw, BROWSER_MOUSE_CLICK_1, x, y);
		break;
	case 'I': case 'i': case 'e':
		if (sscanf(l + 1, "%d %d", &x, &y) != 2) break;
		if (l[0] == 'I') ipad_hold(gw, x, y); else ipad_hold_move(gw, x, y, l[0] == 'e');
		break;
	case 'c': ipad_hold_clear(gw); break;
	case 'V':
		if (sscanf(l + 1, "%d %d %d", &x, &y, &d) != 3) break;
		if (!browser_window_scroll_at_point(bw, x + w->scrollx, y + w->scrolly, 0, d))
			widget_scroll_y(gw, d, false);
		break;
	case 'H': widget_scroll_x(gw, atoi(l + 1), false); break;
	case 'K':
		d = atoi(l + 1);
		if (d > 0) browser_window_key_press(bw, d);
		break;
	case 'Z': {	/* Z percento [ax ay mx my]: cio' che stava in ax,ay va a finire in mx,my (punti della pagina) */
		int ax = 0, ay = 0, mx = 0, my = 0, n = sscanf(l + 1, "%d %d %d %d %d", &d, &ax, &ay, &mx, &my);
		if (n < 1 || d < 50 || d > 300) break;
		if (n == 5) {
			float k = d / 100.0f / browser_window_get_scale(bw);
			zoom_x = (int)((w->scrollx + ax) * k) - mx;
			zoom_y = (int)((w->scrolly + ay) * k) - my;
			zoom_due = 1;	/* si scorre quando la pagina e' stata ridisposta */
		}
		browser_window_set_scale(bw, d / 100.0f, true);
		break;
	}
	case 'W':
		if (sscanf(l + 1, "%d %d", &x, &y) != 2) break;
		if (framebuffer_resize(fbtk_get_nsfb(fbtk), x, y, febpp)) {
			char m[32];
			fewidth = x; feheight = y;
			fbtk_set_pos_and_size(fbtk, 0, 0, x, y);
			for (d = 0; d < TAB_MAX; d++) {
				if (tab[d].gw == NULL) continue;
				fbtk_set_pos_and_size(tab[d].gw->window, 0, 0, x, y);
				fbtk_set_pos_and_size(tab[d].gw->browser, 0, 0, x, y);
				tab[d].stale = d != tab_on;	/* le altre si ridispongono quando passano davanti */
			}
			snprintf(m, sizeof m, "%d %d", x, y);
			ipad_send("W", m);
			browser_window_schedule_reformat(bw);
			fbtk_request_redraw(fbtk);
		}
		break;
	case 'Q': fb_complete = true; break;
	}
}

static void ipad_run(void)
{
	static char buf[8192];
	static int have;

	fcntl(0, F_SETFL, fcntl(0, F_GETFL) | O_NONBLOCK);
	fcntl(3, F_SETFL, fcntl(3, F_GETFL) | O_NONBLOCK);
	while (!fb_complete) {
		struct pollfd p = { 0, POLLIN, 0 };
		int timeout = schedule_run(), n;
		char *s, *e;

		if (zoom_due == 2 && tab_on >= 0) {
			widget_scroll_x(TAB_GW, zoom_x, true);
			widget_scroll_y(TAB_GW, zoom_y, true);
			zoom_due = 3;
		}
		if (zoom_due == 1)
			zoom_due = 2;	/* al giro dopo, a ridisposizione fatta */
		if (fbtk_get_redraw_pending(fbtk))
			timeout = 0;
		poll(&p, 1, timeout);
		while ((n = read(0, buf + have, sizeof buf - 1 - have)) > 0) {
			have += n;
			buf[have] = 0;
			for (s = buf; (e = strchr(s, '\n')); s = e + 1) {
				*e = 0;
				if (tab_on >= 0) ipad_command(TAB_GW, s);
			}
			have -= s - buf;
			memmove(buf, s, have);
			if (have == sizeof buf - 1) have = 0;	/* riga assurda: via */
		}
		if (n == 0)
			fb_complete = true;	/* ipadui non c'e' piu' */
		if (tab_on < 0)
			break;
		fbtk_redraw(fbtk);
		if (zoom_due == 3) {
			ipad_send("Z", "1");
			zoom_due = 0;
		}
		ipad_state(TAB_GW);
		tab_tell();
	}
}
