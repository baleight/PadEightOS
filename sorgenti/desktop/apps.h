// apps.h - le app File, Disegno, Note e Rete di ipadui. Incluso da ipadui.c.
// Note e disegni stanno in DOCDIR: solo li' si scrive e si elimina.
#ifndef DOCDIR
#define DOCDIR "/documenti"
#endif
#ifndef ARCDIR
#define ARCDIR "/archivio"    // i file grandi nella memoria interna, in sola lettura (/bin/archivio)
#endif
#ifndef BUSYBOX
#define BUSYBOX "/bin/busybox"
#endif
#define PC_IP "192.168.7.1"
#define WEBDIR RUNDIR "/web"

static void go(int s); static void set_orient(int o); static int tdown;
static void rate(char *o, int n, unsigned long b);
static void ask(int act, const char *title, const char *l1, const char *yes, int danger);

static int in_dir(const char *p, const char *d) { int n = strlen(d); return !strncmp(p, d, n) && (p[n] == '/' || !p[n]); }
static int in_docs(const char *p) { return in_dir(p, DOCDIR); }
static const char *base(const char *p) { const char *s = strrchr(p, '/'); return s ? s + 1 : p; }
static int exists(const char *p) { struct stat s; return !stat(p, &s); }
static void new_name(char *o, int n, const char *pre, const char *ext)      // primo numero libero
{ int i; for (i = 1; i < 1000; i++) { snprintf(o, n, DOCDIR "/%s%d%s", pre, i, ext); if (!exists(o)) return; } }
static void stem(char *o, int n, const char *p) { char *e; strlcpy(o, base(p), n); if ((e = strrchr(o, '.')) && e > o) *e = 0; }       // il nome di un file, senza cartella ne' estensione
static int ends(const char *s, const char *e) { int a = strlen(s), b = strlen(e); return a >= b && !strcmp(s + a - b, e); }
static int eqi(const char *a, const char *b)            // uguali, senza guardare le maiuscole
{ for (; *a || *b; a++, b++) { int x = *a, y = *b; if (x >= 'A' && x <= 'Z') x += 32; if (y >= 'A' && y <= 'Z') y += 32; if (x != y) return 0; } return 1; }
static int is_ext(const char *n, const char *e) { int a = strlen(n), b = strlen(e); return a > b && eqi(n + a - b, e); }
static int is_img(const char *n) { return is_ext(n, ".jpg") || is_ext(n, ".jpeg") || is_ext(n, ".png"); }
static const char *ap_for(const char *n)        // l'app che apre i file come questo: serve quando non c'e'
{
    static const char *const t[][2] = {{".mp3", "Musica"}, {".wav", "Musica"}, {".vcf", "Contatti"}, {".ics", "Agenda"}, {".ipv", "Video"}, {".pdf", "Libri"}, {".epub", "Libri"}, {".jpg", "Foto"}, {".jpeg", "Foto"}, {".png", "Foto"}}; unsigned i;
    for (i = 0; i < sizeof t / sizeof t[0]; i++) if (is_ext(n, t[i][0])) return t[i][1];
    return 0;
}
static void hsize(char *o, int n, unsigned long b)
{
    if (b < 1024) snprintf(o, n, "%lu B", b);
    else if (b < 1048576) snprintf(o, n, "%lu,%lu KB", b / 1024, b % 1024 * 10 / 1024);
    else snprintf(o, n, "%lu,%lu MB", b / 1048576, b % 1048576 / 104858);
}
// Scrive un file per intero passando da uno provvisorio, cosi' non resta mai a meta'.
static int put_file(const char *p, const void *d, int n)
{
    char t[300]; const char *s = d; int fd, r;
    snprintf(t, sizeof t, "%s~", p);
    if ((fd = open(t, O_WRONLY | O_CREAT | O_TRUNC | O_CLOEXEC, 0644)) < 0) return -1;
    while (n > 0 && (r = write(fd, s, n)) > 0) { s += r; n -= r; }
    close(fd);
    if (n) { unlink(t); return -1; }
    return my_syscall2(__NR_rename, t, p) < 0 ? -1 : 0;
}

static int bar_a(void);                         // moto.h: quanto si vede, 0..256
static void bar(const struct scroll *s)         // dove si e' arrivati in un elenco: una barretta sul bordo destro
{ int a = bar_a(); if (s->max && a > 0) { int hh = imax(30, s->h * s->h / (s->max + s->h)); rrect(s->x + s->w - 8, s->y + (s->h - hh) * s->pos / s->max, 4, hh, 2, C(OUTLINE), a); } }

// ============================================================ Note (e lettore di testi)
#define N_MAX 60000
#define N_LINES 8000
#define N_W (W - 48)
// Lo stesso editor serve anche alle app (i messaggi di Posta): dopo go() mettono in n_emb dove comincia il testo, sotto i loro campi (form.h)
static int n_emb, fm_on; static const char *n_hint;             // n_hint: la scritta quando e' vuoto
#define N_SCR (scr == S_NOTE || n_emb)
#define N_BODY (scr == S_NOTE || (n_emb && fm_on < 0))          // si scrive nel testo, non in un campo
#define N_TOP (n_emb ? n_emb : TOPH)
static unsigned short nt[N_MAX]; static int nl, nc;             // testo e cursore
static int n_ls[N_LINES + 1], n_lines = 1;                      // inizio di ogni riga a capo
static int n_ro, n_dirty, n_kbd = 1; static long n_t;
static char n_path[256];
static struct scroll sc_note = {.dir = -1};
// Testo scelto: [n_sa, n_sb), niente se n_sa < 0. n_menu: solo il menu, dove c'e' il cursore. n_grab: il dito sposta l'inizio (1) o la fine (2),
// allarga dalla parola tenuta premuta (3), oppure e' gia' servito (4).
static int n_sa = -1, n_sb, n_menu, n_grab, n_ga, n_gb, n_gx, n_gy;
#define NU 12                                   // passi di "Annulla"
static unsigned short nu_t[NU][N_MAX]; static int nu_n[NU], nu_c[NU], nu_h, nu_k, nu_cnt; static long nu_ms;
static char io[N_MAX * 3 + 1];

