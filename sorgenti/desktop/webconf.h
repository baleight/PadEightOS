// webconf.h - le scelte di Internet (motore di ricerca, pagina di apertura, barra dei preferiti...) e la barra. La schermata per cambiarle: webset.h.
// Internet e' una sola app con due motori: Chrome sul PC (il modulo "navigatore", schermata sua ma stessa casella, barra e impostazioni) quando il PC
// risponde, NetSurf sull'iPad quando non c'e' (w_chrome).
// Stanno in RUNDIR/internet.conf, che bin/memo salva: una riga di numeri, ognuno piu' uno (0 = mai scelto), e una con l'indirizzo di apertura.
#define WS_FILE RUNDIR "/internet.conf"
#define WS_ENG 4
enum { WE_DDG, WE_BING, WE_GOOGLE, WE_WIKI };
enum { WS_MOTORE, WS_NOSTRA, WS_MIA };          // che cosa si apre
// home 0: quella pagina qui non si vede (Bing resta grigia), si usa la nostra. form e hide: per la casella della pagina iniziale. I risultati di Google
// vogliono un browser completo: si cercano in Chrome, e senza PC con DuckDuckGo (ws_eng)
static const struct { const char *name, *pre, *home, *form, *field, *hide; } ws_e[WS_ENG] = {
    {"DuckDuckGo", "https://html.duckduckgo.com/html/?kl=it-it&q=", "https://html.duckduckgo.com/html/", "https://html.duckduckgo.com/html/", "q", "<input type=hidden name=kl value=it-it>"},
    {"Bing", "https://www.bing.com/search?q=", 0, "https://www.bing.com/search", "q", ""},
    {"Google", "https://www.google.com/search?q=", "https://www.google.com/", 0, 0, 0},
    {"Wikipedia", "https://it.wikipedia.org/w/index.php?search=", "https://it.wikipedia.org/", "https://it.wikipedia.org/w/index.php", "search", ""}};
static int ws_eg, ws_st, ws_bar = 1, ws_fs, ws_js = 1, ws_pc = 1; static char ws_url[400];
static int ws_dirty; static char ws_re[1024];   // il browser va riavviato (caratteri, JavaScript); la pagina da riaprire
static void ws_load(void)
{
    char b[600], *e; int v[6] = {0, 0, 0, 0, 0, 0}, i, n = rdfile(WS_FILE, b, sizeof b);
    if (n <= 0 || !(e = strchr(b, '\n'))) return;
    *e++ = 0; { const char *p = b; for (i = 0; i < 6 && *p; i++) { v[i] = atoi(p); p = skip(p, 1); } }
    if (v[0] >= 1 && v[0] <= WS_ENG) ws_eg = v[0] - 1;
    if (v[1] >= 1 && v[1] <= 3) ws_st = v[1] - 1;
    ws_bar = v[2] != 1; if (v[3] >= 1 && v[3] <= 3) ws_fs = v[3] - 1; ws_js = v[4] != 1; ws_pc = v[5] != 1;
    for (i = 0; (unsigned char)e[i] > ' ' && i < (int)sizeof ws_url - 1; i++) ws_url[i] = e[i];
    ws_url[i] = 0; if (strncmp(ws_url, "http", 4)) ws_url[0] = 0;
    if (ws_st == WS_MIA && !ws_url[0]) ws_st = WS_MOTORE;
}
static void ws_save(void)
{
    char b[600]; int n = snprintf(b, sizeof b, "%d %d %d %d %d %d\n%s\n", ws_eg + 1, ws_st + 1, ws_bar + 1, ws_fs + 1, ws_js + 1, ws_pc + 1, ws_url);
    if (put_file(WS_FILE, b, n)) say("Salvataggio non riuscito");
}
static int ws_eng(void) { return ws_eg == WE_GOOGLE && !(ws_pc && usb_up && nv_stato()) ? WE_DDG : ws_eg; }     // quello che adesso puo' rispondere: Google vuole Chrome, e quindi il cavo
static void url_q(char *o, int n, const char *pre, const char *t);
static void ws_query(char *o, int n, const char *t) { url_q(o, n, ws_e[ws_eng()].pre, t); }            // l'indirizzo che cerca queste parole
static const char *ws_first(void)               // la pagina di apertura; senza Wi-Fi la nostra, che non ha bisogno di niente
{
    if (!wifi_on() || ws_st == WS_NOSTRA) return "file://" RUNDIR "/inizio.html";
    if (ws_st == WS_MIA && ws_url[0]) return ws_url;
    return ws_e[ws_eg].home ? ws_e[ws_eg].home : "file://" RUNDIR "/inizio.html";
}

static int w_chrome(void)                       // Internet si apre in Chrome, se il PC c'e': 0 = no, si usa NetSurf. Se poi il PC non risponde ci pensa il modulo a tornare qui
{
    static const char *const h[WS_ENG] = {"https://duckduckgo.com/", "https://www.bing.com/", "https://www.google.com/", "https://it.wikipedia.org/"}; char u[420];
    if (!ws_pc || !usb_up || !nv_stato()) return 0;
    snprintf(u, sizeof u, "apri:%s", ws_st == WS_MIA && ws_url[0] ? ws_url : h[ws_eg]); return nv_open(u, 0);
}

