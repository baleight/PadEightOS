// leggi.h - il lettore: un testo diviso in pagine, da sfogliare col dito. Lo usano "Leggi" di Internet e le app (libri, notizie, voci di
// Wiki, messaggi). Chi ha qualcosa da far leggere chiama bk_take(), mette in bk_txt il testo (un capoverso per riga, "# " davanti ai
// titoli) e chiama bk_show(). Finche' si legge, l'app a schermo (A) resta la sua: i bottoni li mette lei, e per prima vede i tocchi.
// Le pagine possono essere anche immagini (bk_img): allora le disegna l'app, che chiama lo stesso bk_take() e bk_show().
#define BK_TXT (4 << 20)
#define BK_PG 30000
static char bk_txt[BK_TXT + 8], bk_kind[24], bk_url[400];       // bk_kind: che cos'e' ("Notizie"), per il nome di quello che si salva; bk_url: l'indirizzo, o il file
static int bk_len, bk_pg[BK_PG], bk_np, bk_page, bk_pos;        // dove comincia ogni pagina; quante; quella aperta, e il suo primo byte
static int bk_img, bk_one, bk_low, bk_kept;     // bk_one: una colonna sola; bk_low: i pixel in fondo che disegna l'app; bk_kept: salvata
static int bk_from;                             // la schermata di chi fa leggere: S_BOOKS, S_NEWS, S_WIKI, S_MAIL, S_WEB...
static int bk_free = 1, bk_gen, bk_last;        // bk_free: bk_txt non e' di nessuno; bk_gen: il numero di questa pagina, bk_last: l'ultimo dato
static int bk_size = 1, bk_theme, bk_inv, bk_lw, bk_lf;         // corpo e tema (nelle impostazioni); bk_inv: le pagine PDF sono invertite; larghezza e corpo per cui e' impaginato
static const struct font *const bk_font[3] = {&f_bk1, &f_bk2, &f_bk3};
static int bk_dark(void) { return bk_theme != 1 && (bk_theme == 2) != as_dark; }        // la pagina e' scura: come il sistema (0) o il contrario (2)
static unsigned bk_col(int r) { return bk_theme == 1 ? r == C_SURFACE ? 0xf1e5c8 : r == C_ON_SURFACE ? 0x4a3b28 : r == C_ACCENT ? 0x1854be : 0xffde78 : as_roles[as_hue][bk_dark()][r]; }     // seppia ha i suoi colori: li controlla tinte.py
#define BK_COLS (PORT || bk_one ? 1 : 2)        // in orizzontale due colonne
#define BK_CW (PORT ? 656 : bk_one ? 800 : 440)
#define BK_X(c) ((W - BK_COLS * BK_CW - (BK_COLS - 1) * 72) / 2 + (c) * (BK_CW + 72))
#define BK_TOP (TOPH + 20)
#define BK_BOT (NAVY - 36 - bk_low)
static void w_visit(const char *url);
static int bk_live(void) { return scr == S_READ && !bk_free && rd_gen == bk_gen; }      // la pagina a schermo e' quella in bk_txt: bk_page e bk_pos sono i suoi

