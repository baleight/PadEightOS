// google.h - l'account Google nelle app dell'iPad: facoltativo. Il permesso si da' nella pagina di Google, in Chrome (l'app Navigatore, col PC), partendo da
// AppStorEight, Account; quello che ne esce sta in GS_DIR, che non e' fra i Documenti (lo salva bin/memo) e legge solo il sistema. Lo usa "nsfb --google"
// (../browser/google.h), in una gabbia tutta sua. Le app non lo vedono: guardano questi file, e se non ci sono fanno come hanno sempre fatto.
//   GS_DIR/agenda.txt, contatti.vcf, iscrizioni.txt    quello che e' arrivato, com'e' scritto in ../browser/google.h
//   GS_DIR/chi        "indirizzo TAB cose": con chi si e' collegati, e per quali cose (posta,agenda,contatti,youtube)
//   GS_VUOLE          lo crea la Posta quando le serve un gettone, da un'ora e buono solo per la posta. La risposta e' in GS_GETT: "OK FINO GETTONE" (fino a quando
//                     vale: ms come t_ms) o "ERR motivo"; GS_VUOLE sparisce quando c'e'
//   GS_NUOVO          lo scrive il Navigatore quando il permesso e' stato dato: "cliente segreto gettone cose indirizzo"
#define GS_DIR RUNDIR "/google"
#define GS_CONF GS_DIR "/permesso"
#define GS_VUOLE RUNDIR "/google.vuole"
#define GS_GETT RUNDIR "/google.gettone"
#define GS_NUOVO RUNDIR "/google.nuovo"
#define GS_LAV "/gapi"                          // la cartella del programma, dentro la sua gabbia
#define GS_N 4
#ifdef UI_TEST
#define GS_PRIMA 1500                           // ms: dall'accensione al primo giro
#define GS_RIPROVA 4000                         // dopo un errore
#define GS_FERMO 2500                           // il programma si chiude, se non serve piu'
#else
#define GS_PRIMA 40000
#define GS_RIPROVA 600000
#define GS_FERMO 20000
#endif
enum { GS_POSTA, GS_AGENDA, GS_CONT, GS_YT };
static const struct { const char *nome, *id, *sim, *che, *una, *tante, *file; char lett; int ogni; } gs_c[GS_N] = {         // ogni: minuti fra un giro e l'altro
    {"Posta", "posta", SY_mail, "Le email di Gmail, senza una password a parte", 0, 0, 0, 'T', 0},
    {"Agenda", "agenda", SY_event, "Gli impegni di Google Calendar, accanto ai tuoi", "un impegno", "impegni", "agenda.txt", 'A', 30},
    {"Contatti", "contatti", SY_contacts, "I contatti di Google, anche in Agenda", "un contatto", "contatti", "contatti.vcf", 'C', 360},
    {"YouTube", "youtube", SY_slideshow, "Le tue iscrizioni, aggiunte a quelle dell'iPad", "un'iscrizione", "iscrizioni", "iscrizioni.txt", 'Y', 1440}};
static struct { char cl[204], se[204], ri[1004], chi[200]; int avuti, cose; } gs;      // il permesso: per che cosa Google l'ha dato (avuti), e quello che si usa (cose), un bit l'uno. Niente ri = non collegato
static int gs_pid, gs_in = -1, gs_ev = -1, gs_wifi, gs_via, gs_st[GS_N], gs_num[GS_N], gs_vuole = 7;   // gs_via: il permesso non vale piu'; gs_st: 1 = chiesto; gs_vuole: quello scelto per il prossimo collegamento, senza YouTube finche' non lo si accende (gs_rischio)
static long gs_uso, gs_poi[GS_N], gs_giro[GS_N], gs_ora[GS_N], gs_fino, gs_addio; static char gs_err[GS_N][100], gs_tok[2100];        // gs_poi: quando si richiede, gs_giro: l'ultima volta che lo si e' fatto; gs_ora: a che ora e' andata bene; gs_addio: si aspetta che Google tolga il permesso, al piu' fino a
static void gs_mostra(void);

