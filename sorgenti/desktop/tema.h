// tema.h - l'aspetto (Material Design 3): i colori di adesso, le icone delle app e i componenti comuni. Chi disegna non scrive mai un
// colore: chiede un ruolo, C(PRIMARY), C(ON_SURFACE)... Le tabelle le fa tinte.py (tema_dati.h), i simboli genfont.c (font_sy.h): sono
// caratteri come gli altri, SY_home "  Home".
// ------------------------------------------------------------ quali colori
enum { AS_LIGHT, AS_DARK, AS_AUTO };
static int as_mode, as_hue, as_mono, as_from = 20, as_to = 7, as_dark, as_dk;        // chiaro, scuro o automatico; la tinta; 1 = icone in tinta col tema; da che ora a che ora e' scuro; as_dark: il tema adesso e' scuro; as_dk: lo e' quello che si sta disegnando
static int as_night(void)                       // con "automatico": adesso e' scuro?
{
    int h = wall() > 1700000000 ? wall() / 3600 % 24 : 12;
    return as_from == as_to ? 0 : as_from > as_to ? h >= as_from || h < as_to : h >= as_from && h < as_to;
}
// Un'app puo' vestire tutto il sistema (Tema Gleam): riempie questi e poi chiama as_pick(). Vuoti, vale quello scelto in Aspetto. Li svuota lei, quando si toglie.
static const unsigned *as_tema[2], (*as_tile)[2][2]; static const char *as_nome; static int as_vetro;       // i ruoli, chiaro e scuro; fondo e simbolo delle icone, come as_icon; come si chiama; 1 = pannelli di vetro sopra lo sfondo
static void inval_all(void);
static int as_deep(void);                       // la schermata di adesso e' scura con qualunque tema: filmati, foto intere, Terminale
static void as_pick(void)                       // la tavolozza giusta, prima di ogni disegno; se cambia si ridisegna tutto
{
    int d = as_mode == AS_DARK || (as_mode == AS_AUTO && as_night()); const unsigned *t;
    if (d != as_dark) { as_dark = d; inval_all(); }
    as_dk = d || as_deep(); t = as_tema[as_dk] ? as_tema[as_dk] : as_roles[as_hue][as_dk]; if (t != as_c) { as_c = t; inval_all(); }
}
static int over;                                // si disegna sopra la foto dello sfondo. 1: scurita da foto.c quanto basta, le scritte sono bianche; 2: chiara (sfondo.h), le scritte sono scure con qualunque tema
#define OV(ruolo) (over == 2 ? RGB(18,22,34) : over ? RGB(255,255,255) : C(ruolo))
static int vetro(int x, int y, int w, int h, int r, int giu)     // un pannello di vetro sopra lo sfondo, col bordo che prende luce; 0 = qui il vetro non c'e'
{
    if (!over || !as_vetro) return 0;
    rrect(x, y, w, h, r, RGB(255,255,255), over == 2 ? 190 : 84); rrect(x + 1, y + 1, w - 2, h - 2, r - 1, over == 2 ? RGB(236,241,248) : RGB(20,26,40), (over == 2 ? 130 : 96) + (giu ? 60 : 0)); return 1;
}
static unsigned held(unsigned c, unsigned on) { return mix(c, on, 34); }        // premuto: un velo del colore di quello che c'e' sopra