// ---------------------------------------------------------- testi scaricati
// Li prende e li ripulisce il browser: "nsfb --testo" per "Leggi" (../browser/testo.h), "nsfb --app ID" con la parte per Internet di un'app
// (../app/ID/motore.c, vedi ../browser/app.h). Col Wi-Fi direttamente, altrimenti passando dal PC.
static char nw_err[96];                         // perche' non e' andata
#define NW_N 8
static struct { int pid; char out[96]; } nw_out[NW_N];
static void nw_reaped(int pid)                  // prima di tutti gli altri: chi l'aveva chiesto trova il risultato dove l'aspettava
{
    char p[128]; int i; struct statx x;
    for (i = 0; i < NW_N; i++) if (pid && nw_out[i].pid == pid) {
        nw_out[i].pid = 0; snprintf(p, sizeof p, WTMP "/u/%s", base(nw_out[i].out));
        if (my_syscall2(__NR_rename, p, nw_out[i].out) < 0) continue;
        // si guarda adesso che sta in una cartella nostra, e nessuno lo puo' cambiare: solo un file vero, perche' un collegamento porterebbe a uno che non e' suo
        if (my_syscall5(__NR_statx, AT_FDCWD, nw_out[i].out, AT_SYMLINK_NOFOLLOW, STATX_TYPE, &x) < 0 || !S_ISREG(x.stx_mode)) my_syscall1(__NR_unlink, nw_out[i].out); else my_syscall3(__NR_chown32, nw_out[i].out, 0, 0);
    }
}
static int nw_start(const char *app, const char *mode, const char *arg, const char *out)        // app: 0 = "Leggi"; il numero del processo, o 0 col motivo in nw_err
{
    static char px[64], a[1600], o[96]; static char *av[9]; int pid, k = 0, now = -1;
    nw_err[0] = 0;
    if (!exists(NSDIR "/nsfb")) { strlcpy(nw_err, "Serve il browser, che non c'è", sizeof nw_err); return 0; }
    strlcpy(px, wifi_on() ? "-" : "http://" PROXY_IP ":3128", sizeof px);
    strlcpy(a, arg, sizeof a); strlcpy(o, out, sizeof o); unlink(o);
#ifndef UI_TEST                                 // gira nella gabbia: il risultato lo lascia li', e quando ha finito lo si porta fuori (nw_reaped)
    { int i; for (i = 0; i < NW_N - 1 && nw_out[i].pid; i++) ; now = i; snprintf(o, sizeof o, WTMP "/u/%s", base(out)); gb_file(GB_BROWSER, WTMP "/u", 1); }
#endif
    av[k++] = (char *)NSDIR "/nsfb"; av[k++] = (char *)(app ? "--app" : "--testo"); if (app) av[k++] = (char *)app; av[k++] = px; if (app) av[k++] = (char *)mode; av[k++] = a; av[k++] = o; av[k] = 0;
    unlink(o);
#ifndef UI_TEST
    snprintf(o, sizeof o, RUNDIR "/u/%s", base(out)); sp_gabbia = GB_BROWSER;
#endif
    if (!(pid = run_bg(av, 0))) strlcpy(nw_err, "Non parte", sizeof nw_err);
    sp_gabbia = 0; if (now >= 0) { nw_out[now].pid = pid; strlcpy(nw_out[now].out, out, sizeof nw_out[0].out); }
    return pid;
}
static int nw_read(const char *file, char *b, int max)     // 1 = buono; altrimenti il motivo resta in nw_err
{
    int n = rdfile(file, b, max); char *e;
    if (n > 3 && !strncmp(b, "OK\n", 3)) return 1;
    if (n > 4 && !strncmp(b, "ERR ", 4)) { if ((e = strchr(b, '\n'))) *e = 0; strlcpy(nw_err, b + 4, sizeof nw_err); }
    else strlcpy(nw_err, "La risposta non è arrivata", sizeof nw_err);
    return 0;
}
static int nw_fields(char *l, char **f, int n)             // campi separati da tabulazioni; quelli che mancano restano vuoti
{
    static char none[1]; int k; char *p;
    f[0] = l; for (k = 1; k < n; k++) f[k] = none;
    for (k = 1; k < n && (p = strchr(f[k-1], '\t')); k++) { *p = 0; f[k] = p + 1; }
    return k;
}

