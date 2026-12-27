// sugg.h - parole suggerite sopra la tastiera, mentre si scrive in italiano (note, agenda, ricerche; mai password ne' pagine web).
// SG_FILE: una riga per parola in ordine alfabetico (senza contare gli accenti), con davanti una lettera: 'a' le piu' usate.
// Lo prepara ../parole/parole.py. Senza il file la tastiera resta com'era.
#define SG_H 46
#ifdef UI_TEST
#define SG_FILE RUNDIR "/parole.txt"
#else
#define SG_FILE "/etc/parole.txt"
#endif
static char sg_db[327680]; static int sg_n = -1, sg_ix[27], sg_k, sg_sp;       // sg_sp: l'ultimo spazio l'ha messo un suggerimento
static char sg_w[64], sg_out[3][64];

static void sg_load(void)
{
    int fd, r, c = 0; const char *p, *q;
    sg_n = 0; if ((fd = open(SG_FILE, O_RDONLY | O_CLOEXEC)) < 0) return;
    while (sg_n < (int)sizeof sg_db - 1 && (r = read(fd, sg_db + sg_n, sizeof sg_db - 1 - sg_n)) > 0) sg_n += r;
    close(fd); sg_db[sg_n] = 0;
    for (p = sg_db; *p; p = q + 1) {
        int l; q = p + 1; l = ix_fold(utf8(&q)) - 'a';
        while (c <= l && c < 26) sg_ix[c++] = p - sg_db;
        while (*q && *q != '\n') q++;
        if (!*q) break;
    }
    while (c <= 26) sg_ix[c++] = sg_n;
}
static int sg_on(void)
{
    if (fm_on >= 0) { if (sg_n < 0) sg_load(); return 1; }      // campi (form.h): anche solo per incollare; chi riceve si prende dai contatti
    if (!N_SCR && scr != S_READ && !(scr == S_WEB && w_edit) && !A->typing()) return 0;
    if (sg_n < 0) sg_load();
    return sg_n > 0;
}
static int sg_alpha(int c) { return (c >= 'a' && c <= 'z') || (c >= 'A' && c <= 'Z') || (c >= 0xC0 && c <= 0xFF && c != 0xD7 && c != 0xF7); }
static int sg_put(char *o, int n, int c) { if (c < 128) o[n++] = c; else { o[n++] = 0xC0 | c >> 6; o[n++] = 0x80 | (c & 63); } o[n] = 0; return n; }
static void sg_word(char *o)                    // la parola che si sta scrivendo, fino al cursore
{
    int i, n = 0; const char *s = 0, *p; const unsigned short *u = 0;
    o[0] = 0;
    if (N_BODY) { if (n_ro || n_sa >= 0 || (nc < nl && sg_alpha(nt[nc]))) return; u = nt; n = nc; }
    else if (scr == S_WEB) { if (w_sel) return; u = w_ad; n = w_an; }
    else if (fm_on >= 0) {
        const struct field *f = fm + fm_on; const char *a = f->s + fm_c, *b = a; if (f->kind == FM_WHO) { strlcpy(o, f->s + fm_tok(), imin(sizeof sg_w, fm_c - fm_tok() + 1)); return; }
        if (f->kind != FM_TEXT || (*a && sg_alpha(utf8(&b)))) return;
        for (p = f->s, s = p; p < a;) if (!sg_alpha(utf8(&p))) s = p;
        strlcpy(o, s, imin(60, a - s + 1)); return;
    }
    else s = scr == S_READ ? ix_in : A->typing();
    if (!u && !s) return;
    if (u) { int l = 0; for (i = n; i > 0 && n - i < 30 && sg_alpha(u[i-1]); i--) ; while (i < n) l = sg_put(o, l, u[i++]); return; }
    for (p = s; *s;) { const char *q = s; if (!sg_alpha(utf8(&s))) p = s; (void)q; }
    if (strlen(p) < 60) strcpy(o, p);
}
static int sg_near(const int *a, int n, const int *b, int m)   // a, magari con un errore, e' l'inizio di b?
{
    int i = 0, k;
    while (i < n && i < m && a[i] == b[i]) i++;
    if (i == n) return 1;
    for (k = i + 1; k < n && k < m && a[k] == b[k]; k++) ; if (k >= n && k <= m) return 1;                                  // una lettera sbagliata
    for (k = i; k < n && k + 1 < m && a[k] == b[k+1]; k++) ; if (k >= n) return 1;                                         // una lettera saltata
    for (k = i + 1; k < n && k - 1 < m && a[k] == b[k-1]; k++) ; if (k >= n && k - 1 <= m) return 1;                        // una di troppo
    if (i + 1 < n && i + 1 < m && a[i] == b[i+1] && a[i+1] == b[i]) { for (k = i + 2; k < n && k < m && a[k] == b[k]; k++) ; if (k >= n) return 1; }      // due scambiate
    return 0;
}
static void sg_find(void)
{
    int a[32], b[40], n = 0, m, pass, l, j, i, sc[3], up = 0, caps = 0; const char *s, *p, *e, *w[3];
    for (s = sg_w; *s && n < 31;) { int c = utf8(&s); if ((c >= 'A' && c <= 'Z') || (c >= 0xC0 && c <= 0xDE)) { if (!n) up = 1; caps++; } a[n++] = ix_fold(c); }
    if (fm_on >= 0 && fm[fm_on].kind == FM_WHO) { sg_k = A->suggest(sg_w, sg_out); return; }
    sg_k = 0; if (!n || !sg_n || (l = a[0] - 'a') < 0 || l > 25) return;
    for (pass = 0; pass < 2 && sg_k < 3; pass++) {
        if (pass && n < 4) break;
        for (p = sg_db + sg_ix[l]; p < sg_db + sg_ix[l+1]; p = e + 1) {
            int pts, same = 1; const char *q = sg_w;
            for (m = 0, e = p + 1; *e && *e != '\n';) { int c = utf8(&e); if (same && (!*q || ix_fold(utf8(&q)) != ix_fold(c))) same = 0; if (m < 39) b[m++] = ix_fold(c); }
            for (i = 0; i < n && i < m && a[i] == b[i]; i++) ;
            if (!pass) {
                if (i < n) continue;
                if (m == n && (int)strlen(sg_w) == e - p - 1) { int k; for (k = 0; k < e - p - 1 && ((sg_w[k] | 32) == (p[1+k] | 32)); k++) ; if (k == e - p - 1) continue; }      // gia' scritta cosi'
                pts = (*p - 'a') * 4 + (m > n + 4);
            } else {
                if (i == n || i < 1 || m < n - 1 || !sg_near(a, n, b, m)) continue;
                pts = 200 + (*p - 'a') * 4 + iabs(m - n) * 6;
            }
            for (j = sg_k; j > 0 && sc[j-1] > pts; j--) ;
            if (j > 2) continue;
            for (i = imin(sg_k, 2); i > j; i--) { sc[i] = sc[i-1]; w[i] = w[i-1]; }
            sc[j] = pts; w[j] = p + 1; if (sg_k < 3) sg_k++;
        }
    }
    for (i = 0; i < sg_k; i++) for (s = w[i], l = 0; *s && *s != '\n' && l < 60;) {
        int c = utf8(&s); if ((up && !l) || (caps > 1 && caps == n)) c = (c >= 'a' && c <= 'z') || c >= 0xE0 ? c - 32 : c;
        l = sg_put(sg_out[i], l, c);
    }
}
#define SG_URL (scr == S_WEB && w_edit && w_sel && w_an)           // l'indirizzo della pagina, appena aperta la barra
static void sg_tick(void)                       // a ogni giro: se la parola e' cambiata si cercano i suggerimenti
{
    static char now[64]; static int was;
    if (!kb_on() || !sg_on()) { was = 0; return; }
    {   static int o; int k = (cb_n ? 1 : 0) | cb_new << 1 | SG_URL << 2 | (N_SCR && (n_sa >= 0 || n_menu)) << 3 | (fm_on + 2) << 4; if (k != o) { o = k; inval(0, KBY, W, SG_H); } }
    sg_word(now);
    if (was == (scr + 1 + (fm_on + 1) * 100) && !strcmp(now, sg_w)) return;
    was = scr + 1 + (fm_on + 1) * 100; strcpy(sg_w, now); sg_find(); inval(0, KBY, W, SG_H);
}
static void sg_layout(void)
{
    int i, w = (W - 20) / 3; static char l[64];
    if (sg_on() && !sg_k && !sg_w[0]) {         // nessuna parola cominciata: qui si incolla
        if (cb_n && (!N_BODY || (cb_new && n_sa < 0 && !n_menu))) { cb_lab(l, 40, "Incolla «"); add(B_CPST, 10, KBY + 5, imin(W - 230, width(&f_txt, l) + 32), SG_H - 5, ST_MOD, l); }
        if (SG_URL) add(B_CURL, W - 210, KBY + 5, 200, SG_H - 5, ST_MOD, "Copia indirizzo");
    }
    if (sg_on()) for (i = 0; i < sg_k; i++) add(B_SG + i, 10 + i * w, KBY + 5, w - 6, SG_H - 5, ST_MOD, sg_out[i]);
}
static void key_do(const struct keydef *k, int c);
static void sg_apply(int i)
{
    struct keydef k = {4, 127, 127, 0}; char o[64]; const char *p = o, *s;
    if (i >= sg_k) return;
    if (fm_on >= 0 && fm[fm_on].kind == FM_WHO) { fm_take(i); return; }
    strcpy(o, sg_out[i]);
    if (!strncmp(o, sg_w, strlen(sg_w))) p = o + strlen(sg_w);              // si completa
    else for (s = sg_w; *s; utf8(&s)) key_do(&k, 127);                      // si riscrive (accenti, errori)
    while (*p) { int c = utf8(&p); k.a = k.b = c; key_do(&k, c); }
    k.a = k.b = ' '; key_do(&k, ' '); sg_sp = 1; if (shift == 1) shift = 0;
    inval(0, KBY, W, NAVY - KBY);
}
