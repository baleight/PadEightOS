// guasti.h - le app girano dentro l'interfaccia: se una si chiude male o si blocca, viene giu' tutto e ui-run fa ripartire. Qui si
// capisce di chi era la colpa: dell'app in cui si trovava il programma o, se era in una funzione del sistema, della piu' vicina fra
// quelle che l'avevano chiamata (gli indirizzi di ritorno nella pila). Si segna in GU_FILE, "ID SEGNALE POSTO"; dopo GU_MAX volte quell'app
// resta ferma finche' non la si aggiorna o si tocca Riprova in AppStorEight. Al riavvio dell'iPad si riparte da zero.
#define GU_FILE RUNDIR "/app.guaste"
#define GU_NEW RUNDIR "/app.caduta"             // l'ultima: la legge ui-run,
#define GU_SAY RUNDIR "/app.dire"               // che prima di riavviare l'interfaccia la mette qui: si dice appena si riparte
#define GU_MAX 2
#if defined(__arm__)                            // registri salvati dal kernel nella struct ucontext, in parole
enum { GU_SP = 21, GU_LR = 22, GU_PC = 23 };
#else
enum { GU_SP = 12, GU_LR = 19, GU_PC = 19 };
#endif
static unsigned long gu_top;                    // dove comincia la pila
static struct mod *gu_in(unsigned long a)       // l'app che ha questo indirizzo fra le sue istruzioni
{
    int i, k;
    for (i = 0; i < AP_MAX; i++) if (MO[i].on && a - (unsigned long)MO[i].e.b < MO[i].e.len) {
        const EM_(Ehdr) *e = (const EM_(Ehdr) *)MO[i].e.b; const EM_(Phdr) *p = (const EM_(Phdr) *)(MO[i].e.b + e->e_phoff);
        for (k = 0; k < e->e_phnum; k++) if (p[k].p_type == PT_LOAD && p[k].p_flags & 1 && a - (unsigned long)MO[i].e.b - p[k].p_vaddr < p[k].p_memsz) return MO + i;
    }
    return 0;
}
static void gu_sig(int sig, void *info, unsigned long *u)
{
    unsigned long pc = u[GU_PC], sp = u[GU_SP] & -sizeof(long), *p; struct mod *m = gu_in(pc); char b[80]; int n, fd;
    (void)info;
    if (!m) m = gu_in(u[GU_LR]);
    if (!m && sp < gu_top && gu_top - sp < 8 << 20) for (p = (unsigned long *)sp; !m && p < (unsigned long *)gu_top; p++) m = gu_in(*p);
    n = snprintf(b, sizeof b, "%s %d %lx\n", m ? m->id : "-", sig, pc - (m && gu_in(pc) ? (unsigned long)m->e.b : 0));
    write(1, "guasto: ", 8); write(1, b, n);
#ifdef UI_TEST                                  // alle prove: da dove ci si e' arrivati (test/a-caso.sh): gli indirizzi di codice che sono nella pila
    { extern char __executable_start, etext; struct mod *q; char c[160]; int k = 0; write(1, c, snprintf(c, sizeof c, "dato: %lx da %lx a %lx, %lx, pagina %lx + %d, schermata %d, %dx%d\n", u[26], u[10], u[9], u[15], (unsigned long)w_px, w_off, scr, W, w_pw)); if (sp < gu_top && gu_top - sp < 8 << 20) for (p = (unsigned long *)sp; k < 24 && p < (unsigned long *)gu_top; p++)
        if ((q = gu_in(*p)) || (*p > (unsigned long)&__executable_start && *p < (unsigned long)&etext)) { write(1, c, snprintf(c, sizeof c, "pila: %s %lx\n", q ? q->id : "-", *p - (q ? (unsigned long)q->e.b : 0))); k++; } }
#endif
    if (m && (fd = open(GU_FILE, O_WRONLY | O_CREAT | O_APPEND | O_CLOEXEC, 0644)) >= 0) { write(fd, b, n); close(fd); }
    if (m && (fd = open(GU_NEW, O_WRONLY | O_CREAT | O_TRUNC | O_CLOEXEC, 0644)) >= 0) { write(fd, m->id, strlen(m->id)); close(fd); }
    _exit(128 + sig);
}
static void gu_init(void *top)
{
    static const int s[] = {4, 6, 7, 8, 11, 14}; static char st[16384] __attribute__((aligned(16))); unsigned i;     // istruzione, abort, bus, conto, memoria, 20 s fermi
    struct { void *sp; int flags; unsigned long size; } ss = {st, 0, sizeof st}; long a[5] = {(long)gu_sig, 0x08000004, 0, 0, 0};   // SA_ONSTACK | SA_SIGINFO: con una pila sua, se e' finita quella
    gu_top = (unsigned long)top; my_syscall2(__NR_sigaltstack, &ss, 0);
    for (i = 0; i < sizeof s / sizeof s[0]; i++) my_syscall4(__NR_rt_sigaction, s[i], a, 0, 8);
}
static int gu_count(const char *id)             // quante volte
{
    char b[4096], *l, *e; int n = 0, k = strlen(id);
    rdfile(GU_FILE, b, sizeof b);
    for (l = b; *l; l = e) { if ((e = strchr(l, '\n'))) *e++ = 0; else e = l + strlen(l); n += !strncmp(l, id, k) && l[k] == ' '; }
    return n;
}
static void gu_forget(const char *id)           // si riprova
{
    char b[4096], o[4096], *l, *e; int n = 0, k = strlen(id), fd;
    rdfile(GU_FILE, b, sizeof b);
    for (l = b; *l; l = e) { if ((e = strchr(l, '\n'))) *e++ = 0; else e = l + strlen(l); if (strncmp(l, id, k) || l[k] != ' ') n += snprintf(o + n, sizeof o - n, "%s\n", l); }
    if ((fd = open(GU_FILE, O_WRONLY | O_CREAT | O_TRUNC | O_CLOEXEC, 0644)) >= 0) { write(fd, o, n); close(fd); }
}