// ---------------------------------------------------------- impaginazione
static int ix_on, ix_hl0, ix_hl1;               // il foglio dell'indice; il testo evidenziato: quello trovato con la ricerca (bookix.h), o scelto
static int bk_hx = -1, bk_hyy, bk_hp;           // bk_word: il punto toccato, e il carattere che c'e' sotto
static int bk_it, bk_hy;                        // il testo e' in italiano; la riga appena misurata finisce col trattino
static void bk_lang(void)                       // con le sillabe si va a capo solo nei testi italiani
{
    static const char *const w[] = {" di ", " che ", " la ", " il ", " non ", " the ", " and ", " les ", " und ", " que ", " los "}; int n[2] = {0, 0}, i, k; const char *s = bk_txt;
    for (i = 0; i < 60000 && (s = strchr(s, ' ')); i = s - bk_txt, s++) for (k = 0; k < 11; k++) if (!strncmp(s, w[k], strlen(w[k]))) n[k > 4]++;
    bk_it = n[0] > 3 * n[1];
}
// L'ultimo punto (in byte da s) in cui la parola s..e si puo' dividere in sillabe restando, col trattino, entro w pixel; 0 = nessuno.
static int bk_syl(const struct font *f, const char *s, const char *e, int w)
{
    static const char ac[] = "aaaaaa.ceeeeiiii.nooooo..uuuu"; char l[48]; short at[48], px[48]; int n = 0, k, b, x = 0, best = 0, a0 = 0; const char *s0 = s;
    #define BK_V(c) ((c) == 'a' || (c) == 'e' || (c) == 'i' || (c) == 'o' || (c) == 'u')
    #define BK_C(c) ((c) >= 'a' && (c) <= 'z' && !BK_V(c))
    w -= find(f, '-')->adv;
    while (s < e && n < 48) {
        int cp; at[n] = s - s0; px[n] = x; cp = utf8(&s); x += cp < 32 ? 0 : find(f, cp)->adv;
        if ((cp >= '0' && cp <= '9') || (cp >= 'A' && cp <= 'Z')) return 0;      // numeri, nomi propri, sigle
        l[n++] = cp < 128 ? cp : cp >= 0xe0 && cp < 0xe0 + 29 ? ac[cp - 0xe0] : '.';
    }
    for (k = 0; k < n; k++) {
        int m, c, d, cut;
        if (!BK_V(l[k]) && !BK_C(l[k])) { a0 = k + 1; continue; }                 // apostrofo o punteggiatura
        if (!k || !BK_V(l[k-1]) || !BK_C(l[k])) continue;
        for (b = k; b < n && BK_C(l[b]); b++) ;
        if (b + 1 > n || !BK_V(l[b])) continue;
        m = b - k; c = l[k]; d = l[k+1];                                           // m consonanti fra due vocali
        if (m == 1) cut = k;
        else if (c == d || (c == 'c' && d == 'q') || c == 'l' || c == 'm' || c == 'n' || c == 'r') cut = k + 1;
        else if (c == 's' || (m == 2 && (d == 'l' || d == 'r' || d == 'h' || (c == 'g' && d == 'n')))) cut = k;
        else cut = k + 1;
        if (px[cut] > w) break;
        for (b = cut; b < n && (BK_V(l[b]) || BK_C(l[b])); b++) ;
        if (cut - a0 >= 2 && b - cut >= 2) best = at[cut];
    }
    return best;
}
static int bk_break(const struct font *f, int p, int w, int *next, int *full)      // dove finisce la riga che comincia in p
{
    int i = p, sp = -1, x = 0, xs = 0;          // xs: dove comincia la parola in corso
    bk_hy = 0;
    while (i < bk_len && bk_txt[i] != '\n') {
        const char *s = bk_txt + i; int cp = utf8(&s), a = cp < 32 ? 0 : find(f, cp)->adv;
        if (x + a > w && i > p) {
            if (cp == ' ') { *next = i + 1; *full = 1; return i; }
            if (bk_it && f != &f_big && w - xs > w / 10) {                         // resterebbe troppo vuota: si divide la parola
                int ws = sp < p ? p : sp + 1, e = i, b; while (e < bk_len && bk_txt[e] != ' ' && bk_txt[e] != '\n') e++;
                if ((b = bk_syl(f, bk_txt + ws, bk_txt + e, w - xs))) { bk_hy = 1; *full = 1; return *next = ws + b; }
            }
            if (sp > p) { *next = sp + 1; *full = 1; return sp; }
            *next = i; *full = 1; return i;
        }
        x += a; if (cp == ' ') { sp = i; xs = x; }
        i = s - bk_txt;
    }
    *next = i < bk_len ? i + 1 : i; *full = 0; return i;
}
static void bk_puts(const struct font *f, int x, int y, int p, int end, int just, unsigned c, int hy)   // just: larghezza da riempire; hy: col trattino
{
    int ns = 0, wd = hy ? find(f, '-')->adv : 0, extra = 0, k = 0, lk = 0; const char *s;        // lk: un indirizzo da toccare, in blu
    for (s = bk_txt + p; s < bk_txt + end;) { int cp = utf8(&s); if (cp >= 32) wd += find(f, cp)->adv; ns += cp == ' '; }
    if (just && ns) extra = just - wd;
    if (extra < 0 || extra > just / 4) extra = 0;                   // una riga troppo vuota non si allarga
    if (bk_hx < 0) { int a = p; while (a > 0 && (unsigned char)bk_txt[a-1] > ' ') a--; lk = A->link(a); }       // la parola puo' cominciare nella riga prima
    for (s = bk_txt + p; s < bk_txt + end;) {
        int at = s - bk_txt, cp = utf8(&s); const struct glyph *g;
        if (cp < 32) continue;
        if (cp == ' ' && bk_hx < 0) lk = A->link(s - bk_txt);
        g = find(f, cp);
        if (bk_hx >= 0) { int w = g->adv; if (cp == ' ' && extra) { w += extra / ns + (k < extra % ns); k++; } if (bk_hx >= x && bk_hx < x + w && bk_hyy >= y && bk_hyy < y + f->h + 2) bk_hp = at; x += w; continue; }
        if (at >= ix_hl0 && at < ix_hl1) fill(x, y, g->adv + (cp == ' ' && extra ? extra / ns + 1 : 0), f->h, bk_col(C_PRIMARY_BOX));
        if (cp != ' ') glyph(f, g, x, y + f->asc, lk ? bk_col(C_ACCENT) : c);
        x += g->adv; if (cp == ' ' && extra) { x += extra / ns + (k < extra % ns); k++; }
    }
    if (hy && bk_hx < 0) glyph(f, find(f, '-'), x, y + f->asc, c);
}
static int bk_wid(const struct font *f, int p, int end)
{ int w = 0; const char *s; for (s = bk_txt + p; s < bk_txt + end;) { int cp = utf8(&s); if (cp >= 32) w += find(f, cp)->adv; } return w; }
// Impagina una schermata a partire da p (e se draw la disegna); torna dove comincia la successiva.
static int bk_lay(int p, int draw, unsigned fg)
{
    const struct font *f = bk_font[bk_size]; int c, lh = f->h + 2, next, full, end;
    for (c = 0; c < BK_COLS && p < bk_len; c++) {
        int x = BK_X(c), y = BK_TOP;
        while (p < bk_len && y + lh <= BK_BOT) {
            if (bk_txt[p] == '\r') { p++; continue; }
            if (bk_txt[p] == '\n') { p++; if (y > BK_TOP) y += lh / 2; continue; }
            if (bk_txt[p] == '#' && bk_txt[p+1] == '#' && bk_txt[p+2] == ' ' && (!p || bk_txt[p-1] == '\n')) {     // sottotitolo
                if (y > BK_TOP) { y += lh / 2; if (y + 2 * f_big.h > BK_BOT) break; }
                for (p += 3; p < bk_len && y + f_big.h <= BK_BOT;) {
                    end = bk_break(&f_big, p, BK_CW, &next, &full);
                    if (draw) bk_puts(&f_big, x, y, p, end, 0, fg, 0);
                    y += f_big.h; p = next; if (!full) break;
                }
                y += lh / 4;
                continue;
            }
            if (bk_txt[p] == '#' && bk_txt[p+1] == ' ' && (!p || bk_txt[p-1] == '\n')) {    // un capitolo comincia una colonna nuova
                if (y > BK_TOP) break;
                for (p += 2, y += 28; p < bk_len && y + f_big.h <= BK_BOT;) {
                    end = bk_break(&f_big, p, BK_CW, &next, &full);
                    if (draw) bk_puts(&f_big, x + (BK_CW - bk_wid(&f_big, p, end)) / 2, y, p, end, 0, fg, 0);
                    y += f_big.h; p = next; if (!full) break;
                }
                y += lh;
                continue;
            }
            end = bk_break(f, p, BK_CW, &next, &full);
            if (draw) bk_puts(f, x, y, p, end, full ? BK_CW : 0, fg, bk_hy);
            p = next; y += lh;
        }
    }
    return p;
}
static int bk_wch(int i)                        // il byte i fa parte di una parola (lettere anche accentate, non apostrofi ne' virgolette)
{
    unsigned char c;
    if (i < 0 || i >= bk_len) return 0;
    c = bk_txt[i]; if (c < 128) return (c | 32) >= 'a' && (c | 32) <= 'z';
    while (i > 0 && (bk_txt[i] & 0xC0) == 0x80) i--;
    c = bk_txt[i]; return c >= 0xC3 && c <= 0xCF;
}
static int bk_word(char *o, int n, int x, int y)        // la parola disegnata in x,y, senza maiuscole
{
    int a, b, l = 0;
    if (bk_img || !bk_np) return 0;
    bk_hx = x; bk_hyy = y; bk_hp = -1; bk_lay(bk_pg[bk_page], 1, 0); bk_hx = -1;
    if (bk_hp >= 0 && !bk_wch(bk_hp)) bk_hp += bk_wch(bk_hp - 1) ? -1 : 1;      // fra due parole: quella accanto
    if (bk_hp < 0 || !bk_wch(bk_hp)) return 0;
    for (a = bk_hp; bk_wch(a - 1); a--) ;
    for (b = bk_hp; bk_wch(b); b++) ;
    if (b - a >= n) return 0;
    for (; a < b; a++, l++) { unsigned char c = bk_txt[a]; o[l] = (c >= 'A' && c <= 'Z') || (l && (unsigned char)o[l-1] == 0xC3 && c >= 0x80 && c <= 0x9E) ? c + 32 : c; }
    o[l] = 0; return l;
}
static void bk_paginate(void)                   // tutte le pagine: un romanzo intero richiede un decimo di secondo
{
    int p = 0, q;
    bk_lang(); bk_np = 0; while (p < bk_len && bk_np < BK_PG) { bk_pg[bk_np++] = p; q = bk_lay(p, 0, 0); if (q <= p) break; p = q; }
    if (!bk_np) bk_pg[bk_np++] = 0;
    for (bk_page = 0; bk_page + 1 < bk_np && bk_pg[bk_page+1] <= bk_pos; bk_page++) ;
    bk_lw = W; bk_lf = bk_size;
}


