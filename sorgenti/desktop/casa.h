// casa.h - la Home a pagine: venti icone l'una (5 x 4, in verticale 4 x 5), si gira col dito e i pallini dicono dove si e'. Le caselle sono i bottoni
// ST_TILE: ferma ci sono quelle della sua pagina, mentre si muove quelle delle due che si vedono. In basso resta libero dove nelle app c'e' "Home":
// un tocco in piu' non deve aprire un'app.
enum { B_CASA = B_ROW + 700 };                  // i pallini: B_CASA la pagina prima, B_CASA + 1 quella dopo
#define HO_N 20
#define HO_C (PORT ? 4 : 5)
#define HO_R (PORT ? 5 : 4)
#define HO_Y 112
#define HO_H ((NAVY - HO_Y) / HO_R)
static int ho_pg, ho_x, ho_da, ho_md; static long ho_t;         // la pagina; di quanti pixel si e' spostati; da dove; 1 = segue il dito, 2 = va al suo posto
static int ho_pagine(void) { return imax(1, (home_n + HO_N - 1) / HO_N); }
static void ho_inval(void) { inval(0, HO_Y - 12, W, H - HO_Y + 12); }
static void ho_posa(void) { ho_pg = imax(0, imin(ho_pg, ho_pagine() - 1)); ho_x = ho_pg * W; ho_md = 0; }
static void ho_layout(void)
{
    int i, p, c = HO_C, w = W / c, m = (W - c * w) / 2; home_list(); if (!ho_md) ho_posa();
    for (i = 0; i < home_n; i++) {
        int x = m + i % HO_N % c * w + i / HO_N * W - ho_x; if (x + w <= 0 || x >= W) continue;
        add(home_t[i].id, x, HO_Y + i % HO_N / c * HO_H, w, HO_H, ST_TILE, home_t[i].l);
    }
    if ((p = ho_pagine()) > 1 && !ho_md) for (i = 0; i < 2; i++) add(B_CASA + i, W / 2 - 110 + i * 110, NAVY, 110, NAVH - 6, ST_ROW, 0);
}
static void ho_pallini(void)
{
    int i, n = ho_pagine(), q = imax(0, imin(n - 1, (ho_x + W / 2) / W)); if (n < 2) return;
    for (i = 0; i < n; i++) rrect(W / 2 - n * 10 + i * 20 + 5, NAVY + 20, 10, 10, 5, OV(ON_SURFACE), i == q ? 256 : 80);
}
static void ho_vai(int p)                       // alla pagina p, scorrendo
{
    ho_pg = imax(0, imin(p, ho_pagine() - 1)); if (ho_x == ho_pg * W) { ho_md = 0; ho_inval(); return; }
    ho_da = ho_x; ho_t = now_ms(); ho_md = 2; if (!mt_si() || scr != S_HOME) ho_posa(); ho_inval();
}
static long d_t;
static int ho_ferma(void) { if (ho_md != 2) return 0; ho_posa(); ho_inval(); return 1; }        // un tocco conclude subito
static int ho_muovi(int x, int y)               // da ev_move: 1 = il dito gira pagina
{
    static int x0; int v, m;
    if (!ho_md) {
        if (scr != S_HOME || dlg_on || cc_on || ho_pagine() < 2 || d_y < TOPH || iabs(x - d_x) < 14 || iabs(x - d_x) < iabs(y - d_y) * 3 / 2) return 0;
        ho_md = 1; x0 = d_x + (x > d_x ? 13 : -13); gst = 0; if (press) inval_btn(press); press = 0;
    }
    if (ho_md != 1) return 0;
    v = ho_pg * W + x0 - x; m = (ho_pagine() - 1) * W; if (v < 0) v = v / 3; else if (v > m) v = m + (v - m) / 3;      // oltre l'ultima resiste
    if (v != ho_x) { ho_x = v; ho_inval(); } return 1;
}
static int ho_lascia(int cancel)                // da ev_up
{
    int d = d_x - tx, t = t_ms - d_t; if (ho_md != 1) return 0;
    ho_vai(ho_pg + (cancel ? 0 : iabs(d) > W / 3 || (iabs(d) > 40 && t < 400) ? (d > 0 ? 1 : -1) : 0)); return 1;
}
static void ho_tick(void)
{
    int t, d; if (ho_md == 1 && (!tdown || scr != S_HOME)) { ho_posa(); inval_all(); }
    if (ho_md != 2) return;
    t = now_ms() - ho_t; d = 260 * mt_giri; if (t >= d || scr != S_HOME) { ho_posa(); inval_all(); return; }
    t = 256 - t * 256 / d; ho_x = ho_pg * W + (ho_da - ho_pg * W) * (t * t / 256 * t / 256) / 256; ho_inval();
}
#ifdef UI_TEST                                  // alle prove: pagina, quante sono, icone per riga
static void ho_prova(void) { char b[48]; int fd = open(RUNDIR "/pagina_home", O_WRONLY | O_CREAT | O_TRUNC, 0644); if (fd < 0) return; snprintf(b, sizeof b, "%d %d %d\n", ho_md ? -1 : ho_pg, ho_pagine(), HO_C); write(fd, b, strlen(b)); close(fd); }
#endif
