// store.h - AppStorEight: le app che si aggiungono al sistema. L'elenco e i pacchetti li scarica il browser ("nsfb --negozio",
// ../browser/negozio.h), che accetta solo quelli firmati; a metterle e toglierle ci pensa /bin/app; mo_sync() si accorge di che cosa e'
// cambiato in APPDIR e carica, sostituisce o toglie le app mentre l'interfaccia gira, senza riavviare niente.
// L'elenco e' un testo: "chiave valore" una per riga, una riga vuota fra un'app e l'altra (lo scrive ../app/negozio.py). Le stesse
// righe, meno, stanno nell'app.txt di ogni app installata: cosi' si vedono, e si tolgono, anche senza Internet.
#define AE_MAX 64
#define AE_IC 72                                // lato delle icone
#define AE_ROW 96
#define AE_Y (TOPH + 62)
#define AE_COLS (PORT ? 1 : 2)
#define AE_CW ((W - 24 - (AE_COLS - 1) * 12) / AE_COLS)
#define AE_DIR RUNDIR "/negozio"
#define AE_PKG RUNDIR "/pacchetto.app"
#define AE_ESI RUNDIR "/negozio.esito"
#define AE_SER RUNDIR "/negozio.serie"          // il numero dell'ultimo elenco visto: resta anche spegnendo (bin/memo)
#define AE_OLD 600                              // dopo dieci minuti, tornando, si riguarda se c'e' qualcosa di nuovo
#ifdef UI_TEST
#define APPBIN RUNDIR "/ns/app"
#define STCONF RUNDIR "/negozio.conf"
#define STREL RUNDIR "/versione"
#define OSBASE RUNDIR "/base"
#define SISBIN RUNDIR "/ns/sistema"
#else
#define APPBIN "/bin/app"
#define STCONF "/etc/negozio.conf"
#define STREL "/etc/versione"
#define OSBASE "/etc/base"
#define SISBIN "/bin/sistema"
#endif
enum { B_AGAPRI = B_PIN + 1, B_STRIAV, B_AGAUTO = B_ROW + 500 };
enum { SV_GET, SV_WAIT, SV_RUN, SV_OPEN, SV_UP, SV_BAD, SV_NO, SV_RIAV, SV_FINE, SV_PC };        // che cosa si puo' fare con un'app: installarla; e' in coda; ci si sta lavorando; aprirla; aggiornarla; riprovarla; niente, e' per un altro sistema. Linux: riavviare; niente, e' l'ultimo; serve il PC
static struct ae_app { char id[24]; const char *name, *ver, *brief, *text, *news, *file, *sha, *have; int api, icon, hue, bad; long size; char own[200]; } AE[AE_MAX];  // have: la versione installata; own: il testo di app.txt, se non e' nell'elenco
static int ae_n, ae_v[AE_MAX], ae_vn, ae_tab, ae_cat, ae_inst, ae_new;  // ae_v: quelle da mostrare; ae_tab: tutte, installate, da aggiornare; ae_cat: c'e' l'elenco
static char ae_txt[98304], ae_sel[24], ae_want[40], ae_err[96];         // ae_sel: l'app aperta ("": l'elenco); ae_want: quella che serviva a un'altra app
static struct { char id[24], name[32], ver[16], file[120], sha[72]; long size; } ae_q[AE_MAX]; static int ae_qn;     // da installare: la prima e' in corso
static int ae_cpid, ae_pid, ae_ph, ae_pc, ae_in = -1, ae_ev = -1, ae_out = -1, mo_due; static long ae_at;            // ae_ph: 1 si scarica, 2 si installa, 3 si toglie
static unsigned *ae_px; static int ae_pxn;       // i simboli dell'elenco: conta solo la trasparenza
static struct scroll sc_ae = {.dir = -1}; static int tc_on;

// ---------------------------------------------------------- app che arrivano e se ne vanno
static void mo_away(struct mod *m)              // quest'app sta per sparire: niente a schermo o in sospeso deve piu' usarla
{
    const char *b = (const char *)m->e.b; struct app *a = &m->a; int i;
    #define MO_HAS(p) ((unsigned long)((const char *)(p) - b) < m->e.len)
    if (!m->on) return;
    if (dlg_on && (A == a || MO_HAS(dlg.title) || MO_HAS(dlg.l1) || MO_HAS(dlg.yes) || MO_HAS(dlg.more))) dlg_on = 0;
    if (A == a || (f_pick && ap_of(f_pick) == a)) { a->save(); go(S_HOME); d_sc = 0; tc_on = zm_fing = 0; }
    if (!bk_free && ap_of(bk_from) == a) bk_free = 1;
    for (i = 0; i < rt_n; i++) if (ap_of(RT[i].own) == a || ap_of(RT[i].fown) == a) { rt_clear(); break; }
    if (a->home && (i = rc_find(a->home)) >= 0) { int e = rc_ord[i]; for (rc_n--; i < rc_n; i++) rc_ord[i] = rc_ord[i+1]; rc_ord[rc_n] = e; }
    fd_n = 0; fd_need = scr == S_FIND; nb = 0; press = flash = 0;
}
static void mo_try(const char *id)              // la carica e la avvia, se non e' gia' caduta troppe volte
{
    struct mod *m; const char *why = gu_count(id) >= GU_MAX ? "si è chiusa male" : 0;
    if (!why && (!(m = mo_load(id)) || mo_start(m))) why = em_err;
    if (!why || mb_n == AP_MAX) return;
    strlcpy(MB[mb_n].id, id, sizeof MB[0].id); strlcpy(MB[mb_n++].why, why, sizeof MB[0].why); printf("app %s: %s\n", id, why);
}
static void ae_scan(void);
static void mo_sync(int force)                  // una volta al secondo basta guardare la data della cartella
{
    static long ts = -1, tn; struct dirent de, *r; struct stat st; char p[128]; DIR *d; int i;
    if (mo_safe || stat(APPDIR, &st) || (!force && st.st_mtim.tv_sec == ts && st.st_mtim.tv_nsec == tn) || exists(APPDIR "/.uso")) return;
    ts = st.st_mtim.tv_sec; tn = st.st_mtim.tv_nsec;
    for (i = 0; i < AP_MAX; i++) if (MO[i].id[0]) {
        mo_path(p, sizeof p, MO[i].id);
        if (!stat(p, &st) && st.st_ino == MO[i].ino && st.st_mtim.tv_sec * 1000ul + st.st_mtim.tv_nsec / 1000000 == MO[i].when) continue;
        mo_away(MO + i); mo_drop(MO + i);
    }
    mb_n = 0;
    if ((d = opendir(APPDIR))) { while (!readdir_r(d, &de, &r) && r) if (de.d_name[0] != '.' && strcmp(de.d_name, "gleam") && !mo_id(de.d_name)) mo_try(de.d_name); closedir(d); }
    ae_scan(); inval_all();
}
static void gu_tell(void)                       // appena ripartiti: quali app non vanno piu' bene, e di chi era la colpa
{
    char id[40], p[160], b[2048]; static char t[80], u[64]; const char *n = id; char *e; int i, v = 0, k = rdfile(GU_SAY, id, sizeof id);
    for (i = 0; i < mb_n; i++) v += MB[i].why[0] != 's';                      // non "si è chiusa male": e' di un altro sistema, o rovinata
    if (v && !mo_safe) {
        if (v == 1) strcpy(u, "Un'app va aggiornata"); else snprintf(u, sizeof u, "%d app vanno aggiornate", v);
        ae_tab = 2; ask(B_STORE, u, "I documenti restano al loro posto.", v == 1 ? "Vedi quale" : "Vedi quali", 0);
        strcpy(dlg.l2, v == 1 ? "Il sistema è cambiato: per ora non si apre." : "Il sistema è cambiato: per ora non si aprono.");
    }
    if (mo_safe) { ask(0, "Avviata senza le app", "In AppStorEight puoi riprovare o toglierne qualcuna.", 0, 0); strcpy(dlg.l2, "L'interfaccia si chiudeva di continuo."); }
    unlink(GU_SAY); if (!k || mo_safe) return;
    snprintf(p, sizeof p, APPDIR "/%s/app.txt", id); rdfile(p, b, sizeof b);
    if ((e = strstr(b, "\nnome "))) { n = e + 6; if ((e = strchr(n, '\n'))) *e = 0; }
    if (gu_count(id) < GU_MAX) { snprintf(t, sizeof t, "%s si è chiusa da sola: ora riparte", n); say(t); return; }
    snprintf(t, sizeof t, "%s è ferma", n); ask(0, t, "In AppStorEight puoi riprovarla, aggiornarla o toglierla.", 0, 0); strcpy(dlg.l2, "Si è chiusa male due volte.");
}

