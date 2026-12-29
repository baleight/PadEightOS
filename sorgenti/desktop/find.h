// find.h - Cerca (dalla Home: il pulsante in alto, o il dito trascinato in giu'). Mentre si scrive trova app, impegni, note, libri,
// musica, radio, podcast, video e preferiti che stanno sull'iPad, e fa i conti ("12*3,5"). Da qui non esce niente: solo i pulsanti in
// basso portano le stesse parole in Internet, Wikipedia, dizionario, YouTube e Mappe.
#define FD_ROW 56
#define FD_Y (TOPH + 64)
#define FD_MAX 48
#define FD_TXT 600000                           // le note e i preferiti: letti quando si apre, la memoria torna libera uscendo
#define FD_NT 80
enum { FD_SUM, FD_APP, FD_NOTE, FD_FAV };
static struct { struct app *a; int kind, i, pos; const char *lab; char t[120], d[90]; } FD[FD_MAX]; static struct app *fd_a;     // a: l'app che l'ha trovato (0: qui)
static struct { char path[120]; int at; } fd_nt[FD_NT];
static char *fd_tx, fd_in[66]; static int fd_n, fd_nn, fd_tl, fd_fav = -1, fd_edit, fd_il, fd_need;
static struct scroll sc_fd = {.dir = -1};
static int fd_w[6][24], fd_wl[6], fd_wn;        // le parole cercate, senza maiuscole ne' accenti
static double fd_v;
static const struct { short id, sub; const char *t, *k; } fd_app[] = {      // sub: la parte dell'app da aprire; k: altri nomi
    {B_NAVI, 0, "Internet", "browser web siti pagine google navigare navigatore chrome chromium gmail drive"},
    {B_FILE, 0, "File", "documenti archivio cartelle"}, {B_NOTE, 0, "Note", "appunti scrivere elenchi lista spesa testo"},
    {B_CLOCK, 0, "Orologio", "ora comodino"}, {B_CLOCK, 1, "Sveglia", "svegliare orologio"}, {B_CLOCK, 2, "Timer", "conto rovescia orologio cucina"},
    {B_CLOCK, 3, "Cronometro", "orologio tempo"},
    {B_NET, 0, "Rete", "usb cavo condivisione"}, {B_WIFI, 0, "Wi-Fi", "wifi rete password collegare"}, {B_SYS, 0, "Sistema", "impostazioni luminosità volume batteria rotazione levetta colori ricarica schermo"},
    {B_CHECK, 0, "Collaudo guidato", "prova tasti sistema"}, {B_GUIDE, 0, "Guida", "aiuto istruzioni manuale gesti"},
    {B_POWER, 0, "Spegni o sospendi", "spegnere riavvia riavviare sospensione"}};
#define FD_APPS ((int)(sizeof fd_app / sizeof fd_app[0]))

static void fd_free(void) { if (fd_tx) my_syscall2(__NR_munmap, fd_tx, FD_TXT); fd_tx = 0; fd_nn = fd_tl = 0; fd_fav = -1; }
static int fd_file(const char *p)               // aggiunge un file in fd_tx: dove comincia, o -1
{
    int fd, k, a = fd_tl;
    if (fd_tl > FD_TXT - 4096 || (fd = open(p, O_RDONLY | O_NONBLOCK | O_CLOEXEC)) < 0) return -1;
    while (fd_tl < FD_TXT - 2 && (k = read(fd, fd_tx + fd_tl, FD_TXT - 2 - fd_tl)) > 0) fd_tl += k;
    close(fd); fd_tx[fd_tl++] = 0; return a;
}
static void fd_load(void)
{
    static const char *const no[] = {"agenda.txt", "preferiti.txt", "mappe.txt", "meteo.txt", "podcast.txt", "radio.txt", "notizie.txt"};
    struct dirent de, *r; DIR *d; int a, k; char p[300]; long q;
    fd_need = 0; n_save(); fd_nn = fd_tl = 0; fd_fav = -1;
    if (!fd_tx) { q = my_syscall6(__NR_mmap2, 0, FD_TXT, PROT_READ | PROT_WRITE, MAP_PRIVATE | MAP_ANONYMOUS, -1, 0); if (q < 0 && q > -4096) return; fd_tx = (char *)q; }
    fd_fav = fd_file(FAVS);
    if ((d = opendir(DOCDIR))) {
        while (fd_nn < FD_NT && !readdir_r(d, &de, &r) && r) {
            for (k = 0; k < 7 && strcmp(de.d_name, no[k]); k++) ;
            if (k < 7 || de.d_name[0] == '.' || !ends(de.d_name, ".txt") || snprintf(p, sizeof p, DOCDIR "/%s", de.d_name) >= (int)sizeof fd_nt[0].path || (a = fd_file(p)) < 0) continue;
            strcpy(fd_nt[fd_nn].path, p); fd_nt[fd_nn++].at = a;
        }
        closedir(d);
    }
    for (k = 0; k < ap_n; k++) AP[k]->find(1);
}

