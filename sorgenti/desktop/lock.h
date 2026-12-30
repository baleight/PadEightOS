// lock.h - schermata di blocco: compare al risveglio, si toglie scorrendo. Evita i tocchi involontari; se si e' scelto un codice (codice.h) poi lo chiede.
static int lock_on = 1, locked, lk_x, lk_drag, lk_min = -1;     // lk_x: spostamento del cursore
#define LKW 520
#define LKN 110
#define LKX ((W - LKW) / 2)
#define LKY (H - 156)
static const char *const g_nm[7] = {"domenica", "lunedì", "martedì", "mercoledì", "giovedì", "venerdì", "sabato"};
static const char *const m_nm[12] = {"gennaio", "febbraio", "marzo", "aprile", "maggio", "giugno", "luglio", "agosto", "settembre", "ottobre", "novembre", "dicembre"};
static void date_it(char *o, int n)
{
    long z = wall() / 86400 + 719468; int e = z / 146097, d = z - e * 146097L, y = (d - d / 1460 + d / 36524 - d / 146096) / 365, k = d - (365 * y + y / 4 - y / 100), m = (5 * k + 2) / 153;
    snprintf(o, n, "%s %d %s %d", g_nm[(wall() / 86400 + 4) % 7], k - (153 * m + 2) / 5 + 1, m_nm[(m + 2) % 12], y + e * 400 + (m >= 10));
}
static void numc(int y, const char *s, unsigned c)              // cifre grandi al centro; quelle uguali restano ferme
{
    const char *p; int w = 0, dw = nfind('0')->adv, x;
    for (p = s; *p; p++) w += *p >= '0' && *p <= '9' ? dw : nfind(*p)->adv;
    for (x = (W - w) / 2, p = s; *p; p++) { const struct glyph *g = nfind(*p); int a = *p >= '0' && *p <= '9' ? dw : g->adv; glyph(&f_num, g, x + (a - g->adv) / 2, y + f_num.asc, c); x += a; }
}
static void lock_set(void);
#include "codice.h"
#include "suona.h"
static void lock_draw(void)
{
    char b[320]; int x = LKX + 6 + lk_x;
    if (cz_st) { cz_draw(); return; }
    if (wall() > 1700000000) { hhmm(b, wall() % 86400); numc(110, b, OV(ON_SURFACE)); date_it(b, sizeof b); b[0] -= 'a' - 'A'; textc(&f_big, 0, 290, W, 40, b, OV(ON_SURFACE)); }
    else textc(&f_big, 0, 200, W, 40, "iPad 1 con Linux", OV(ON_SURFACE));
    if (bat >= 0) { snprintf(b, sizeof b, bat_st == 'C' ? "Batteria %d%%, in carica" : "Batteria %d%%", bat); textc(&f_txt, 0, 344, W, 30, b, OV(ON_SURFACE_VAR)); }
    ck_status(b, sizeof b); textc(&f_txt, 0, 376, W, 30, b, OV(ON_SURFACE_VAR));
    ap_lines(L_LOCK, b, sizeof b);
    textc(&f_txt, 0, 410, W, 30, clip(&f_txt, b, W - 40), OV(ON_SURFACE));
    int v = vetro(LKX, LKY, LKW, 76, 28, 0); if (!v) rrect(LKX, LKY, LKW, 76, 38, C(BOX_HIGH), 256);
    if (lk_x < 120) textc(&f_txt, LKX + LKN, LKY, LKW - LKN, 76, "Scorri per sbloccare", v ? OV(ON_SURFACE) : C(ON_SURFACE_VAR));
    suo_draw(); rrect(x, LKY + 6, LKN, 64, 32, lk_drag ? held(C(PRIMARY), C(ON_PRIMARY)) : C(PRIMARY), 256); sym(x + (LKN - 24) / 2, LKY + 26, SY_arrow_forward, C(ON_PRIMARY));
}
static void lk_inval(void) { inval(LKX, LKY, LKW, 76); }
static void lock_set(void) { locked = 1; lk_x = lk_drag = 0; lk_min = -1; cz_st = CZ_NO; cz_key = -1; }
static void lk_down(int x, int y) { if (cz_st) { cz_down(x, y); return; } lk_drag = suo_giu = 0; if (suo_down(x, y)) return; lk_drag = x >= LKX - 20 && x < LKX + LKN + 40 && y >= LKY - 24 && y < LKY + 100; lk_inval(); }
static void lk_move(int x) { if (lk_drag) { lk_x = imax(0, imin(LKW - LKN - 12, x - d_x)); lk_inval(); } }
static void lk_up(int cancel)
{
    if (cz_st) { cz_up(tx, ty, cancel); return; }
    if (suo_giu) { suo_up(cancel); return; }
    if (lk_drag && !cancel && lk_x > (LKW - LKN) * 3 / 4) { if (cz_has) { lk_x = lk_drag = 0; cz_open(CZ_APRE); return; } locked = 0; inval_all(); }
    lk_x = lk_drag = 0; if (locked) lk_inval();
}
static void lk_second(void) { int m = wall() / 60 % 1440; cz_second(); if (locked && !cz_st) suo_second(); if (locked && !cz_st && (m != lk_min || uptime_s % 15 == 0)) { lk_min = m; inval(0, 90, W, 352); } }