static int gs_parola(const char **s, char *o, int n)            // la prossima parola, di soli caratteri visibili: quant'e' lunga, 0 = manca o e' troppo lunga
{
    const char *p = *s; int k = 0; while (*p == ' ') p++;
    while (*p > ' ' && *p < 127 && k < n - 1) o[k++] = *p++;
    o[k] = 0; if (*p && *p != ' ' && *p != '\n') { o[0] = 0; k = 0; } *s = p; return k;
}
static int gs_bit(const char *s)                // "posta,agenda" -> i bit
{ int i, v = 0; for (i = 0; i < GS_N; i++) { const char *p = strstr(s, gs_c[i].id); int l = strlen(gs_c[i].id); if (p && (p == s || p[-1] == ',') && (!p[l] || p[l] == ',' || p[l] == '\n')) v |= 1 << i; } return v; }
static void gs_nomi(int v, char *o)             // e viceversa; o: almeno 40
{ int i, n = 0; for (o[0] = 0, i = 0; i < GS_N; i++) if (v >> i & 1) n += snprintf(o + n, 12, "%s%s", n ? "," : "", gs_c[i].id); }
static int gs_scrivi(const char *p, const char *d, int n)       // solo per noi, e intero o niente
{
    char t[120]; int f, r; snprintf(t, sizeof t, "%s~", p); unlink(t);
    if ((f = open(t, O_WRONLY | O_CREAT | O_EXCL | O_CLOEXEC, 0600)) < 0) return -1;
    r = write(f, d, n); close(f); if (r != n || my_syscall2(__NR_rename, t, p) < 0) { unlink(t); return -1; } return 0;
}
static void gs_salva(void)
{
    static char b[1800]; char a[40], c[40]; int n; mkdir(GS_DIR, 0700); gs_nomi(gs.avuti, a); gs_nomi(gs.cose, c);
    n = snprintf(b, sizeof b, "%s %s %s %s %s %s\n", gs.cl, gs.se, gs.ri, a[0] ? a : "-", c[0] ? c : "-", gs.chi[0] ? gs.chi : "-"); if (gs_scrivi(GS_CONF, b, n)) say("Salvataggio non riuscito");
    n = snprintf(b, sizeof b, "%s\t%s\n", gs.chi, c); gs_scrivi(GS_DIR "/chi", b, n);
}
static void gs_conta(int i)                     // quante cose ci sono nel file: una per riga, o per scheda
{
    static char b[8192]; char p[80]; int f, r, k, n = 0, riga = 1; gs_num[i] = 0; if (!gs_c[i].file) return;
    snprintf(p, sizeof p, GS_DIR "/%s", gs_c[i].file); if ((f = open(p, O_RDONLY | O_CLOEXEC)) < 0) return;
    while ((r = read(f, b, sizeof b)) > 0) for (k = 0; k < r; k++) { if (riga && (i != GS_CONT || b[k] == 'B')) n++; riga = b[k] == '\n'; }
    close(f); if (i == GS_CONT) { n = 0; if ((f = open(p, O_RDONLY | O_CLOEXEC)) >= 0) { int m = 0; while ((r = read(f, b, sizeof b)) > 0) for (k = 0; k < r; k++) { m = b[k] == "BEGIN:VCARD\n"[m] ? m + 1 : b[k] == 'B'; if (m == 12) { n++; m = 0; } } close(f); } }
    gs_num[i] = n;
}
static void gs_carica(void)                     // all'accensione, al primo giro
{
    static char b[1800]; const char *s = b; char a[40], c[40]; int i; memset(&gs, 0, sizeof gs);
    if (rdfile(GS_CONF, b, sizeof b) < 20) return;
    if (!gs_parola(&s, gs.cl, sizeof gs.cl) || !gs_parola(&s, gs.se, sizeof gs.se) || !gs_parola(&s, gs.ri, sizeof gs.ri) || !gs_parola(&s, a, sizeof a) || !gs_parola(&s, c, sizeof c)) { memset(&gs, 0, sizeof gs); return; }
    gs_parola(&s, gs.chi, sizeof gs.chi); if (!strcmp(gs.chi, "-")) gs.chi[0] = 0; gs.avuti = gs_bit(a); gs.cose = gs_bit(c) & gs.avuti;
    for (i = 0; i < GS_N; i++) { gs_poi[i] = t_ms + GS_PRIMA; gs_giro[i] = t_ms - 86400000; gs_conta(i); }
}