static const struct font *n_font(void) { return n_ro ? &f_m10 : &f_txt; }
static int n_lh(void) { return n_ro ? 21 : 28; }
static int n_adv(int c) { return c == '\t' ? 40 : c < 32 ? 0 : find(n_font(), c)->adv; }
// Elenchi: un capoverso che comincia con "[ ] " o "[x] " ha una casella da spuntare. Nel file restano quei quattro caratteri.
static int n_pre(int i) { return !n_ro && i + 4 <= nl && nt[i] == '[' && (nt[i+1] == ' ' || nt[i+1] == 'x') && nt[i+2] == ']' && nt[i+3] == ' ' && (!i || nt[i-1] == '\n'); }
static int n_cw(int s, int i) { return i < s + 4 && n_pre(s) ? 9 : n_adv(nt[i]); }     // larghezza del carattere i nella riga che comincia a s
static void n_wrap(void)
{
    int i, x = 0, sp = -1, st = 0;
    n_lines = 1; n_ls[0] = 0;
    for (i = 0; i < nl && n_lines < N_LINES; i++) {
        int c = nt[i];
        if (c == '\n') { n_ls[n_lines++] = st = i + 1; x = 0; sp = -1; continue; }
        x += n_cw(st, i);
        if (c == ' ') sp = i;
        else if (x > N_W && i > st) { st = sp >= st ? sp + 1 : i; n_ls[n_lines++] = st; i = st - 1; x = 0; sp = -1; }
    }
}
static int n_line(int pos) { int a = 0, b = n_lines - 1; while (a < b) { int m = (a + b + 1) / 2; if (n_ls[m] <= pos) a = m; else b = m - 1; } return a; }
static int n_end(int k) { int e = k + 1 < n_lines ? n_ls[k+1] : nl; return e > n_ls[k] && nt[e-1] == '\n' ? e - 1 : e; }
static int n_x(int k, int pos) { int i, x = 0; for (i = n_ls[k]; i < pos; i++) x += n_cw(n_ls[k], i); return x; }
static int n_para(int k) { while (k > 0 && nt[n_ls[k]-1] != '\n') k--; return k; }        // la riga dove comincia il capoverso
static int n_at(int k, int x)                   // posizione nel testo piu' vicina a x nella riga k
{
    int i, e = n_end(k), p = 0;
    if (k + 1 < n_lines && e == n_ls[k+1] && e > n_ls[k]) e--;      // a capo automatico: resta su questa riga
    for (i = n_ls[k]; i < e; i++) { int a = n_cw(n_ls[k], i); if (p + a / 2 >= x) break; p += a; }
    if (n_pre(n_ls[k])) i = imax(i, n_ls[k] + 4);
    return i;
}
static void n_size(void)
{
    sc_note.x = 0; sc_note.y = N_TOP; sc_note.w = W; sc_note.h = (kb_on() ? KBY : NAVY) - N_TOP;
    sc_note.max = imax(0, n_lines * n_lh() + 24 - sc_note.h);
    if (sc_note.pos > sc_note.max) sc_note.pos = sc_note.max;
}
static void n_show(int from)                    // ridisegna dalla riga from e tiene visibile il cursore
{
    int old = sc_note.pos, y = n_line(nc) * n_lh();
    n_size();
    if (y < sc_note.pos) sc_note.pos = y;
    if (y + n_lh() + 16 > sc_note.pos + sc_note.h) sc_note.pos = imin(sc_note.max, y + n_lh() + 16 - sc_note.h);
    if (old != sc_note.pos) from = 0;
    y = imax(N_TOP, N_TOP + 8 + imax(0, from) * n_lh() - sc_note.pos);
    inval(0, y, W, N_TOP + sc_note.h - y); nav_inval(292, 120);
}
static int n_save(void)
{
    int i, n = 0;
    if (!n_dirty || n_ro) return 0;
    if (!n_path[0]) { if (!nl) { n_dirty = 0; return 0; } new_name(n_path, sizeof n_path, "nota-", ".txt"); }
    for (i = 0; i < nl; i++) n += u8put(io + n, nt[i]);
    if (put_file(n_path, io, n)) { say("Salvataggio non riuscito"); n_t = t_ms + 10000; return -1; }
    n_dirty = 0; inval(0, 0, W, TOPH);
    return 0;
}
static void n_new(void) { n_save(); n_sa = -1; n_menu = nu_k = 0; nl = nc = n_ro = n_dirty = 0; n_path[0] = 0; n_kbd = 1; sc_note.pos = sc_note.v = 0; n_wrap(); }
// Legge un testo. Fuori da DOCDIR, o se troppo lungo, in sola lettura. -1 = errore, -2 = binario, 1 = non si puo' riscrivere
static int n_load(const char *p)
{
    struct stat st; int fd, n = 0, r, i, z = 0, cut = 0;
    if (stat(p, &st) || !S_ISREG(st.st_mode)) return -1;
    if ((fd = open(p, O_RDONLY | O_NONBLOCK | O_CLOEXEC)) < 0) return -1;     // NONBLOCK: /proc/kmsg non deve bloccare
    n_save();
    while (n < (int)sizeof io - 1 && (r = read(fd, io + n, sizeof io - 1 - n)) > 0) n += r;
    if (n == (int)sizeof io - 1) cut = 1;
    close(fd);
    for (i = 0; i < n && i < 4096; i++) { unsigned char c = io[i]; z += c < 32 ? !strchr("\t\n\r\f\b\033", c) || !c : c >= 0x80 && c < 0xA0 && (!i || (unsigned char)io[i-1] < 0x80); }      // caratteri che in un testo non ci sono
    if (z * 10 > imin(n, 4096) || (n > 3 && (!memcmp(io, "%PDF", 4) || !memcmp(io, "PK\3\4", 4)))) return -2;      // un file vuoto va bene
    io[n] = 0;
    for (i = nl = 0; i < n; ) {
        const unsigned char *u = (const unsigned char *)io + i; int c = u[0], k = c >= 0xF0 ? 4 : c >= 0xE0 ? 3 : c >= 0xC2 ? 2 : 1, j;
        for (j = 1; j < k; j++) if ((u[j] & 0xC0) != 0x80) k = 1;    // non e' UTF-8: byte singolo
        if (k == 2) c = (c & 31) << 6 | (u[1] & 63);
        else if (k == 3) c = (c & 15) << 12 | (u[1] & 63) << 6 | (u[2] & 63);
        else if (k == 4) { c = 0xFFFD; cut = 1; }                    // fuori portata: non va riscritto
        i += k;
        if (c == '\r') { cut = 1; continue; }
        if (!c) c = ' ';
        if (nl == N_MAX) { cut = 1; break; }
        nt[nl++] = c;
    }
    n_sa = -1; n_menu = nu_k = 0; n_ro = cut || !in_docs(p); n_dirty = 0; nc = 0; n_kbd = 0; sc_note.pos = sc_note.v = 0;
    strlcpy(n_path, p, sizeof n_path);
    n_wrap();
    return cut && in_docs(p);
}
static int n_open(const char *p)
{
    int r = n_load(p);
    if (r < 0) return r;
    go(S_NOTE); if (r) say("Testo lungo o con caratteri speciali: sola lettura");
    return 0;
}
static void n_edit(int from) { n_wrap(); n_dirty = 1; n_t = t_ms; n_show(from); inval(0, 0, W, TOPH); if (nl < 2) nav_inval(420, 356); }
static void nu_snap(int now)                    // prima di una modifica: com'era il testo. Scrivendo di seguito basta una volta ogni tanto
{
    int s;
    if (n_ro) return;
    if (!now && nu_k && t_ms - nu_ms < 1200 && ++nu_cnt < 60) { nu_ms = t_ms; return; }
    if (nu_k == NU) { nu_h = (nu_h + 1) % NU; nu_k--; }
    s = (nu_h + nu_k++) % NU; memcpy(nu_t[s], nt, nl * sizeof nt[0]); nu_n[s] = nl; nu_c[s] = nc; nu_ms = t_ms; nu_cnt = 0;
    if (nu_k == 1) nav_inval(784, 114);
}
static void n_undo(void)
{
    while (nu_k) {
        int s = (nu_h + --nu_k) % NU;
        if (nu_n[s] == nl && !memcmp(nu_t[s], nt, nl * sizeof nt[0])) continue;      // non era cambiato niente
        memcpy(nt, nu_t[s], nu_n[s] * sizeof nt[0]); nl = nu_n[s]; nc = nu_c[s]; nu_ms = -9999; n_sa = -1; n_menu = 0; n_edit(0); break;
    }
    inval_all();
}
static void n_inv(int a, int b)                 // ridisegna le righe da a a b, con i pallini sotto
{
    int y0 = imax(N_TOP, N_TOP + 4 + n_line(imin(a, b)) * n_lh() - sc_note.pos), y1 = imin(N_TOP + sc_note.h, N_TOP + 34 + (n_line(imax(a, b)) + 1) * n_lh() - sc_note.pos);
    if (y1 > y0) inval(0, y0, W, y1 - y0);
}
static void n_unsel(void) { if (n_sa >= 0 || n_menu) { n_sa = -1; n_menu = 0; inval(0, N_TOP, W, sc_note.h); } }
static void n_seldel(void)                      // toglie il testo scelto
{
    int k;
    if (n_sa < 0 || n_ro) return;
    k = n_line(n_sa) - 1; memmove(nt + n_sa, nt + n_sb, (nl - n_sb) * sizeof nt[0]); nl -= n_sb - n_sa; nc = n_sa; n_unsel(); n_edit(k); nav_inval(292, 606);
}
static void n_paste(void)
{
    int k;
    if (n_ro || !cb_n) return;
    if (nl - (n_sa >= 0 ? n_sb - n_sa : 0) + cb_n > N_MAX) { say("Non ci sta: la nota è piena"); return; }
    nu_snap(1); n_seldel(); n_unsel(); k = n_line(nc) - 1;
    memmove(nt + nc + cb_n, nt + nc, (nl - nc) * sizeof nt[0]); memcpy(nt + nc, cb, cb_n * sizeof nt[0]); nl += cb_n; nc += cb_n; cb_new = 0; n_edit(k); nav_inval(292, 606);
}
static int n_wch(int i) { int c = i >= 0 && i < nl ? nt[i] : 0; return ((c | 32) >= 'a' && (c | 32) <= 'z') || (c >= '0' && c <= '9') || (c >= 0xC0 && c < 0x2000 && c != 0xD7 && c != 0xF7); }
static int n_pos(int x, int y) { return n_at(imax(0, imin((y - N_TOP - 8 + sc_note.pos) / n_lh(), n_lines - 1)), x - 24); }
static void n_hold(int x, int y)                // il dito fermo: sceglie la parola; dove non ce ne sono, il menu per incollare
{
    int k = imax(0, imin((y - N_TOP - 8 + sc_note.pos) / n_lh(), n_lines - 1)), p = n_pos(x, y), a = n_wch(p) ? p : n_wch(p - 1) ? p - 1 : -1, b;
    if (x > 24 + n_x(k, n_end(k)) + 32) { a = -1; p = n_end(k); if (k + 1 < n_lines && p == n_ls[k+1] && p > n_ls[k]) p--; }      // oltre la fine della riga: si incolla li'
    n_unsel(); n_grab = 4; if (d_y >= N_TOP + 8 + n_lines * n_lh() - sc_note.pos) { a = -1; p = nl; }
    if (!n_ro) nc = p;
    if (a < 0) { n_menu = 1; inval(0, N_TOP, W, sc_note.h); return; }
    for (b = a + 1; n_wch(b); b++) ;
    while (n_wch(a - 1)) a--;
    n_sa = n_ga = a; n_sb = n_gb = b; n_grab = 3; n_gx = n_gy = 0; if (!n_ro) nc = b;
    inval(0, N_TOP, W, sc_note.h);
}
static void n_hxy(int p, int *x, int *y) { int k = n_line(p); *x = 24 + n_x(k, p); *y = N_TOP + 8 + (k + 1) * n_lh() - sc_note.pos + 8; }     // il pallino sotto un estremo
static int n_catch(int x, int y)                // il dito e' su un pallino?
{
    int i, hx, hy, d, bd = 38 * 38, g = 0;
    if (n_sa < 0) return 0;
    for (i = 1; i < 3; i++) {
        n_hxy(i == 1 ? n_sa : n_sb, &hx, &hy); d = (x - hx) * (x - hx) + (y - hy) * (y - hy);
        if (hy > N_TOP && hy < N_TOP + sc_note.h + 12 && d < bd) { bd = d; g = i; n_gx = x - hx; n_gy = y - hy + 8 + n_lh() / 2; }
    }
    return n_grab = g;
}
static void n_drag(int x, int y)
{
    int p, a = n_sa, b = n_sb;
    if (n_grab == 4 || n_sa < 0) return;
    p = n_pos(x - n_gx, y - n_gy);
    if (n_grab == 1) n_sa = imax(0, imin(p, n_sb - 1)); else if (n_grab == 2) n_sb = imin(nl, imax(p, n_sa + 1)); else { n_sa = imin(p, n_ga); n_sb = imax(p, n_gb); }
    if (n_sa != a) n_inv(a, n_sa);
    if (n_sb != b) n_inv(b, n_sb);
    if (!n_ro) nc = n_sb;
}
static void n_edge(void)                        // scegliendo, vicino ai bordi il testo scorre
{
    static long t; int d = ty < N_TOP + 34 ? -1 : ty > N_TOP + sc_note.h - 30 ? 1 : 0;
    if (!d || t_ms - t < 70) return;
    t = t_ms; if (scroll_to(&sc_note, sc_note.pos + d * n_lh())) n_drag(tx, ty);
}
static void n_do(int w)                         // una voce del menu
{
    if (w == CM_ALL) { n_sa = 0; n_sb = nl; n_menu = 0; if (!n_ro) nc = nl; inval(0, N_TOP, W, sc_note.h); return; }
    if (w == CM_PASTE) { n_paste(); return; }
    if (n_sa < 0) return;
    cb_from16(nt + n_sa, n_sb - n_sa);
    if (w == CM_CUT) { nu_snap(1); n_seldel(); } else n_unsel();
}
static void n_insert(int c)
{
    int k = n_line(nc) - 1;
    if (n_ro) return;
    if (nl >= N_MAX || n_lines >= N_LINES) { say("La nota è piena"); return; }
    memmove(nt + nc + 1, nt + nc, (nl - nc) * sizeof nt[0]); nt[nc++] = c; nl++; n_edit(k);
}
static void n_unbox(int k)                      // toglie la casella
{
    int s = n_ls[k];
    memmove(nt + s, nt + s + 4, (nl - s - 4) * sizeof nt[0]); nl -= 4; nc = imax(s, nc - 4); n_edit(k - 1);
}
static void n_list(void)                        // "Elenco": mette o toglie la casella dove si scrive
{
    int k = n_para(n_line(nc)), s = n_ls[k], c = nc, i;
    if (n_ro) return;
    if (n_pre(s)) { n_unbox(k); return; }
    if (nl + 4 > N_MAX) { say("La nota è piena"); return; }
    nc = s; for (i = 0; i < 4; i++) n_insert("[ ] "[i]);
    nc = c + 4; n_edit(k - 1);
}
static void n_enter(void)                       // Invio: in un elenco comincia un'altra voce; in una voce vuota lo chiude
{
    int k = n_para(n_line(nc)), s = n_ls[k], i;
    if (!n_pre(s) || nc < s + 4) { n_insert('\n'); return; }
    if (s + 4 == nl || nt[s+4] == '\n') { n_unbox(k); return; }
    n_insert('\n'); if (nl + 4 <= N_MAX) for (i = 0; i < 4; i++) n_insert("[ ] "[i]);
}
static void n_delete(int at)                    // toglie il carattere in posizione at
{
    int k;
    if (n_ro || at < 0 || at >= nl) return;
    k = n_line(at) - 1;
    memmove(nt + at, nt + at + 1, (nl - at - 1) * sizeof nt[0]); nl--; nc = at; n_edit(k);
}
static void n_move(int key)
{
    int k = n_line(nc), o = k;
    if (key == K_LEFT) nc = imax(0, nc - 1);
    else if (key == K_RIGHT) nc = imin(nl, nc + 1);
    else { int x = n_x(k, nc); k += key == K_UP ? -1 : 1; if (k < 0 || k >= n_lines) return; nc = n_at(k, x); }
    n_show(imin(o, n_line(nc)));
}
static void n_tap(int x, int y)
{
    int k = (y - N_TOP - 8 + sc_note.pos) / n_lh(), o = n_line(nc);
    if (n_sa >= 0 || n_menu) { n_unsel(); if (!n_ro) nc = n_pos(x, y); return; }       // un tocco altrove: non e' piu' scelto niente
    if (n_ro) return;
    if (k >= 0 && k < n_lines && n_pre(n_ls[n_para(k)]) && (!n_kbd || (x < 64 && n_para(k) == k))) {       // la casella; a tastiera chiusa basta toccare la voce
        nu_snap(1); k = n_para(k); nt[n_ls[k]+1] = nt[n_ls[k]+1] == ' ' ? 'x' : ' '; nc = n_end(k); n_dirty = 1; n_t = t_ms; n_show(k); inval(0, 0, W, TOPH); return;
    }
    k = imax(0, imin(k, n_lines - 1)); nc = n_at(k, x - 24);
    if (!n_kbd) { n_kbd = 1; n_show(0); inval_all(); } else n_show(imin(o, k));
}
static void n_draw(void)
{
    int lh = n_lh(), k, i, y, sy0 = cy0, sy1 = cy1; const struct font *f = n_font(); unsigned ink = C(ON_SURFACE), dim = C(ON_SURFACE_VAR), sel = C(PRIMARY_BOX);
    fill(0, N_TOP, W, sc_note.h, n_ro ? C(SURFACE) : C(CARD));
    cy0 = imax(cy0, N_TOP); cy1 = imin(cy1, N_TOP + sc_note.h); k = imax(0, (cy0 - N_TOP - 8 + sc_note.pos) / lh);       // niente sotto la barra in alto
    for (; k < n_lines && (y = N_TOP + 8 + k * lh - sc_note.pos) < cy1; k++) {
        int x = 24, e = n_end(k), p = n_ls[n_para(k)], done = n_pre(p) && nt[p+1] != ' ', x0;
        if (!n_ro) fill_a(24, y + lh - 1, W - 48, 1, C(OUTLINE_VAR), 110);
        i = n_ls[k];
        if (n_pre(i)) { tick(x, y + 2, done); x += 36; i += 4; }
        for (x0 = x; i < e; i++) {
            int c = nt[i], in = i >= n_sa && i < n_sb && n_sa >= 0;
            if (in) fill(x, y, n_adv(c), lh - 1, sel);
            if (c > 32) glyph(f, find(f, c), x, y + (lh - f->h) / 2 + f->asc, in ? C(ON_PRIMARY_BOX) : done ? dim : ink);
            x += n_adv(c);
        }
        if (done && x > x0) fill(x0, y + lh / 2 + 1, x - x0, 1, dim);
        if (n_sa >= 0 && e >= n_sa && e < n_sb && e < nl && nt[e] == '\n') fill(x, y, 9, lh - 1, sel);     // anche l'a capo
        if (!n_ro && n_sa < 0 && n_line(nc) == k && !(n_emb && fm_on >= 0)) caret(24 + n_x(k, nc), y + 2, lh - 4);
    }
    if (n_sa >= 0) for (i = 0; i < 2; i++) { int hx, hy; n_hxy(i ? n_sb : n_sa, &hx, &hy); fill(hx - 1, hy - 8 - lh, 3, lh, C(ACCENT)); rrect(hx - 10, hy - 8, 20, 20, 10, C(ACCENT), 256); }
    if (!nl) text(f, 28, N_TOP + 8, n_ro ? "(file vuoto)" : n_hint ? n_hint : "Scrivi qui la tua nota...", dim);
    cy0 = sy0; cy1 = sy1; bar(&sc_note);
}