// ---------------------------------------------------------- l'elenco
static int ae_ver(const char *a, const char *b) // 1 = la versione a viene dopo b ("1.10" dopo "1.9")
{
    while (*a || *b) {
        int x = 0, y = 0;
        while (*a >= '0' && *a <= '9') x = x * 10 + *a++ - '0';
        while (*b >= '0' && *b <= '9') y = y * 10 + *b++ - '0';
        if (x != y) return x > y;
        if (*a) a++;
        if (*b) b++;
    }
    return 0;
}
static struct ae_app *ae_id(const char *id) { int i; for (i = 0; i < ae_n; i++) if (!strcmp(AE[i].id, id)) return AE + i; return 0; }
static int ae_lines(char *b, void (*fn)(const char *k, char *v))        // "chiave valore" per riga; la riga vuota arriva come chiave ""
{
    char *l, *e, *v; int n = 0;
    for (l = b; *l; l = e, n++) { if ((e = strchr(l, '\n'))) *e++ = 0; else e = l + strlen(l); if ((v = strchr(l, ' '))) *v++ = 0; fn(l, v ? v : l + strlen(l)); }
    return n;
}
static int ae_young(const char *v) { char r[16]; return rdfile(STREL, r, sizeof r) > 0 && ae_ver(v, r); }     // vuole un sistema piu' nuovo di questo
static struct ae_app ae_e;                      // quella che si sta leggendo
// Linux stesso e' una voce come le altre: la versione nuova sta nella testa dell'elenco ("os VERSIONE NUCLEO PESO SHA256 FILE" e "osnovita"),
// la mette /bin/sistema, e vale dopo un riavvio. Un altro nucleo vuol dire un altro kernel: quello si cambia solo dal PC.
#define OS_ID "sistema"
static struct { char *f[5]; const char *news; } os_n; static char os_have[16], os_base[16], os_nuc[40], os_male[16]; static int os_riav, os_prova;     // os_male: quella che non e' partita
static int is_os(const struct ae_app *a) { return !strcmp(a->id, OS_ID); }
static char *strtok1(char *s) { char *e = s; while (*e && *e != ' ' && *e != '\n') e++; *e = 0; return s; }
static void os_leggi(void)
{
    char b[128], *p; os_have[0] = os_base[0] = os_nuc[0] = os_male[0] = 0; os_riav = exists(RUNDIR "/sistema.riavvia"); os_prova = 0;
    if (rdfile(STREL, b, sizeof b)) strlcpy(os_have, strtok1(b), sizeof os_have);
    if (rdfile(OSBASE, b, sizeof b) && !strncmp(b, "versione ", 9) && (p = strstr(b, "\nnucleo "))) { strlcpy(os_nuc, strtok1(p + 8), sizeof os_nuc); strlcpy(os_base, strtok1(b + 9), sizeof os_base); }
    if (rdfile(RUNDIR "/sistema.stato", b, sizeof b) && (p = strchr(b, ' '))) { char *v = p + 1, *x = strchr(v, ' '); if (x) { *x++ = 0; os_prova = !strncmp(x, "prova", 5); if (!strncmp(x, "guasto", 6)) strlcpy(os_male, v, sizeof os_male); } }
}
static void os_voce(void)                       // la mette in fondo all'elenco: "Aggiorna tutte" la fa per ultima
{
    struct ae_app *a = AE + ae_n; char **f = os_n.f;
    os_leggi(); if (!os_have[0] || !os_base[0] || ae_n == AE_MAX) return;
    memset(a, 0, sizeof *a); ae_n++; strcpy(a->id, OS_ID); a->name = "Linux per iPad"; a->have = a->ver = os_have; a->icon = -1; a->api = APP_API; a->news = os_n.news;
    a->brief = "Il sistema: interfaccia, Internet, Wi-Fi, audio."; a->text = os_riav ? "La versione nuova è pronta: vale dopo un riavvio, che dura circa un minuto." : "Si aggiorna da Internet, come le app. I documenti e le impostazioni restano. Se una versione nuova non parte bene, l'iPad torna da solo a quella di prima.";
    if (f[4] && ae_ver(f[0], os_have)) { a->ver = f[0]; a->size = num(f[2]); a->sha = f[3]; a->file = f[4]; if (strcmp(f[1], os_nuc)) a->api = -1; }
}
static const char *os_cosa(const struct ae_app *a) { static char t[80]; snprintf(t, sizeof t, "C'è la versione %s: adesso hai la %s", a->ver, os_have); return t; }
static void os_chiedi(void) { ask(B_STRIAV, "Riavviare adesso?", "Dura circa un minuto.", "Riavvia", 0); strcpy(dlg.l2, "Serve per finire l'aggiornamento di Linux."); }
static void ae_add(void)
{
    struct ae_app *o = ae_e.id[0] ? ae_id(ae_e.id) : 0;
    if (o && o->api != APP_API && ae_e.api == APP_API) *o = ae_e;            // della stessa app si tiene quella per questo sistema
    else if (!o && ae_e.id[0] && strcmp(ae_e.id, "gleam") && ae_e.name && ae_e.ver && ae_n < AE_MAX) AE[ae_n++] = ae_e;
    memset(&ae_e, 0, sizeof ae_e); ae_e.icon = -1;
}
static void ae_key(const char *k, char *v)
{
    if (!*k) ae_add();
    else if (!strcmp(k, "os")) { int i; for (i = 0; i < 5 && v && *v; i++) { os_n.f[i] = v; if ((v = strchr(v, ' '))) *v++ = 0; } if (i < 5) os_n.f[4] = 0; }
    else if (!strcmp(k, "osnovita")) os_n.news = v;
    else if (!strcmp(k, "app")) strlcpy(ae_e.id, v, sizeof ae_e.id);
    else if (!strcmp(k, "nome")) ae_e.name = v; else if (!strcmp(k, "versione")) ae_e.ver = v;
    else if (!strcmp(k, "breve")) ae_e.brief = v; else if (!strcmp(k, "testo")) { char *p = v; ae_e.text = v; while ((p = strstr(p, "\\n"))) p[0] = ' ', p[1] = '\n'; } else if (!strcmp(k, "novita")) ae_e.news = v;
    else if (!strcmp(k, "file")) ae_e.file = v; else if (!strcmp(k, "sha256")) ae_e.sha = v;
    else if (!strcmp(k, "api")) ae_e.api = atoi(v); else if (!strcmp(k, "sistema")) { if (ae_young(v)) ae_e.api = -1; } else if (!strcmp(k, "icona")) ae_e.icon = atoi(v); else if (!strcmp(k, "tinta")) ae_e.hue = atoi(v); else if (!strcmp(k, "peso")) ae_e.size = num(v);
}
static int ae_state(const struct ae_app *a)
{
    int i;
    for (i = 0; i < ae_qn; i++) if (!strcmp(ae_q[i].id, a->id)) return i || !ae_pid ? SV_WAIT : SV_RUN;
    if (ae_ph == 3 && !strcmp(ae_sel, a->id)) return SV_RUN;
    if (is_os(a)) return os_riav ? SV_RIAV : !a->file ? SV_FINE : a->api != APP_API ? SV_PC : !strcmp(os_male, a->ver) ? SV_BAD : SV_UP;
    if (!a->have) return a->file && a->api == APP_API ? SV_GET : SV_NO;
    if (a->file && a->api == APP_API && (ae_ver(a->ver, a->have) || (a->bad && strcmp(MB[a->bad-1].why, "si è chiusa male")))) return SV_UP;
    return a->bad ? SV_BAD : SV_OPEN;
}
static int ae_old(const struct ae_app *a) { return a->bad && MB[a->bad-1].why[0] != 's'; }    // non si apre perche' e' di un altro sistema, o rovinata: la cura e' aggiornarla
static int ae_less(const char *a, const char *b) { while (*a && (*a | 32) == (*b | 32)) a++, b++; return (*a | 32) < (*b | 32); }
static void ae_list(void)                       // quelle della linguetta scelta, per nome
{
    int i, k, s;
    for (ae_vn = ae_inst = ae_new = i = 0; i < ae_n; i++) {
        s = ae_state(AE + i); ae_inst += AE[i].have != 0; ae_new += s == SV_UP || s == SV_PC || (s == SV_BAD && ae_old(AE + i));
        if ((ae_tab == 1 && !AE[i].have) || (ae_tab == 2 && !(AE[i].have && (s == SV_UP || s == SV_WAIT || s == SV_RUN || s == SV_RIAV || s == SV_PC || (is_os(AE + i) && s == SV_BAD) || ae_old(AE + i))))) continue;
        if (!ae_tab && s == SV_FINE) continue;  // fra le app da installare Linux si vede solo se c'e' da fare qualcosa
        for (k = ae_vn++; k > 0 && (is_os(AE + i) || (!is_os(AE + ae_v[k-1]) && ae_less(AE[i].name, AE[ae_v[k-1]].name))); k--) ae_v[k] = ae_v[k-1];
        ae_v[k] = i;
    }
}
#ifdef UI_TEST
static int ae_dump(const char *dir)             // "ipadui icone CARTELLA": le icone delle app, per ../app/negozio.py
{
    static unsigned char o[1 + ICON * ICON]; char p[300]; int i, j, k, n = 0;
    for (i = 0; i < mb_n; i++) { printf("%s: %s\n", MB[i].id, MB[i].why); return 1; }
    for (i = 0; i < ap_n; i++) for (j = 0; j < i; j++) {        // due app non possono avere lo stesso bottone o la stessa schermata
        for (k = 0; k < 8 && AP[i]->scr[k]; k++) if (ap_of(AP[i]->scr[k]) != AP[i]) { printf("%s: la schermata %d e' gia' di %s\n", AP[i]->id, AP[i]->scr[k], ap_of(AP[i]->scr[k])->id); return 1; }
        if (AP[i]->home && AP[i]->home == AP[j]->home) { printf("%s e %s hanno lo stesso bottone\n", AP[i]->id, AP[j]->id); return 1; }
    }
    for (i = 0; i < ap_n; i++) if (mo_id(AP[i]->id)) {                  // la tinta e la maschera del simbolo
        if (!AP[i]->sym) { printf("%s: manca il simbolo\n", AP[i]->id); return 1; }
        o[0] = AP[i]->hue; memcpy(o + 1, AP[i]->sym->px, ICON * ICON); snprintf(p, sizeof p, "%s/%s.icona", dir, AP[i]->id); n += !put_file(p, o, sizeof o); }
    printf("%d icone\n", n); return !n;
}
#endif
static void ae_pict(int i, int x, int y, int l)         // l'icona, grande l, coi colori di adesso: dell'app, se c'e', o col simbolo e la tinta che stanno nell'elenco
{
    static struct icon m; const struct ae_app *s = AE + i; const struct app *a = s->have ? ap_id(s->id) : 0; int k;
    if (is_os(s)) { app_fig(&ic_settings, 0, s->name, 0, x, y, l, 0); return; }
    if (a) { app_fig(a->sym, a->hue, a->name, a->icon, x, y, l, 0); return; }
    if (s->icon >= 0 && s->icon < ae_pxn) for (k = 0; k < ICON * ICON; k++) m.px[k] = ae_px[s->icon * ICON * ICON + k] >> 24;
    app_fig(s->icon >= 0 && s->icon < ae_pxn ? &m : 0, s->hue, s->name, 0, x, y, l, 0);
}
static void ae_scan(void)                       // rilegge l'elenco e quello che c'e' in APPDIR
{
    static char own[AP_MAX][1200]; struct dirent de, *r; struct stat st; DIR *d; char p[128]; int i, k = 0; struct ae_app *a;
    ae_n = 0; memset(&ae_e, 0, sizeof ae_e); ae_e.icon = -1;
    memset(&os_n, 0, sizeof os_n); ae_cat = rdfile(AE_DIR "/catalogo", ae_txt, sizeof ae_txt) > 0;
    if (ae_cat) { ae_lines(ae_txt, ae_key); ae_add(); }
    if (!ae_px && !stat(AE_DIR "/icone", &st) && st.st_size >= ICON * ICON * 4) {
        int fd = open(AE_DIR "/icone", O_RDONLY | O_CLOEXEC); long q = my_syscall6(__NR_mmap2, 0, st.st_size, PROT_READ, MAP_PRIVATE, fd, 0);
        close(fd); if (q > 0 || q < -4095) { ae_px = (unsigned *)q; ae_pxn = st.st_size / (ICON * ICON * 4); }
    }
    if ((d = opendir(APPDIR))) {
        while (!readdir_r(d, &de, &r) && r && k < AP_MAX) {
            if (de.d_name[0] == '.' || !strcmp(de.d_name, "gleam") || strlen(de.d_name) >= sizeof ae_e.id) continue;
            snprintf(p, sizeof p, APPDIR "/%s/app.txt", de.d_name); memset(&ae_e, 0, sizeof ae_e); ae_e.icon = -1;
            if (!rdfile(p, own[k], sizeof own[0])) continue;
            ae_lines(own[k++], ae_key); if (!ae_e.ver || !ae_e.name) continue;
            strlcpy(ae_e.id, de.d_name, sizeof ae_e.id);
            if (!(a = ae_id(ae_e.id))) { if (ae_n == AE_MAX) continue; a = AE + ae_n++; *a = ae_e; a->file = 0; a->icon = -1; }
            a->have = ae_e.ver;
            for (i = 0; i < mb_n; i++) if (!strcmp(MB[i].id, a->id)) a->bad = i + 1;
        }
        closedir(d);
    }
    if (mo_safe) for (i = 0; i < ae_n; i++) if (AE[i].have) AE[i].bad = 0;
    os_voce(); if (ae_sel[0] && !ae_id(ae_sel)) ae_sel[0] = 0;
    ae_list();
}

