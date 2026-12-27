// bookix.h - nel lettore (leggi.h): indice dei capitoli, ricerca nel testo e barra per cambiare pagina. E' un foglio sopra la lettura
// (ix_on). Una parola trovata resta evidenziata nella pagina. Se le pagine sono immagini (bk_img) c'e' solo la barra, e l'indice se
// lo prepara l'app: titoli in bk_txt, dove cominciano in ix_at, le pagine in ix_pg, quanti in ix_n.
#define IX_MAX 1500
#define IX_ROW 52
#define IX_Y (TOPH + 104)
static int ix_on, ix_edit, ix_n, ix_il, ix_sl, ix_m, ix_found, ix_from, ix_to, ix_back = -1;     // ix_found: l'elenco e' quello delle parole trovate; ix_back: dove si leggeva prima di saltare in ix_to
static int ix_at[IX_MAX], ix_pg[IX_MAX]; static char ix_in[48], ix_q[48]; static struct scroll sc_ix = {.dir = -1};

static void ix_reset(void) { ix_on = ix_edit = ix_n = ix_sl = ix_found = ix_hl0 = ix_hl1 = 0; ix_back = ix_to = -1; ix_q[0] = 0; }
static int ix_fold(int c)                       // senza maiuscole ne' accenti
{
    static const char ac[] = "aaaaaaaceeeeiiiidnooooo/ouuuuyty";
    return c >= 'A' && c <= 'Z' ? c + 32 : c == 0x2019 || c == 0x2018 ? '\'' : c >= 0xC0 && c <= 0xFF ? ac[(c - 0xC0) & 31] : c;
}
static int ix_page(int pos) { int a = 0, b = bk_np - 1; while (a < b) { int m = (a + b + 1) / 2; if (bk_pg[m] <= pos) a = m; else b = m - 1; } return a; }
static int ix_head(int i) { return bk_txt[i] == '#' && (bk_txt[i+1] == ' ' || (bk_txt[i+1] == '#' && bk_txt[i+2] == ' ')); }
static void ix_chapters(void)
{
    int i; const char *e;
    ix_n = ix_found = 0;
    for (i = 0; i < bk_len && ix_n < IX_MAX; i = e - bk_txt + 1) { if (ix_head(i)) ix_at[ix_n++] = i; if (!(e = strchr(bk_txt + i, '\n'))) break; }
}
static int ix_cur(void) { if (bk_img) { int j, m = -1; for (j = 0; j < ix_n; j++) if (ix_pg[j] <= bk_page + BK_COLS - 1 && (m < 0 || ix_pg[j] >= ix_pg[m])) m = j; return m; } int i, k = -1, e = bk_page + 1 < bk_np ? bk_pg[bk_page + 1] : bk_len; for (i = 0; i < ix_n && ix_at[i] < e; i++) k = i; return k; }      // il capitolo che si sta leggendo
static void ix_scroll(void) { int k = ix_cur(), h = NAVY - 8 - IX_Y; sc_ix.v = 0; sc_ix.pos = ix_found ? 0 : imax(0, imin(k * IX_ROW - h / 2 + IX_ROW / 2, ix_n * IX_ROW - h)); }
static void ix_open(void) { ix_on = 1; ix_edit = 0; ix_from = ix_back >= 0 && bk_pos == ix_to ? ix_back : bk_pos; if (bk_img) zm_reset(); else ix_chapters(); ix_scroll(); if (bk_img && !bk_np) ix_on = 0; inval_all(); }
static void ix_close(void) { ix_on = ix_edit = ix_sl = 0; shift = 0; if (bk_img) A->page(); inval_all(); }
static void ix_go(int pos)
{
    bk_page = ix_page(pos); ix_to = bk_pos = bk_pg[bk_page]; ix_back = ix_from != bk_pos ? ix_from : -1; ix_close();
}
static int ix_match(int i, const int *pat)      // dove finisce la parola cercata se comincia in i, altrimenti 0
{
    const char *s = bk_txt + i; int k;
    for (k = 0; k < ix_m; k++) if (ix_fold(utf8(&s)) != pat[k]) return 0;
    return s - bk_txt;
}
static int ix_pat[48];
static void ix_search(void)
{
    const char *s; int i, e;
    while (ix_il && ix_in[ix_il-1] == ' ') ix_in[--ix_il] = 0;
    if (!ix_il) return;
    strcpy(ix_q, ix_in); for (ix_m = 0, s = ix_q; *s && ix_m < 48;) ix_pat[ix_m++] = ix_fold(utf8(&s));
    for (i = ix_n = 0; i < bk_len && ix_n < IX_MAX;) {
        unsigned char c = bk_txt[i]; int f;
        if (c < 128) f = c >= 'A' && c <= 'Z' ? c + 32 : c; else { s = bk_txt + i; f = ix_fold(utf8(&s)); }
        if (f == ix_pat[0] && (e = ix_match(i, ix_pat))) { ix_at[ix_n++] = i; i = e; continue; }
        for (i++; (bk_txt[i] & 0xC0) == 0x80; i++) ;
    }
    ix_found = 1; ix_scroll();
}
static void ix_key(const struct keydef *k, int sp, int c)
{
    if (sp) { if (k->a == K_HIDE) { ix_edit = 0; inval_all(); } return; }
    if (k->a == '\r') { ix_edit = 0; ix_search(); inval_all(); return; }
    if (k->a == 127) { while (ix_il && (ix_in[--ix_il] & 0xC0) == 0x80) ; ix_in[ix_il] = 0; }
    else if (c >= 32 && ix_il < (int)sizeof ix_in - 3) { if (c < 128) ix_in[ix_il++] = c; else { ix_in[ix_il++] = 0xC0 | c >> 6; ix_in[ix_il++] = 0x80 | (c & 63); } ix_in[ix_il] = 0; }
    inval(12, TOPH + 8, W - 24, 56);
}