// ---------------------------------------------------------- conti: + - * x / % e parentesi (i due punti no: "15:30" e' un'ora)
static const char *fd_p; static int fd_bad, fd_ops;
static double fd_sum(void);
static int fd_ch(void) { while (*fd_p == ' ') fd_p++; return *fd_p; }
static double fd_num(void)
{
    double v = 0, f = 1; int c = fd_ch(), n = 0;
    if (c == '-') { fd_p++; return -fd_num(); }
    if (c == '(') { fd_p++; v = fd_sum(); n = 1; if (fd_ch() == ')') fd_p++; else fd_bad = 1; }
    else {
        for (; (c = *fd_p) >= '0' && c <= '9'; fd_p++, n++) v = v * 10 + c - '0';
        if (c == ',' || c == '.') for (fd_p++; (c = *fd_p) >= '0' && c <= '9'; fd_p++, n++) v += (c - '0') * (f /= 10);
    }
    if (!n) fd_bad = 1;
    if (fd_ch() == '%') { fd_p++; fd_ops++; v /= 100; }
    return v;
}
static double fd_mul(void)
{
    double v = fd_num(), b; int c;
    while ((c = fd_ch()) == '*' || c == 'x' || c == 'X' || c == '/') { fd_p++; fd_ops++; b = fd_num(); if (c == '/') { if (b == 0) fd_bad = 1; else v /= b; } else v *= b; }
    return v;
}
static double fd_sum(void) { double v = fd_mul(); int c; while ((c = fd_ch()) == '+' || c == '-') { fd_p++; fd_ops++; if (c == '+') v += fd_mul(); else v -= fd_mul(); } return v; }

static int num_fmt(char *o, double v)           // 10 cifre significative; 1 = troppo grande
{
    char d[11]; int e = 0, i, n = 10, neg = v < 0; double m = neg ? -v : v, p = 1;
    if (m == 0) { strcpy(o, "0"); return 0; }
    if (!(m < 1e99)) { strcpy(o, "Errore"); return 1; }
    while (m / p >= 10) { p *= 10; e++; }
    if (e) m /= p; else { while (m * p < 1) { p *= 10; e--; if (e < -99) { strcpy(o, "0"); return 0; } } m *= p; }
    m += 5e-10; if (m >= 10) { m /= 10; e++; }
    for (i = 0; i < 10; i++) { int k = m; if (k > 9) k = 9; d[i] = '0' + k; m = (m - k) * 10; }
    while (n > 1 && d[n-1] == '0') n--;
    if (neg) *o++ = '-';
    if (e > 9 || e < -6) { *o++ = d[0]; if (n > 1) { *o++ = ','; for (i = 1; i < n; i++) *o++ = d[i]; } snprintf(o, 8, "e%d", e); return 0; }
    if (e < 0) { *o++ = '0'; *o++ = ','; for (i = -1; i > e; i--) *o++ = '0'; for (i = 0; i < n; i++) *o++ = d[i]; }
    else for (i = 0; i <= e || i < n; i++) { if (i == e + 1) *o++ = ','; *o++ = i < n ? d[i] : '0'; }
    *o = 0;
    return 0;
}