// ============================================================ File
#define F_MAX 500
#define F_Y (TOPH + 56)
#define F_H (NAVY - F_Y - 12)
#define F_ROW 56
static struct fent { char name[100]; char dir, reg; unsigned long size; } F[F_MAX];
static short fi[F_MAX]; static int nf, f_sel = -1, f_more; static char f_dir[256] = DOCDIR;
static struct scroll sc_file = {.dir = -1};
static int f_pick; static void f_chose(const char *p);           // f_pick: la schermata dell'app che fa scegliere un file (torna.h)
static void f_path(char *o, int n, const char *name) { snprintf(o, n, "%s/%s", f_dir[1] ? f_dir : "", name); }
static void f_scan(void)
{
    struct dirent de, *r; DIR *d = opendir(f_dir); char p[400]; int i;
    nf = f_more = 0; f_sel = -1;
    if (!d) return;
    while (!readdir_r(d, &de, &r) && r) {
        struct stat st; struct fent *e = F + nf;
        if (de.d_name[0] == '.' || (!strcmp(de.d_name, "lost+found") && !strcmp(f_dir, ARCDIR))) continue;       // i file nascosti no
        if (nf == F_MAX || strlen(de.d_name) >= sizeof e->name) { f_more++; continue; }
        strlcpy(e->name, de.d_name, sizeof e->name); f_path(p, sizeof p, e->name);
        e->dir = e->reg = 0; e->size = 0;
        if (!stat(p, &st)) { e->dir = S_ISDIR(st.st_mode); e->reg = S_ISREG(st.st_mode); e->size = st.st_size; }
        for (i = nf++; i > 0; i--) {            // cartelle prima, poi per nome
            struct fent *o = F + fi[i-1];
            if (o->dir > e->dir || (o->dir == e->dir && strcmp(o->name, e->name) < 0)) break;
            fi[i] = fi[i-1];
        }
        fi[i] = e - F;
    }
    closedir(d);
}
static void f_go(const char *dir) { strlcpy(f_dir, dir, sizeof f_dir); sc_file.pos = sc_file.v = 0; go(S_FILE); }
static int arc_on(void) { char s[8]; return rdfile(RUNDIR "/archivio.stato", s, sizeof s) > 1 && s[0] == 'o' && s[1] == 'k'; }
static void f_choose(void) { f_pick = scr; f_go(DOCDIR); }      // un'app fa scegliere un file: arriva al suo aggancio "file"
static int f_up(void)                           // 0 = piu' su non si va
{
    char *s = strrchr(f_dir, '/');
    if (f_pick && (!f_dir[1] || !strcmp(f_dir, ARCDIR) || !strcmp(f_dir, DOCDIR))) { f_chose(0); return 1; }
    if (!f_dir[1] || !strcmp(f_dir, ARCDIR)) return 0;
    if (s == f_dir) s++;
    *s = 0; f_go(f_dir[0] ? f_dir : "/"); return 1;
}
static void f_open(int i)
{
    struct fent *e = F + fi[i]; char p[400]; int r;
    f_path(p, sizeof p, e->name);
    if (e->dir) { if (strlen(p) < sizeof f_dir) { char q[256]; strlcpy(q, p, sizeof q); f_go(q); } return; }
    if (!e->reg) { say("È un dispositivo, non un file"); return; }
    if (f_pick) { f_chose(p); return; }
    if (ap_open(p, S_FILE)) return;
    if (ap_for(p)) { ap_want(ap_for(p)); return; }
    r = n_open(p);
    if (r) say(r == -2 ? "File binario: non si può mostrare come testo" : "Non si può leggere");
}
static long doc_size(const char *dir, int depth)        // quanto occupa una cartella
{
    struct dirent de, *r; struct stat st; DIR *d = opendir(dir); char p[420]; long n = 0;
    if (!d) return 0;
    while (!readdir_r(d, &de, &r) && r) {
        if (!strcmp(de.d_name, ".") || !strcmp(de.d_name, "..")) continue;
        snprintf(p, sizeof p, "%s/%s", dir, de.d_name); if (stat(p, &st)) continue;
        if (!S_ISDIR(st.st_mode)) n += st.st_size; else if (depth) n += doc_size(p, depth - 1);
    }
    closedir(d); return n;
}
static int doc_room(long n)                     // c'e' posto per altri n byte? Oltre la misura di memo (28 MB compressi sul 64 GB, meno su altri chip) non si salva piu' NULLA
{
    char b[64]; long t = 0;
    if (rdfile(RUNDIR "/memoria.stato", b, sizeof b) > 5) t = num(skip(b, 2));
    if (doc_size(DOCDIR, 3) + n <= (t > 1 << 20 ? t : 30171136) / 16 * 15) return 1;
    say("Nei Documenti non c'è più posto: elimina qualche file"); return 0;
}
static void doc_warn(void)                      // se succede lo stesso, si dice; ogni mezzo minuto si guarda, una volta sola si avvisa
{
    static int k, told; char b[40]; int full;
    if (++k % 30) return;
    full = rdfile(RUNDIR "/memoria.stato", b, sizeof b) > 5 && !strncmp(b, "pieno", 5);
    if (full && !told && !dlg_on) say("I Documenti sono troppi: le ultime modifiche non sono salvate");
    if (!dlg_on) told = full;
}
static void f_copy(void)                        // copia il file scelto nei Documenti
{
    struct fent *e = F + fi[f_sel]; char p[400], q[256], t[260], m[96]; int a, b, r = 0, w = 0; unsigned long tot = 0;
    f_path(p, sizeof p, e->name); snprintf(q, sizeof q, DOCDIR "/%s", e->name); snprintf(t, sizeof t, "%s~", q);
    if (exists(q)) { say("Nei Documenti c'è già un file con questo nome"); return; }
    if (e->size <= 16u << 20 && !doc_room(e->size)) return;
    if ((a = open(p, O_RDONLY | O_NONBLOCK | O_CLOEXEC)) < 0) { say("Non si può leggere"); return; }
    if ((b = open(t, O_WRONLY | O_CREAT | O_TRUNC | O_CLOEXEC, 0644)) >= 0) {
        while (tot <= 16u << 20 && (r = read(a, io, sizeof io)) > 0 && (w = write(b, io, r)) == r) tot += r;
        close(b);
    }
    close(a);
    if (b < 0 || r || my_syscall2(__NR_rename, t, q) < 0) { unlink(t); say(tot > 16u << 20 ? "Troppo grande: massimo 16 MB" : "Copia non riuscita"); return; }
    snprintf(m, sizeof m, "Copiato nei Documenti: %s", e->name); say(m);
}
static const char *f_sym(const struct fent *e)          // il simbolo di un file
{
    const char *n = e->name;
    if (e->dir) return SY_folder_f; if (!e->reg) return SY_memory;
    if (is_img(n)) return SY_image; if (is_ext(n, ".pdf")) return SY_picture_as_pdf; if (is_ext(n, ".epub")) return SY_menu_book; if (is_ext(n, ".ipv")) return SY_movie;
    return is_ext(n, ".mp3") || is_ext(n, ".wav") ? SY_audio_file : SY_draft;
}
static void f_draw(void)
{
    int i, y, sy0 = cy0, sy1 = cy1, d = !strcmp(f_dir, DOCDIR); char b[128]; const char *t = d ? "Documenti" : !strcmp(f_dir, ARCDIR) ? "Archivio" : in_docs(f_dir) || in_dir(f_dir, ARCDIR) ? f_dir + 1 : f_dir;
    if (f_more) snprintf(b, sizeof b, "%d elementi, altri %d non mostrati", nf, f_more); else snprintf(b, sizeof b, nf == 1 ? "1 elemento" : "%d elementi", nf);
    textr(&f_small, W - 28, TOPH + 21, b, C(ON_SURFACE_VAR));
    while (width(&f_title, t) > W - 90 - width(&f_small, b)) t++;
    text(&f_title, 28, TOPH + 16, t, C(ON_SURFACE));
    card(12, F_Y - 4, W - 24, F_H + 8);
    if (!nf) empty(250, SY_folder_f, d ? "Nessun documento" : "Cartella vuota", d ? "Crea una nota, o scarica un file da Internet." : 0);
    cy0 = imax(cy0, F_Y); cy1 = imin(cy1, F_Y + F_H);
    for (i = 0; i < nf; i++) {
        struct fent *e = F + fi[i]; int on = i == f_sel; unsigned c = on ? C(ON_PRIMARY_BOX) : C(ON_SURFACE);
        y = F_Y + i * F_ROW - sc_file.pos;
        if (y >= cy1 || y + F_ROW <= cy0) continue;
        if (on) rrect(16, y + 2, W - 40, F_ROW - 4, 12, C(PRIMARY_BOX), 256); else if (down_on(B_ROW + i)) rrect(16, y + 2, W - 40, F_ROW - 4, 12, C(ON_SURFACE), 24);
        if (!on && i != f_sel - 1 && i < nf - 1) line(76, y + F_ROW - 1, W - 112);
        if (e->dir) badge(24, y + 8, f_sym(e), C(PRIMARY_BOX), C(ON_PRIMARY_BOX)); else badge(24, y + 8, f_sym(e), C(SECONDARY_BOX), C(ON_SECONDARY_BOX));
        if (on) badge(24, y + 8, SY_check, C(PRIMARY), C(ON_PRIMARY));
        if (e->dir) b[0] = 0; else if (e->reg) hsize(b, sizeof b, e->size); else strcpy(b, "dispositivo");
        text(&f_txt, 76, y + (F_ROW - f_txt.h) / 2, clip(&f_txt, e->name, W - 220), c);
        if (e->dir) sym(W - 64, y + 16, SY_chevron_right, C(ON_SURFACE_VAR)); else textr(&f_small, W - 40, y + (F_ROW - f_small.h) / 2, b, on ? c : C(ON_SURFACE_VAR));
    }
    cy0 = sy0; cy1 = sy1; bar(&sc_file);
}