// ---------------------------------------------------------- la barra: tutto il libro da sinistra a destra
#define IX_X0 34
#define IX_X1 (W - 34)
static int ix_pages(void) { return bk_img ? (bk_np + BK_COLS - 1) / BK_COLS : bk_np; }
static void ix_slide(int x)
{
    int n = ix_pages(), p = n < 2 ? 0 : (imax(0, imin(x - IX_X0, IX_X1 - IX_X0)) * (n - 1) + (IX_X1 - IX_X0) / 2) / (IX_X1 - IX_X0);
    if (bk_img) p *= BK_COLS;
    if (p == bk_page) return;
    bk_page = p; if (!bk_img) bk_pos = bk_pg[p];
    inval_all();
}
static int ix_down(int x, int y)
{
    if (!ix_on || ix_edit || y < TOPH || y >= IX_Y - 4) return 0;
    ix_sl = 1; ix_slide(x); return 1;
}
static void ix_up(void) { ix_sl = 0; if (!bk_img) { ix_to = bk_pos; ix_back = ix_from != bk_pos ? ix_from : -1; } if (!ix_found) ix_scroll(); inval_all(); }

// ---------------------------------------------------------- schermata
static void ix_layout(void)
{
    int i, h = (ix_edit ? KBY : NAVY) - 8 - IX_Y, n = ix_n; static char b[40];
    if (bk_img && !ix_n) return;
    if (!bk_img) nav(B_IXFIND, 292, 150, ix_edit ? ST_NORM : ST_TXT, SY_search " Cerca");
    if (ix_found) nav(B_IXCH, 450, 150, ST_TXT, SY_toc " Capitoli");
    if (ix_back >= 0) { snprintf(b, sizeof b, SY_undo " Torna a pagina %d", ix_page(ix_back) + 1); nav(B_IXBACK, 786, 230, ST_NORM, b); }     // dove si leggeva prima di saltare qui
    sc_ix.x = 12; sc_ix.y = IX_Y; sc_ix.w = W - 24; sc_ix.h = h; sc_ix.max = imax(0, n * IX_ROW - h); sc_ix.pos = imin(sc_ix.pos, sc_ix.max);
    for (i = sc_ix.pos / IX_ROW; i < n && i * IX_ROW - sc_ix.pos < h; i++) { int a = IX_Y + i * IX_ROW - sc_ix.pos, b = imin(a + IX_ROW, IX_Y + h); a = imax(a, IX_Y); if (b > a) add(B_ROW + i, 18, a, W - 40, b - a, ST_ROW, 0); }
}
static int ix_piece(char *o, int n, int a, int b)       // un pezzo di testo su una riga sola
{
    int l = 0;
    for (; a < b && l < n - 1; a++) o[l++] = bk_txt[a] == '\n' || bk_txt[a] == '\r' ? ' ' : bk_txt[a];
    while (l && a < b && (bk_txt[a] & 0xC0) == 0x80) { a--; l--; }
    o[l] = 0; return l;
}
static void ix_draw(void)
{
    int i, y, x, cur = ix_cur(), h = (ix_edit ? KBY : NAVY) - 8 - IX_Y, sy0 = cy0, sy1 = cy1; char b[200];
    fill(0, TOPH, W, NAVY - TOPH, C(SURFACE));
    if (ix_edit) {
        find_box(0, 12, TOPH + 24, W - 24, 48, ix_in, "Cerca nel testo: scrivi e premi Invio", 1);
    } else {
        int n = ix_pages(), k = bk_img ? bk_page / BK_COLS : bk_page;
        if (bk_img && BK_COLS > 1 && bk_page + 1 < bk_np) snprintf(b, sizeof b, "Pagine %d-%d di %d", bk_page + 1, bk_page + 2, bk_np); else snprintf(b, sizeof b, "Pagina %d di %d", bk_page + 1, bk_np);
        text(&f_lab, 30, TOPH + 14, b, C(ON_SURFACE)); snprintf(b, sizeof b, "%d%%", bk_np > 1 ? imin(100, bk_page * 100 / (bk_np - 1)) : 100); textr(&f_lab, W - 30, TOPH + 14, b, C(ON_SURFACE_VAR));
        slider(28, TOPH + 44, W - 56, n > 1 ? 1000 * k / (n - 1) : 0);
    }
    if (bk_img && !ix_n) { textc(&f_txt, 0, IX_Y + h / 2 - 30, W, 40, "Scorri la barra in alto per scegliere la pagina, poi tocca Indietro.", C(ON_SURFACE_VAR)); return; }
    if (!ix_n) { snprintf(b, sizeof b, "«%s» non c'è", ix_q); empty(IX_Y + h / 2 - 100, ix_found ? SY_search_off : SY_toc, ix_found ? b : "Nessun capitolo", ix_found ? 0 : "Usa la barra in alto, oppure Cerca."); return; }
    card(12, IX_Y - 4, W - 24, h + 8);
    cy0 = imax(cy0, IX_Y); cy1 = imin(cy1, IX_Y + h);
    for (i = sc_ix.pos / IX_ROW; i < ix_n; i++) {
        int p, w, on = i == cur && !ix_found; unsigned c = on ? C(ON_PRIMARY_BOX) : C(ON_SURFACE), d = on ? c : C(ON_SURFACE_VAR); y = IX_Y + i * IX_ROW - sc_ix.pos;
        if (y >= cy1) break;
        if (on) rrect(18, y + 2, W - 40, IX_ROW - 4, 12, C(PRIMARY_BOX), 256); else { if (i + 1 < ix_n && (i + 1 != cur || ix_found)) line(34, y + IX_ROW - 1, W - 72); veil(B_ROW + i, 18, y + 2, W - 40, IX_ROW - 4, 12); }
        snprintf(b, sizeof b, "%d", (bk_img ? ix_pg[i] : ix_page(ix_at[i])) + 1); textr(&f_small, W - 40, y + (IX_ROW - f_small.h) / 2, b, d); w = W - 94 - width(&f_small, b);
        if (!ix_found) {                        // un capitolo; i sottotitoli rientrano
            int sub = bk_txt[ix_at[i]+1] == '#', a = ix_at[i] + 2 + sub; const char *e = strchr(bk_txt + a, '\n');
            ix_piece(b, sizeof b, a, e ? e - bk_txt : bk_len); text(sub ? &f_txt : &f_lab, sub ? 62 : 34, y + (IX_ROW - f_txt.h) / 2, clip(sub ? &f_txt : &f_lab, b, w - (sub ? 32 : 0)), c);
        } else {                                // una riga con la parola in mezzo
            int a = ix_at[i], e = ix_match(a, ix_pat), z = y + (IX_ROW - f_txt.h) / 2; x = 34;
            for (p = a; p > 0 && a - p < 46 && bk_txt[p-1] != '\n'; p--) ;
            if (p > 0 && bk_txt[p-1] != '\n') while (p < a && bk_txt[p-1] != ' ') p++; else while (p < a && (bk_txt[p] == '#' || bk_txt[p] == ' ')) p++;     // senza i segni dei titoli
            ix_piece(b, sizeof b, p, a); text(&f_txt, x, z, b, d); x += width(&f_txt, b);
            ix_piece(b, sizeof b, a, e); rrect(x - 3, z - 2, width(&f_txt, b) + 6, f_txt.h + 4, 6, C(PRIMARY_BOX), 256); text(&f_txt, x, z, b, C(ON_PRIMARY_BOX)); x += width(&f_txt, b);
            for (p = e; p < bk_len && p - e < 150 && bk_txt[p] != '\n'; p++) ;
            ix_piece(b, sizeof b, e, p); if (34 + w > x) text(&f_txt, x, z, clip(&f_txt, b, 34 + w - x), d);
        }
    }
    cy0 = sy0; cy1 = sy1; bar(&sc_ix);
}
static void ix_tap(int i)
{
    if (i < 0 || i >= ix_n) return;
    if (bk_img) { bk_page = imax(0, imin(ix_pg[i], bk_np - 1)); ix_close(); return; }
    if (ix_found) { ix_hl0 = ix_at[i]; ix_hl1 = ix_match(ix_at[i], ix_pat); }
    ix_go(ix_at[i]);
}
static int ix_action(int id)
{
    switch (id) {
    case B_IXOPEN: ix_open(); break;
    case B_IXFIND: ix_edit = !ix_edit; if (ix_edit) { ix_in[ix_il = 0] = 0; shift = 0; } inval_all(); break;
    case B_IXBACK: ix_go(ix_back); ix_back = ix_to = -1; break;
    case B_IXCH: ix_chapters(); ix_scroll(); inval_all(); break;
    default: return 0;
    }
    return 1;
}