// ---------------------------------------------------------- scaricare, installare, togliere
static void gs_tick(void); static void gs_morto(int p);         // google.h
static void avv_guarda(void); static int avv_due, avv_pid;            // aggiorna.h
static void ae_show(void) { if (scr == S_STORE) inval_all(); }
static const char *ae_proxy(void) { static char px[64]; strlcpy(px, wifi_on() ? "-" : "http://" PROXY_IP ":3128", sizeof px); return px; }
static int ae_base(char *o, int n)              // dove sta AppStorEight
{ char *e; rdfile(STCONF, o, n); if ((e = strchr(o, '\n'))) *e = 0; if (!strncmp(o, "http", 4)) return 1; strlcpy(ae_err, "Manca l'indirizzo di AppStorEight", sizeof ae_err); return 0; }
static void ae_fetch(void)                      // l'elenco
{
    static char base[200], ser[16]; static char *av[] = {(char *)NSDIR "/nsfb", (char *)"--negozio", 0, (char *)"catalogo", base, (char *)AE_DIR, ser, (char *)AE_ESI, 0};
    if (ae_cpid) return;
    ae_err[0] = 0; if (!ae_base(base, sizeof base)) { ae_show(); return; }
    if (!rdfile(AE_SER, ser, sizeof ser)) strcpy(ser, "0"); else { char *e = strchr(ser, '\n'); if (e) *e = 0; }
    av[2] = (char *)ae_proxy(); unlink(AE_ESI); if (!(ae_cpid = run_bg(av, 0))) strcpy(ae_err, "Non parte");
    ae_show();
}
static void ae_done(void) { int i; for (i = 1; i < ae_qn; i++) ae_q[i-1] = ae_q[i]; if (ae_qn) ae_qn--; ae_ph = ae_pc = 0; unlink(AE_PKG); }
static void ae_close(void) { if (ae_in >= 0) close(ae_in); if (ae_ev >= 0) close(ae_ev); if (ae_out >= 0) close(ae_out); ae_in = ae_ev = ae_out = -1; }
static void ae_next(void)                       // il prossimo della coda
{
    static char base[200], url[330], sz[16]; static char *ev[] = {(char *)"NETSURFRES=" NSDIR "/res", (char *)"HOME=" RUNDIR, (char *)"PATH=/bin", 0};
    static char *av[] = {(char *)NSDIR "/nsfb", (char *)"--negozio", 0, (char *)"prendi", url, sz, 0, (char *)AE_PKG, (char *)AE_ESI, 0};
    if (ae_pid || !ae_qn) return;
    if (!ae_base(base, sizeof base)) { say(ae_err); ae_qn = 0; return; }
    snprintf(url, sizeof url, "%s/%s", base, ae_q[0].file); snprintf(sz, sizeof sz, "%ld", ae_q[0].size);
    av[2] = (char *)ae_proxy(); av[6] = ae_q[0].sha; unlink(AE_ESI); ae_pc = 0; ae_ph = 1;
    if (!(ae_pid = spawn(av, ev, RUNDIR "/negozio.log", &ae_in, &ae_ev))) { say("Non parte"); ae_done(); }
}
static long ae_room(void)                       // quanti byte restano nella memoria interna per le app; -1: non si sa
{ char b[64]; long u, t; if (rdfile(RUNDIR "/app.stato", b, sizeof b) < 4 || !strncmp(b, "errore", 6)) return -1; u = num(skip(b, 1)); t = num(skip(b, 2)); return imax(0, t - u); }
static int ae_get(struct ae_app *a)             // in coda; 0 = non si puo'
{
    long r = ae_room(), n = a->size; int i, s = ae_state(a);
    if ((s != SV_GET && s != SV_UP && !(s == SV_BAD && is_os(a))) || ae_qn == AE_MAX || !a->file || !a->sha) return 0;
    for (i = 0; i < ae_qn; i++) n += ae_q[i].size;
    if (!is_os(a) && r >= 0 && n > r + (a->have ? a->size : 0)) { say("Nella memoria interna non c'è più posto: togli qualche app"); return 0; }
    strlcpy(ae_q[ae_qn].id, a->id, sizeof ae_q[0].id); strlcpy(ae_q[ae_qn].name, a->name, sizeof ae_q[0].name); strlcpy(ae_q[ae_qn].ver, a->ver, sizeof ae_q[0].ver);
    strlcpy(ae_q[ae_qn].file, a->file, sizeof ae_q[0].file); strlcpy(ae_q[ae_qn].sha, a->sha, sizeof ae_q[0].sha); ae_q[ae_qn++].size = a->size;
    ae_next(); ae_list(); ae_show(); return 1;
}
static void ae_all(int up)                      // tutte quelle che mancano, o da aggiornare
{ int i; for (i = 0; i < ae_n; i++) if (ae_state(AE + i) == (up ? SV_UP : SV_GET) && !ae_get(AE + i)) break; }
static void ae_undo(const char *id)             // non serve piu'
{
    int i, k;
    for (i = 0; i < ae_qn; i++) if (!strcmp(ae_q[i].id, id)) {
        if (!i && ae_pid) { if (ae_ph != 1) return; KILL(ae_pid, SIGTERM); ae_pid = 0; ae_close(); ae_done(); ae_next(); }
        else { for (k = i + 1; k < ae_qn; k++) ae_q[k-1] = ae_q[k]; ae_qn--; }
        break;
    }
    ae_list(); ae_show();
}
static void ae_have(const char *id, char *o, int n)     // la versione che c'e' adesso in APPDIR
{ char p[128], b[2048], *e; snprintf(p, sizeof p, APPDIR "/%s/app.txt", id); rdfile(p, b, sizeof b); o[0] = 0; if ((e = strstr(b, "\nversione "))) { strlcpy(o, e + 10, n); if ((e = strchr(o, '\n'))) *e = 0; } }
static void ae_reaped(int pid)
{
    char b[160], v[24], *e; int k; static char m[120];
    gs_morto(pid); if (!pid) return;
    if (pid == avv_pid) { avv_pid = 0; ae_scan(); if (!os_prova && !os_male[0]) avv_due = 3; return; }        // AVV_FATTO: la versione nuova e' confermata
    if (pid == ae_cpid) {
        ae_cpid = 0;
        if (nw_read(AE_ESI, b, sizeof b)) {
            ae_at = wall(); if (ae_px) my_syscall2(__NR_munmap, ae_px, ae_pxn * ICON * ICON * 4); ae_px = 0; ae_pxn = 0;
            if (rdfile(AE_DIR "/catalogo", ae_txt, sizeof ae_txt) && (e = strstr(ae_txt, "\nserie "))) { char s[16]; snprintf(s, sizeof s, "%ld", (long)num(e)); put_file(AE_SER, s, strlen(s)); }
            ae_scan();
            avv_guarda();
            if (ae_want[0]) { for (k = 0; k < ae_n; k++) if (!strcmp(AE[k].name, ae_want)) strlcpy(ae_sel, AE[k].id, sizeof ae_sel); ae_want[0] = 0; }
        } else { strlcpy(ae_err, nw_err, sizeof ae_err); if (ae_n && scr == S_STORE) say(ae_err); }
        ae_show(); return;
    }
    if (pid != ae_pid) return;
    ae_pid = 0;
    if (ae_ph == 1) {
        static char *av[] = {(char *)APPBIN, (char *)"installa", (char *)AE_PKG, 0};
        ae_close();
        if (!nw_read(AE_ESI, b, sizeof b)) { ask(0, "Non installata", 0, 0, 0); two_lines("Non installata", nw_err); ae_done(); }
        else { ae_ph = 2; av[0] = (char *)(strcmp(ae_q[0].id, OS_ID) ? APPBIN : SISBIN); if (!(ae_pid = run_bg(av, &ae_out))) { say("Non parte"); ae_done(); } }
    } else if (ae_ph == 2) {
        k = read(ae_out, b, sizeof b - 1); b[imax(0, k)] = 0; if ((e = strchr(b, '\n'))) *e = 0;
        ae_close(); ae_have(ae_q[0].id, v, sizeof v);
        if (!strcmp(ae_q[0].id, OS_ID)) {
            ae_done(); ae_scan(); if (!os_riav) two_lines("Linux non è stato aggiornato", b[0] ? b : "Qualcosa è andato storto"); else if (scr == S_STORE && !dlg_on && !ae_qn) os_chiedi(); else avv_due = 2;       // AVV_PRONTO
            ae_next(); ae_list(); ae_show(); return;
        }
        if (strcmp(v, ae_q[0].ver)) two_lines("Non installata", b[0] ? b : "Qualcosa è andato storto"); else { snprintf(m, sizeof m, "%s è pronta: è nella Home", ae_q[0].name); say(m); }
        ae_done(); mo_due = 1;
    } else { ae_ph = 0; mo_due = 1; if (!strcmp(ae_sel, OS_ID)) { ae_scan(); if (os_riav) os_chiedi(); } }
    ae_next(); ae_list(); ae_show();
}
static void ae_tick(void)
{
    static char b[64]; static int n; int k, pc = ae_pc; gs_tick();
    while (ae_ev >= 0 && (k = read(ae_ev, b + n, sizeof b - 1 - n)) > 0) {
        char *l = b, *e; n += k; b[n] = 0;
        while ((e = strchr(l, '\n'))) { *e = 0; if (l[0] == 'p') ae_pc = imin(100, num(l)); l = e + 1; }
        n = strlen(l); memmove(b, l, n + 1); if (n == sizeof b - 1) n = 0;
    }
    if (ae_ev < 0) n = 0;
    if (pc != ae_pc) ae_show();
}