// ---------------------------------------------------------- la ricerca
static int fd_al(int c) { return (c >= 'a' && c <= 'z') || (c >= '0' && c <= '9') || c >= 0xC0; }
static const char *fd_word(const char *s, int k)            // la prima parola di s che comincia come la k-esima cercata
{
    const int *p = fd_w[k]; int m = fd_wl[k], prev = 0, c, j; const char *b, *q;
    while (*s) {
        b = s; c = (unsigned char)*s;
        if (c < 128) { s++; if (c >= 'A' && c <= 'Z') c += 32; } else c = ix_fold(utf8(&s));
        if (c == p[0] && !fd_al(prev)) { for (q = s, j = 1; j < m && *q && ix_fold(utf8(&q)) == p[j]; j++) ; if (j == m) return b; }
        prev = c;
    }
    return 0;
}
static const char *fd_all(const char *s)                    // se ci sono tutte, dove comincia la prima
{
    const char *r = 0, *q; int k;
    for (k = 0; k < fd_wn; k++) { if (!(q = fd_word(s, k))) return 0; if (!k) r = q; }
    return r;
}
static void fd_put(int kind, int i, int pos, const char *t, const char *d)
{
    if (fd_n == FD_MAX) return;
    FD[fd_n].a = 0; FD[fd_n].kind = kind; FD[fd_n].i = i; FD[fd_n].pos = pos; strlcpy(FD[fd_n].t, t, sizeof FD[0].t); strlcpy(FD[fd_n++].d, d, sizeof FD[0].d);
}
static void fd_add(const char *lab, int i, const char *t, const char *d)     // un risultato di un'app: il suo tipo, scritto a destra (l'icona e' quella dell'app)
{ int n = fd_n; fd_put(-1, i, 0, t, d); if (fd_n > n) { FD[n].a = fd_a; FD[n].lab = lab; } }
static const char *fd_line(char *o, int n, const char *s)   // una riga di una nota, senza la casella
{
    int l; while (*s == ' ' || *s == '\n' || *s == '\r') s++;
    if (s[0] == '[' && (s[1] == ' ' || s[1] == 'x') && s[2] == ']' && s[3] == ' ') s += 4;
    for (l = 0; s[l] && s[l] != '\n' && s[l] != '\r' && l < n - 1; l++) o[l] = s[l];
    o[l] = 0; return o;
}
static void fd_note(int i)
{
    const char *a = fd_tx + fd_nt[i].at, *q = fd_all(a), *s; char t[124], h[90]; int in = q != 0, n = 0;
    if (!in && !fd_all(base(fd_nt[i].path))) return;
    if (!in) q = a;
    fd_line(h, sizeof h, a);
    for (s = q; s > a && s[-1] != '\n'; s--) ;
    if (q > s + 60) { s = q - 40; while (s < q && s[-1] != ' ') s++; strcpy(t, "… "); n = strlen(t); }        // la parola deve restare in vista
    fd_line(t + n, sizeof t - n, s);
    if (!t[0]) stem(t, sizeof t, fd_nt[i].path);
    fd_put(FD_NOTE, i, q - a, t, strcmp(t, h) ? h : "");
}
static int fd_words(int pass, int k)            // le app per nome
{
    int i, j; char t[260];
    for (i = 0; i < ap_n && k < 6; i++) for (j = 0; AP[i]->words && AP[i]->words[j].name && k < 6; j++) {
        const struct ap_word *w = AP[i]->words + j; snprintf(t, sizeof t, "%s %s", w->name, w->also);
        if (pass ? !fd_all(w->name) && fd_all(t) : fd_all(w->name) != 0) { fd_put(FD_APP, -1 - j, 0, w->name, ""); FD[fd_n-1].a = AP[i]; FD[fd_n-1].lab = w->kind; k++; }
    }
    return k;
}
static void fd_apps(int a, int b)               // i risultati delle app che vengono fra a e b
{
    int o, i;
    for (o = a; o < b; o++) for (i = 0; i < ap_n; i++) if (AP[i]->find_ord == o) { fd_a = AP[i]; fd_a->find(0); }
}
static void fd_search(void)
{
    const char *s; char t[260], *e; int i, k, n, pass;
    if (fd_need || !fd_tx) fd_load();
    fd_n = 0; sc_fd.pos = sc_fd.v = 0;
    for (s = fd_in, fd_wn = n = 0; fd_wn < 6;) {
        int c = *s ? ix_fold(utf8(&s)) : 0;
        if (c > ' ') { if (n < 24) fd_w[fd_wn][n++] = c; } else { if (n) fd_wl[fd_wn++] = n; n = 0; if (!c) break; }
    }
    if (!fd_wn) return;
    fd_p = fd_in; fd_bad = fd_ops = 0; fd_v = fd_sum();
    if (!fd_ch() && fd_ops && !fd_bad) { strcpy(t, "= "); if (!num_fmt(t + 2, fd_v)) fd_put(FD_SUM, 0, 0, t, ""); }
    for (pass = k = 0; pass < 2; pass++) for (i = 0; i < FD_APPS && k < 6; i++) {            // prima quelle col nome giusto
        snprintf(t, sizeof t, "%s %s", fd_app[i].t, fd_app[i].k);
        if (pass ? !fd_all(fd_app[i].t) && fd_all(t) : fd_all(fd_app[i].t) != 0) { fd_put(FD_APP, i, 0, fd_app[i].t, ""); k++; }
        if (i == FD_APPS - 1) k = fd_words(pass, k);
    }
    fd_apps(1, 30);
    for (i = 0, n = fd_n; fd_tx && i < fd_nn && fd_n < n + 8; i++) fd_note(i);
    fd_apps(30, 99);
    if (fd_tx && fd_fav >= 0) for (s = fd_tx + fd_fav, k = 0; *s && k < 5; s += s[n] ? n + 1 : n) {
        for (n = 0; s[n] && s[n] != '\n'; n++) ;
        strlcpy(t, s, imin(n + 1, sizeof t)); if (!t[0] || !fd_all(t)) continue;
        if ((e = strchr(t, '\t'))) *e++ = 0; else e = t;
        fd_put(FD_FAV, 0, s - (fd_tx + fd_fav), e, t); k++;
    }
#ifdef UI_TEST
    {   int o = open(RUNDIR "/trovati", O_WRONLY | O_CREAT | O_TRUNC, 0644); static const char kn[][2] = {"=", "A", "N", "F"}; for (i = 0; i < fd_n; i++) { n = snprintf(t, sizeof t, "%s|%s|%s\n", FD[i].kind < 0 ? FD[i].lab : kn[FD[i].kind], FD[i].t, FD[i].d); write(o, t, n); } close(o); }
#endif
}
static void fd_open(void)
{
    go(S_FIND); fd_in[fd_il = 0] = 0; fd_n = fd_wn = 0; fd_edit = fd_need = 1; sc_fd.pos = 0; inval_all();
}
static void fd_tick(void) { static long t; if (scr != S_FIND || !fd_need) { t = 0; return; } if (!t) t = t_ms; else if (t_ms - t > 60 && !tdown) { int p = sc_fd.pos; t = 0; fd_load(); if (fd_il) { fd_search(); sc_fd.pos = p; inval_all(); } } }   // si legge dopo aver mostrato la schermata