// ---------------------------------------------------------- il programma: acceso quando serve, e poco piu'
static void gs_chiudi(void) { if (gs_in >= 0) close(gs_in); if (gs_ev >= 0) close(gs_ev); gs_in = gs_ev = -1; }
static void gs_ferma(void) { int i; if (gs_pid) KILL(gs_pid, SIGTERM); gs_pid = 0; gs_chiudi(); for (i = 0; i < GS_N; i++) gs_st[i] = 0; }
static int gs_rete(void) { return wifi_on() || usb_up; }
static void gs_di(const char *s) { if (gs_in >= 0) write(gs_in, s, strlen(s)); gs_uso = t_ms; }
static int gs_parti(void)
{
    static char px[64], r[1700]; static char *av[] = {(char *)NSDIR "/nsfb", (char *)"--google", px, (char *)RUNDIR GS_LAV, 0}, *ev[] = {(char *)"PATH=/bin", (char *)"HOME=" RUNDIR, (char *)"GABBIA=google", 0};
    if (gs_pid && gs_wifi != wifi_on()) gs_ferma();             // si e' cambiata strada
    if (gs_pid) return 1;
    if (!gs.ri[0] || !exists(av[0])) return 0;
    gs_wifi = wifi_on(); strlcpy(px, gs_wifi ? "-" : "http://" PROXY_IP ":3128", sizeof px); gb_file(GB_GOOGLE, WTMP GS_LAV, 1);
    if (!(gs_pid = spawn(av, ev, RUNDIR "/google.log", &gs_in, &gs_ev))) return 0;
    snprintf(r, sizeof r, "I %s %s %s\n", gs.cl, gs.se, gs.ri); gs_di(r); memset(r, 0, sizeof r); return 1;
}
static void gs_chiedi(int i)
{
    char c[80]; long d = today(); int y, m, g, y2, m2, g2;
    if (gs_st[i] || gs_via || gs_addio || !(gs.cose >> i & 1)) return;
    gs_poi[i] = t_ms + GS_RIPROVA; gs_giro[i] = t_ms; if (!gs_parti()) return;
    if (i == GS_AGENDA) { d_civil(d - 40, &y, &m, &g); d_civil(d + 400, &y2, &m2, &g2); snprintf(c, sizeof c, "A %d-%d%d-%d%d %d-%d%d-%d%d Europe/Rome %d\n", y, m / 10, m % 10, g / 10, g % 10, y2, m2 / 10, m2 % 10, g2 / 10, g2 % 10, gs.cose >> GS_CONT & 1 && ap_id("contatti")); }   // i compleanni li da' Contatti
    else { c[0] = gs_c[i].lett; c[1] = '\n'; c[2] = 0; }
    gs_di(c); gs_st[i] = 1; gs_mostra();
}
static int gs_apri(const char *p)               // da leggere, solo se e' un file vero
{
    struct statx x; int f = open(p, O_RDONLY | O_CLOEXEC | O_NOFOLLOW | O_NONBLOCK);
    if (f >= 0 && (my_syscall5(__NR_statx, f, "", 0x1000, STATX_TYPE, &x) < 0 || !S_ISREG(x.stx_mode))) { close(f); f = -1; }      // AT_EMPTY_PATH: quello aperto, non quello che nel frattempo potrebbe averne preso il posto
    return f;
}
static int gs_prendi(const char *nome)          // una copia di un file che ha scritto lui: solo se e' cambiato, senno' si riscriverebbe la memoria interna per niente. 0 = fatto
{
    static char a[16384], b[16384]; char p[80], q[80], t[84]; int f, g, o, n, m, tot = 0, r = -1;
    snprintf(p, sizeof p, WTMP GS_LAV "/%s", nome); snprintf(q, sizeof q, GS_DIR "/%s", nome); snprintf(t, sizeof t, "%s~", q);
    if ((f = gs_apri(p)) < 0) return -1;
    if ((g = gs_apri(q)) >= 0) {
        do { n = read(f, a, sizeof a); m = read(g, b, sizeof b); } while (n == m && n > 0 && !memcmp(a, b, n));
        close(g); if (!n && !m) { close(f); return 0; }
        lseek(f, 0, SEEK_SET);
    }
    unlink(t); mkdir(GS_DIR, 0700);
    if ((o = open(t, O_WRONLY | O_CREAT | O_EXCL | O_CLOEXEC, 0600)) >= 0) {
        while ((n = read(f, a, sizeof a)) > 0 && (tot += n) <= 1500000 && write(o, a, n) == n) ;
        close(o); if (!n && my_syscall2(__NR_rename, t, q) >= 0) r = 0; else unlink(t);
    }
    close(f); return r;
}
static void gs_lavoro(int v)                    // via la copia che il programma lascia nella sua cartella: l'ha gia' avuta chi doveva, o non serve piu'
{ int i; char p[90]; for (i = 0; i < GS_N; i++) if (v >> i & 1 && gs_c[i].file) { snprintf(p, sizeof p, WTMP GS_LAV "/%s", gs_c[i].file); unlink(p); strcpy(p + strlen(p), "~"); unlink(p); } }
static void gs_risposta(const char *s)          // alla Posta: il gettone, o perche' non c'e'
{ gs_scrivi(GS_GETT, s, strlen(s)); unlink(GS_VUOLE); }
static void gs_dagettone(void) { static char b[2200]; snprintf(b, sizeof b, "OK %ld %s\n", gs_fino, gs_tok); gs_risposta(b); memset(b, 0, sizeof b); }
static void gs_perposta(void)
{
    char b[8];
    if (gs_st[GS_POSTA]) return;
    if (!gs.ri[0] || !(gs.cose >> GS_POSTA & 1)) gs_risposta("ERR L'account Google non è più collegato\n");
    else if (gs_via) gs_risposta("ERR Google non accetta più il permesso: collega di nuovo l'account, in AppStorEight\n");
    else if (gs_tok[0] && t_ms < gs_fino && (!rdfile(GS_VUOLE, b, sizeof b) || b[0] != '1')) gs_dagettone();        // 1: quello che c'e' e' stato rifiutato
    else if (!gs_rete()) gs_risposta("ERR Non c'è Internet\n");
    else { gs_chiedi(GS_POSTA); if (!gs_st[GS_POSTA]) gs_risposta("ERR Non riesco a chiedere il permesso a Google\n"); }
}

