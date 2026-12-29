// sfondo.h - una foto come sfondo della Home e del blocco. La prepara FOTOBIN ("sfondo W H USCITA FOTO"), ritagliata a
// misura dello schermo e un po' scurita, in SF_RAW. Il percorso scelto resta nei Documenti, in .sfondo.
// Un'immagine che sta nella cartella di un'app la prepara il programma "sfondo" di quell'app, con gli stessi argomenti: in fondo puo' aggiungere un
// numero, 1 = l'immagine e' chiara e ci si scrive sopra in scuro.
#undef FOTOBIN
#define FOTOBIN PROG("foto", "foto")             // il programma dell'app Foto: e' da li' che si sceglie lo sfondo
#define SF_SET DOCDIR "/.sfondo"
#define SF_RAW RUNDIR "/sfondo.raw"
static const unsigned *sf_px; static int sf_w, sf_h, sf_pid, sf_rw, sf_rh, sf_try, sf_chiaro, sf_cambia; static char sf_path[300];
static void sf_drop(void) { if (sf_px) my_syscall2(__NR_munmap, sf_px, sf_w * sf_h * 4); sf_px = 0; sf_w = sf_h = 0; }
static const char *sf_bin(void)                 // chi la prepara
{
    static char b[340]; char *e;
    if (strncmp(sf_path, APPDIR "/", sizeof APPDIR)) return FOTOBIN;
    strlcpy(b, sf_path, sizeof b); if ((e = strrchr(b, '/'))) strcpy(e, "/sfondo"); return b;
}
static void sf_start(void)                      // prepara l'immagine per lo schermo di adesso
{
    static char cmd[8] = "sfondo", w[8], h[8]; static char *av[] = {0, cmd, w, h, (char *)SF_RAW, sf_path, 0};
    if (sf_w == W && sf_h == H && sf_px) return;
    sf_drop(); av[0] = (char *)sf_bin();
    if (!sf_path[0] || sf_pid || !exists(av[0]) || !exists(sf_path)) return;     // l'archivio si monta dopo l'avvio: si riprova
    snprintf(w, sizeof w, "%d", sf_rw = W); snprintf(h, sizeof h, "%d", sf_rh = H); unlink(SF_RAW);
    gb_file(GB_LETTURA, SF_RAW, 0); sp_gabbia = GB_LETTURA; sf_pid = run_bg(av, 0); sp_gabbia = 0;
}
static void sf_reaped(int pid)
{
    int fd; long p, n, l;
    if (!pid || pid != sf_pid) return;
    sf_pid = 0;
    if (!sf_path[0]) return;                    // tolto nel frattempo
    if (sf_rw != W || sf_rh != H || sf_cambia) { sf_cambia = 0; sf_start(); return; }
    n = (long)W * H * 4;
    if ((fd = open(SF_RAW, O_RDONLY | O_CLOEXEC)) >= 0 && ((l = lseek(fd, 0, SEEK_END)) == n || l == n + 4)) {
        sf_chiaro = 0; if (l > n && (lseek(fd, n, SEEK_SET) != n || read(fd, &sf_chiaro, 4) != 4)) sf_chiaro = 0;
        p = my_syscall6(__NR_mmap2, 0, n, PROT_READ, MAP_SHARED, fd, 0);
        if ((unsigned long)p < (unsigned long)-4095) { sf_px = (const unsigned *)p; sf_w = W; sf_h = H; }
    } else sf_try = 1000;                       // non si apre: basta
    if (fd >= 0) close(fd);
    inval_all();
}
static void sf_second(void) { if (sf_path[0] && !sf_px && !sf_pid && sf_try < 120) { sf_try++; sf_start(); } }
static void sf_usa(const char *p)               // senza dire niente
{ strlcpy(sf_path, p, sizeof sf_path); put_file(SF_SET, sf_path, strlen(sf_path)); sf_try = 0; sf_drop(); sf_cambia = !!sf_pid; sf_start(); inval_all(); }
static void sf_set(const char *p) { sf_usa(p); say("Sfondo impostato"); }
static void sf_clear(void) { unlink(SF_SET); sf_path[0] = 0; sf_drop(); inval_all(); }
static void sf_init(void)
{
    char *e; rdfile(SF_SET, sf_path, sizeof sf_path); if ((e = strchr(sf_path, '\n'))) *e = 0;
    sf_start();
}
