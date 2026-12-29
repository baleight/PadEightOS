// webset.h - Impostazioni di Internet (l'ingranaggio nella sua barra): motore, pagina di apertura, caratteri, e i preferiti da riordinare.
// Le scelte e la barra: webconf.h. E' una "struct app" senza icona, cosi' ha i suoi campi per scrivere (form.h).
#define WS_LW (PORT ? 736 : 484)
#define WS_RX (PORT ? 16 : 512)
#define WS_RY (PORT ? 660 : 48)
#define WS_RW (PORT ? 736 : 496)
#define WS_RH (PORT ? 300 : 656)
#define WS_ROWS ((WS_RH - 60) / 52)
enum { WR_ENG = B_ROW, WR_ST = B_ROW + 4, WR_FS = B_ROW + 7, WR_BAR = B_ROW + 10, WR_JS, WR_CLR, WR_PAGE, WR_OK, WR_NO, WR_PC, WR_FV = B_ROW + 20, WR_UP = B_ROW + 40, WR_ED = B_ROW + 60, WR_DEL = B_ROW + 80 };
static const char *const ws_stl[3] = {"Sito del motore", "Pagina iniziale", "Un indirizzo"}, *const ws_fsl[3] = {"Normali", "Grandi", "Molto grandi"};
static int ws_ed = -1, ws_pg, ws_da, ws_da_pc; static char ws_et[100], ws_eu[400];     // ws_ed: il preferito che si cambia; -2 l'indirizzo di apertura
static void ws_edit(int i)
{
    ws_ed = i; fm_clear(); fm_lw = 100;
    if (i >= 0) { strlcpy(ws_et, fv[i].t, sizeof ws_et); fm_add(ws_et, sizeof ws_et, "Nome", "", FM_NAME); }
    strlcpy(ws_eu, i >= 0 ? fv[i].u : ws_url, sizeof ws_eu); fm_add(ws_eu, sizeof ws_eu, "Indirizzo", "www.esempio.it", FM_ASC);
    layout(); fm_focus(0, -1); inval_all();
}
static void ws_done(int ok)
{
    static char u[420]; int i = ws_ed; char *c;
    if (ok) {
        for (c = ws_eu; *c; c++) if ((unsigned char)*c <= ' ') memmove(c, c + 1, strlen(c)), c--;
        if (!strchr(ws_eu, '.') || (strstr(ws_eu, "://") && strncmp(ws_eu, "http", 4))) { say("Questo indirizzo non è completo"); return; }
        snprintf(u, sizeof u, "%s%s", url_pre(ws_eu), ws_eu);
        if (i == -2) { strlcpy(ws_url, u, sizeof ws_url); ws_st = WS_MIA; ws_save(); }
        else if (i >= 0 && i < fv_n) { fv[i].u = u; fv[i].t = ws_et[0] ? ws_et : u; fv_save(); }
    }
    ws_ed = -1; fm_clear(); inval_all();
}
static void ws_field(int i) { if (i == -1) ws_done(1); }
static void ws_layout(void)
{
    int i, k, x = 16, w = WS_LW, r = WS_ROWS;
    if (ws_ed != -1) {
        for (i = 0; i < fm_k; i++) fm_place(i, 32, 96 + i * 52, W - 64);
        i = 104 + fm_k * 52; add(WR_OK, W - 172, i, 140, 44, ST_ACC, "Salva"); add(WR_NO, W - 324, i, 140, 44, ST_OUT, "Annulla"); return;
    }
    fv_sync(); if (ws_pg * r >= fv_n) ws_pg = 0;
    seg_add(WR_ENG, WS_ENG, x + 16, 92, w - 32, 44); seg_add(WR_ST, 3, x + 16, 224, w - 32, 44); seg_add(WR_FS, 3, x + 16, 356, w - 32, 44);
    add(WR_BAR, x, 424, w, 52, ST_ROW, 0); add(WR_JS, x, 476, w, 52, ST_ROW, 0); add(WR_PC, x, 528, w, 52, ST_ROW, 0); add(WR_CLR, x, 596, w, 52, ST_ROW, 0);
    x = WS_RX; w = WS_RW;
    for (k = 0; k < r && (i = ws_pg * r + k) < fv_n; k++) {
        int y = WS_RY + 52 + k * 52;
        add(WR_FV + k, x, y, w - 156, 52, ST_ROW, 0); if (i) add(WR_UP + k, x + w - 156, y + 2, 48, 48, ST_ICO, SY_arrow_upward);
        add(WR_ED + k, x + w - 106, y + 2, 48, 48, ST_ICO, SY_edit); add(WR_DEL + k, x + w - 56, y + 2, 48, 48, ST_ICO, SY_delete);
    }
    if (fv_n > r) { static char l[40]; snprintf(l, sizeof l, "Pagina %d di %d", ws_pg + 1, (fv_n + r - 1) / r); add(WR_PAGE, x + w - 176, WS_RY + 6, 164, 40, ST_NORM, l); }
}
static void ws_draw(void)
{
    int i, k, x = 16, w = WS_LW, r = WS_ROWS; const char *s;
    if (ws_ed != -1) { card(16, 48, W - 32, 112 + fm_k * 52); text(&f_title, 32, 60, ws_ed == -2 ? "La pagina che si apre per prima" : "Preferito", C(ON_SURFACE)); fm_draw(); return; }
    card(x, 48, w, 124); text(&f_title, x + 16, 58, "Motore di ricerca", C(ON_SURFACE));
    for (i = 0; i < WS_ENG; i++) seg(WR_ENG + i, i, WS_ENG, ws_eg == i, ws_e[i].name);
    s = ws_eg == WE_GOOGLE ? "Col PC collegato. Senza PC cerca DuckDuckGo." : ws_eg == WE_BING ? "Alcune parti dei risultati possono sovrapporsi." : ws_eg == WE_WIKI ? "Cerca solo fra le voci dell'enciclopedia." : "Il più leggero, con risultati in italiano.";
    text(&f_small, x + 16, 144, clip(&f_small, s, w - 32), C(ON_SURFACE_VAR));
    card(x, 180, w, 124); text(&f_title, x + 16, 190, "Quando si apre", C(ON_SURFACE));
    for (i = 0; i < 3; i++) seg(WR_ST + i, i, 3, ws_st == i, ws_stl[i]);
    s = ws_st == WS_MIA ? ws_url : ws_st == WS_NOSTRA ? "Ricerca, preferiti e pagine viste di recente." : ws_e[ws_eg].home ? ws_e[ws_eg].home : "Senza PC la pagina di Bing non si vede: si apre quella iniziale.";
    text(&f_small, x + 16, 276, clip(&f_small, s, w - 32), C(ON_SURFACE_VAR));
    card(x, 312, w, 100); text(&f_title, x + 16, 322, "Caratteri delle pagine", C(ON_SURFACE));
    for (i = 0; i < 3; i++) seg(WR_FS + i, i, 3, ws_fs == i, ws_fsl[i]);
    card(x, 420, w, 164); ss_row(WR_BAR, x, 424, w, 52, SY_star, "Barra dei preferiti", 0); lever(x + w - 72, 434, ws_bar, 0);
    ss_row(WR_JS, x, 476, w, 52, SY_web_asset, "JavaScript", "Spento: pagine più veloci, qualcuna incompleta"); lever(x + w - 72, 486, ws_js, 0);
    ss_row(WR_PC, x, 528, w, 52, SY_desktop_windows, "Usa Chrome del PC", "Quando è collegato col cavo: i siti si vedono interi"); lever(x + w - 72, 538, ws_pc, 0);
    card(x, 592, w, 60); ss_row(WR_CLR, x, 596, w, 52, SY_delete_sweep, "Cancella pagine viste e cookie", "Dell'iPad. Quelli di Chrome, dal suo menu");
    x = WS_RX; w = WS_RW; card(x, WS_RY, w, WS_RH); text(&f_title, x + 16, WS_RY + 14, "Preferiti", C(ON_SURFACE));
    if (!fv_n) empty_in(x, w, WS_RY + (PORT ? 80 : 220), SY_star, "Nessun preferito", "Apri una pagina e tocca la stella in basso.");
    for (k = 0; k < r && (i = ws_pg * r + k) < fv_n; k++) {
        int y = WS_RY + 52 + k * 52;
        veil(WR_FV + k, x + 4, y, w - 164, 52, 12); text(&f_txt, x + 16, y + 4, clip(&f_txt, fv[i].t, w - 188), C(ON_SURFACE));
        s = strstr(fv[i].u, "://"); text(&f_small, x + 16, y + 28, clip(&f_small, s ? s + 3 : fv[i].u, w - 188), C(ON_SURFACE_VAR));
    }
}
static int ws_del;
static int ws_action(int id)
{
    int i, r = WS_ROWS; static char u[4100], l[120];
    if (scr != S_WSET) return 0;
    if (id == WR_OK || id == WR_NO) { ws_done(id == WR_OK); return 1; }
    if (id >= WR_ENG && id < WR_ENG + WS_ENG) ws_eg = id - WR_ENG;
    else if (id >= WR_ST && id < WR_ST + 3) { if (id == WR_ST + WS_MIA) { ws_edit(-2); return 1; } ws_st = id - WR_ST; }
    else if (id >= WR_FS && id < WR_FS + 3) { if (ws_fs != id - WR_FS) ws_dirty = 1; ws_fs = id - WR_FS; }
    else if (id == WR_BAR) { ws_bar = !ws_bar; w_resize(); }
    else if (id == WR_JS) { ws_js = !ws_js; ws_dirty = 1; }
    else if (id == WR_PC) ws_pc = !ws_pc;
    else if (id == WR_CLR) { ask(WR_CLR, "Cancellare pagine viste e cookie?", "Le schede aperte si chiudono. I preferiti restano.", "Cancella", 1); return 1; }
    else if (id == WR_PAGE) { ws_pg++; inval_all(); return 1; }
    else if (id >= WR_FV && id < WR_FV + r) { if ((i = ws_pg * r + id - WR_FV) < fv_n) { strlcpy(u, fv[i].u, sizeof u); if (ws_da != S_WEB && ws_pc && nv_open(u, 0)) return 1; go(S_WEB); w_to(u); } return 1; }
    else if (id >= WR_UP && id < WR_UP + r) { if ((i = ws_pg * r + id - WR_UP) > 0 && i < fv_n) { char *a = fv[i].u, *b = fv[i].t; fv[i] = fv[i-1]; fv[i-1].u = a; fv[i-1].t = b; fv_save(); } inval_all(); return 1; }
    else if (id >= WR_ED && id < WR_ED + r) { if ((i = ws_pg * r + id - WR_ED) < fv_n) { if (strlen(fv[i].u) >= sizeof ws_eu) say("Questo indirizzo è troppo lungo per cambiarlo qui"); else ws_edit(i); } return 1; }
    else if (id >= WR_DEL && id < WR_DEL + r) { if ((ws_del = ws_pg * r + id - WR_DEL) < fv_n) { strlcpy(l, clip(&f_txt, fv[ws_del].t, 440), sizeof l); ask(WR_DEL, "Togliere questo preferito?", l, "Togli", 1); } return 1; }
    else return 0;
    ws_save(); w_homepage(); inval_all(); return 1;
}
static int ws_confirm(int act)
{
    if (scr != S_WSET) return 0;
    if (act == WR_CLR) { hi_n = 0; w_homepage(); if (w_pid) { ws_re[0] = 0; ws_dirty = 2; } say("Cancellati"); return 1; }        // i cookie stanno solo nella memoria del browser: chiudendolo spariscono
    if (act == WR_DEL && ws_del < fv_n) { int i; for (i = ws_del; i < fv_n - 1; i++) fv[i] = fv[i+1]; fv_n--; fv_save(); inval_all(); return 1; }
    return 0;
}
static int ws_back(void) { if (ws_ed != -1) { ws_done(0); return 1; } if (ws_da != S_WEB || ws_pc > ws_da_pc) { action(B_NAVI); return 1; } go(S_WEB); if (!w_pid) w_start(ws_first()); return 1; }
static void ws_leave(int to)
{
    (void)to; ws_ed = -1;
    if (ws_dirty && w_pid) { if (ws_dirty == 1) strlcpy(ws_re, strncmp(w_url, "http", 4) ? "" : w_url, sizeof ws_re); if (!ws_re[0]) strlcpy(ws_re, ws_first(), sizeof ws_re); kill(w_pid, SIGTERM); }
    ws_dirty = 0;
}
static void ws_enter(int from) { ws_da = from; ws_da_pc = ws_pc; }
static int ws_reopen(int s) { go(s); return 1; }
static const struct ap_word ws_words[] = {{0}};
static struct app ws_app = {.api = APP_API, .size = sizeof(struct app), .id = "internet", .name = "Impostazioni di Internet", .scr = {S_WSET}, .words = ws_words, .layout = ws_layout, .draw = ws_draw, .action = ws_action, .confirm = ws_confirm,
    .back = ws_back, .field = ws_field, .leave = ws_leave, .enter = ws_enter, .reopen = ws_reopen};