// ---------------------------------------------------------- aprire una pagina
static void bk_step(int d); static void rs_off(void); static void rt_hold(int from); static void bk_layout(void);
#include "bookix.h"
static void bk_take(int from)                   // prima di cambiare bk_txt e il resto per far leggere altro; from: la schermata di chi lo fa
{
    if (!bk_free && scr == S_READ) A->leave(S_READ);
    if (!bk_free) rt_hold(from);                // se serve per tornarci, la pagina di adesso si mette da parte (torna.h)
    bk_free = 1; bk_gen = ++bk_last;
}
static void bk_show(int from, const char *kind, const char *url)        // si legge dall'inizio, o da bk_pos se lo si mette subito dopo
{
    if (kind != bk_kind) strlcpy(bk_kind, kind, sizeof bk_kind);
    if (url != bk_url) strlcpy(bk_url, url, sizeof bk_url);
    bk_from = from; bk_free = bk_img = bk_one = bk_low = bk_kept = bk_np = bk_pos = bk_page = bk_lw = 0; ix_reset(); go(S_READ); inval_all();
}
static void bk_again(void)                      // la pagina che e' ancora in bk_txt, dove si era arrivati
{
    if (bk_free) return;
    ix_reset(); go(S_READ); if (bk_img) A->page(); inval_all();
}
static void bk_compose(const char *title, const char *when, char *body, const char *tail)       // un articolo; tail: una riga in fondo
{
    int n = snprintf(bk_txt, BK_TXT, "# %s\n", title); char *l, *e;
    if (when && when[0]) n += snprintf(bk_txt + n, BK_TXT - n, "%s\n\n", when);
    for (l = body; *l && n < BK_TXT - 4096; l = e) {
        if ((e = strchr(l, '\n'))) *e++ = 0; else e = l + strlen(l);
        if (*l) n += snprintf(bk_txt + n, BK_TXT - n, strncmp(l, "## ", 3) ? "%s\n\n" : "%s\n", l);
    }
    if (tail) n += snprintf(bk_txt + n, BK_TXT - n, "%s\n", tail);
    bk_len = imin(n, BK_TXT - 1); memset(bk_txt + bk_len, 0, 8);
}
static int bk_article(int from, const char *file, const char *title, const char *when)  // quello che ha lasciato nw_start in file: "OK", titolo, capoversi; 0: il motivo in nw_err
{
    static char b[786432]; char *t, *e;
    if (!nw_read(file, b, sizeof b)) return 0;
    t = b + 3; if ((e = strchr(t, '\n'))) *e++ = 0; else e = t + strlen(t);
    bk_take(from); bk_compose(title ? title : t, when, e, 0); return 1;
}

