// suona.h - quello che si sta ascoltando, da qualunque app venga: Musica (m_...) o SpotifEight (sp_..., servizi.h). Lo mostrano il centro di controllo
// (cc.h) e la schermata di blocco, qui, con gli stessi tre comandi. Vince chi suona; se tacciono tutte e due, quella che ha suonato per ultima.
static int suo_spf(void) { static int u; char t[8]; const char *s; if (sp_playing()) u = 1; else if (m_playing()) u = 0; return sp_now(t, sizeof t, &s) && (u || !m_now(t, sizeof t, &s)); }
static int suo_now(char *t, int n, const char **s) { return suo_spf() ? sp_now(t, n, s) : m_now(t, n, s); }
static int suo_playing(void) { return suo_spf() ? sp_playing() : m_playing(); }
static void suo_toggle(void) { if (suo_spf()) sp_toggle(); else m_toggle(); }
static void suo_skip(int d) { if (suo_spf()) sp_skip(d); else m_skip(d); }

// ------------------------------------------------------------ sul blocco: un pannello fra la data e il cursore
#define SUO_X LKX
#define SUO_Y (LKY - 122)
#define SUO_H 92
#define SUO_B(i) (SUO_X + LKW - 190 + (i) * 58)   // i tre pulsanti, larghi 56
static int suo_giu;                              // quale si sta toccando, piu' uno
static void suo_inval(void) { inval(SUO_X, SUO_Y, LKW, SUO_H); }
static void suo_draw(void)
{
    char t[200]; const char *s = ""; int i, v; if (!suo_now(t, sizeof t, &s)) return;
    if (!(v = vetro(SUO_X, SUO_Y, LKW, SUO_H, 24, 0))) rrect(SUO_X, SUO_Y, LKW, SUO_H, 24, C(BOX_HIGH), 256);
    text(&f_lab, SUO_X + 24, SUO_Y + 22, clip(&f_lab, t, LKW - 230), v ? OV(ON_SURFACE) : C(ON_SURFACE)); text(&f_small, SUO_X + 24, SUO_Y + 48, clip(&f_small, s ? s : "", LKW - 230), v ? OV(ON_SURFACE_VAR) : C(ON_SURFACE_VAR));
    for (i = 0; i < 3; i++) {
        unsigned bg = C(PRIMARY), fg = i == 1 ? C(ON_PRIMARY) : v ? OV(ON_SURFACE) : C(ON_SURFACE); int x = SUO_B(i), y = SUO_Y + 18;
        if (i == 1) rrect(x, y, 56, 56, 28, suo_giu == 2 ? held(bg, fg) : bg, 256); else if (suo_giu == i + 1) rrect(x, y, 56, 56, 28, fg, 40);
        sym(x + 16, y + 16, i == 0 ? SY_skip_previous_f : i == 2 ? SY_skip_next_f : suo_playing() ? SY_pause_f : SY_play_arrow_f, fg);
    }
}
static int suo_down(int x, int y)
{ char t[8]; const char *s; int i; if (x < SUO_X || x >= SUO_X + LKW || y < SUO_Y || y >= SUO_Y + SUO_H || !suo_now(t, sizeof t, &s)) return 0; for (suo_giu = i = 0; i < 3; i++) if (x >= SUO_B(i) && x < SUO_B(i) + 58) suo_giu = i + 1; suo_inval(); return 1; }
static void suo_up(int cancel) { int k = suo_giu; suo_giu = 0; if (!k) return; if (!cancel && tx >= SUO_B(k - 1) - 16 && tx < SUO_B(k - 1) + 74 && ty >= SUO_Y - 16 && ty < SUO_Y + SUO_H + 16) { if (k == 2) suo_toggle(); else suo_skip(k == 1 ? -1 : 1); } suo_inval(); }
static void suo_second(void)                     // e' cambiato il brano, o si e' fermato
{ static unsigned era; char t[200]; const char *s = "", *p; unsigned k = suo_now(t, sizeof t, &s) ? 7 + suo_playing() : 0; if (k) { for (p = t; *p; p++) k = k * 31 + (unsigned char)*p; for (p = s ? s : ""; *p; p++) k = k * 31 + (unsigned char)*p; } if (k != era) { era = k; suo_inval(); } }
