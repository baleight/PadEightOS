// pezzi.h - i componenti comuni che si toccano: righe di un elenco, pulsante diviso, campo di testo, foglio dal basso, schermata vuota.
// I bottoni sono in draw_btn (ST_...): questi si disegnano qui e per il tocco usano add(id, ..., ST_ROW, 0).
static void app_icon(int id, int x, int y, int s, int down);    // l'icona dell'app con quel bottone nella Home
static void veil(int id, int x, int y, int w, int h, int r) { if (down_on(id)) rrect(x, y, w, h, r, C(ON_SURFACE), 24); }     // il velo di quello che si tocca
static void frame(int x, int y, int w, int h, int r, unsigned c)        // arrotonda gli angoli di un'immagine gia' disegnata: fuori resta il colore c
{
    int i, j, k; const unsigned char *t;
    if (x >= cx1 || y >= cy1 || x + w <= cx0 || y + h <= cy0) return;
    r = imin(RMAX, imin(r, imin(w, h) / 2)); if (r < 1) return;
    for (t = corner(r), j = 0; j < r; j++) for (k = 0; k < 2; k++) {
        int yy = k ? y + h - 1 - j : y + j; if (yy < cy0 || yy >= cy1) continue;
        for (i = 0; i < r; i++) { int v = 255 - t[j * r + i]; if (v > 0) { v += v >> 7; dot(x + i, yy, c, v); dot(x + w - 1 - i, yy, c, v); } }
    }
}
// Una riga: a sinistra il simbolo nel suo cerchio (s = 0: niente), il nome e sotto una spiegazione, a destra un valore. on: scelta.
enum { TN_PLAIN, TN_MAIN, TN_THIRD, TN_GOOD, TN_WARN, TN_BAD };        // il colore del cerchio
static void tones(int tone, unsigned *bg, unsigned *fg)          // il fondo e quello che ci sta sopra
{
    static const unsigned char k[6][2] = {{C_SECONDARY_BOX, C_ON_SECONDARY_BOX}, {C_PRIMARY_BOX, C_ON_PRIMARY_BOX}, {C_TERTIARY_BOX, C_ON_TERTIARY_BOX}, {C_GOOD_BOX, C_ON_GOOD_BOX}, {C_WARN_BOX, C_ON_WARN_BOX}, {C_ERROR_BOX, C_ON_ERROR_BOX}};
    *bg = as_c[k[tone][0]]; *fg = as_c[k[tone][1]];
}
static void badge_t(int x, int y, const char *s, int tone) { unsigned bg, fg; tones(tone, &bg, &fg); badge(x, y, s, bg, fg); }
static void item(int id, int x, int y, int w, int h, const char *s, int tone, const char *t, const char *sub, const char *val, int on)
{
    int a = x + (s ? 60 : 16), r = val && val[0] ? width(&f_small, val) + 16 : 0; unsigned c = on ? C(ON_PRIMARY_BOX) : C(ON_SURFACE), d = on ? c : C(ON_SURFACE_VAR); char u[200];
    if (y >= cy1 || y + h <= cy0) return;
    if (on) rrect(x, y + 2, w, h - 4, 12, C(PRIMARY_BOX), 256); else veil(id, x, y + 2, w, h - 4, 12);
    if (s) badge_t(x + 8, y + (h - 40) / 2, s, tone);
    strlcpy(u, clip(&f_txt, t, x + w - 14 - r - a), sizeof u); text(&f_txt, a, sub && sub[0] ? y + h / 2 - 22 : y + (h - f_txt.h) / 2, u, c);
    if (sub && sub[0]) text(&f_small, a, y + h / 2 + 2, clip(&f_small, sub, x + w - 14 - r - a), d);
    if (r) textr(&f_small, x + w - 14, y + (h - f_small.h) / 2, val, d);
}
static void item_line(int x, int y, int w, int h) { line(x + 60, y + h - 1, w - 74); }       // la riga sotto, dal nome in poi
// Un pulsante diviso in n parti: la parte i e' il bottone id, che si aggiunge a parte (ST_ROW)
static void seg(int id, int i, int n, int on, const char *t)
{
    struct btn *b = btn(id); int x, y, w, h, r, z = down_on(id); if (!b) return;
    x = b->x; y = b->y; w = b->w; h = b->h; r = h / 2;
    if (on || z) {                              // i pezzi in fondo sono tondi da una parte sola
        int s0 = cx0, s1 = cx1, a = i ? x : x + 1, e = i == n - 1 ? x + w - 1 : x + w; unsigned c = on ? C(PRIMARY) : C(ON_SURFACE);
        cx0 = imax(cx0, a); cx1 = imin(cx1, e); rrect(i ? x - 2 * r : a, y + 1, e - a + (i ? 2 * r : 0) + (i < n - 1 ? 2 * r : 0), h - 2, r - 1, on && z ? held(c, C(ON_PRIMARY)) : c, on ? 256 : 24); cx0 = s0; cx1 = s1;
    }
    {   int s0 = cx0, s1 = cx1; cx0 = imax(cx0, x); cx1 = imin(cx1, x + w); edge(i ? x - 2 * r : x, y, w + (i ? 2 * r : 0) + (i < n - 1 ? 2 * r : 0), h, r, 1, C(OUTLINE)); cx0 = s0; cx1 = s1; }
    if (i) fill(x, y, 1, h, C(OUTLINE));
    textc(width(&f_lab, t) > w - 8 ? &f_small : &f_lab, x, y, w, h, t, on ? C(ON_PRIMARY) : C(ON_SURFACE));
}
static void seg_add(int id, int n, int x, int y, int w, int h) { int i; for (i = 0; i < n; i++) add(id + i, x + i * w / n, y, (i + 1) * w / n - i * w / n, h, ST_ROW, 0); }
// Dove si scrive: il fondo, col contorno quando e' quello attivo, e la barretta
static void field_box(int x, int y, int w, int h, int r, int on) { rrect(x, y, w, h, r, C(BOX_HIGHEST), 256); if (on) edge(x, y, w, h, r, 2, C(ACCENT)); }
static void caret(int x, int y, int h) { fill(x - 1, y, 2, h, C(ACCENT)); }
static void type_box(int id, int x, int y, int w, int h, const char *ic, const char *s, const char *hint, int edit)      // si scrive una riga: simbolo, parole (la fine, se non ci stanno) e barretta
{
    rrect(x, y, w, h, h / 2, edit ? C(BOX_HIGHEST) : C(BOX_HIGH), 256); if (edit) edge(x, y, w, h, h / 2, 2, C(ACCENT)); else veil(id, x, y, w, h, h / 2);
    sym(x + 18, y + (h - 24) / 2, ic, C(ON_SURFACE_VAR)); if (edit) while (width(&f_txt, s) > w - 80) { s++; while ((*s & 0xC0) == 0x80) s++; }
    text(&f_txt, x + 52, y + (h - f_txt.h) / 2, *s ? clip(&f_txt, s, w - 72) : hint, *s ? C(ON_SURFACE) : C(ON_SURFACE_VAR));
    if (edit) caret(*s ? x + 53 + width(&f_txt, s) : x + 49, y + (h - 28) / 2, 28);
}
static void find_box(int id, int x, int y, int w, int h, const char *s, const char *hint, int edit) { type_box(id, x, y, w, h, SY_search, s, hint, edit); }
#define ADDR_H 60                               // la striscia sopra la tastiera, dove si vede quello che si scrive
static void type_bar(const char *ic, const char *s, const char *hint) { fill(0, KBY - ADDR_H, W, ADDR_H, C(BOX)); type_box(0, 12, KBY - ADDR_H + 6, W - 24, 48, ic, s, hint, 1); }
static void tick(int x, int y, int on)          // casella da spuntare, 24 x 24
{
    if (!on) { edge(x + 2, y + 2, 20, 20, 5, 2, C(ON_SURFACE_VAR)); return; }
    rrect(x + 2, y + 2, 20, 20, 5, C(PRIMARY), 256); sym_at(x + 3, y + 3, 18, SY_check, C(ON_PRIMARY));
}
static void empty_in(int x, int w, int y, const char *s, const char *t, const char *u)      // non c'e' niente da mostrare: simbolo, titolo e che cosa si puo' fare
{
    rrect(x + w / 2 - 40, y, 80, 80, 28, C(SECONDARY_BOX), 256); sym(x + w / 2 - 12, y + 28, s, C(ON_SECONDARY_BOX));
    textc(&f_title, x, y + 96, w, 32, t, C(ON_SURFACE)); if (u) textc(width(&f_txt, u) > w - 40 ? &f_small : &f_txt, x, y + 130, w, 28, u, C(ON_SURFACE_VAR));
}
static void empty(int y, const char *s, const char *t, const char *u) { empty_in(0, W, y, s, t, u); }
static int sheet(int h)                         // un foglio alto h che sale dal basso, sopra la barra: torna dove comincia
{
    int y = NAVY - h; fill_a(0, 0, W, NAVY, 0, 80); rrect(PORT ? 0 : 112, y, PORT ? W : 800, h + 28, 28, C(BOX_LOW), 256); fill(PORT ? 0 : 112, NAVY, PORT ? W : 800, 28, C(BOX)); rrect(W / 2 - 16, y + 12, 32, 4, 2, C(OUTLINE), 256); return y;
}
// Un testo mandato a capo: torna dove finisce
static int para(const struct font *f, int x, int y, int w, const char *s, unsigned c)
{
    while (*s) {
        const char *p = s, *sp = 0, *q; int a = 0; char l[200]; int n;
        while (*p && *p != '\n') { q = p; a += find(f, utf8(&q))->adv; if (a > w && sp) break; if (*p == ' ') sp = p; p = q; if (p - s > 190) break; }
        if (*p && *p != '\n' && sp) p = sp;
        n = imin(p - s, (int)sizeof l - 1); memcpy(l, s, n); l[n] = 0; text(f, x, y, l, c); y += f->h + 2;
        s = *p == ' ' || *p == '\n' ? p + 1 : p;
    }
    return y;
}
static int para_h(const struct font *f, int w, const char *s) { int a = cy0, b = cy1, h; cy0 = cy1 = 0; h = para(f, 0, 0, w, s, 0); cy0 = a; cy1 = b; return h; }     // quanto verrebbe alto
static int notice(int x, int y, int w, const char *s, int tone, const char *t)      // un avviso nel suo riquadro, col simbolo: torna dove finisce
{
    int h = para_h(&f_txt, w - 72, t) + 26; unsigned bg, fg; tones(tone, &bg, &fg);
    rrect(x, y, w, h, 16, bg, 256); sym(x + 16, y + (h - 24) / 2, s, fg); para(&f_txt, x + 56, y + 14, w - 72, t, fg); return y + h;
}