// ---------------------------------------------------------- sfogliare
static void bk_step(int d)
{
    int n = bk_page + (bk_img ? d * BK_COLS : d);
    rs_off(); if (!bk_np) return;
    if (n < 0 || n >= bk_np) { say(d > 0 ? "Sei alla fine" : "Sei all'inizio"); return; }
    bk_page = n; if (bk_img) A->page(); else bk_pos = bk_pg[n];
    inval_all();
}
// Testo scelto: 1 col dito ancora giu', 2 scelto. E' quello evidenziato (ix_hl0, ix_hl1); rs_ga-rs_gb e' la parola da cui si e' partiti.
static int rs_on, rs_ga, rs_gb;
static void rs_off(void) { if (rs_on) { rs_on = ix_hl0 = ix_hl1 = 0; inval_all(); } }
static int bk_hold(int x, int y)                // il dito fermo su una parola: al rilascio si cerca nel dizionario, trascinando si allarga (copy.h)
{
    char w[64];
    if (bk_img || ix_on || y < BK_TOP || y >= BK_BOT || !bk_word(w, sizeof w, x, y)) return 0;
    for (rs_ga = bk_hp; bk_wch(rs_ga - 1); rs_ga--) ;
    for (rs_gb = bk_hp; bk_wch(rs_gb); rs_gb++) ;
    ix_hl0 = rs_ga; ix_hl1 = rs_gb; rs_on = 1; inval(0, TOPH, W, NAVY - TOPH); return 1;
}
static void bk_gesture(int dx, int dy, int x)   // trascinando, o toccando i lati, si gira pagina
{
    int tap = iabs(dx) < 20 && iabs(dy) < 20;
    if (ix_on || (tap && A->touch(T_TAP, x, d_y))) return;
    if (tap && !bk_img && d_y >= BK_BOT) { ix_open(); return; }          // il numero della pagina
    if (iabs(dx) > 50 && iabs(dx) > iabs(dy)) bk_step(dx < 0 ? 1 : -1); else if (tap) bk_step(x < W * 3 / 10 ? -1 : 1);
}
static void bk_resize(void) { if (scr == S_READ && bk_img && !ix_on) A->page(); }

