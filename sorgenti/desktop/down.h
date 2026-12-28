// down.h - i file che arrivano da Internet: scaricati, o allegati ai messaggi di Posta.
// Il browser scarica cio' che non sa mostrare (../browser/scarica.h). Qui la striscia in fondo alla pagina: a che punto e', poi Apri,
// Salva (nei Documenti) e Chiudi. PDF ed EPUB si aprono da soli e "Indietro" torna alla pagina. In RAM, uno alla volta.
#define DL_DIR RUNDIR "/scarico"                // e' la cartella del browser: un collegamento dentro la gabbia (init.sh)
static void dir_clean(const char *dir)           // svuota una cartella, tranne gli allegati di un messaggio da spedire
{
    struct dirent de, *r; DIR *d = opendir(dir); char p[420];
    if (!d) return;
    while (!readdir_r(d, &de, &r) && r) { snprintf(p, sizeof p, "%s/%s", dir, de.d_name); if (de.d_name[0] != '.' && !cp_uses(p)) unlink(p); }
    closedir(d);
}
static void two_lines(const char *title, const char *s)         // un avviso col motivo, che puo' essere lungo
{
    static char l1[120]; const char *p = s, *sp = 0; int a = 0, n;
    while (*p && a <= 520) { if (*p == ' ') sp = p; a += find(&f_txt, utf8(&p))->adv; }
    if (a <= 520) sp = 0;
    ask(0, title, 0, 0, 0); n = sp ? sp - s : (int)strlen(s); strlcpy(dlg.l2, s, imin(n + 1, (int)sizeof dlg.l2)); if (sp) { strlcpy(l1, sp + 1, sizeof l1); dlg.l1 = l1; }
}
static int file_copy(const char *a, const char *b)              // passando da un file provvisorio
{
    char t[300]; int i, o, r = 0, w = 0;
    snprintf(t, sizeof t, "%s~", b);
    if ((i = open(a, O_RDONLY | O_NOFOLLOW | O_NONBLOCK | O_CLOEXEC)) < 0) return -1;      // il browser non deve poter dare un collegamento a un file non suo
    if ((o = open(t, O_WRONLY | O_CREAT | O_TRUNC | O_CLOEXEC, 0644)) >= 0) { while ((r = read(i, io, sizeof io)) > 0 && (w = write(o, io, r)) == r) ; close(o); }
    close(i); if (o < 0 || r || my_syscall2(__NR_rename, t, b) < 0) { unlink(t); return -1; }
    return 0;
}
static int at_save(const char *p)                // nei Documenti, senza coprire quelli con lo stesso nome
{
    char q[256], m[96]; const char *n = base(p), *d = strrchr(n, '.'); int i, l = d ? d - n : (int)strlen(n); struct stat st;
    if (stat(p, &st) || !doc_room(st.st_size)) return 0;
    snprintf(q, sizeof q, DOCDIR "/%s", n);
    for (i = 2; exists(q) && i < 100; i++) { snprintf(q, sizeof q, DOCDIR "/%s", n); snprintf(q + strlen(DOCDIR) + 1 + l, 32, " (%d)%s", i, d && strlen(d) < 12 ? d : ""); }
    if (file_copy(p, q)) { say("Non si può salvare: forse lo spazio è finito"); return 0; }
    snprintf(m, sizeof m, "Nei Documenti: %s", base(q)); say(clip(&f_txt, m, 640)); return 1;
}
static void url_f(char *o, int n, const char *p)        // l'indirizzo di un file, con le percentuali
{
    int k = snprintf(o, n, "file://");
    for (; *p && k < n - 4; p++) if ((unsigned char)*p <= ' ' || strchr("%?#\"", *p) || (unsigned char)*p > 127) { o[k++] = '%'; o[k++] = "0123456789ABCDEF"[*p >> 4 & 15]; o[k++] = "0123456789ABCDEF"[*p & 15]; } else o[k++] = *p;
    o[k] = 0;
}
static int hex1(int c) { return c >= 'a' ? c - 'a' + 10 : c >= 'A' ? c - 'A' + 10 : c - '0'; }
static void w_dentro(char *u, int n)            // una pagina che sta fuori dalla gabbia: il browser ne apre una copia
{
    char p[300], q[300]; int k = 0; const char *s = u + 7;
    if (strncmp(u, "file://", 7) || !strncmp(s, DL_DIR "/", sizeof DL_DIR) || !strcmp(s, HOMEPG)) return;
    for (; *s && *s != '#' && k < (int)sizeof p - 1; s++) { int a = *s; if (a == '%' && s[1] && s[2]) { a = hex1(s[1]) << 4 | hex1(s[2]); s += 2; } p[k++] = a; } p[k] = 0;
    my_syscall2(__NR_mkdir, WTMP "/pagina", 0755); dir_clean(WTMP "/pagina"); snprintf(q, sizeof q, WTMP "/pagina/%s", base(p));
    if (file_copy(p, q)) return;
    if (!strcmp(base(p), "pagina.html")) {      // un messaggio di Posta: con le sue immagini, cid0, cid1...
        struct dirent de, *r; DIR *d; char a[600]; int m = strlen(p) - 11;
        p[m] = 0; if ((d = opendir(p))) { while (!readdir_r(d, &de, &r) && r) if (!strncmp(de.d_name, "cid", 3) && !strchr(de.d_name, '~')) { snprintf(a, sizeof a, "%s%s", p, de.d_name); snprintf(q, sizeof q, WTMP "/pagina/%s", de.d_name); file_copy(a, q); } closedir(d); }
        p[m] = 'p';
    }
    snprintf(q, sizeof q, RUNDIR "/pagina/%s", base(p)); url_f(u, n, q);
}
static void any_open(const char *p)             // un allegato, o un file scaricato
{
    const char *n = base(p); static char u[320];
    if (ap_open(p, scr)) return;
    if (is_ext(n, ".htm") || is_ext(n, ".html")) { url_f(u, sizeof u, p); w_visit(u); }
    else if (ap_for(n)) ap_want(ap_for(n));
    else if (n_open(p)) say("Questo tipo di file qui non si apre");
}