// ============================================================ Rete
#define NOX (PORT ? 24 : 560)                   // riquadro con l'esito della prova
#define NOY (PORT ? 730 : 216)
#define NOW (PORT ? 720 : 440)
#define NOH (PORT ? 224 : 484)
static int web_pid, ping_pid, ping_fd = -1, ping_n; static char ping_out[1200];
#include "gabbia.h"
static int run_bg(char *const av[], int *out)   // avvia un programma che muore insieme all'interfaccia
{
    int p[2] = {-1, -1}, pid;
    if (out && pipe(p)) return 0;
    if (!(pid = fork())) {
        static char *ev[] = {(char *)"PATH=/bin:/sbin:/usr/bin:/usr/sbin", 0}; int n = open("/dev/null", O_RDWR);
        my_syscall5(__NR_prctl, 1 /* PR_SET_PDEATHSIG */, SIGTERM, 0, 0, 0);
        dup2(n, 0); dup2(out ? p[1] : n, 1); dup2(out ? p[1] : n, 2);
        if (n > 2) close(n);
        if (out) { close(p[0]); close(p[1]); }
        pipe_sig(0);
        if (sp_gabbia) gabbia(sp_gabbia);
        execve(av[0], av, ev);
        _exit(127);
    }
    if (out) { close(p[1]); if (pid > 0) { *out = p[0]; my_syscall3(__NR_fcntl, p[0], F_SETFD, FD_CLOEXEC); my_syscall3(__NR_fcntl, p[0], F_SETFL, O_NONBLOCK); } else close(p[0]); }
    return pid > 0 ? pid : 0;
}
static void web_index(void)                     // busybox httpd non elenca le cartelle: pagina rigenerata qui
{
    static char h[80000], old[80000]; struct dirent de, *r; DIR *d; int n; char s[24], p[400];
    n = snprintf(h, sizeof h, "<!doctype html><html lang=it><meta charset=utf-8><meta name=viewport content='width=device-width'><title>Documenti dell'iPad</title>"
        "<style>body{font:18px sans-serif;max-width:40em;margin:2em auto;padding:0 1em}li{margin:.6em 0}small{color:#777}</style><h1>Documenti dell'iPad</h1><ul>\n");
    if ((d = opendir(DOCDIR))) {
        while (!readdir_r(d, &de, &r) && r && n < (int)sizeof h - 4000) {
            struct stat st; const char *c; int k, m = n;
            snprintf(p, sizeof p, DOCDIR "/%s", de.d_name);
            if (stat(p, &st) || !S_ISREG(st.st_mode) || ends(de.d_name, "~") || de.d_name[0] == '.') continue;
            hsize(s, sizeof s, st.st_size);
            n += snprintf(h + n, 64, "<li><a href=\"d/");
            for (c = de.d_name; *c; c++) { k = (unsigned char)*c; n += snprintf(h + n, 8, "%%%c%c", "0123456789ABCDEF"[k >> 4], "0123456789ABCDEF"[k & 15]); }
            n += snprintf(h + n, 8, "\">");
            for (c = de.d_name; *c; c++) { if (*c == '<' || *c == '>' || *c == '&') n += snprintf(h + n, 8, "&#%d;", *c); else h[n++] = *c; }
            n += snprintf(h + n, 64, "</a> <small>%s</small>\n", s);
            if (n > (int)sizeof h - 200) { n = m; break; }
        }
        closedir(d);
    }
    n += snprintf(h + n, 200, "</ul><p><small>Ricarica la pagina per vedere i nuovi file.</small>\n");
    if (strcmp(h, old)) { strcpy(old, h); put_file(WEBDIR "/index.html", h, n); }
}
static void web_stop(void) { if (web_pid) kill(web_pid, SIGTERM); web_pid = 0; }
static void web_start(void)                     // solo sul cavo USB, non sul Wi-Fi
{
    static char port[32]; snprintf(port, sizeof port, "%s%s8080", ip, ip[0] ? ":" : "");
    char *av[] = {(char *)BUSYBOX, (char *)"httpd", (char *)"-f", (char *)"-p", port, (char *)"-h", (char *)WEBDIR, (char *)"-c", (char *)RUNDIR "/httpd.conf", 0};
    static const char acl[] = "A:192.168.7.\nD:*\n";       // ascoltare su 192.168.7.2 non basta (vedi init.sh): si rifiuta chi non viene dal cavo
    put_file(RUNDIR "/httpd.conf", acl, sizeof acl - 1);
    mkdir(WEBDIR, 0755); unlink(WEBDIR "/d"); symlink(DOCDIR, WEBDIR "/d");
    unlink(WEBDIR "/index.html"); web_index();
    if (!exists(WEBDIR "/index.html")) put_file(WEBDIR "/index.html", "", 0);
    web_pid = run_bg(av, 0);
}
static void ping_start(void)
{
    char *av[] = {(char *)BUSYBOX, (char *)"ping", (char *)"-c", (char *)"4", (char *)"-W", (char *)"2", (char *)PC_IP, 0};
    if (ping_pid) return;
    ping_n = 0; ping_out[0] = 0; ping_pid = run_bg(av, &ping_fd);
}
static void net_reaped(int pid)                 // un figlio e' terminato
{
    if (pid == web_pid) { web_pid = 0; say("La condivisione si è interrotta"); if (scr == S_NET) inval_all(); }
    if (pid == ping_pid) { ping_pid = 0; if (scr == S_NET) inval_all(); }
}
static void net_tick(void)
{
    while (ping_fd >= 0) {
        int r = read(ping_fd, ping_out + ping_n, sizeof ping_out - 1 - ping_n);
        if (r > 0) { ping_n += r; ping_out[ping_n] = 0; if (scr == S_NET) inval(NOX, NOY, NOW, NOH); if (ping_n >= (int)sizeof ping_out - 1) { close(ping_fd); ping_fd = -1; } }
        else if (r == 0) { close(ping_fd); ping_fd = -1; }
        else break;
    }
}
static void net_draw(void)
{
    static const char *const k[5] = {"Collegamento USB", "Indirizzo dell'iPad", "Ricezione", "Invio", "Accesso dal PC"}, *const u[5] = {SY_usb, SY_lan, SY_arrow_downward, SY_arrow_upward, SY_terminal};
    char v[96]; int i, y, w = PORT ? 720 : 512; const char *s;
    card(24, 48, w, 372);
    for (i = 0; i < 5; i++) {
        y = 52 + i * 73;
        if (i == 0) strcpy(v, usb_up ? "Attivo" : "Scollegato");
        if (i == 1) strcpy(v, ip[0] ? ip : "nessuno");
        if (i == 2) rate(v, sizeof v, net_rx);
        if (i == 3) rate(v, sizeof v, net_tx);
        if (i == 4) { if (pc_off) strcpy(v, "Spento"); else snprintf(v, sizeof v, "Acceso, con telnet %s", ip[0] ? ip : "192.168.7.2"); veil(B_PCIN, 24, y + 1, w, 75, 16); lever(w - 48, y + 20, !pc_off, 0); }
        badge_t(40, y + 16, u[i], i ? TN_PLAIN : usb_up ? TN_GOOD : TN_WARN);
        text(&f_small, 96, y + 15, k[i], C(ON_SURFACE_VAR)); text(&f_txt, 96, y + 35, v, C(ON_SURFACE)); if (i < 4) line(96, y + 72, w - 88);
    }
    card(24, 432, w, PORT ? 188 : 268);
    text(&f_title, 44, 448, "File condivisi", C(ON_SURFACE));
    if (web_pid) {
        text(&f_txt, 44, 482, "Apri questo indirizzo nel browser del PC:", C(ON_SURFACE));
        snprintf(v, sizeof v, "http://%s:8080", ip[0] ? ip : "192.168.7.2"); rrect(44, 516, w - 40, 56, 16, C(PRIMARY_BOX), 256); textc(&f_big, 44, 516, w - 40, 56, v, C(ON_PRIMARY_BOX));
        text(&f_small, 44, 584, "Si vedono solo note, disegni e file in Documenti.", C(ON_SURFACE_VAR));
    } else { text(&f_txt, 44, 482, "Condivisione spenta.", C(ON_SURFACE)); text(&f_small, 44, 512, "Accendila per scaricare i Documenti sul PC.", C(ON_SURFACE_VAR)); }
    {   struct btn *b = btn(B_WEB); card(b->x, b->y, b->w, b->h); veil(B_WEB, b->x, b->y, b->w, b->h, 16); badge_t(b->x + 16, b->y + 20, SY_desktop_windows, web_pid ? TN_MAIN : TN_PLAIN);
        text(&f_txt, b->x + 72, b->y + (b->h - f_txt.h) / 2, PORT ? "Condividi i file" : "Condividi i file col PC", C(ON_SURFACE)); lever(b->x + b->w - 72, b->y + 24, web_pid != 0, 0); }
    card(NOX, NOY, NOW, NOH);
    if (!ping_out[0]) textc(&f_small, NOX, NOY, NOW, NOH, ping_pid ? "Prova in corso..." : "Qui compare l'esito della prova.", C(ON_SURFACE_VAR));
    for (y = NOY + 16, s = ping_out; *s && y < NOY + NOH - 20; y += 18) {
        for (i = 0; *s && *s != '\n'; s++) if (i < 52 && *s >= 32) v[i++] = *s;
        v[i] = 0; if (*s) s++;
        text(&f_m8, NOX + 16, y, v, C(ON_SURFACE));
    }
}