// ---------------------------------------------------------- salvare: la pagina diventa un libro, che si rilegge anche senza rete
#define LB_DIR DOCDIR "/Libri"
#define LB_TOT (8 << 20)                        // in tutto: a ogni modifica i Documenti si salvano per intero, compressi (2,7 MB in 4 s)
static int lb_part(char *o, const char *s, int max)        // un pezzo del nome del file, senza tagliare un carattere a meta'
{
    int l = strlen(s), i;
    if (l > max) for (l = max; l && (s[l] & 0xC0) == 0x80; l--) ;
    for (i = 0; i < l; i++) o[i] = s[i] == '/' || (unsigned char)s[i] < 32 ? '-' : s[i];
    o[l] = 0; return l;
}
static long lb_used(void)
{
    struct dirent de, *r; struct stat st; DIR *d = opendir(LB_DIR); char p[420]; long n = 0;
    if (!d) return 0;
    while (!readdir_r(d, &de, &r) && r) if (de.d_name[0] != '.') { snprintf(p, sizeof p, LB_DIR "/%s", de.d_name); if (!stat(p, &st)) n += st.st_size; }
    closedir(d); return n;
}
static void bk_keep(void)
{
    char t[96], p[200]; const char *e = strchr(bk_txt, '\n'); int i, n = bk_len;
    if (bk_img || strncmp(bk_txt, "# ", 2) || !e) return;
    if (n > 3 << 20) { say("È troppo lungo per salvarlo"); return; }
    i = imin(e - bk_txt - 2, 90); while (i && (bk_txt[2+i] & 0xC0) == 0x80) i--;
    { char s[96]; memcpy(s, bk_txt + 2, i); s[i] = 0; lb_part(t, s, 90); }
    snprintf(p, sizeof p, LB_DIR "/%s - %s.txt", t, bk_kind);
    if (!exists(p)) {
        if (lb_used() + n > LB_TOT) { say("La libreria è piena: elimina qualche libro"); return; }
        mkdir(DOCDIR, 0755); mkdir(LB_DIR, 0755);
        if (!strncmp(bk_url, "http", 4)) n += snprintf(bk_txt + n, BK_TXT - n, "\nDa: %s\n", bk_url);
        i = put_file(p, bk_txt, n); memset(bk_txt + bk_len, 0, imin(n - bk_len + 1, BK_TXT + 8 - bk_len));
        if (i) { say("Non si può salvare"); return; }
    }
    bk_kept = 1; say(ap_id("libri") ? "Salvata in Libri: si legge anche senza rete" : "Salvata nei Documenti, nella cartella Libri"); inval_all();
}

