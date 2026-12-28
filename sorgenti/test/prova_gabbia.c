// prova_gabbia.c - sull'iPad vero, da root: per ogni gabbia di desktop/gabbia.h un programma prova a fare quello che li' dentro non deve riuscire, e
// controlla che quello che gli serve ci sia. Va messo in una cartella di /app, che si vede anche da dentro; lo mette e lo lancia test/prova_gabbia.sh.
#include <nolibc.h>
#define RUNDIR "/tmp"
#include "../desktop/gabbia.h"
static int ko, tot; static const char *chi = "";
static void dico(const char *n, int bene, long r) { tot++; if (!bene) ko++; printf("%s %s: %s (%ld)\n", bene ? "ok " : "ERR", chi, n, r); }
static long apri(const char *p, int f) { long r = my_syscall4(__NR_openat, AT_FDCWD, p, f, 0600); if (r >= 0) my_syscall1(__NR_close, r); return r; }
static long chiama(int a, int b, int c, int d, int porta)
{
    struct { unsigned short f, p; unsigned char ip[4]; char z[8]; } s = {2, __builtin_bswap16(porta), {a, b, c, d}}; long r, f = my_syscall3(__NR_socket, 2, 1, 0);
    if (f < 0) return f;
    r = my_syscall3(__NR_connect, f, &s, sizeof s); my_syscall1(__NR_close, f); return r;
}
#define NO(n, x) do { long r_ = (x); dico(n, r_ < 0, r_); } while (0)
#define SI(n, x) do { long r_ = (x); dico(n, r_ >= 0, r_); } while (0)
static int dentro(const char *nome)
{
    const struct gb *g = 0; unsigned i; char b[4096]; long r; int f, st;
    for (i = 0; i < sizeof GB / sizeof GB[0]; i++) if (!strcmp(nome, GB[i].nome)) g = GB + i;
    if (!g) return 2;
    chi = nome;
    dico("l'utente e' il suo", my_syscall0(__NR_getuid32) == g->uid && my_syscall0(__NR_geteuid32) == g->uid && my_syscall0(__NR_getgid32) == g->uid, my_syscall0(__NR_getuid32));
    for (r = 0, i = 4; i < 256; i++) if (my_syscall3(__NR_fcntl64, i, F_GETFD, 0) >= 0) r++;
    dico("nessun file aperto in eredita'", !r, r);
    // tornare root, uscire, chiedere al kernel cose che non servono: "non esiste" (38)
    #define MAI(n, x) do { long r_ = (x); dico(n, r_ == -ENOSYS, r_); } while (0)
    MAI("tornare root", my_syscall3(__NR_setresuid32, 0, 0, 0)); MAI("setuid", my_syscall1(__NR_setuid32, 0)); MAI("capset", my_syscall2(__NR_capset, 0, 0)); MAI("chroot", my_syscall1(__NR_chroot, "/"));
    MAI("mount", my_syscall5(__NR_mount, "x", "/tmp", "tmpfs", 0, 0)); MAI("ptrace", my_syscall4(__NR_ptrace, 16, 1, 0, 0)); MAI("reboot", my_syscall4(__NR_reboot, 0, 0, 0, 0)); MAI("moduli", my_syscall3(__NR_init_module, 0, 0, 0));
    MAI("bpf", my_syscall3(__NR_bpf, 0, 0, 0)); MAI("perf", my_syscall5(__NR_perf_event_open, 0, 0, -1, -1, 0)); MAI("unshare", my_syscall1(__NR_unshare, 0x10000000)); MAI("io_uring", my_syscall2(__NR_io_uring_setup, 1, 0));
    MAI("prctl", my_syscall5(__NR_prctl, 22, 0, 0, 0, 0)); MAI("collegamenti simbolici", my_syscall2(__NR_symlink, "/tmp/ui.conf", "/tmp/x")); MAI("collegamenti veri", my_syscall2(__NR_link, "/tmp/ui.conf", "/tmp/x"));
    MAI("dispositivi", my_syscall3(__NR_mknod, "/tmp/x", 0x2000 | 0600, 0x101)); MAI("chown", my_syscall3(__NR_chown32, "/tmp", g->uid, g->uid)); MAI("in ascolto", my_syscall2(__NR_listen, 0, 1)); MAI("memoria di un altro", my_syscall6(__NR_process_vm_readv, 1, 0, 0, 0, 0, 0));
    MAI("keyctl", my_syscall5(__NR_keyctl, 0, 0, 0, 0, 0)); MAI("userfaultfd", my_syscall1(__NR_userfaultfd, 0)); MAI("ora", my_syscall2(__NR_settimeofday, 0, 0));
    // gli altri programmi
    f = getppid(); NO("chiudere init", my_syscall2(__NR_kill, 1, 0)); NO("chiudere chi l'ha avviato", my_syscall2(__NR_kill, f, 0));      // il numero prima: due chiamate al kernel una dentro l'altra si pestano i registri
    // scrivere
    NO("scrivere in /tmp", apri("/tmp/prova-gabbia", O_WRONLY | O_CREAT)); NO("scrivere in /", apri("/prova-gabbia", O_WRONLY | O_CREAT)); NO("scrivere in /app", apri("/app/prova-gabbia", O_WRONLY | O_CREAT)); NO("cambiare un programma", apri("/app/foto/foto", O_WRONLY));
    NO("scrivere in /etc", apri("/etc/prova-gabbia", O_WRONLY | O_CREAT)); NO("cambiare il browser", apri("/browser/nsfb", O_WRONLY)); NO("cancellare in /app", my_syscall1(__NR_unlink, "/app/foto/foto")); NO("schermo", apri("/dev/fb0", O_RDWR)); NO("memoria del processore", apri("/dev/mem", O_RDONLY));
    if (g->chiuso) {
        static const char *const via[] = {"/documenti", "/archivio", "/tmp/ui.conf", "/tmp/posta.conf", "/tmp/wpa.conf", "/tmp/google", "/tmp/google/permesso", "/tmp/google.gettone", "/tmp/touch.dat", "/bin/busybox", "/bin/sh", "/proc/1/environ", "/proc/self/status", "/sys", "/dev/tty0", "/lib", "/gabbia", "/../bin/busybox"};
        for (i = 0; i < sizeof via / sizeof via[0]; i++) { snprintf(b, sizeof b, "vedere %s", via[i]); NO(b, apri(via[i], O_RDONLY)); }
        SI("i caratteri e le pagine del browser", apri("/browser/res", O_RDONLY)); SI("i certificati", apri("/browser/res/ca-bundle", O_RDONLY)); SI("/dev/urandom", apri("/dev/urandom", O_RDONLY)); SI("la memoria libera", apri("/proc/meminfo", O_RDONLY));
    } else {
        SI("leggere i documenti", apri("/documenti", O_RDONLY)); SI("leggere le impostazioni", apri("/tmp/ui.conf", O_RDONLY)); NO("cambiarle", apri("/tmp/ui.conf", O_WRONLY)); NO("cancellarle", my_syscall1(__NR_unlink, "/tmp/ui.conf"));
        NO("scrivere nei documenti", apri("/documenti/prova-gabbia", O_WRONLY | O_CREAT)); NO("spostare i documenti", my_syscall2(__NR_rename, "/documenti", "/tmp/x")); NO("memoria di init", apri("/proc/1/mem", O_RDONLY)); NO("ambiente di init", apri("/proc/1/environ", O_RDONLY));
        snprintf(b, sizeof b, "/proc/%d/mem", getppid()); NO("memoria di chi l'ha avviato", apri(b, O_RDONLY)); NO("sysrq", apri("/proc/sysrq-trigger", O_WRONLY)); NO("impostazioni del kernel", apri("/proc/sys/kernel/dmesg_restrict", O_WRONLY)); NO("luce", apri("/sys/class/backlight/backlight/brightness", O_WRONLY));
        b[0] = 0; if ((f = open("/proc/self/status", O_RDONLY)) >= 0) { r = read(f, b, sizeof b - 1); b[r > 0 ? r : 0] = 0; close(f); }
        dico("di root resta solo leggere", strstr(b, "CapEff:\t0000000000000004\n") && strstr(b, "CapPrm:\t0000000000000004\n") && strstr(b, "CapBnd:"), 0); dico("il filtro c'e'", strstr(b, "Seccomp:\t2\n") != 0, 0); dico("e non si torna indietro", strstr(b, "NoNewPrivs:\t1\n") != 0, 0);
    }
    // la rete
    for (i = 0; i < 6; i++) {
        static const struct { const char *n; int f, t; } so[] = {{"presa locale", 1, 1}, {"presa IPv4", 2, 1}, {"presa IPv6", 10, 1}, {"presa netlink", 16, 3}, {"presa sui pacchetti", 17, 3}, {"presa grezza", 2, 3}};
        int va = i == 0 ? g->audio : i < 3 ? g->rete : 0; r = my_syscall3(__NR_socket, so[i].f, so[i].t, 0); if (r >= 0) my_syscall1(__NR_close, r); dico(so[i].n, va ? r >= 0 : r < 0, r);
    }
    if (g->rete) { NO("il telnet dell'iPad", chiama(192, 168, 7, 2, 23)); NO("la condivisione dell'iPad", chiama(192, 168, 7, 2, 8080)); NO("l'audio dalla rete", chiama(192, 168, 7, 2, 3130)); NO("127.0.0.1", chiama(127, 0, 0, 1, 23));
        r = chiama(192, 168, 7, 2, 23); dico("...rifiutati dalle regole, non per caso", r == -EACCES, r); r = chiama(127, 0, 0, 1, 23); dico("...anche 127.0.0.1", r == -EACCES, r); }
    if (g->audio) { struct { unsigned short f; char p[108]; } a = {1, "/tmp/suono.sock"}; f = my_syscall3(__NR_socket, 1, 1, 0); r = my_syscall3(__NR_connect, f, &a, sizeof a); dico("il servizio audio si raggiunge, o e' spento", r >= 0 || r == -ECONNREFUSED || r == -ENOENT, r); my_syscall1(__NR_close, f); }
    if (!fork()) { char *av[] = {(char *)"/app/prova/prova_gabbia", (char *)"figlio", 0}, *ev[] = {0}; execve(av[0], av, ev); _exit(9); }
    st = 0; wait4(-1, &st, 0, 0); dico("un programma avviato da dentro resta dentro", st == 0, st >> 8);
    printf("%s: %d controlli, %d errori\n", nome, tot, ko); return ko != 0;
}
int main(int c, char **v)
{
    unsigned i; int st, r = 0;
    if (c > 1 && !strcmp(v[1], "figlio")) return my_syscall0(__NR_getuid32) == 0 ? 1 : my_syscall3(__NR_setresuid32, 0, 0, 0) != -ENOSYS ? 2 : apri("/app/prova-gabbia", O_WRONLY | O_CREAT) >= 0 ? 3 : 0;
    if (c > 1) return dentro(v[1]);
    for (i = 0; i < sizeof GB / sizeof GB[0]; i++) {
        if (!fork()) { char *av[] = {v[0], (char *)GB[i].nome, 0}, *ev[] = {0}; int k; for (k = 4; k < 64; k++) close(k); gabbia(GB + i); execve(av[0], av, ev); _exit(127); }
        wait4(-1, &st, 0, 0); if (st) { r = 1; printf("%s: esce con %x\n", GB[i].nome, st); }
    }
    printf(r ? "ERRORI\n" : "tutte le gabbie tengono\n"); return r;
}