// ---------------------------------------------------------- la striscia
static void dl_path(char *o, int n) { snprintf(o, n, DL_DIR "/%s", dl_name); }
static void dl_show(void) { if (scr == S_WEB) { inval(0, NAVY - DL_H, W, DL_H); inval(W - 8, TOPH, 8, NAVY - TOPH); if (toast[0]) toast_inval(); } }
static void dl_off(void)                        // via la striscia, e il file
{
    char p[300];
    if (dl_st == 1) w_cmd("A\n"); else if (dl_st == 2) { dl_path(p, sizeof p); unlink(p); }
    dl_st = 0; dl_show();
}
static void dl_drop(void) { if (dl_st) dl_off(); dir_clean(DL_DIR); }                    // Internet si chiude: libera la memoria
static void dl_gone(void) { if (dl_st == 1) { dl_st = 0; dir_clean(DL_DIR); dl_show(); } }      // il browser non c'e' piu': il pezzo arrivato non serve
static void dl_open(void)
{
    char p[300]; dl_path(p, sizeof p);
    if (!exists(p)) { dl_st = 0; dl_show(); say("Il file non c'è più"); return; }
    rt_thru = rt_here() && !w_nav; any_open(p);                 // toccato in un'altra app (un collegamento in un messaggio): si torna li', non a una pagina vuota
}
static void dl_event(const char *s)             // "stato KB_in_tutto KB_arrivati nome"
{
    int st = atoi(s);
    if (st < 0 && ends(s, " Annullato")) { dl_st = 0; dl_show(); return; }
    dl_tot = atoi(skip(s, 1)); dl_got = atoi(skip(s, 2)); strlcpy(dl_name, skip(s, 3), sizeof dl_name); dl_st = st < 0 ? 3 : st + 1; dl_show();
    if (st >= 0) for (char *c = dl_name; *c; c++) if (*c == '/') *c = '_';        // un nome, mai un percorso
    if (dl_st == 1) return;
    if (scr != S_WEB) { say(dl_st == 2 ? "Il file è arrivato: lo trovi in Internet" : "Il file non è arrivato"); return; }
    if (dl_st == 2 && !dlg_on && !locked && !asleep && !rc_on && !cc_on && !nt_on && !w_edit && !w_kbd && (is_ext(dl_name, ".pdf") || is_ext(dl_name, ".epub"))) dl_open();
}
static void dl_layout(void)
{
    int x = W - 128, y = NAVY - DL_H + 8;
    if (!DL_ON) return;
    add(B_DLNO, x, y, 116, 44, ST_OUT, dl_st == 1 ? "Annulla" : "Chiudi");
    if (dl_st == 2) { add(B_DLSAVE, x - 122, y, 116, 44, ST_NORM, "Salva"); add(B_DLOPEN, x - 244, y, 116, 44, ST_ACC, "Apri"); }
}
static void dl_draw(void)
{
    char a[24], z[24], t[64]; int y = NAVY - DL_H, w = W - 24 - 144 - (dl_st == 2 ? 244 : 0), tw;
    if (!DL_ON || cy1 <= y) return;
    fill(0, y, W, DL_H, C(BOX_LOW));
    if (dl_st == 3) { sym(24, y + 18, SY_warning, C(WARN)); text(&f_txt, 58, y + (DL_H - f_txt.h) / 2, clip(&f_txt, dl_name, w - 34), C(ON_SURFACE)); return; }
    hsize(a, sizeof a, (unsigned long)dl_got << 10); hsize(z, sizeof z, (unsigned long)dl_tot << 10);
    if (dl_st == 1 && dl_tot) snprintf(t, sizeof t, "%s di %s", a, z); else strcpy(t, a);
    tw = width(&f_small, t); textr(&f_small, 24 + w, y + (dl_st == 1 ? 14 : 21), t, C(ON_SURFACE_VAR));
    text(&f_txt, 24, y + (dl_st == 1 ? 9 : 19), clip(&f_txt, dl_name, w - tw - 20), C(ON_SURFACE));
    if (dl_st == 1) gauge(24, y + 42, w, dl_tot ? imin(1000, dl_got / (dl_tot / 1000 + 1)) : 0, C(PRIMARY));
}
static int dl_action(int id)
{
    char p[300]; struct stat st;
    switch (id) {
    case B_DLOPEN: dl_open(); break;
    case B_DLSAVE:
        dl_path(p, sizeof p);
        if (stat(p, &st)) dl_open(); else if (st.st_size > 16 << 20) say("Troppo grande da salvare: massimo 16 MB"); else if (at_save(p)) dl_off();
        break;
    case B_DLNO: dl_off(); break;
    default: return 0;
    }
    return 1;
}
