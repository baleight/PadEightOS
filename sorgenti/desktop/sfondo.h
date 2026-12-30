// sfondo.h - l'immagine dietro alla Home e al blocco. La prepara un programma a parte ("sfondo W H USCITA FOTO"), ritagliata a misura dello schermo,
// in SF_RAW: per una foto dell'utente FOTOBIN, che la scurisce un po'; per quelle del sistema GLDIR/sfondo, che in fondo aggiunge un numero,
// 1 = l'immagine e' chiara e ci si scrive sopra in scuro. Quale si vede lo decide gleam.h; la foto scelta dall'utente resta nei Documenti, in .sfondo.
#undef FOTOBIN
#define FOTOBIN PROG("foto", "foto")             // il programma dell'app Foto: e' da li' che si sceglie lo sfondo
#define SF_SET DOCDIR "/.sfondo"
#define SF_RAW RUNDIR "/sfondo.raw"
#ifndef GLDIR
#define GLDIR "/gleam"
#endif
static const unsigned *sf_px; static int sf_w, sf_h, sf_pid, sf_rw, sf_rh, sf_try, sf_chiaro, sf_cambia; static char sf_path[300]; static char sf_mia[300];     // sf_path: quella di adesso; sf_mia: la foto dell'utente
static void sf_drop(void) { if (sf_px) my_syscall2(__NR_munmap, sf_px, sf_w * sf_h * 4); sf_px = 0; sf_w = sf_h = 0; }
static const char *sf_bin(void) { return strncmp(sf_path, GLDIR "/", sizeof GLDIR) ? FOTOBIN : GLDIR "/sfondo"; }       // chi la prepara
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
static void sf_mostra(const char *p) { if (p != sf_path) strlcpy(sf_path, p, sizeof sf_path); sf_try = 0; sf_drop(); sf_cambia = !!sf_pid; sf_start(); inval_all(); }
static void sf_usa(const char *p);