// ---------------------------------------------------------- collegare e scollegare
static void gs_pulisci(int v)                   // via quello che era arrivato per queste cose
{ int i; char p[80]; gs_lavoro(v); for (i = 0; i < GS_N; i++) if (v >> i & 1) { if (gs_c[i].file) { snprintf(p, sizeof p, GS_DIR "/%s", gs_c[i].file); unlink(p); } gs_num[i] = 0; gs_ora[i] = 0; gs_err[i][0] = 0; } if (v >> GS_POSTA & 1) { memset(gs_tok, 0, sizeof gs_tok); unlink(GS_GETT); } }
static void gs_nuovo(void)                      // il permesso appena dato
{
    static char b[1800]; const char *s = b; char a[40], prima[200]; int i, n = rdfile(GS_NUOVO, b, sizeof b), v;
    unlink(GS_NUOVO); strlcpy(prima, gs.chi, sizeof prima); if (n < 20) return;
    gs_ferma(); v = gs.cose; memset(&gs, 0, sizeof gs); gs_via = 0; gs_addio = 0;
    if (!gs_parola(&s, gs.cl, sizeof gs.cl) || !gs_parola(&s, gs.se, sizeof gs.se) || !gs_parola(&s, gs.ri, sizeof gs.ri) || !gs_parola(&s, a, sizeof a) || !gs_bit(a)) { memset(&gs, 0, sizeof gs); gs_pulisci(15); two_lines("Non collegato", "Il PC ha mandato qualcosa che non capisco: aggiorna il programma del Navigatore."); return; }
    gs_parola(&s, gs.chi, sizeof gs.chi); memset(b, 0, sizeof b); gs.avuti = gs.cose = gs_bit(a);
    gs_pulisci(strcmp(prima, gs.chi) ? 15 : v & ~gs.cose); gs_salva(); for (i = 0; i < GS_N; i++) { gs_poi[i] = t_ms; gs_err[i][0] = 0; }
    ae_sel[0] = 0; gg_on = 2; if (scr != S_STORE) go(S_STORE); inval_all(); say("Account collegato");
}
static void gs_scollega(void)                   // via tutto subito; a Google lo si dice, se risponde
{
    int vale = !gs_via; if (!gs.ri[0]) return;
    gs_ferma(); if (vale) gs_addio = t_ms; if (vale && gs_rete() && gs_parti()) { gs_di("R\n"); gs_addio = t_ms + 40000; }
    gs_pulisci(15); unlink(GS_CONF); unlink(GS_DIR "/chi"); my_syscall1(__NR_rmdir, GS_DIR); memset(&gs, 0, sizeof gs); gs_via = 0; if (!vale) say("Account scollegato"); gs_mostra();
}
static void gs_salutato(int bene)
{
    gs_addio = 0; gs_ferma(); gs_lavoro(15); gs_mostra();
    if (bene) say("Account scollegato"); else two_lines("Scollegato dall'iPad", "Google però non ha risposto. Per togliere il permesso anche lì: myaccount.google.com, App e servizi di terze parti.");
}
#ifdef UI_TEST
#define GS_PONV NSDIR "/posta.nv"               // sul PC i programmi delle app stanno tutti insieme, e "nv" ce l'ha anche il Navigatore
#else
#define GS_PONV PROG("posta", "nv")
#endif
static int gs_da(void) { return exists(GS_PONV); }          // da quale riga: la Posta 2 e' un programma del PC, e all'account ci pensa li'
static int gs_collega(int v)                    // la pagina di Google si apre in Chrome, e il permesso torna in GS_NUOVO
{
    char u[60] = "google:"; if (gs_da()) v &= ~1; gs_nomi(v, u + 7);
    if (!(nv_stato() & 1)) return ap_want("Navigatore");
    if (!nv_open(u, 1)) { gg_on = 0; strcpy(ae_want, "Navigatore"); ae_look(ae_want); inval_all(); say("Prima aggiorna il Navigatore"); }
    return 1;
}

