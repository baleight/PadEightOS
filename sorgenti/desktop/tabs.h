// tabs.h - le schede di Internet: piu' pagine aperte insieme, nello stesso browser (../browser/schede.h). Il pulsante col loro numero
// apre la schermata S_TABS, con l'ultima immagine di ognuna. YouTube ha la sua, cosi' non prende il posto della pagina aperta.
#define WT_MAX 8
#define WT_CW (W / 4 + 16)                      // un cartellino: titolo e crocetta, sotto l'immagine (un quarto della pagina)
#define WT_CH (PG_H / 4 + 44)
#define WT_GX ((W - 3 * WT_CW) / 4)
#define WT_GY ((PG_H - 3 * WT_CH) / 4)
static struct { char u[200], t[100]; int par, load; unsigned seen; short w, h; unsigned px[PG_AREA / 16]; } wt[WT_MAX];      // par: la scheda da cui e' nata; -1 nessuna; -2 un'altra app ("Indietro", dalla sua prima pagina, la chiude)
static int wt_ord[WT_MAX], wt_n, wt_cur, wt_ok; static unsigned wt_clock; static long wt_wait;    // wt_wait: da quando si aspetta che il browser disegni quella davanti (wt_ok: ha risposto)
static void q_row(unsigned *d, const unsigned *r, int w)        // una riga di un'immagine rimpicciolita quattro volte (media di 16 pixel)
{
    int x, i, k;
    for (x = 0; x < w; x++, r += 4) {
        const unsigned *p = r; unsigned rb = 0, g = 0;
        for (k = 0; k < 4; k++, p += W) for (i = 0; i < 4; i++) { rb += p[i] & 0xff00ff; g += p[i] & 0xff00; }
        *d++ = (rb >> 4 & 0xff00ff) | (g >> 4 & 0xff00);
    }
}
static int wt_has(int i) { int k; for (k = 0; k < wt_n; k++) if (wt_ord[k] == i) return 1; return 0; }
static int wt_tube(int i) { return !strncmp(wt[i].u, TUBE, sizeof TUBE - 1); }
static int wt_last(int tube)                    // l'ultima vista fra quelle di YouTube (o fra le altre); -1 = non ce n'e'
{
    int k, i, b = -1;
    for (k = 0; k < wt_n; k++) { i = wt_ord[k]; if (wt_tube(i) == tube && (b < 0 || i == wt_cur || (b != wt_cur && wt[i].seen >= wt[b].seen))) b = i; }
    return b;
}
static void wt_shot(void)                       // la pagina davanti, com'e' adesso
{
    int y, w = W / 4, h = W_PH / 4;
    if (!w_pid || !w_px || w_pw != W || wt_wait || w_zk != 256) return;
    for (y = 0; y < h; y++) q_row(wt[wt_cur].px + y * w, w_px + y * 4 * W, w);
    wt[wt_cur].w = w; wt[wt_cur].h = h;
}
static void wt_front(int i)                     // da qui in poi si parla della scheda i
{
    wt_cur = i; wt[i].seen = ++wt_clock; wt_ok = 0; wt_wait = t_ms ? t_ms : 1; w_nav = 1; w_edit = w_touch = w_drag = w_hold = w_v = w_wx = w_wy = w_off = 0; w_zk = 256; w_zt = 0;
    w_max = w_pos = w_back = w_fwd = w_vuota = 0; w_bl = t_ms + 2500; inval_all();
}
static void wt_boot(const char *u)              // il browser e' appena partito: una scheda sola
{ wt_n = 1; wt_ord[0] = wt_cur = 0; wt_wait = 0; wt[0].par = -1; wt[0].load = 1; wt[0].w = 0; wt[0].t[0] = 0; wt[0].seen = ++wt_clock; strlcpy(wt[0].u, u, sizeof wt[0].u); }
static void wt_show(int i)
{
    char c[16];
    if (i != wt_cur) {
        wt_shot(); snprintf(c, sizeof c, "t %d\n", i); w_cmd(c); wt_front(i);
        v_left = !strncmp(wt[i].u, TUBE "/guarda?", sizeof TUBE + 7);              // sta ancora tornando ai risultati
    }
    w_edit = 0; if (scr != S_WEB) go(S_WEB);
}
static int wt_new(const char *url, int front, int par)          // -1: non c'e' piu' posto
{
    static char c[2200]; int i;
    for (i = 0; i < WT_MAX && wt_has(i); i++) ;
    if (i == WT_MAX) return -1;
    if (front) wt_shot();
    snprintf(c, sizeof c, "%c %d %s\n", front ? 'n' : 'b', i, url); w_cmd(c);
    strlcpy(wt[i].u, url, sizeof wt[i].u); wt[i].t[0] = 0; wt[i].w = 0; wt[i].par = par; wt[i].load = 1; wt[i].seen = 0; wt_ord[wt_n++] = i;
    if (front) { wt_front(i); w_load = 1; v_left = 0; } else inval(0, NAVY, W, NAVH);
    return i;
}
static void wt_close(int i)
{
    char c[24]; int k, to = -1, p = wt[i].par, last = wt_n < 2;
    if (!wt_has(i)) return;
    if (last) { w_homepage(); wt_new("file://" HOMEPG, 1, -1); }                   // al suo posto la pagina iniziale
    else if (i == wt_cur) {
        if (p >= 0 && wt_has(p)) to = p; else for (k = 0; k < wt_n; k++) if (wt_ord[k] != i && (to < 0 || wt[wt_ord[k]].seen >= wt[to].seen)) to = wt_ord[k];
    }
    snprintf(c, sizeof c, "x %d %d\n", i, to); w_cmd(c);
    for (k = 0; wt_ord[k] != i; k++) ;
    for (wt_n--; k < wt_n; k++) wt_ord[k] = wt_ord[k+1];
    for (k = 0; k < WT_MAX; k++) if (wt[k].par == i) wt[k].par = -1;               // il numero si riusa
    if (to >= 0) wt_front(to);
    if (last) go(S_WEB); else inval_all();
}
static void wt_leave(void) { if (w_pid && wt_n > 1 && wt[wt_cur].par == -2) wt_close(wt_cur); }     // l'aveva aperta un'altra app: ci si torna, e non resta li'
static void wt_drop(int tube)                   // Internet o YouTube si chiude dalle app recenti: via le sue schede
{
    int k, o = 0;
    for (k = 0; k < wt_n; k++) o += wt_tube(wt_ord[k]) != tube;
    if (!o) { kill(w_pid, SIGTERM); return; }   // decine di MB di RAM
    for (k = wt_n - 1; k >= 0; k--) if (wt_tube(wt_ord[k]) == tube) wt_close(wt_ord[k]);
}
static void wt_event(char t, const char *s)     // J e j del browser
{
    int i = atoi(s), k; const char *e;
    if (i < 0 || i >= WT_MAX) return;
    if (t == 'J') {
        for (k = 0, s = skip(s, 1); *s && k < WT_MAX; s = skip(s, 1)) wt_ord[k++] = atoi(s) & (WT_MAX - 1);
        wt_n = k;
        if (i == wt_cur) wt_ok = 1; else if (!wt_wait || t_ms - wt_wait > 3000) { wt_front(i); wt_ok = 1; }       // l'ha cambiata lui: un file scaricato non lascia una scheda bianca
    } else {
        if (atoi(skip(s, 1)) < 0) { if (i == wt_cur) wt_wait = 0; return; }        // non l'ha aperta, o l'ha chiusa lui: subito dopo arriva J
        wt[i].load = atoi(skip(s, 1)); s = skip(s, 2); for (e = s; *e && *e != ' '; e++) ;
        k = imin(e - s, (int)sizeof wt[0].u - 1); memcpy(wt[i].u, s, k); wt[i].u[k] = 0;
        strlcpy(wt[i].t, skip(e, 0), sizeof wt[0].t); for (k = strlen(wt[i].t); k > 90 && (wt[i].t[k-1] & 0x80); k--) wt[i].t[k-1] = 0;     // niente mezze lettere in fondo
    }
    if (scr == S_TABS) inval_all(); else if (scr == S_WEB) inval(0, NAVY, W, NAVH);
}