// ---------------------------------------------------------- i preferiti: una riga l'uno, indirizzo, tabulazione, titolo
#define FV_MAX 200
static char fv_b[50000]; static struct { char *u, *t; } fv[FV_MAX]; static int fv_n, fv_full;     // fv_full: ce ne sono altri che qui non stanno: non si riscrive
static int fav_ch;                              // quante volte sono cambiati
static void fv_sync(void)                       // li rilegge se sono cambiati, anche da File
{
    static long mt = -2, sz; static int ch = -1; struct stat st; char *p, *e; int n;
    if (stat(FAVS, &st)) { st.st_mtime = -1; st.st_size = 0; }
    if (ch == fav_ch && mt == (long)st.st_mtime && sz == (long)st.st_size) return;
    ch = fav_ch; mt = st.st_mtime; sz = st.st_size; fv_n = 0; fv_full = sz >= (long)sizeof fv_b - 1;
    if (mt == -1 || (n = rdfile(FAVS, fv_b, sizeof fv_b)) <= 0) return;
    for (p = fv_b; *p; p = e + 1) {
        if ((e = strchr(p, '\n'))) *e = 0;
        if (*p && *p != '\t') {
            if (fv_n == FV_MAX) { fv_full = 1; break; }
            fv[fv_n].u = p; if ((p = strchr(p, '\t'))) *p++ = 0; fv[fv_n].t = p && *p ? p : fv[fv_n].u; fv_n++;
        }
        if (!e) break;
    }
}
static int fv_save(void)                        // 0 = fatto. Dopo si rileggono: fv puo' indicare testi di altri
{
    static char o[60000]; int i, n = 0;
    if (fv_full) { say("Sono troppi per cambiarli qui: apri preferiti.txt da File"); return 1; }
    for (i = 0; i < fv_n; i++) {
        int a = strlen(fv[i].u), b = strlen(fv[i].t); if (n + a + b + 2 > (int)sizeof o) break;
        memcpy(o + n, fv[i].u, a); n += a; o[n++] = '\t'; memcpy(o + n, fv[i].t, b); n += b; o[n++] = '\n';
    }
    i = i < fv_n || put_file(FAVS, o, n); if (i) say("Salvataggio non riuscito");
    fav_ch++; fv_sync(); w_homepage(); return i;
}

// ---------------------------------------------------------- la barra, sopra la pagina
#define WB_H 40
#define W_TOP (TOPH + (ws_bar ? WB_H : 0))      // dove comincia la pagina. TOPH e PG_H restano quelli delle app
#define W_PH (NAVY - W_TOP)                     // e quanto e' alta
#define WB_ROW (B_ROW + 200)                    // i bottoni di Internet che non hanno un nome fra i B_
#define WB_MORE (B_ROW + 300)
#define WB_GEAR (B_ROW + 301)
#define WB_NAVI (B_ROW + 302)
#define WB_NAV2 (B_ROW + 303)
static void wb_layout(void)
{
    int i, x = 8, w;
    if (!ws_bar) return;
    fv_sync();
    for (i = 0; i < fv_n && i < 40; i++) {
        w = imax(56, imin(200, width(&f_small, fv[i].t) + 28)); if (x + w > W - 60) break;
        add(WB_ROW + i, x, TOPH, w, WB_H, ST_ROW, 0); x += w + 6;
    }
    if (!fv_n) add(WB_MORE, 0, TOPH, W, WB_H, ST_ROW, 0); else add(WB_MORE, W - 56, TOPH, 56, WB_H, ST_ROW, 0);
}
static void wb_draw(void)
{
    int i;
    if (!ws_bar || cy0 >= TOPH + WB_H || cy1 <= TOPH) return;
    fill(0, TOPH, W, WB_H, C(BOX_LOW));
    for (i = 0; i < nb; i++) if (B[i].id >= WB_ROW && B[i].id < WB_ROW + fv_n) {
        const char *t = fv[B[i].id - WB_ROW].t; int on = scr == S_WEB && !strcmp(fv[B[i].id - WB_ROW].u, w_url); unsigned bg = on ? C(PRIMARY_BOX) : C(BOX_HIGHEST), fg = on ? C(ON_PRIMARY_BOX) : C(ON_SURFACE);
        rrect(B[i].x, TOPH + 5, B[i].w, 30, 15, down_on(B[i].id) ? held(bg, fg) : bg, 256);
        textc(&f_small, B[i].x, TOPH + 5, B[i].w, 30, clip(&f_small, t, B[i].w - 24), fg);
    }
    if (!fv_n) { sym(16, TOPH + 8, SY_star, C(ON_SURFACE_VAR)); text(&f_small, 50, TOPH + (WB_H - f_small.h) / 2, "Qui stanno i preferiti: per aggiungere la pagina aperta tocca la stella in basso", C(ON_SURFACE_VAR)); }
    else { if (down_on(WB_MORE)) rrect(W - 52, TOPH + 2, 48, 36, 18, C(ON_SURFACE), 24); sym(W - 40, TOPH + 8, SY_more_horiz, C(ON_SURFACE_VAR)); }
}
static void w_navi(void)                        // la stessa pagina in Chrome, sul PC
{
    if (strncmp(w_url, "http", 4)) say("Apri prima un sito");
    else if (!nv_stato()) ap_want("Navigatore");
    else nv_open(w_url, 1);                     // se il PC non c'e', la sua schermata dice che cosa fare
}
static int w_blank(void)                        // la pagina e' tutta di un colore: qui non si vede niente
{
    int x, y; unsigned c;
    if (!w_px || w_pw != W || w_max > 0) return 0;
    c = w_px[0] & 0xffffff;
    for (y = 0; y < W_PH; y += 3) for (x = 0; x < W; x += 5) if ((w_px[y * W + x] & 0xffffff) != c) return 0;
    return 1;
}