// ---------------------------------------------------------- quando
static void gs_evento(char *l)
{
    char *s = l[1] ? l + 2 : l + 1; int i;
    if (l[0] == 'r') { if (gs_addio) gs_salutato(1); return; }
    if (l[0] == 'x') {
        if (gs_addio) { gs_salutato(1); return; }                 // non valeva gia' piu'
        gs_ferma(); gs_via = 1; if (exists(GS_VUOLE)) gs_perposta(); say("L'account Google va collegato di nuovo"); gs_mostra(); return;
    }
    if (l[0] == 't') {
        long d = num(s); const char *p = skip(s, 1); gs_st[GS_POSTA] = 0; gs_err[GS_POSTA][0] = 0;
        if (d < 1 || strlen(p) >= sizeof gs_tok) return;
        strcpy(gs_tok, p); gs_fino = t_ms + imax(d - 120, d / 2) * 1000; gs_ora[GS_POSTA] = wall(); if (exists(GS_VUOLE)) gs_dagettone(); gs_mostra(); return;
    }
    for (i = 0; i < GS_N; i++) if (l[0] == 'e' ? s[0] == gs_c[i].lett : gs_c[i].file && l[0] == (gs_c[i].lett | 32)) break;
    if (l[0] == 'e' && s[0] == 'R') { if (gs_addio) gs_salutato(0); return; }
    if (i == GS_N) return;
    if (!gs_st[i]) { gs_lavoro(1 << i); return; }               // non era piu' chiesto
    gs_st[i] = 0;
    if (l[0] == 'e') { strlcpy(gs_err[i], s[1] ? s + 2 : "Non riuscito", sizeof gs_err[0]); if (i == GS_POSTA && exists(GS_VUOLE)) { char b[130]; snprintf(b, sizeof b, "ERR %s\n", gs_err[i]); gs_risposta(b); } }
    else if (gs.cose >> i & 1) {
        if (gs_prendi(gs_c[i].file)) strcpy(gs_err[i], "Memoria piena"); else { gs_err[i][0] = 0; gs_num[i] = imax(0, atoi(s)); gs_ora[i] = wall(); gs_poi[i] = t_ms + gs_c[i].ogni * 60000L; }
    }
    gs_lavoro(1 << i); gs_mostra();
}
static void gs_tick(void)
{
    static char b[2400]; static int n, letto; static long vt; int k; char *l, *e;
    if (!letto) { letto = 1; gs_carica(); }
    if (gs_ev < 0) n = 0;
    while (gs_ev >= 0 && (k = read(gs_ev, b + n, sizeof b - 1 - n)) > 0) {
        n += k; b[n] = 0; gs_uso = t_ms;
        for (l = b; gs_ev >= 0 && (e = strchr(l, '\n')); l = e + 1) { *e = 0; gs_evento(l); }
        if (gs_ev < 0) { n = 0; break; }
        n -= l - b; memmove(b, l, n); if (n == (int)sizeof b - 1) n = 0;
    }
    if (t_ms - vt < 200) return;
    vt = t_ms; if (exists(GS_NUOVO)) gs_nuovo(); if (exists(GS_VUOLE)) gs_perposta();
}
static void gs_secondo(void)
{
    int i, attesa = 0; for (i = 0; i < GS_N; i++) attesa |= gs_st[i];
    if (gs_addio && t_ms > gs_addio) { gs_salutato(0); return; }
    if (gs_pid && !gs_addio && t_ms - gs_uso > (attesa ? 150000 : GS_FERMO)) gs_ferma();
    if (!gs.ri[0] || gs_via || gs_addio || !gs_rete()) return;
    for (i = GS_AGENDA; i < GS_N; i++) {        // chi la sta guardando la vuole fresca
        int guarda = (i == GS_AGENDA && scr == S_AGENDA) || (i == GS_CONT && scr == S_CONT);
        if (gs.cose >> i & 1 && (t_ms >= gs_poi[i] || (guarda && t_ms - gs_giro[i] > 300000))) gs_chiedi(i);
    }
}
static void gs_morto(int p)
{
    int i; if (!p || p != gs_pid) return;
    gs_pid = 0; gs_tick(); gs_chiudi(); for (i = 0; i < GS_N; i++) if (gs_st[i]) { gs_st[i] = 0; strcpy(gs_err[i], "Il collegamento con Google si è interrotto"); if (i == GS_POSTA) gs_risposta("ERR Il collegamento con Google si è interrotto\n"); }
    if (gs_addio) gs_salutato(0);
    gs_mostra();
}
static void gs_dorme(int on) { int i; if (on == 1) { gs_ferma(); return; } if (!on) for (i = GS_AGENDA; i < GS_N; i++) if (gs_poi[i] < t_ms + 8000) gs_poi[i] = t_ms + 8000; }       // al risveglio il Wi-Fi ci mette un po'