// ---------------------------------------------------------- la schermata
static int wt_y0(void) { int r = imin(wt_n, WT_MAX) / 3 + 1; return TOPH + (PG_H - r * WT_CH - (r - 1) * WT_GY) / 2; }
#define WT_X(k) (WT_GX + (k) % 3 * (WT_CW + WT_GX))
#define WT_Y(k) (wt_y0() + (k) / 3 * (WT_CH + WT_GY))
static void wt_host(char *o, int n, const char *u)              // il nome del sito
{
    const char *p = strstr(u, "://"); int k = 0;
    if (!strncmp(u, "file:", 5) || !strncmp(u, "about:", 6)) { strlcpy(o, "Pagina iniziale", n); return; }
    p = p ? p + 3 : u; if (!strncmp(p, "www.", 4)) p += 4;
    while (*p && *p != '/' && *p != '?' && k < n - 1) o[k++] = *p++;
    o[k] = 0;
}
static void wt_layout(void)
{
    int k;
    nav(B_WTNEW, 292, 170, wt_n < WT_MAX ? ST_ACC : ST_DIS, SY_add "  Nuova scheda");
    for (k = 0; k < wt_n; k++) { add(B_ROW + 50 + k, WT_X(k) + WT_CW - 52, WT_Y(k), 52, 44, ST_ROW, ""); add(B_ROW + k, WT_X(k), WT_Y(k), WT_CW, WT_CH, ST_ROW, ""); }
    if (wt_n < WT_MAX) add(B_ROW + 49, WT_X(k), WT_Y(k), WT_CW, WT_CH, ST_ROW, "");
}
static void wt_draw(void)
{
    int k, j, i, x, y, w, h, px, py, q; char b[80]; unsigned bg, fg;
    for (k = 0; k <= wt_n && k <= WT_MAX; k++) {
        x = WT_X(k); y = WT_Y(k);
        if (x - 4 >= cx1 || y - 4 >= cy1 || x + WT_CW + 4 <= cx0 || y + WT_CH + 4 <= cy0) continue;
        if (k == wt_n) {                        // l'ultimo: una nuova
            if (wt_n == WT_MAX) break;
            veil(B_ROW + 49, x, y, WT_CW, WT_CH, 16); edge(x, y, WT_CW, WT_CH, 16, 1, C(OUTLINE));
            badge_t(x + WT_CW / 2 - 20, y + WT_CH / 2 - 40, SY_add, TN_MAIN); textc(&f_lab, x, y + WT_CH / 2 + 10, WT_CW, 30, "Nuova scheda", C(ON_SURFACE)); continue;
        }
        i = wt_ord[k]; w = wt[i].w; h = wt[i].h;
        bg = i == wt_cur ? C(PRIMARY_BOX) : C(CARD); fg = i == wt_cur ? C(ON_PRIMARY_BOX) : C(ON_SURFACE); if (press == B_ROW + k && press_in) bg = held(bg, fg);
        if (i == wt_cur) rrect(x - 4, y - 4, WT_CW + 8, WT_CH + 8, 20, C(PRIMARY), 256);
        rrect(x, y, WT_CW, WT_CH, 16, bg, 256);
        wt_host(b, sizeof b, wt[i].u);
        text(&f_lab, x + 14, y + (38 - f_lab.h) / 2 + 1, clip(&f_lab, wt[i].t[0] && strncmp(wt[i].t, "http", 4) ? wt[i].t : wt[i].load ? "Carico..." : b, WT_CW - 64), fg);
        q = press == B_ROW + 50 + k && press_in; if (q) rrect(x + WT_CW - 42, y + 2, 36, 36, 18, C(ERROR_BOX), 256);
        sym(x + WT_CW - 36, y + 8, SY_close, q ? C(ON_ERROR_BOX) : fg);
        px = x + 8; py = y + 38;
        if (w != W / 4) { rrect(px, py, W / 4, PG_H / 4, 8, C(BOX_HIGH), 256); textc(&f_txt, px, py, W / 4, PG_H / 4, clip(&f_txt, b, W / 4 - 16), C(ON_SURFACE_VAR)); continue; }
        for (j = imax(0, cy0 - py); j < h && py + j < cy1; j++) if ((q = imax(0, cx0 - px)) < imin(w, cx1 - px)) cpy32(bb + (py + j) * W + px + q, wt[i].px + j * w + q, imin(w, cx1 - px) - q);
        frame(px, py, w, h, 8, bg);
    }
}
static void wt_blur(int bot)                    // intanto che il browser disegna: l'ultima immagine, ingrandita, o una pagina bianca
{
    int x, y, w = wt[wt_cur].w; const unsigned *s; unsigned *d;
    if (w != W / 4) { fill(0, W_TOP, W, bot - W_TOP, C(SURFACE)); return; }
    for (y = imax(cy0, W_TOP); y < imin(cy1, bot); y++) { s = wt[wt_cur].px + (y - W_TOP + w_off) / 4 * w; d = bb + y * W; for (x = cx0; x < cx1; x++) d[x] = s[x / 4]; }
}
static int wt_action(int id)
{
    int k = id - B_ROW;
    if (scr == S_TABS && k >= 0) {
        if (k == 49) id = B_WTNEW; else if (k >= 50 && k < 50 + wt_n) { wt_close(wt_ord[k - 50]); return 1; } else { if (k < wt_n) wt_show(wt_ord[k]); return 1; }
    }
    if (id == B_WTAB) { w_edit = 0; wt_shot(); go(S_TABS); return 1; }
    if (id == B_WTNEW) { w_homepage(); if (wt_new(ws_first(), 1, -1) < 0) say("Ci sono già 8 schede: chiudine una"); else go(S_WEB); return 1; }
    return 0;
}