// ---------------------------------------------------------- aprire un risultato, o cercare altrove
static void fd_tap(int i)
{
    int k, p, a; char path[240]; static char u[420];
    if (i < 0 || i >= fd_n) return;
    k = FD[i].i; p = FD[i].pos; fd_edit = 0;
    if (FD[i].a) { struct app *w = FD[i].a; if (!w->found(k) && k < 0) action(w->words[-1 - k].id); return; }
    switch (FD[i].kind) {
    case FD_SUM: if (!c_show(fd_v)) { char t[32]; const char *q = t; cb_n = 0; num_fmt(t, fd_v); while (*q) cb[cb_n++] = *q++; cb_new = 1; say("Copiato: si può incollare"); } break;
    case FD_APP:
        a = fd_app[k].id;
        if (a == B_CLOCK) { action(a); ck_tab = fd_app[k].sub; inval_all(); }
        else action(a);
        break;
    case FD_NOTE: {
        const char *s, *e; strlcpy(path, fd_nt[k].path, sizeof path);
        if (!fd_tx) fd_load();
        for (a = 0, s = fd_tx ? fd_tx + fd_nt[k].at : "", e = s + p; s < e && *s; a++) { if (*s == '\r') a--; utf8(&s); }     // da byte a caratteri
        if (n_open(path)) { say("Non si può aprire"); return; }
        nc = imin(a, nl); k = n_line(nc); sc_note.pos = imax(0, imin(k * n_lh() - sc_note.h / 3, sc_note.max)); inval_all(); break;
    }
    case FD_FAV:
        if (!fd_tx) fd_load();
        if (!fd_tx || fd_fav < 0) return;
        for (a = 0; a < 400 && fd_tx[fd_fav + p + a] > ' '; a++) u[a] = fd_tx[fd_fav + p + a];
        u[a] = 0; w_visit(u); break;
    }
}
static const char *url_pre(const char *s)       // quello che manca davanti a un indirizzo scritto a mano, come fa la barra di Internet (w_go)
{ int i = 0; if (strstr(s, "://")) return ""; while (s[i] && strchr("0123456789.:", s[i])) i++; return i && (!s[i] || s[i] == '/') ? "http://" : "https://"; }
static void url_q(char *o, int n, const char *pre, const char *t)       // pre + le parole, con le percentuali
{
    static const char hx[] = "0123456789ABCDEF"; int k = snprintf(o, n, "%s", pre); const unsigned char *s = (const unsigned char *)t;
    for (; *s && k < n - 4; s++) if ((*s | 32) >= 'a' && (*s | 32) <= 'z') o[k++] = *s; else if (*s >= '0' && *s <= '9') o[k++] = *s; else { o[k++] = '%'; o[k++] = hx[*s >> 4]; o[k++] = hx[*s & 15]; }
    o[k] = 0;
}
static void fd_url(char *o, int n, const char *pre) { url_q(o, n, pre, fd_in); }
static int fd_seek(int i, int j)                // il posto, nella barra in basso, del bottone j dell'app i
{
    int k = 1, a, b;                            // il primo e' Internet
    for (a = 0; a < ap_n; a++) for (b = 0; b < 2; b++) { if (a == i && b == j) return k; if (AP[a]->seek[b]) k++; }
    return -1;
}
static int fd_action(int id)
{
    static char u[420]; int k = id - B_FDGO, i, j;
    if (id == B_FIND) { fd_open(); return 1; }
    if (id == B_FDFIELD) { if (!fd_edit) { fd_edit = 1; inval_all(); } return 1; }
    if (k < 0 || k > 4) return 0;
    while (fd_il && fd_in[fd_il-1] == ' ') fd_in[--fd_il] = 0;
    if (!fd_il) return 1;
    fd_edit = 0;
    if (!k) {                                   // "repubblica.it" e' un indirizzo, il resto si cerca
        if (strchr(fd_in, '.') && !strchr(fd_in, ' ') && fd_in[fd_il-1] != '.') snprintf(u, sizeof u, "%s%s", url_pre(fd_in), fd_in); else ws_query(u, sizeof u, fd_in);
        w_visit(u);
    } else { for (i = 0; i < ap_n; i++) for (j = 0; j < 2; j++) if (AP[i]->seek[j] && fd_seek(i, j) == k) { AP[i]->lookup(j, fd_in); i = ap_n - 1; break; } }
    return 1;
}
static void fd_key(const struct keydef *k, int sp, int c)
{
    int had = fd_il;
    if (sp) { if (k->a == K_HIDE) fd_edit = 0; else if (k->a == K_DEL) { fd_in[fd_il = 0] = 0; fd_search(); } else return; inval_all(); return; }
    if (c == '\r') { if (fd_n) fd_tap(0); else action(B_FDGO); return; }
    if (c == 127) { while (fd_il && (fd_in[fd_il-1] & 0xC0) == 0x80) fd_il--; if (fd_il) fd_il--; }
    else if (c >= 32 && fd_il < (int)sizeof fd_in - 4) { if (c < 128) fd_in[fd_il++] = c; else if (c < 2048) { fd_in[fd_il++] = 0xC0 | c >> 6; fd_in[fd_il++] = 0x80 | (c & 63); } }
    else return;
    fd_in[fd_il] = 0; fd_search(); inval(0, TOPH, W, KBY - TOPH); if (!had != !fd_il) nav_inval(292, 724);
}
static void fd_layout(void)
{
    int i, j, x, h = (fd_edit ? KBY : NAVY) - 8 - FD_Y;
    add(B_FDFIELD, 12, TOPH + 8, W - 24, 48, ST_ROW, 0);
    nav(B_FDGO, 292, 126, fd_il ? ST_NORM : ST_DIS, "Internet"); x = 426;
    for (i = 0; i < ap_n; i++) for (j = 0; j < 2; j++) if (AP[i]->seek[j] && x + AP[i]->seek_w[j] <= 1016) { nav(B_FDGO + fd_seek(i, j), x, AP[i]->seek_w[j], fd_il ? ST_NORM : ST_DIS, AP[i]->seek[j]); x += AP[i]->seek_w[j] + 8; }
    sc_fd.x = 12; sc_fd.y = FD_Y; sc_fd.w = W - 24; sc_fd.h = h; sc_fd.max = imax(0, fd_n * FD_ROW - h); sc_fd.pos = imin(sc_fd.pos, sc_fd.max);
    for (i = 0; i < fd_n; i++) { int a = FD_Y + i * FD_ROW - sc_fd.pos, b = imin(a + FD_ROW, FD_Y + h); a = imax(a, FD_Y); if (b > a) add(B_ROW + i, 18, a, W - 40, b - a, ST_ROW, 0); }
}
static int fd_icon(int i)                       // di quale app e' l'icona di un risultato: il suo bottone nella Home
{
    int k = FD[i].kind, a;
    if (FD[i].a) return FD[i].a->home;
    if (k != FD_APP) return k == FD_NOTE ? B_NOTE : B_NAVI;
    a = fd_app[FD[i].i].id; return a == B_WIFI ? B_NET : a == B_CHECK || a == B_GUIDE || a == B_POWER ? B_SYS : a;
}
static void fd_draw(void)
{
    static const char *const kn[] = {"Calcolatrice", "App", "Nota", "Preferito"};
    int i, y, h = (fd_edit ? KBY : NAVY) - 8 - FD_Y, sy0 = cy0, sy1 = cy1;
    find_box(B_FDFIELD, 12, TOPH + 8, W - 24, 48, fd_in, fd_edit ? "Scrivi quello che cerchi" : "Tocca qui per cercare", fd_edit);
    if (!fd_n) {
        y = FD_Y + h / 2 - 90; empty(imax(FD_Y + 4, y), fd_il ? SY_search_off : SY_search, fd_il ? "Niente su questo iPad" : "Che cosa cerchi?", fd_il ? "Con Invio si cerca in Internet." : PORT ? "App, note, impegni, libri, musica e video." : "App, note, impegni, libri, musica, video. E i conti, come 12*3,5.");
        if (!fd_il) textc(&f_small, 0, imax(FD_Y + 4, y) + 160, W, 24, "I pulsanti in basso cercano le stesse parole fuori.", C(ON_SURFACE_VAR));
        return;
    }
    card(12, FD_Y - 4, W - 24, h + 8);
    cy0 = imax(cy0, FD_Y); cy1 = imin(cy1, FD_Y + h);
    for (i = 0; i < fd_n; i++) {
        int k = FD[i].kind, r, u = k == FD_SUM; const char *lab = k < 0 ? FD[i].lab : k == FD_APP && FD[i].a && FD[i].lab ? FD[i].lab : kn[k]; const struct font *f = u ? &f_big : &f_txt;
        r = width(&f_small, lab) + 20; y = FD_Y + i * FD_ROW - sc_fd.pos;
        if (y >= cy1 || y + FD_ROW <= cy0) continue;
        veil(B_ROW + i, 16, y + 2, W - 40, FD_ROW - 4, 12);
        if (i < fd_n - 1) line(76, y + FD_ROW - 1, W - 112);
        if (u) badge_t(24, y + 8, SY_calculate, TN_MAIN); else app_icon(fd_icon(i), 24, y + 8, 40, 0);
        textr(&f_small, W - 40, y + (FD_ROW - f_small.h) / 2, lab, C(ON_SURFACE_VAR));
        text(f, 76, FD[i].d[0] ? y + 6 : y + (FD_ROW - f->h) / 2, clip(f, FD[i].t, W - 118 - r), C(ON_SURFACE));
        if (FD[i].d[0]) text(&f_small, 76, y + 30, clip(&f_small, FD[i].d, W - 118 - r), C(ON_SURFACE_VAR));
    }
    cy0 = sy0; cy1 = sy1; bar(&sc_fd);
}