// ---------------------------------------------------------- la pagina, in AppStorEight, Account
enum { B_GSPAG = B_ROW + 300, B_GSGO, B_GSORA, B_GSVIA, B_GSALTRO, B_GSCO, B_GSYT = B_GSCO + GS_N, GS_RH = 76 };
static void gs_mostra(void) { if (scr == S_STORE && gg_on == 2) inval_all(); }
// YouTube no, se non lo si vuole apposta: le sue API non si possono usare insieme a quelle non documentate, che sono quelle con cui l'app YouTube cerca e guarda i
// video, e chi lo fa rischia il progetto e l'account ("termination of the Google account": developers.google.com/youtube/terms/developer-policies-guide).
// Le stesse iscrizioni si portano nell'app col file di Google Takeout, senza rischi.
#define GS_RISCHIO "YouTube: Google non vuole che le sue API si usino insieme a programmi non ufficiali, come questa app. Può togliere il progetto e, nel caso peggiore, chiudere l'account. Senza rischi: il file iscrizioni.csv di Google Takeout, messo nei Documenti."
static void gs_rischio(int act) { ask(act, "YouTube: c'è un rischio", "nel caso peggiore, il tuo account.", "Lo voglio lo stesso", 1); strcpy(dlg.l2, "Google vieta questo uso: può chiudere il progetto e,"); }
static int gs_c_e(int i) { return ap_id(gs_c[i].id) != 0; }     // l'app e' installata
static const char *gs_che(void)
{
    static char b[330];
    if (!gs.ri[0]) return gs_addio ? "Tolgo il permesso..." : gs_da() ? "È facoltativo. Scegli quali app possono usare il tuo account: poi si apre la pagina di Google, in Internet, e lì confermi. Le app possono solo leggere." : "È facoltativo. Scegli quali app possono usare il tuo account: poi si apre la pagina di Google, in Internet, e lì confermi. Le app possono solo leggere; la Posta anche spedire e cancellare.";
    if (gs_via) return "Google non accetta più il permesso: forse l'hai tolto, o è scaduto. Collega di nuovo l'account: quello che era già arrivato resta.";
    snprintf(b, sizeof b, "Collegato%s%s. Il permesso sta solo sull'iPad, e si aggiorna da solo quando c'è Internet: il PC non serve più.", gs.chi[0] ? " a " : "", gs.chi); return b;
}
static int gs_y(void) { return TOPH + 84 + imax(56, para_h(&f_txt, W - 232, gs_che())) + 88; }
static void gs_layout(void)
{
    int y = gs_y() - 72, i, k = 0; for (i = 1; i < GS_N; i++) k |= gs_st[i];
    if (!gs.ri[0] || gs_via) add(B_GSGO, 148, y, 220, 48, gs_addio || (!(gs_vuole >> gs_da()) && !gs.ri[0]) ? ST_OFF : ST_ACC, gs_via ? "Collega di nuovo" : "Collega");
    else add(B_GSORA, 148, y, 220, 48, k || gs.cose < 2 ? ST_OFF : ST_NORM, k ? "Aggiorno..." : SY_refresh "  Aggiorna adesso");
    if (gs.ri[0]) add(B_GSVIA, 380, y, 140, 48, ST_OUT, "Scollega");
    for (i = gs_da(); i < GS_N; i++) add(B_GSCO + i, 20, gs_y() + 8 + (i - gs_da()) * GS_RH, W - 40, GS_RH, ST_ROW, 0);
}
static int gs_si(int i) { return i < gs_da() ? 0 : (gs.ri[0] ? gs.cose : gs_c_e(i) ? gs_vuole : 0) >> i & 1; }
static void gs_draw(void)
{
    int y = gs_y(), da = gs_da(), i, on = gs.ri[0] && !gs_via; char b[120], h[8];
    card(12, TOPH + 12, W - 24, y - TOPH - 24); rrect(36, TOPH + 40, 84, 84, 28, C(SECONDARY_BOX), 256); sym(66, TOPH + 70, on ? SY_check : gs_via ? SY_warning : SY_account_circle, C(ON_SECONDARY_BOX));
    text(&f_title, 148, TOPH + 36, "Nelle app dell'iPad", C(ON_SURFACE)); para(&f_txt, 148, TOPH + 72, W - 232, gs_che(), C(ON_SURFACE_VAR));
    card(12, y, W - 24, (GS_N - da) * GS_RH + 16);
    for (i = da; i < GS_N; i++) {
        int yy = y + 8 + (i - da) * GS_RH, c = gs_c_e(i), si = gs_si(i); const char *s = gs_c[i].che;
        veil(B_GSCO + i, 20, yy + 2, W - 40, GS_RH - 4, 12);
        if (!c) s = "Non è installata: tocca per vederla in AppStorEight";
        else if (on && si && gs_st[i] && i) s = "Scarico...";
        else if (on && si && gs_err[i][0]) s = "Non aggiornata: qui sotto c'è il perché";
        else if (on && si && i == GS_POSTA) s = "Pronta: apri Posta e scegli questo account";
        else if (on && si && gs_ora[i]) { hhmm(h, gs_ora[i] % 86400); if (gs_num[i] == 1) snprintf(b, sizeof b, "C'è %s, visto alle %s", gs_c[i].una, h); else snprintf(b, sizeof b, "%d %s, alle %s", gs_num[i], gs_c[i].tante, h); s = b; }
        else if (on && si && gs_num[i] > 1) { snprintf(b, sizeof b, "%d %s", gs_num[i], gs_c[i].tante); s = b; }
        item(-1, 20, yy, W - 40 - 76, GS_RH, gs_c[i].sim, on && si && gs_err[i][0] ? TN_WARN : si ? TN_MAIN : TN_PLAIN, gs_c[i].nome, s, 0, 0); if (i < GS_N - 1) item_line(20, yy, W - 40, GS_RH);
        lever(W - 20 - 68, yy + (GS_RH - 32) / 2, si, !c || (gs_via && gs.ri[0]));
    }
    y += (GS_N - da) * GS_RH + 28;
    for (i = 0; i < GS_N; i++) if (on && gs_si(i) && gs_err[i][0]) { snprintf(b, sizeof b, "%s: %s.", gs_c[i].nome, gs_err[i]); notice(12, y, W - 24, SY_warning, TN_WARN, b); return; }
    if (gs_si(GS_YT)) { notice(12, y, W - 24, SY_warning, TN_WARN, GS_RISCHIO); return; }
    if (!gs.ri[0] && !gs_addio) notice(12, y, W - 24, SY_info, TN_PLAIN, "La prima volta serve un passo sul PC, una volta sola: crei un progetto Google tutto tuo, così il permesso è fra te e Google. Lo spiega il file GOOGLE.md, accanto al programma del Navigatore.");
}
static int gs_azione(int id)
{
    int i = id - B_GSCO, k; static char t[80];
    if (id == B_GSPAG) { gg_on = 2; inval_all(); return 1; }
    if (gg_on != 2) return 0;
    if (id == B_GSGO) { for (k = i = 0; i < GS_N; i++) if (gs.ri[0] ? gs.cose >> i & 1 : gs_si(i)) k |= 1 << i; if (k) gs_collega(k); else say("Scegli almeno un'app"); return 1; }
    if (id == B_GSORA) { if (!gs_rete()) say("Non c'è Internet"); else for (i = GS_AGENDA; i < GS_N; i++) gs_chiedi(i); inval_all(); return 1; }
    if (id == B_GSVIA) { ask(B_GSVIA, "Scollegare l'account?", "Le app dell'iPad non lo useranno più.", "Scollega", 1); strcpy(dlg.l2, "Quello che c'è su Google resta dov'è."); return 1; }
    if (i < 0 || i >= GS_N) return 0;
    if (!gs_c_e(i)) { gg_on = 0; strcpy(ae_want, gs_c[i].nome); ae_look(ae_want); if (ae_want[0] && !ae_cpid) ae_fetch(); inval_all(); return 1; }
    if (!gs.ri[0]) { if (i == GS_YT && !gs_si(i)) gs_rischio(B_GSYT); else gs_vuole ^= 1 << i; inval_all(); return 1; }
    if (gs_via) { say("Prima collega di nuovo l'account"); return 1; }
    if (gs.cose >> i & 1) { gs.cose &= ~(1 << i); gs_st[i] = 0; gs_pulisci(1 << i); gs_salva(); }
    else if (gs.avuti >> i & 1) { gs.cose |= 1 << i; gs_salva(); gs_poi[i] = t_ms; }
    else if (gs_vuole = gs.cose | 1 << i, i == GS_YT) gs_rischio(B_GSALTRO);
    else { snprintf(t, sizeof t, "Aggiungere %s?", gs_c[i].nome); ask(B_GSALTRO, t, "Serve un altro sì nella pagina di Google.", "Continua", 0); strcpy(dlg.l2, "Si apre in Internet, col PC collegato."); }
    inval_all(); return 1;
}
static int gs_conferma(int act)
{
    if (act == B_GSVIA) gs_scollega(); else if (act == B_GSALTRO) gs_collega(gs_vuole); else if (act == B_GSYT) { gs_vuole |= 1 << GS_YT; inval_all(); } else return 0;
    return 1;
}
