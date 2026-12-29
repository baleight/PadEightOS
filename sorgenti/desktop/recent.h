// recent.h - app recenti: dito su dalla barra in basso e tenuto fermo, o due volte il tasto Home. Una scheda per app con la
// sua ultima immagine: un tocco la riapre dov'era, la crocetta la toglie e chiude i suoi programmi (browser, musica).
#define RC_MAX 6
#define RC_COLS (PORT ? 2 : 3)
#define RC_CW 288                               // scheda: titolo e crocetta in alto, sotto l'immagine (un quarto dello schermo)
#define RC_CH (PORT ? 280 : 226)
#define RC_X(i) ((W - RC_COLS * RC_CW - (RC_COLS - 1) * 28) / 2 + (i) % RC_COLS * (RC_CW + 28))
#define RC_Y(i) ((PORT ? 94 : 150) + (i) / RC_COLS * (RC_CH + (PORT ? 14 : 24)))
static struct { int id, sub, w, h; unsigned px[PG_AREA / 16]; } RC[RC_MAX];
static int rc_ord[RC_MAX] = {0, 1, 2, 3, 4, 5}, rc_n, rc_press = -1;     // rc_ord: dalla piu' recente; rc_press -2: il dito che l'ha aperta
static int rc_tile(int s)                       // la casella della Home a cui appartiene una schermata (0: nessuna)
{
    static const short t[][2] = {{S_SYS, B_SYS}, {S_FILE, B_FILE}, {S_NOTE, B_NOTE}, {S_NOTES, B_NOTE}, {S_NET, B_NET}, {S_WIFI, B_NET},
        {S_CLOCK, B_CLOCK}}; unsigned i;
    if (s == S_READ) s = rd_from;
    if (s == S_TABS || s == S_WSET) return B_NAVI;
    if (s == S_WEB) return wt_n && wt_tube(wt_cur) && ap_tile(B_TUBE) ? B_TUBE : B_NAVI;
    for (i = 0; i < sizeof t / sizeof t[0]; i++) if (t[i][0] == s) return t[i][1];
    return ap_of(s)->id && !strcmp(ap_of(s)->id, "navigatore") ? B_NAVI : ap_of(s)->home;       // Chrome e NetSurf: per chi usa l'iPad sono la stessa app
}
static void rc_via(void); static void rc_vera(int i); static void rc_keep(int to);
#include "anima.h"
static int rc_find(int id) { int i; for (i = 0; i < rc_n; i++) if (RC[rc_ord[i]].id == id) return i; return -1; }
static void rc_shot(int e)                      // lo schermo senza le barre, rimpicciolito quattro volte (media di 16 pixel)
{
    int w = W / 4, h = PG_H / 4, y;
    for (y = 0; y < h; y++) {
        int yy = TOPH + y * 4;
        const unsigned *r = A->row(yy); q_row(RC[e].px + y * w, r ? r : bb + yy * W, w);
    }
    RC[e].w = w; RC[e].h = h;
}
static void rc_keep(int to)                     // si lascia l'app (per la schermata "to"): in cima, con l'immagine di adesso
{
    int id = rc_tile(scr), i, e;
    if (!id || rc_on || (to != S_HOME && rc_tile(to == S_READ ? bk_from : to) == id)) return;
    if ((i = rc_find(id)) < 0) { i = rc_n < RC_MAX ? rc_n++ : RC_MAX - 1; RC[rc_ord[i]].id = id; RC[rc_ord[i]].w = 0; }
    for (e = rc_ord[i]; i > 0; i--) rc_ord[i] = rc_ord[i-1];
    rc_ord[0] = e; RC[e].sub = scr;
    if (!cc_on && !dlg_on && !locked && ra_md != RA_VA) rc_shot(e);           // sotto a un riquadro resta l'immagine di prima
}
static void rc_open(void)
{
    if (ra_md == RA_DITO) { rc_press = -1; ra_apri(); return; }
    if (rc_on || locked || dlg_on || scr == S_CAL) return;
    if (scr != S_HOME) ra_foto();
    rc_keep(S_HOME); cc_on = sl_who = 0; press = flash = 0; rc_press = -1; toast[0] = 0; rc_on = 1; ra_apri();
}
static void rc_via(void) { if (!rc_on) return; rc_on = 0; rc_press = -1; ra_ferma(); ra_libera(); inval_all(); }
static void rc_close(void) { if (!rc_on) return; ra_fine(); if (!rc_on) return; rc_press = -1; ra_torna(); }
static void rc_vera(int i)
{
    int e = rc_ord[i], id = RC[e].id, sub = RC[e].sub;
    if (id == rc_tile(scr)) { rc_via(); return; }         // e' quella sotto
    if (ap_tile(id) && ap_tile(id)->reopen(sub)) return;
    if (sub == S_NOTE) { go(S_NOTE); return; }     // la nota che era aperta, non l'elenco
    if (sub == S_READ && !bk_free && rc_tile(bk_from) == id) { bk_again(); return; }
    action(id);
}
static void rc_kill(int i)
{
    int e = rc_ord[i], id = RC[e].id, cur = id == rc_tile(scr);
    for (rc_n--; i < rc_n; i++) rc_ord[i] = rc_ord[i+1];
    rc_ord[rc_n] = e;
    if (cur) { go(S_HOME); rc_on = 1; rc_press = -1; }
    if (id == B_NAVI) { struct app *c = ap_id("navigatore"); if (w_pid) wt_drop(0); dl_drop(); hi_n = 0; if (c) c->close(); }
    if (ap_tile(id)) ap_tile(id)->close();
    if (!rc_n) rc_via();
    inval_all();
}
static int rc_hit(int x, int y)                 // la scheda sotto il dito, piu' 100 se e' la crocetta; -1 fuori
{
    int i;
    for (i = 0; i < rc_n; i++) if (x >= RC_X(i) && x < RC_X(i) + RC_CW && y >= RC_Y(i) && y < RC_Y(i) + RC_CH) return x >= RC_X(i) + RC_CW - 56 && y < RC_Y(i) + 48 ? 100 + i : i;
    return -1;
}
static void rc_down(int x, int y) { if (!rc_on) return; rc_press = rc_hit(x, y); if (rc_press >= 0) inval(RC_X(rc_press % 100), RC_Y(rc_press % 100), RC_CW, RC_CH); }
static void rc_up(int cancel)
{
    int p = rc_press;
    rc_press = -1; if (p == -2) return;
    if (p >= 0) inval(RC_X(p % 100), RC_Y(p % 100), RC_CW, RC_CH);
    if (cancel || rc_hit(tx, ty) != p) return;
    if (p < 0) rc_close(); else if (p >= 100) rc_kill(p - 100); else ra_vai(p);
}
static void rc_draw(void)
{
    int i, j, k, y;
    if (ra_md == RA_DITO || ra_nude) { ra_pagina(); return; }          // la pagina e il dito: le schede non ci sono ancora
    textc(&f_big, 0, PORT ? 40 : 76, W, 44, rc_n ? "App recenti" : "Nessuna app recente", OV(ON_SURFACE));
    textc(&f_txt, 0, PORT ? NAVY + 4 : 660, W, 30, rc_n ? "Tocca per riaprire, la crocetta per chiudere" : "Tocca lo schermo per tornare alla Home", OV(ON_SURFACE_VAR));
    for (i = 0; i < rc_n; i++) {
        int e = rc_ord[i], x = RC_X(i), w = RC[e].w, h = RC[e].h, px, py, via = ra_md && ra_i == i; const char *l = ""; unsigned bg = rc_press == i ? held(C(CARD), C(ON_SURFACE)) : C(CARD);
        y = RC_Y(i) + ra_dy;
        if (x >= cx1 || y >= cy1 || x + RC_CW <= cx0 || y + RC_CH <= cy0) continue;
        for (j = 0; j < home_n; j++) if (home_t[j].id == RC[e].id) l = home_t[j].l;
        rrect(x, y, RC_CW, RC_CH, 16, bg, 256);
        app_icon(RC[e].id, x + 12, y + 9, 30, 0); text(&f_lab, x + 52, y + (48 - f_lab.h) / 2, l, C(ON_SURFACE));
        if (rc_press == 100 + i) rrect(x + RC_CW - 44, y + 4, 40, 40, 20, C(ERROR_BOX), 256);
        sym(x + RC_CW - 36, y + 12, SY_close, rc_press == 100 + i ? C(ON_ERROR_BOX) : C(ON_SURFACE_VAR));
        if (via) continue;                      // la sua immagine e' in viaggio
        if (!w) { app_icon(RC[e].id, x + (RC_CW - 80) / 2, y + 48 + (RC_CH - 56 - 80) / 2, 80, 0); continue; }
        px = x + (RC_CW - w) / 2; py = y + 47 + (RC_CH - 54 - h) / 2;
        for (j = imax(0, cy0 - py); j < h && py + j < cy1; j++) { k = imax(0, cx0 - px); cpy32(bb + (py + j) * W + px + k, RC[e].px + j * w + k, imin(w, cx1 - px) - k); }
        frame(px, py, w, h, 8, bg);
    }
    ra_pagina();
}