static void ae_look(const char *name)           // la scheda dell'app con questo nome
{ int i; for (i = 0; i < ae_n; i++) if (!strcmp(AE[i].name, name)) { strlcpy(ae_sel, AE[i].id, sizeof ae_sel); ae_want[0] = 0; return; } }

// ---------------------------------------------------------- l'account: facoltativo
// L'accesso a Google si fa nella sua pagina, in Chrome (l'app Navigatore, sul PC), e li' resta: qui non passano ne' la password ne' altro. Si sa solo se e' fatto.
#define GG_N 9
#define GG_COLS 3
static int gg_on;                               // si guarda questa pagina; 2: quella delle app dell'iPad (google.h)
#include "google.h"
static int avv_on; static long avv_poi; static void avv_salva(void);       // aggiorna.h
static void ss_row(int id, int x, int y, int w, int h, const char *s, const char *t, const char *sub); static void action(int id);
static const struct { const char *l, *u; } gg_sv[GG_N] = {{SY_mail "   Gmail", "https://mail.google.com/"}, {SY_slideshow "   YouTube", "https://www.youtube.com/"}, {SY_event "   Calendar", "https://calendar.google.com/"},
    {SY_photo_library "   Foto", "https://photos.google.com/"}, {SY_folder_f "   Drive", "https://drive.google.com/"}, {SY_draft "   Documenti", "https://docs.google.com/document/"}, {SY_contacts "   Contatti", "https://contacts.google.com/"},
    {SY_location_on "   Maps", "https://www.google.com/maps"}, {SY_sticky_note_2 "   Keep", "https://keep.google.com/"}};