// ---------------------------------------------------------- la guida, da Sistema: c'e' anche senza l'app Libri
#ifdef UI_TEST
#define BK_GUIDE RUNDIR "/Guida.txt"
#else
#define BK_GUIDE "/etc/Guida.txt"
#endif
static void bk_guide(void)
{
    int fd, n; bk_take(S_SYS); bk_len = 0;
    if ((fd = open(BK_GUIDE, O_RDONLY | O_CLOEXEC)) >= 0) { while (bk_len < BK_TXT && (n = read(fd, bk_txt + bk_len, BK_TXT - bk_len)) > 0) bk_len += n; close(fd); }
    memset(bk_txt + bk_len, 0, 8);
    if (bk_len) bk_show(S_SYS, "Guida", ""); else say("La guida non c'è");
}

// ---------------------------------------------------------- "Leggi" di Internet: solo il testo della pagina aperta
#define LG_OUT RUNDIR "/articolo.dat"
static int lg_pid; static char lg_url[400];
static void lg_start(const char *url)
{
    if (lg_pid) KILL(lg_pid, SIGTERM);
    strlcpy(lg_url, url, sizeof lg_url); lg_pid = nw_start(0, 0, url, LG_OUT); say(lg_pid ? "Preparo il testo della pagina..." : nw_err); inval_all();
}
static void lg_reaped(int pid)
{
    if (!pid || pid != lg_pid) return;
    lg_pid = 0; if (scr != S_WEB) return;
    if (bk_article(S_WEB, LG_OUT, 0, 0)) bk_show(S_WEB, "Internet", lg_url); else { say(nw_err); inval_all(); }
}

