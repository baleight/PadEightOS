// form.h - campi di una riga, col cursore che si sposta: account e ricerca di Posta, intestazioni di un messaggio, Contatti.
// Ogni schermata mette qui i suoi quando si apre (fm_add) e li dispone nel suo layout (fm_place).
#define FM_N 12
#define FM_H 44
enum { FM_ASC, FM_PW, FM_NAME, FM_TEXT, FM_WHO };       // indirizzo, password, nome (con la maiuscola), parole coi suggerimenti, destinatari coi contatti
static struct field { char *s; short n, kind; const char *lab, *hint; short x, y, w; } fm[FM_N];
static int fm_k, fm_on = -1, fm_c, fm_o, fm_lw = 110;   // quanti; quello in uso; cursore e primo byte che si vede; larghezza delle etichette
#define fm_done() A->field(-1)                  // Invio nell'ultimo campo
#define fm_edited(i) A->field(i)                // il campo i e' cambiato
static void fm_clear(void) { fm_k = 0; fm_on = -1; }
static void fm_add(char *s, int n, const char *lab, const char *hint, int kind)
{ if (fm_k < FM_N) { struct field f = {s, n, kind, lab, hint, 0, 0, 0}; fm[fm_k++] = f; } }
static void fm_place(int i, int x, int y, int w) { if (i < fm_k) { fm[i].x = x; fm[i].y = y; fm[i].w = w; if (w) add(B_FM + i, x, y - 2, w, FM_H + 4, ST_ROW, 0); } }
#define FM_SYM(f) ((f)->lab[0] == '\xEE')        // l'etichetta e' un simbolo: la casella per cercare
static int fm_x0(const struct field *f) { return f->x + (FM_SYM(f) ? 48 : f->lab[0] ? fm_lw : 14); }       // dove comincia il testo
static void fm_inval(int i) { if (i >= 0 && i < fm_k) inval(fm[i].x, fm[i].y, fm[i].w, FM_H); }
static void fm_see(void)                        // il cursore resta in vista
{
    struct field *f = fm + fm_on; int w = f->x + f->w - 18 - fm_x0(f), x; const char *p;
    if (fm_c < fm_o) fm_o = fm_c;
    for (;;) {
        for (x = 0, p = f->s + fm_o; p < f->s + fm_c;) x += find(&f_txt, utf8(&p))->adv;
        if (x <= w || fm_o >= fm_c) break;
        p = f->s + fm_o; utf8(&p); fm_o = p - f->s;
    }
}
static void fm_focus(int i, int x)              // x: dove si e' toccato; -1 in fondo
{
    struct field *f = fm + i; const char *p; int a, had = fm_on;
    if (i < 0 || i >= fm_k) return;
    if (fm_on != i) { fm_inval(fm_on); fm_on = i; fm_o = 0; }
    fm_c = strlen(f->s);
    if (x >= 0) { for (p = f->s + fm_o, a = fm_x0(f); *p;) { const char *q = p; int w = find(&f_txt, utf8(&q))->adv; if (a + w / 2 >= x) break; a += w; p = q; } fm_c = p - f->s; }
    fm_see(); sh_man = 0; sh_keep = shift = !f->s[0] && (f->kind == FM_NAME || f->kind == FM_TEXT);
    if (had < 0) inval_all(); else { fm_inval(i); inval(0, KBY, W, NAVY - KBY); }
}
static int fm_step(int d)                       // il campo dopo (o prima), saltando quelli che non si vedono
{
    int i;
    for (i = fm_on + d; i >= 0 && i < fm_k; i += d) if (fm[i].w) { fm_focus(i, -1); return 1; }
    return 0;
}
static void fm_set(int i, const char *s) { if (i < fm_k) { strlcpy(fm[i].s, s, fm[i].n); if (i == fm_on) { fm_c = strlen(fm[i].s); fm_o = 0; fm_see(); } fm_inval(i); } }
static void fm_key(const struct keydef *k, int sp, int c)
{
    struct field *f = fm + fm_on; int l, n; char u[4]; const char *p;
    if (fm_on < 0) return;
    l = strlen(f->s); fm_c = imin(fm_c, l);
    if (sp) switch (k->a) {
        case K_HIDE: fm_on = -1; shift = 0; if (n_emb) n_kbd = 0; inval_all(); return;
        case K_LEFT: if (fm_c) do fm_c--; while (fm_c && (f->s[fm_c] & 0xC0) == 0x80); break;
        case K_RIGHT: if (f->s[fm_c]) { p = f->s + fm_c; utf8(&p); fm_c = p - f->s; } break;
        case K_UP: fm_step(-1); return;
        case K_DOWN: if (!fm_step(1) && n_emb) fm_done(); return;
        case K_DEL: if (!f->s[fm_c]) return; p = f->s + fm_c; utf8(&p); n = p - f->s - fm_c; memmove(f->s + fm_c, f->s + fm_c + n, l - fm_c - n + 1); fm_edited(fm_on); break;
        default: return;
    } else if (c == '\r' || c == '\t') { if (!fm_step(1) && (c == '\r' || n_emb)) fm_done(); return; }
    else if (c == 127) {
        if (!fm_c) return;
        for (n = fm_c - 1; n && (f->s[n] & 0xC0) == 0x80; n--) ;
        memmove(f->s + n, f->s + fm_c, l - fm_c + 1); fm_c = n; fm_edited(fm_on);
    } else if (c >= 32) {
        n = u8put(u, c); if (l + n >= f->n) return;
        memmove(f->s + fm_c + n, f->s + fm_c, l - fm_c + 1); memcpy(f->s + fm_c, u, n); fm_c += n; fm_edited(fm_on);
        if (c == ' ' && f->kind == FM_NAME && !shift) { sh_keep = shift = 1; inval(0, NAVY - KBH, W, KBH); }      // "Mario Rossi"
    } else return;
    if (fm_on >= 0) { fm_see(); fm_inval(fm_on); }
}
static void n_body(void) { fm_on = -1; n_kbd = 1; sh_man = 0; sh_keep = shift = !nl; n_size(); inval_all(); }        // dai campi al testo sotto (n_emb)
// Campi FM_WHO, piu' nomi separati da virgole: dove comincia quello che si sta scrivendo, e il suggerimento i al suo posto
static int fm_tok(void) { const char *s = fm[fm_on].s; int a = fm_c; while (a && s[a-1] != ',') a--; while (s[a] == ' ' && a < fm_c) a++; return a; }
static void fm_take(int i)
{
    struct field *f = fm + fm_on; char o[260]; int a = fm_tok(), l, n = strlen(f->s);
    if (!A->chosen(i, o, sizeof o)) return;
    l = strlen(o); if (n - (fm_c - a) + l >= f->n) return;
    memmove(f->s + a + l, f->s + fm_c, n - fm_c + 1); memcpy(f->s + a, o, l); fm_c = a + l; fm_edited(fm_on); fm_see(); fm_inval(fm_on); inval(0, KBY, W, 46);
}
static void fm_draw(void)
{
    int i, sx1 = cx1;
    for (i = 0; i < fm_k; i++) {
        struct field *f = fm + i; int on = i == fm_on, x = fm_x0(f), y = f->y + (FM_H - f_txt.h) / 2, cx = -1; const char *p = f->s + (on ? fm_o : 0), *c = f->s + fm_c;
        if (!f->w || f->y >= cy1 || f->y + FM_H <= cy0) continue;
        field_box(f->x, f->y, f->w, FM_H, FM_SYM(f) ? FM_H / 2 : 12, on);
        if (FM_SYM(f)) sym(f->x + 16, f->y + (FM_H - 24) / 2, f->lab, C(ON_SURFACE_VAR)); else if (f->lab[0]) text(&f_small, f->x + 14, f->y + (FM_H - f_small.h) / 2, f->lab, on ? C(ACCENT) : C(ON_SURFACE_VAR));
        cx1 = imin(sx1, f->x + f->w - 8);
        if (!f->s[0]) text(&f_txt, x + 3, y, f->hint, C(ON_SURFACE_VAR));
        for (;; ) {
            const struct glyph *g; int cp;
            if (on && p == c) cx = x;
            if (!*p || x > f->x + f->w) break;
            cp = utf8(&p); if (f->kind == FM_PW && !on) cp = 0x2022;
            g = find(&f_txt, cp); if (cp > ' ') glyph(&f_txt, g, x, y + f_txt.asc, C(ON_SURFACE));
            x += g->adv;
        }
        if (cx >= 0) caret(cx, f->y + 8, FM_H - 16);
        cx1 = sx1;
    }
}