// ------------------------------------------------------------ icone delle app
static int mask_px(const unsigned char *m, int n, int i, int j, int s)          // il pixel (i, j) di una maschera n x n portata a s x s, 0..255. Piu' piccola: la media di quelli coperti. Piu' grande: sfumata fra i quattro vicini, poi coi bordi ravvivati
{
    int a = 0, u, v;
    if (s == n) return m[j * n + i];
    if (s > n) {
        const unsigned char *q; u = imax(0, imin((n - 1) * 256 - 1, (2 * i + 1) * n * 128 / s - 128)); v = imax(0, imin((n - 1) * 256 - 1, (2 * j + 1) * n * 128 / s - 128)); q = m + (v >> 8) * n + (u >> 8);
        a = ((q[0] * (256 - (u & 255)) + q[1] * (u & 255)) * (256 - (v & 255)) + (q[n] * (256 - (u & 255)) + q[n+1] * (u & 255)) * (v & 255)) >> 16; return imax(0, imin(255, (a - 128) * s / n + 128));
    }
    {   int x0 = i * n * 16 / s, x1 = (i + 1) * n * 16 / s, y0 = j * n * 16 / s, y1 = (j + 1) * n * 16 / s;
        for (v = y0 >> 4; v <= (y1 - 1) >> 4; v++) for (u = x0 >> 4; u <= (x1 - 1) >> 4; u++)
            a += m[v * n + u] * (imin(x1, (u + 1) * 16) - imax(x0, u * 16)) * (imin(y1, (v + 1) * 16) - imax(y0, v * 16));
        return a / ((x1 - x0) * (y1 - y0)); }
}
static void mask_at(const unsigned char *m, int n, int x, int y, int s, unsigned c)     // una maschera n x n disegnata s x s
{
    int i, j, a, i0 = imax(0, cx0 - x), i1 = imin(s, cx1 - x), j1 = imin(s, cy1 - y);
    for (j = imax(0, cy0 - y); j < j1; j++) { unsigned *p = bb + (y + j) * W + x; for (i = i0; i < i1; i++) if ((a = mask_px(m, n, i, j, s))) p[i] = a >= 255 ? c : mix(p[i], c, a + (a >> 7)); }
}
static void sym_at(int x, int y, int s, const char *t, unsigned c)      // un simbolo di f_sy piu' piccolo: s x s invece di 24 x 24
{
    static unsigned char m[24 * 24]; static int now; int cp = utf8(&t), i, j;
    if (cp != now) { const struct glyph *g = find(&f_sy, cp); memset(m, 0, sizeof m); now = cp;
        for (j = 0; j < g->h; j++) for (i = 0; i < g->w; i++) { int u = i + g->x, v = 24 - g->y + j; if (u >= 0 && u < 24 && v >= 0 && v < 24) m[v * 24 + u] = f_sy.px[g->off + j * g->w + i]; } }
    mask_at(m, 24, x, y, s, c);
}
// Il quadrato colorato col simbolo: lato s. Tutte le icone hanno lo stesso tono, chiaro o scuro: cambia la tinta (0..AS_HUES-1).
static void app_tile(const struct icon *ic, int hue, const char *name, void (*more)(int x, int y, int s, unsigned c, unsigned bg), int x, int y, int s, int down)
{
    const unsigned *q = (as_tile ? as_tile : as_icon)[hue % AS_HUES][as_dark]; int mono = as_mono && !as_tile, i; unsigned bg = mono ? C(PRIMARY_BOX) : q[0], fg = mono ? C(ON_PRIMARY_BOX) : q[1]; int k = (s * ICON + 46) / 92;
    if (down) bg = held(bg, fg);
    if (!as_tile) rrect(x, y, s, s, (s * 28 + 46) / 92, bg, 256);
    else {                                      // con un tema: piu' chiara in alto, a fasce
        int s0 = cy0, s1 = cy1;
        for (i = 0; i < 23; i++) { cy0 = imax(s0, y + s * i / 23); cy1 = imin(s1, y + s * (i + 1) / 23); if (cy0 < cy1) rrect(x, y, s, s, (s * 28 + 46) / 92, mix(bg, i < 12 ? RGB(255,255,255) : 0, i < 12 ? (12 - i) * 7 / 2 : (i - 11) * 3 / 2), 256); }
        cy0 = s0; cy1 = s1;
    }
    if (ic) mask_at(ic->px, ICON, x + (s - k) / 2, y + (s - k) / 2, k, fg);
    else { char b[8]; const char *e = name; utf8(&e); strlcpy(b, name, e - name + 1); textc(&f_big, x, y, s, s, b, fg); }
    if (more) more(x, y, s, fg, bg);
}

// L'icona di un'app. Un tema puo' avere le sue figure: as_figura la disegna per nome e risponde 1, o 0 se ci pensa il sistema.
static int (*as_figura)(const struct icon *ic, int hue, const char *name, int x, int y, int s, int down);
static void app_fig(const struct icon *ic, int hue, const char *name, void (*more)(int x, int y, int s, unsigned c, unsigned bg), int x, int y, int s, int down)
{ if (!as_figura || !as_figura(ic, hue, name, x, y, s, down)) app_tile(ic, hue, name, more, x, y, s, down); }

// ------------------------------------------------------------ componenti
static void card(int x, int y, int w, int h) { rrect(x, y, w, h, 16, C(CARD), 256); }
static void line(int x, int y, int w) { fill_a(x, y, w, 1, C(OUTLINE_VAR), 150); }
static void sym(int x, int y, const char *s, unsigned c) { text(&f_sy, x, y, s, c); }                 // un simbolo, 24 x 24
static void badge(int x, int y, const char *s, unsigned bg, unsigned c) { rrect(x, y, 40, 40, 20, bg, 256); sym(x + 8, y + 8, s, c); }       // un simbolo nel suo cerchio
static void lever(int x, int y, int on, int off)                // interruttore, 52 x 32; off: non si puo' usare
{
    if (off) { rrect(x, y, 52, 32, 16, C(ON_SURFACE), 20); rrect(x + (on ? 26 : 8), y + (on ? 6 : 8), on ? 20 : 16, on ? 20 : 16, on ? 10 : 8, C(ON_SURFACE), 70); return; }
    if (on) { rrect(x, y, 52, 32, 16, C(PRIMARY), 256); rrect(x + 24, y + 4, 24, 24, 12, C(THUMB), 256); sym_at(x + 28, y + 8, 16, SY_check, C(ON_THUMB)); return; }
    rrect(x, y, 52, 32, 16, C(OUTLINE), 256); rrect(x + 2, y + 2, 48, 28, 14, C(BOX_HIGHEST), 256); rrect(x + 8, y + 8, 16, 16, 8, C(OUTLINE), 256);
}
static void slider(int x, int y, int w, int f)                  // cursore, alto 44: f da 0 a 1000
{
    int k = x + 6 + (w - 12) * f / 1000;
    rrect(x, y + 14, imax(0, k - 8 - x), 16, 8, C(PRIMARY), 256);
    if (k + 8 < x + w) { rrect(k + 8, y + 14, x + w - k - 8, 16, 8, C(TRACK), 256); if (k + 24 < x + w) rrect(x + w - 10, y + 20, 4, 4, 2, C(ACCENT), 256); }
    rrect(k - 2, y, 4, 44, 2, C(ACCENT), 256);
}
static void gauge(int x, int y, int w, int f, unsigned c)       // avanzamento, alto 8: f da 0 a 1000
{
    int k = f <= 0 ? 0 : imax(8, w * imin(f, 1000) / 1000);
    if (k) rrect(x, y, k, 8, 4, c, 256);
    if (w - k > 12) rrect(x + (k ? k + 4 : 0), y, w - k - (k ? 4 : 0), 8, 4, C(TRACK), 256);
}