// ---------------------------------------------------------- schermata
static void bk_turns(void) { nav(B_BPREV, 292, 130, bk_page > 0 ? ST_TXT : ST_DIS, SY_chevron_left " Pagina"); nav(B_BNEXT, 428, 130, bk_page + 1 < bk_np ? ST_TXT : ST_DIS, "Pagina " SY_chevron_right); }
static void bk_nav(int id, const char *l)       // i bottoni di una pagina sola; l'ultimo lo sceglie l'app (B_BWEB: apre bk_url in Internet)
{
    bk_turns(); nav(B_BFP, 564, 96, ST_TXT, SY_text_fields " Testo"); nav(B_BTHEME, 666, 74, ST_TXT, "Tema"); nav(B_IXOPEN, 746, 80, ST_TXT, "Indice");
    nav(B_BKEEP, 832, 74, bk_kept ? ST_DIS : ST_TXT, bk_kept ? "Salvata" : "Salva"); nav(id, 912, 104, id != B_BWEB || bk_url[0] ? ST_NORM : ST_DIS, l);
}
static void bk_layout(void)
{
    if (!bk_img && (bk_lw != W || bk_lf != bk_size)) bk_paginate();      // i bottoni dipendono dal numero di pagine
    if (ix_on) ix_layout(); else if (A != &no_app) A->layout(); else if (rd_from != S_SYS) bk_nav(B_BWEB, SY_language " Sito");
    else { bk_turns(); nav(B_BFP, 564, 130, ST_TXT, SY_text_fields " Testo"); nav(B_BTHEME, 700, 110, ST_TXT, SY_contrast " Tema"); nav(B_IXOPEN, 816, 130, ST_NORM, SY_toc " Indice"); }     // la guida
}
static void bk_draw(void)
{
    char b[64];
    if (ix_on) { ix_draw(); return; }
    if (bk_img) { A->draw(); return; }
    fill(0, TOPH, W, NAVY - TOPH, bk_col(C_SURFACE));
    bk_lay(bk_pg[bk_page], 1, bk_col(C_ON_SURFACE));
    snprintf(b, sizeof b, "%d di %d  •  %d%%", bk_page + 1, bk_np, bk_np > 1 ? bk_page * 100 / (bk_np - 1) : 100);
    textc(&f_small, 0, BK_BOT + 6, W, 26, b, mix(bk_col(C_SURFACE), bk_col(C_ON_SURFACE), 180));
    if (bk_low) A->draw();
}
static int bk_action(int id)
{
    switch (id) {
    case B_BPREV: bk_step(-1); break;
    case B_BNEXT: bk_step(1); break;
    case B_BFM: case B_BFP: bk_size = btn(B_BFM) ? imax(0, imin(2, bk_size + (id == B_BFP ? 1 : -1))) : (bk_size + 1) % 3; save_conf(); inval_all(); break;
    case B_BTHEME: if (bk_img) bk_inv = !bk_inv; else bk_theme = (bk_theme + 1) % 3; save_conf(); inval_all(); break;
    case B_BWEB: if (bk_from == S_WEB) go(S_WEB); else if (bk_url[0]) w_visit(bk_url); break;
    case B_BKEEP: bk_keep(); break;
    default: return ix_action(id);
    }
    return 1;
}