static const char *gg_what(int n)
{
    return !(n & 1) ? "Per entrare serve l'app Navigatore: porta sull'iPad Chrome, che gira sul PC." : n & 4 ? "Hai fatto l'accesso: qui sotto trovi le tue cose. Resta sul PC, nel Chrome dell'iPad, finché non esci."
        : "È facoltativo: tutto funziona anche senza. Si entra nella pagina di Google, in Chrome sul PC: la password la scrivi lì, e le app dell'iPad non la vedono.";
}
static int gg_y(void) { return TOPH + 84 + imax(56, para_h(&f_txt, W - 232, gg_what(nv_stato()))) + 88; }       // dove cominciano i servizi
static void gg_layout(void)
{
    int n = nv_stato(), y = gg_y() - 72, i, w = (W - 24 - 24 - (GG_COLS - 1) * 12) / GG_COLS;
    add(B_GSPAG, 512, y, 232, 48, gs.ri[0] ? ST_NORM : ST_OUT, SY_apps "  Nelle app dell'iPad");
    if (!(n & 1)) { add(B_ACCNV, 148, y, 220, 48, ST_ACC, "Vedi il Navigatore"); return; }
    if (!(n & 4)) add(B_ACCIN, 148, y, 220, 48, ST_ACC, "Entra con Google"); else { add(B_ACCIN, 148, y, 220, 48, ST_NORM, "Gestisci l'account"); add(B_ACCOUT, 380, y, 120, 48, ST_OUT, "Esci"); }
    for (i = 0; i < GG_N; i++) add(B_ACCSV + i, 24 + i % GG_COLS * (w + 12), gg_y() + 56 + i / GG_COLS * 68, w, 56, ST_NORM, gg_sv[i].l);
}
static void gg_draw(void)
{
    int n = nv_stato(), y = gg_y(); const char *t = "Sono pagine web: si aprono in Internet, col PC collegato.";
    card(12, TOPH + 12, W - 24, y - TOPH - 24); rrect(36, TOPH + 40, 84, 84, 28, C(SECONDARY_BOX), 256); sym(66, TOPH + 70, n & 4 ? SY_check : SY_account_circle, C(ON_SECONDARY_BOX));
    text(&f_title, 148, TOPH + 36, "Account Google", C(ON_SURFACE)); para(&f_txt, 148, TOPH + 72, W - 232, gg_what(n), C(ON_SURFACE_VAR));
    if (!(n & 1)) return;
    card(12, y, W - 24, 56 + (GG_N + GG_COLS - 1) / GG_COLS * 68 + 44); text(&f_lab, 28, y + 18, n & 4 ? "Le tue cose" : "Si usano anche così, ma con l'accesso ci trovi le tue cose", C(ACCENT));
    text(&f_small, 28, y + 56 + (GG_N + GG_COLS - 1) / GG_COLS * 68 + 10, t, C(ON_SURFACE_VAR));
}
static int gg_action(int id)
{
    if (gs_azione(id)) return 1;
    if (id == B_ACCNV) { gg_on = 0; strcpy(ae_want, "Navigatore"); ae_look(ae_want); if (ae_want[0]) { if (!ae_cpid) ae_fetch(); if (ae_n && ae_want[0]) say("La cerco in AppStorEight..."); } inval_all(); return 1; }
    if (id == B_ACCIN) return nv_open(nv_stato() & 4 ? "https://myaccount.google.com/" : "https://accounts.google.com/", 1);
    if (id == B_ACCOUT) { ask(B_ACCOUT, "Uscire dall'account Google?", "Si esce da tutti i servizi, nel Chrome dell'iPad.", "Esci", 0); strcpy(dlg.l2, "Quello che usi sul PC non cambia."); return 1; }
    if (id >= B_ACCSV && id < B_ACCSV + GG_N) return nv_open(gg_sv[id-B_ACCSV].u, 1);
    return 0;
}

