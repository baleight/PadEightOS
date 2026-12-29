// notes.h - Note comincia da qui: l'elenco di quelle salvate, dalla piu' recente. Sono i testi della cartella Documenti, tranne quelli che
// scrivono le app; la nota aperta e' S_NOTE (apps.h). E' una "struct app" senza icona, come webset.h: l'icona di Note la apre app_action().
#define NN_MAX 300
#define NN_Y 48
#define NN_H (NAVY - 12 - NN_Y)
#define NN_ROW 64
static struct nota { char f[200]; char t[180], s[200]; long m; int n; } nn[NN_MAX]; static int nn_n; static short nn_o[NN_MAX];
static struct scroll sc_nn = {.dir = -1};
static int nn_app(const char *f)                // lo scrive un'app: non e' una nota
{
    static const char *const no[] = {"agenda.txt", "preferiti.txt", "mappe.txt", "meteo.txt", "podcast.txt", "radio.txt", "notizie.txt", "collaudo.txt"}; unsigned i;
    for (i = 0; i < sizeof no / sizeof no[0]; i++) if (!strcmp(f, no[i])) return 1;
    return 0;
}
static int nn_num(const char *f) { const char *p = strrchr(f, '-'); return p ? atoi(p + 1) : 0; }       // nota-12.txt: 12
static int nn_prima(const struct nota *a, const struct nota *b)         // senza data (l'orologio non era ancora regolato) vanno in fondo, per numero
{ return a->m != b->m ? a->m > b->m : a->n != b->n ? a->n > b->n : strcmp(a->f, b->f) < 0; }
static void nn_testo(struct nota *e, const char *p)     // il titolo e' la prima riga scritta, sotto quello che segue
{
    static char b[1200]; const char *s = b; char l[180]; int fd = open(p, O_RDONLY | O_NONBLOCK | O_CLOEXEC), n = 0, k;
    if (fd >= 0) { n = read(fd, b, sizeof b - 1); close(fd); }
    b[n > 0 ? n : 0] = 0; e->t[0] = e->s[0] = 0;
    for (k = 0; *s && k < 6; ) {
        fd_line(l, sizeof l, s); while (*s == ' ' || *s == '\n' || *s == '\r') s++; while (*s && *s != '\n') s++;
        for (n = strlen(l); n > 0 && strchr(" \t\r", l[n-1]); n--) ; l[n] = 0; for (n = 0; l[n]; n++) if (l[n] == '\t') l[n] = ' ';
        if (!l[0]) continue;
        if (!k++) strlcpy(e->t, l, sizeof e->t);
        else { n = strlen(e->s); if (n < (int)sizeof e->s - 8) snprintf(e->s + n, sizeof e->s - n, "%s%s", n ? "  •  " : "", l); }
    }
    for (k = 0; k < 2; k++) {                   // niente mezze lettere in fondo
        char *q = k ? e->s : e->t; int m = strlen(q), j = m; if (m < (k ? (int)sizeof e->s : (int)sizeof e->t) - 1) continue;
        while (j > 0 && (q[j-1] & 0xC0) == 0x80) j--; if (j > 0 && (q[j-1] & 0x80)) q[j-1] = 0;
    }
    if (!e->t[0]) stem(e->t, sizeof e->t, e->f);
}
static void nn_scan(void)
{
    struct dirent de, *r; struct stat st; DIR *d = opendir(DOCDIR); char p[300]; int i, k; struct nota x;
    for (nn_n = 0; d && !readdir_r(d, &de, &r) && r; ) {
        if (de.d_name[0] == '.' || !ends(de.d_name, ".txt") || nn_app(de.d_name) || strlen(de.d_name) >= sizeof x.f) continue;
        snprintf(p, sizeof p, DOCDIR "/%s", de.d_name); if (stat(p, &st) || !S_ISREG(st.st_mode)) continue;
        strcpy(x.f, de.d_name); x.n = nn_num(x.f); x.m = st.st_mtime > 1700000000 ? st.st_mtime : 0;
        if (nn_n < NN_MAX) k = nn_n++;
        else { for (k = 0, i = 1; i < NN_MAX; i++) if (nn_prima(nn + k, nn + i)) k = i; if (!nn_prima(&x, nn + k)) continue; }     // piu' di 300: restano le piu' recenti
        strcpy(nn[k].f, x.f); nn[k].n = x.n; nn[k].m = x.m;
    }
    if (d) closedir(d);
    for (i = 0; i < nn_n; i++) {
        snprintf(p, sizeof p, DOCDIR "/%s", nn[i].f); nn_testo(nn + i, p);
        for (k = i; k > 0 && nn_prima(nn + i, nn + nn_o[k-1]); k--) nn_o[k] = nn_o[k-1];
        nn_o[k] = i;
    }
}
static void nn_data(char *o, int n, long m)     // oggi l'ora, poi il giorno
{
    int y, g, me, y2, d; o[0] = 0; if (!m) return;
    if (m / 86400 == today()) { hhmm(o, m % 86400); return; }
    if (m / 86400 == today() - 1) { strlcpy(o, "ieri", n); return; }
    d_civil(today(), &y2, &me, &d); d_civil(m / 86400, &y, &me, &g);
    if (y == y2) snprintf(o, n, "%d %s", g, m_nm[me-1]); else snprintf(o, n, "%d %s %d", g, m_nm[me-1], y);
}
static void nn_layout(void)
{
    int i, a, b;
    nav(B_NNEW, 846, 170, ST_ACC, SY_note_add "  Nuova nota");
    sc_nn.x = 12; sc_nn.y = NN_Y; sc_nn.w = W - 24; sc_nn.h = NN_H; sc_nn.max = imax(0, nn_n * NN_ROW - NN_H); sc_nn.pos = imax(0, imin(sc_nn.pos, sc_nn.max));
    for (i = sc_nn.pos / NN_ROW; i < nn_n; i++) { a = NN_Y + i * NN_ROW - sc_nn.pos; if (a >= NN_Y + NN_H) break; b = imin(a + NN_ROW, NN_Y + NN_H); a = imax(a, NN_Y); if (b > a) add(B_ROW + i, 16, a, W - 40, b - a, ST_ROW, 0); }
}
static void nn_draw(void)
{
    int i, y, s0 = cy0, s1 = cy1; char d[40];
    card(12, NN_Y - 4, W - 24, NN_H + 8);
    if (!nn_n) { empty(PORT ? 330 : 230, SY_draft, "Nessuna nota", "Tocca Nuova nota per scrivere la prima."); return; }
    cy0 = imax(cy0, NN_Y); cy1 = imin(cy1, NN_Y + NN_H);
    for (i = sc_nn.pos / NN_ROW; i < nn_n; i++) {
        struct nota *e = nn + nn_o[i]; if ((y = NN_Y + i * NN_ROW - sc_nn.pos) >= cy1) break;
        nn_data(d, sizeof d, e->m); item(B_ROW + i, 16, y, W - 40, NN_ROW, SY_draft, TN_MAIN, e->t, e->s, d, 0); if (i < nn_n - 1) item_line(16, y, W - 40, NN_ROW);
    }
    cy0 = s0; cy1 = s1; bar(&sc_nn);
}
static int nn_action(int id)
{
    char p[300]; int r;
    if (scr != S_NOTES || id < B_ROW || id >= B_ROW + nn_n) return 0;
    snprintf(p, sizeof p, DOCDIR "/%s", nn[nn_o[id - B_ROW]].f);
    if ((r = n_open(p)) < 0) { say(r == -2 ? "Non è un testo" : "Non si può aprire"); nn_scan(); inval_all(); }
    return 1;
}
static const char *nn_title(char *b, int n) { if (!nn_n) return "Note"; snprintf(b, n, "Note  •  %d", nn_n); return b; }
static void nn_enter(int from) { if (from != S_NOTE) sc_nn.pos = 0; nn_scan(); }
static struct scroll *nn_scroller(void) { return &sc_nn; }
static int nn_reopen(int s) { go(s); return 1; }
static const struct ap_word nn_words[] = {{0}};
static struct app nn_ap = {.api = APP_API, .size = sizeof(struct app), .id = "note", .name = "Note", .scr = {S_NOTES}, .words = nn_words, .layout = nn_layout, .draw = nn_draw, .action = nn_action, .title = nn_title,
    .enter = nn_enter, .scroller = nn_scroller, .reopen = nn_reopen};