// ============================================================ aggancio a ipadui
static void app_layout(void)
{
    int i;
    if (scr == S_NOTE) {
        if (!n_ro) {
            nav(B_NLIST, 292, 120, n_pre(n_ls[n_para(n_line(nc))]) ? ST_NORM : ST_TXT, SY_checklist " Elenco");
            nav(B_NDEL, 420, 120, nl ? ST_TXT : ST_DIS, SY_delete " Elimina"); nav(B_NOPEN, 548, 110, ST_TXT, SY_folder_f " Apri");
            nav(B_NNEW, 666, 110, nl ? ST_TXT : ST_DIS, SY_note_add " Nuova"); nav(B_NUNDO, 784, 114, nu_k ? ST_TXT : ST_DIS, SY_undo " Annulla"); nav(B_NKBD, 906, 110, n_kbd ? ST_NORM : ST_TXT, SY_keyboard " Tasti"); }
    } else if (scr == S_FILE) {
        int doc = in_docs(f_dir), reg = f_sel >= 0 && F[fi[f_sel]].reg;
        if (arc_on()) nav(B_FARC, 292, 144, strcmp(f_dir, ARCDIR) ? ST_TXT : ST_NORM, SY_hard_drive "  Archivio");
        nav(B_FDOC, 444, 164, strcmp(f_dir, DOCDIR) ? ST_TXT : ST_NORM, SY_folder_f "  Documenti");
        if (f_pick) { nav(B_FNOPICK, 648, 118, ST_TXT, SY_close " Annulla"); nav(B_FOPEN, 774, 242, f_sel >= 0 ? ST_ACC : ST_DIS, SY_attach_file "  Allega"); }
        else {
            if (doc && po_ready()) { nav(B_FDEL, 616, 128, reg ? ST_RED : ST_DIS, SY_delete " Elimina"); nav(B_FSEND, 752, 126, reg ? ST_TXT : ST_DIS, SY_send "  Invia"); }
            else nav(doc ? B_FDEL : B_FCOPY, 648, 230, !reg ? ST_DIS : doc ? ST_RED : ST_TXT, doc ? SY_delete "  Elimina" : SY_content_copy " Copia nei Documenti");
            nav(B_FOPEN, 886, 130, f_sel >= 0 ? ST_ACC : ST_DIS, "Apri");
        }
        sc_file.x = 12; sc_file.y = F_Y; sc_file.w = W - 24; sc_file.h = F_H; sc_file.max = imax(0, nf * F_ROW - F_H); sc_file.pos = imin(sc_file.pos, sc_file.max);
        for (i = 0; i < nf; i++) { int a = F_Y + i * F_ROW - sc_file.pos, b = imin(a + F_ROW, F_Y + F_H); a = imax(a, F_Y); if (b > a) add(B_ROW + i, 18, a, W - 40, b - a, ST_ROW, 0); }
    } else if (scr == S_NET) {
        nav(B_WIFI, 816, 200, ST_ACC, SY_wifi "  Wi-Fi");
        add(B_PCIN, 24, 345, PORT ? 720 : 512, 75, ST_ROW, 0);
        add(B_WEB, PORT ? 24 : 560, PORT ? 634 : 48, PORT ? 354 : 440, 80, ST_ROW, 0);
        add(B_PING, PORT ? 390 : 560, PORT ? 646 : 144, PORT ? 354 : 440, 56, ping_pid ? ST_OFF : ST_NORM, ping_pid ? "Prova in corso..." : SY_sync "  Prova il collegamento");
    }
}
static void app_draw(void)
{
    if (scr == S_NOTE) n_draw();
    else if (scr == S_FILE) f_draw();
    else if (scr == S_NET) net_draw();
}
static const char *app_title(char *b, int n)
{
    char t[48];
    if (scr == S_NOTE) { strlcpy(t, n_path[0] ? base(n_path) : "Nuova nota", sizeof t); snprintf(b, n, "%s%s", t, n_ro ? "  (sola lettura)" : n_dirty ? "  •" : ""); return b; }
    return scr == S_FILE ? f_pick ? "Scegli il file da allegare" : "File" : "Rete";
}
static int app_action(int id)                   // 1 = gestita
{
    if (scr == S_FILE && id >= B_ROW) {
        int i = id - B_ROW;
        if (i < nf) { if (F[fi[i]].dir || f_sel == i) f_open(i); else { f_sel = i; inval(12, F_Y, W - 24, F_H); nav_inval(490, 526); } }
        return 1;
    }
    switch (id) {
    case B_FILE: f_go(DOCDIR); break;
    case B_NOTE: go(S_NOTES); break;
    case B_NET: go(S_NET); break;
    case B_NKBD: n_kbd = !n_kbd; n_show(0); inval_all(); break;
    case B_NNEW: n_new(); if (scr != S_NOTE) go(S_NOTE); inval_all(); break;
    case B_NUNDO: n_undo(); break;
    case B_NLIST: nu_snap(1); n_unsel(); n_list(); if (!n_kbd) { n_kbd = 1; n_show(0); } inval_all(); break;
    case B_NOPEN: case B_FDOC: f_go(DOCDIR); break;
    case B_FARC: f_go(ARCDIR); break;
    case B_NDEL: ask(id, "Eliminare questa nota?", "Non si può recuperare.", "Elimina", 1); break;
    case B_FOPEN: if (f_sel >= 0) f_open(f_sel); break;
    case B_FCOPY: if (f_sel >= 0) f_copy(); break;
    case B_FSEND: if (f_sel >= 0 && F[fi[f_sel]].reg) { char p[400]; f_path(p, sizeof p, F[fi[f_sel]].name); cp_new(4, p); } break;
    case B_FNOPICK: f_chose(0); break;
    case B_FDEL: if (f_sel >= 0) { ask(id, "Eliminare il file?", "Non si può recuperare.", "Elimina", 1); strlcpy(dlg.l2, F[fi[f_sel]].name, 60); } break;
    case B_WEB: if (web_pid) web_stop(); else { web_start(); if (!web_pid) say("Condivisione non riuscita"); } inval_all(); break;
    case B_PING: ping_start(); inval_all(); break;
    case B_PCIN: {                              // una shell di root senza password, solo dal cavo: serve ad aggiornare e a copiare i documenti (bin/entra)
        char *av[] = {(char *)BUSYBOX, (char *)"pkill", (char *)"-f", (char *)"^/bin/busybox telnetd", 0};
        pc_off = !pc_off; save_conf(); if (pc_off) { run_bg(av, 0); say("Per aggiornare dal PC va riacceso"); } inval_all(); break; }
    default: return 0;
    }
    return 1;
}
static int app_confirm(int act)                 // risposta "si'" a una domanda
{
    char p[400];
    if (act == B_NDEL) { n_dirty = 0; if (n_path[0]) unlink(n_path); n_new(); go(S_NOTES); say("Nota eliminata"); }
    else if (act == B_FDEL && f_sel >= 0 && in_docs(f_dir)) {
        int bad; f_path(p, sizeof p, F[fi[f_sel]].name); bad = unlink(p);
        if (!strcmp(p, n_path)) { n_dirty = 0; n_path[0] = 0; n_new(); }    // era aperta in Note
        d_gone(p);
        f_scan(); say(bad ? "Eliminazione non riuscita" : "File eliminato");
    } else return 0;
    return 1;
}
static int rt_here(void);
static int app_back(void)                       // 1 = gestita, senno' si esce (torna.h)
{
    if (scr == S_NOTE && n_kbd && !n_ro) { n_kbd = 0; n_size(); inval_all(); return 1; }
    if (scr == S_NOTE && !rt_here()) { go(S_NOTES); return 1; }        // all'elenco (notes.h), se non l'ha aperta un'altra app
    if (scr == S_FILE) return f_up();
    return 0;
}
static void app_enter(int s)                    // chiamata da go()
{
    n_save(); n_sa = -1; n_menu = n_grab = 0;
    if (s == S_FILE) f_scan();
    if (s == S_NOTE) { n_wrap(); n_size(); }
    sc_note.v = sc_file.v = 0;
}
static void app_second(void)
{
    if (web_pid) web_index();
    if (scr == S_NET) inval(24, 48, PORT ? 720 : 512, PORT ? 572 : 652);
}