// ---------------------------------------------------------- schermata
static void ae_put(int id, int x, int y, int w, int h, int s)   // il bottone di un'app; quello di SV_RUN lo disegna ae_bar
{
    static const char *const lb[] = {"Installa", "In coda", "", "Apri", "Aggiorna", "Riprova", "Non va qui", "Riavvia", "Aggiornato", "Dal PC"};
    add(id, x, y, w, h, s == SV_NO || s == SV_FINE || s == SV_PC ? ST_OFF : s == SV_RUN ? ST_ROW : s == SV_UP || s == SV_RIAV || (id == B_STGO && (s == SV_GET || s == SV_OPEN)) ? ST_ACC : s == SV_OPEN ? ST_OUT : ST_NORM, lb[s]);
}
static void ae_layout(void)
{
    static const char *tn[3]; static char t1[24], t2[32];
    int i, s, x = 12, h = NAVY - 8 - AE_Y, up = 0, no = 0; struct ae_app *a;
    ae_list(); sc_ae.max = 0; if (gg_on == 2) { gs_layout(); return; } if (gg_on) { gg_layout(); return; }
    nav(B_STREF, 292, 130, ae_cpid ? ST_DIS : ST_TXT, SY_refresh " Ricarica"); if (!ae_sel[0]) nav(B_ACC, 866, 150, ST_TXT, SY_account_circle " Account");
    if ((a = ae_id(ae_sel))) {
        s = ae_state(a); ae_put(B_STGO, W - 196, TOPH + 28, 160, 48, s);
        if (is_os(a)) {
            if (s != SV_RUN && s != SV_WAIT && s != SV_RIAV && strcmp(os_have, os_base)) { snprintf(t1, sizeof t1, "Torna alla %s", os_base); add(B_STDEL, W - 196, TOPH + 86, 160, 44, ST_OUT, t1); }
            add(B_AGAUTO, 12, NAVY - 72, W - 24, 60, ST_ROW, 0); return;
        }
        if (a->have && s != SV_RUN && s != SV_WAIT) add(B_STDEL, W - 196, TOPH + 86, 160, 44, ST_OUT, "Togli");
        if (s == SV_UP && !a->bad) nav(B_STOPEN, 430, 130, ST_NORM, "Apri");
        return;
    }
    snprintf(t1, sizeof t1, "Installate (%d)", ae_inst); snprintf(t2, sizeof t2, ae_new ? "Da aggiornare (%d)" : "Da aggiornare", ae_new); tn[0] = "Tutte"; tn[1] = t1; tn[2] = t2;
    for (i = 0; i < 3; i++) { int w = width(&f_lab, tn[i]) + 32; add(B_STTAB + i, x, TOPH + 9, w, 44, i == ae_tab ? ST_CHON : ST_CHIP, tn[i]); x += w + 8; }
    for (i = 0; i < ae_n; i++) { s = ae_state(AE + i); up += s == SV_UP; no += s == SV_GET; }
    if (mo_safe) nav(B_STOPEN, 430, 240, ST_ACC, SY_restart_alt "  Riavvia con le app");
    else if (up > 1) nav(B_STALL, 430, 200, ST_ACC, SY_deployed_code_update "  Aggiorna tutte"); else if (no > 1 && ae_tab != 2) nav(B_STALL, 430, 200, ST_NORM, SY_download "  Installa tutte");
    sc_ae.x = 12; sc_ae.y = AE_Y; sc_ae.w = W - 12; sc_ae.h = h; sc_ae.max = imax(0, (ae_vn + AE_COLS - 1) / AE_COLS * AE_ROW - h); sc_ae.pos = imin(sc_ae.pos, sc_ae.max);
    for (i = 0; i < ae_vn; i++) {
        int y = AE_Y + i / AE_COLS * AE_ROW - sc_ae.pos, y0 = imax(y, AE_Y), y1 = imin(y + AE_ROW, AE_Y + h); x = 12 + i % AE_COLS * (AE_CW + 12);
        if (y1 <= y0) continue;
        if (y + 26 >= AE_Y - 20 && y + 70 <= AE_Y + h + 20) ae_put(B_ROW + 100 + i, x + AE_CW - 134, y + 26, 118, 44, ae_state(AE + ae_v[i]));
        add(B_ROW + i, x, y0, AE_CW, y1 - y0, ST_ROW, 0);
    }
}
static void ae_bar(int x, int y, int w, int h)  // il lavoro in corso, al posto del bottone: toccandolo mentre si scarica si annulla
{
    int s0 = cx0, s1 = cx1, m = x + w * ae_pc / 100, k; char b[16];
    if (ae_ph != 1) { rrect(x, y, w, h, h / 2, C(BOX_HIGHEST), 256); textc(&f_lab, x, y, w, h, ae_ph == 3 ? "Tolgo..." : "Installo...", C(ON_SURFACE_VAR)); return; }
    snprintf(b, sizeof b, "%d%%", ae_pc);
    for (k = 0; k < 2; k++) {                   // la parte fatta e quella che manca, ognuna coi suoi colori
        unsigned c = k ? C(ON_SURFACE) : C(ON_PRIMARY);
        cx0 = imax(s0, k ? m : x); cx1 = imin(s1, k ? x + w : m); if (cx0 >= cx1) continue;
        rrect(x, y, w, h, h / 2, k ? C(TRACK) : C(PRIMARY), 256); textc(&f_lab, x, y, w - 22, h, b, c); sym_at(x + w - 36, y + (h - 20) / 2, 20, SY_close, c);
    }
    cx0 = s0; cx1 = s1;
}
static void ae_two(int x, int y, int w, const char *s)          // al massimo due righe
{
    char l[160]; const char *p = s, *sp = 0; int a = 0;
    while (*p && a <= w) { if (*p == ' ') sp = p; a += find(&f_small, utf8(&p))->adv; }
    if (a <= w || !sp) { text(&f_small, x, y, clip(&f_small, s, w), C(ON_SURFACE_VAR)); return; }
    strlcpy(l, s, imin(sp - s + 1, (int)sizeof l)); text(&f_small, x, y, l, C(ON_SURFACE_VAR)); text(&f_small, x, y + 20, clip(&f_small, sp + 1, w), C(ON_SURFACE_VAR));
}
static void ae_draw(void)
{
    int i, s, x, y, h = NAVY - 8 - AE_Y, sy0 = cy0, sy1 = cy1; struct ae_app *a; char b[160], z[24]; long r = ae_room();
    if (gg_on == 2) { gs_draw(); return; } if (gg_on) { gg_draw(); return; }
    if ((a = ae_id(ae_sel))) {                  // una sola
        int w = imin(W - 72, 760), t; s = ae_state(a);
        ae_pict(a - AE, 36, TOPH + 28, 92);
        text(&f_big, 152, TOPH + 34, clip(&f_big, a->name, W - 364), C(ON_SURFACE)); hsize(z, sizeof z, a->size);
        if (s == SV_RIAV) snprintf(b, sizeof b, "Hai la %s   •   Manca il riavvio", os_have); else if (!a->have) snprintf(b, sizeof b, "Versione %s   •   %s da scaricare", a->ver, z); else if (a->file && is_os(a)) snprintf(b, sizeof b, "Hai la %s   •   Nuova: %s, %s", a->have, a->ver, z); else if (s == SV_UP) snprintf(b, sizeof b, "Hai la %s   •   Nuova: %s, %s", a->have, a->ver, z); else snprintf(b, sizeof b, "Installata   •   Versione %s", a->have);
        text(&f_small, 152, TOPH + 78, clip(&f_small, b, W - 364), C(ON_SURFACE_VAR));
        y = TOPH + 148;
        if (a->bad) y = notice(12, y, W - 24, SY_error, TN_BAD, MB[a->bad-1].why[0] == 's' ? "Si è chiusa male due volte, per questo è ferma. Puoi riprovare, aggiornarla o toglierla." : MB[a->bad-1].why) + 12;
        else if (s == SV_NO) y = notice(12, y, W - 24, SY_warning, TN_WARN, "Serve una versione più nuova di Linux per l'iPad: la trovi in «Da aggiornare», oppure si installa dal PC.") + 12;
        else if (s == SV_PC) y = notice(12, y, W - 24, SY_warning, TN_WARN, "Questa versione cambia anche il kernel: si installa dal PC, col cavo e ./installa.") + 12;
        else if (s == SV_BAD && is_os(a)) y = notice(12, y, W - 24, SY_error, TN_BAD, "Questa versione non è partita bene, e l'iPad è tornato a quella di prima. Puoi riprovare.") + 12;
        t = (a->brief ? para_h(&f_txt, w, a->brief) + 12 : 0) + (a->text ? para_h(&f_txt, w, a->text) + 12 : 0) + (a->news ? para_h(&f_txt, w, a->news) + 44 : 0);
        if (t) {
            card(12, y, W - 24, t + 32); x = y + t + 44; y += 22;
            if (a->brief) y = para(&f_txt, 36, y, w, a->brief, C(ON_SURFACE)) + 12;
            if (a->text) y = para(&f_txt, 36, y, w, a->text, C(ON_SURFACE_VAR)) + 12;
            if (a->news) { text(&f_lab, 36, y + 4, "Novità", C(ACCENT)); para(&f_txt, 36, y + 32, w, a->news, C(ON_SURFACE_VAR)); }
            y = x;
        }
        if (is_os(a)) { card(12, NAVY - 72, W - 24, 60); ss_row(B_AGAUTO, 12, NAVY - 72, W - 24, 60, SY_deployed_code_update, "Cerca da solo gli aggiornamenti", "Linux e app: se c'è qualcosa di nuovo ti avvisa"); lever(W - 84, NAVY - 58, avv_on, 0); }
        else if (a->have) para(&f_small, 36, y, w, "Se la togli, i tuoi documenti restano dove sono.", C(ON_SURFACE_VAR));
        if (s == SV_RUN) ae_bar(W - 196, TOPH + 28, 160, 48);
        return;
    }
    if (r < 0 && ae_inst) strcpy(b, "Restano fino al riavvio"); else if (r >= 0) { hsize(z, sizeof z, r); snprintf(b, sizeof b, "Liberi %s", z); } else b[0] = 0;
    if (!PORT || !ae_new) textr(&f_small, W - 20, TOPH + 21, b, r < 0 ? C(WARN) : C(ON_SURFACE_VAR));
    if (!ae_vn) {
        int m = AE_Y + h / 2 - 110, no = !ae_tab && !ae_cpid;
        empty(m, ae_tab == 2 ? SY_check_circle : ae_tab == 1 ? SY_apps : ae_cpid ? SY_search : ae_err[0] ? SY_wifi_off : SY_apps, ae_tab == 2 ? "Tutto aggiornato" : ae_tab == 1 ? "Nessuna app installata" : ae_cpid ? "Cerco le app..." : ae_err[0] ? "L'elenco non è arrivato" : "Nessuna app",
            no && ae_err[0] ? ae_err : ae_tab == 1 ? "Quelle che puoi installare sono in «Tutte»." : 0);
        if (no) textc(&f_txt, 0, m + 160, W, 28, "Serve Internet: Wi-Fi acceso, oppure il PC collegato.", C(ON_SURFACE_VAR));
        return;
    }
    cy0 = imax(cy0, AE_Y); cy1 = imin(cy1, AE_Y + h);
    for (i = 0; i < ae_vn; i++) {
        a = AE + ae_v[i]; x = 12 + i % AE_COLS * (AE_CW + 12); y = AE_Y + i / AE_COLS * AE_ROW - sc_ae.pos;
        if (y >= cy1 || y + AE_ROW <= cy0 || x >= cx1 || x + AE_CW <= cx0) continue;
        card(x, y + 4, AE_CW, AE_ROW - 8); veil(B_ROW + i, x, y + 4, AE_CW, AE_ROW - 8, 16);
        ae_pict(ae_v[i], x + 10, y + 12, AE_IC); text(&f_lab, x + 94, y + 14, clip(&f_lab, a->name, AE_CW - 240), C(ON_SURFACE));
        if (a->bad) text(&f_small, x + 94, y + 42, MB[a->bad-1].why[0] == 's' ? "Si è chiusa male: è ferma" : "Va aggiornata", C(ERROR)); else ae_two(x + 94, y + 40, AE_CW - 240, ae_state(a) == SV_RIAV ? "Pronto: manca il riavvio" : is_os(a) && a->file ? os_cosa(a) : a->brief ? a->brief : "");
        if (ae_state(a) == SV_RUN) ae_bar(x + AE_CW - 134, y + 26, 118, 44);
    }
    cy0 = sy0; cy1 = sy1; bar(&sc_ae);
}
static void ae_enter(int from)
{
    if (from == S_STORE) return;
    ae_scan(); if (ae_want[0]) { ae_sel[0] = gg_on = 0; ae_look(ae_want); }
    if (!ae_cat || wall() - ae_at > AE_OLD) ae_fetch();
}
static void ae_del(void)
{
    static char id[24]; static char *av[] = {(char *)APPBIN, (char *)"togli", id, 0};
    if (ae_pid) { say("Aspetta che finisca l'installazione"); return; }
    strlcpy(id, ae_sel, sizeof id); av[0] = (char *)(strcmp(id, OS_ID) ? APPBIN : SISBIN); ae_ph = 3; if (!(ae_pid = run_bg(av, 0))) { ae_ph = 0; say("Non parte"); }
    ae_show();
}
static int ap_want(const char *name)            // quello che si chiede lo fa un'app che non c'e'
{ static char t[64]; snprintf(t, sizeof t, "Serve l'app %s", name); strlcpy(ae_want, name, sizeof ae_want); ask(B_STORE, t, "Si installa in pochi secondi.", "Vedi l'app", 0); strcpy(dlg.l2, "La trovi in AppStorEight."); return 0; }
static int ae_confirm(int act)
{
    if (gs_conferma(act)) return 1;
    if (act == B_STRIAV) action(B_PBOOT); else if (act == B_STDEL) ae_del(); else if (act == B_STALL) ae_all(0); else if (act == B_STORE) { gg_on = 0; go(S_STORE); } else if (act == B_ACCOUT) nv_open("https://accounts.google.com/Logout", 1); else return 0;
    return 1;
}
static int ae_action(int id)
{
    static char t[80], u[80]; struct ae_app *a; struct app *p; int i = id - B_ROW, k; long n = 0;
    if (id == B_STORE) { ae_want[0] = ae_sel[0] = 0; gg_on = 0; go(S_STORE); return 1; }
    if (id == B_ACC) { gg_on = 1; go(S_STORE); inval_all(); return 1; }        // anche da Cerca
    if (id == B_AGAPRI) { ae_want[0] = 0; gg_on = 0; strcpy(ae_sel, OS_ID); go(S_STORE); inval_all(); return 1; }     // da Sistema e da Cerca
    if (scr != S_STORE) return 0;
    if (id == B_AGAUTO) { avv_on = !avv_on; avv_salva(); if (avv_on) avv_poi = t_ms; inval_all(); return 1; }
    if (gg_action(id)) return 1;
    if (id == B_STREF) { ae_fetch(); return 1; }
    if (id >= B_STTAB && id < B_STTAB + 3) { ae_tab = id - B_STTAB; sc_ae.pos = sc_ae.v = 0; inval_all(); return 1; }
    if (id == B_STALL) {
        for (k = i = 0; i < ae_n; i++) k += ae_state(AE + i) == SV_UP;
        if (k > 1) { ae_all(1); return 1; }
        for (k = i = 0; i < ae_n; i++) if (ae_state(AE + i) == SV_GET) { k++; n += AE[i].size; }
        hsize(u, sizeof u, n); snprintf(t, sizeof t, "Installare %d app?", k); ask(B_STALL, t, "Si possono togliere quando vuoi.", "Installa", 0); snprintf(dlg.l2, sizeof dlg.l2, "Da scaricare: %s", u); return 1;
    }
    if (id == B_STOPEN && mo_safe) { unlink(GU_FILE); n_save(); ap_save(); ap_stop(); exit(0); }
    if (i >= 0 && i < ae_vn) { strlcpy(ae_sel, AE[ae_v[i]].id, sizeof ae_sel); inval_all(); return 1; }
    a = id == B_STGO || id == B_STDEL || id == B_STOPEN ? ae_id(ae_sel) : i >= 100 && i < 100 + ae_vn ? AE + ae_v[i-100] : 0;
    if (!a) return 0;
    if (id == B_STDEL && is_os(a)) { snprintf(t, sizeof t, "Tornare a Linux %s?", os_base); ask(B_STDEL, t, "Vale dopo un riavvio. Potrai aggiornare di nuovo.", "Torna indietro", 1); strcpy(dlg.l2, "È la versione messa dal PC."); return 1; }
    if (id == B_STDEL) { snprintf(t, sizeof t, "Togliere %s?", a->name); ask(B_STDEL, t, "Si può rimettere quando vuoi.", "Togli", 1); strcpy(dlg.l2, "I tuoi documenti restano."); return 1; }
    k = id == B_STOPEN ? SV_OPEN : ae_state(a);
    if (k == SV_RIAV) os_chiedi(); else if (k == SV_FINE || k == SV_PC) ;
    else if (k == SV_GET || k == SV_UP || (k == SV_BAD && is_os(a))) ae_get(a);
    else if (k == SV_WAIT || k == SV_RUN) ae_undo(a->id);
    else if (k == SV_BAD && ae_old(a) && !ae_cat) { ae_fetch(); say("Cerco l'aggiornamento..."); }
    else if (k == SV_BAD) { gu_forget(a->id); mo_due = 1; say("Riprovo..."); }
    else if (k == SV_OPEN) { if ((p = ap_id(a->id)) && p->home) action(p->home); else say(mo_safe ? "Prima tocca «Riavvia con le app»" : "Non è ancora pronta"); }
    return 1;
}
static int ae_back(void) { if (!ae_sel[0] && !gg_on) return 0; if (gg_on) gg_on--; else ae_sel[0] = 0; inval_all(); return 1; }
static int ae_reopen(int s) { go(s); return 1; }
static const char *ae_title(char *b, int n) { struct ae_app *a = ae_id(ae_sel); (void)b; (void)n; return gg_on == 2 ? "Account nelle app" : gg_on ? "Account" : a ? a->name : 0; }
static struct scroll *ae_scroller(void) { return ae_sel[0] || gg_on ? 0 : &sc_ae; }
static int ae_busy(void) { return ae_pid || ae_cpid; }          // lo schermo resta acceso finche' ha finito
static void ae_stop(void) { gs_ferma(); if (ae_pid) KILL(ae_pid, SIGTERM); if (ae_cpid) KILL(ae_cpid, SIGTERM); ae_close(); }
static void ae_find(int load)                   // Cerca: anche quelle che si potrebbero installare
{
    int i;
    if (load) { if (!ae_n) ae_scan(); return; }
    for (i = 0; i < ae_n; i++) if (!AE[i].have && (fd_all(AE[i].name) || (AE[i].brief && fd_all(AE[i].brief)))) fd_add("Da installare", i, AE[i].name, AE[i].brief ? AE[i].brief : "");
}
static int ae_found(int i) { if (i < 0 || i >= ae_n) return 0; strlcpy(ae_want, AE[i].name, sizeof ae_want); go(S_STORE); return 1; }
static void ae_icon8(int x, int y, int s, unsigned c, unsigned bg) { (void)c; textc(s > 80 ? &f_title : &f_lab, x, y + s * 7 / 92, s, s, "8", bg); }        // sulla borsa
static struct app st_app;
#include "aggiorna.h"
static const struct ap_word ae_words[] = {{B_STORE, "AppStorEight", "app store negozio installare aggiornare togliere scaricare"}, {B_AGAPRI, "Aggiornamenti", "aggiornamento aggiornare sistema linux versione novita software"}, {B_ACC, "Account Google", "account google accesso login entrare collegare gmail drive calendar keep"}, {0}};
static struct app st_app = {.api = APP_API, .size = sizeof(struct app), .id = "appstoreight", .name = "AppStorEight", .home = B_STORE, .ord = 900, .scr = {S_STORE}, .words = ae_words, .ev = {&ae_ev, &gs_ev}, .find_ord = 28,
    .sym = &ic_shopping_bag, .hue = 0, .icon = ae_icon8, .stop = ae_stop, .reopen = ae_reopen, .enter = ae_enter, .layout = ae_layout, .draw = ae_draw, .title = ae_title, .action = ae_action, .confirm = ae_confirm, .back = ae_back, .scroller = ae_scroller,
    .tick = ae_tick, .second = avv_second, .line = avv_line, .sleep = gs_dorme, .reaped = ae_reaped, .busy = ae_busy, .find = ae_find, .found = ae_found};
