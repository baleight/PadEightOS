// gabbia.h - chi apre roba che arriva da fuori (pagine, posta, PDF, foto, musica) gira in un processo a parte che non e' root: se un file fatto apposta
// riuscisse a prenderne il controllo, li' dentro non c'e' niente da rubare o da rovinare. Le app la chiedono a spawn() con GABBIA=NOME fra le variabili
// (dal sistema 1.2; prima non la guarda nessuno). Quello che un programma deve poter scrivere glielo da' chi lo avvia: vedi app/comune/gabbia.h.
static const struct gb { const char *nome; int uid; char chiuso, rete, audio; } GB[] = {
    {"browser", 1000, 1, 1, 0},                 // vede solo /gabbia, che prepara init.sh: i programmi, i caratteri e una cartella /tmp sua. Niente documenti ne' password
    {"posta",   1001, 1, 1, 0},                 // lo stesso, ma i file dell'uno l'altro non li legge
    {"radio",   1004, 1, 1, 1},                 // lo stesso, e in piu' il servizio audio
    {"lettura", 1002, 0, 0, 0},                 // legge qualunque file, ma non ne scrive, e non ha la rete: quello che legge non lo puo' mandare a nessuno
    {"ascolto", 1003, 0, 0, 1},                 // lo stesso, e in piu' il servizio audio
    {"google",  1005, 1, 1, 0}};                // come il browser: ha in mano il permesso dell'account (google.h), e sta da solo
#define GB_BROWSER (&GB[0])
#define GB_LETTURA (&GB[3])
#define GB_GOOGLE (&GB[5])
#ifdef UI_TEST
#define WTMP RUNDIR                             // nelle prove il browser finto sta insieme a tutto il resto
#else
#define WTMP "/gabbia/tmp"
#include <linux/filter.h>
#include <linux/seccomp.h>
// Al kernel, da li' dentro, si possono chiedere solo queste cose, e collegamenti solo dove serve: tutto il resto risponde "non esiste". Cosi' un errore in
// una parte del kernel che a questi programmi non serve non si puo' usare per uscirne. Con un kernel senza seccomp non succede niente.
static void gb_filtro(const struct gb *g)
{
    static const unsigned ok[] = {__NR_restart_syscall, __NR_exit, __NR_exit_group, __NR_fork, __NR_vfork, __NR_clone, __NR_execve, __NR_wait4, __NR_waitid, __NR_kill, __NR_tkill, __NR_tgkill, __NR_getpid, __NR_getppid, __NR_gettid,
        __NR_read, __NR_write, __NR_readv, __NR_writev, __NR_pread64, __NR_pwrite64, __NR_open, __NR_openat, __NR_close, __NR_lseek, __NR__llseek, __NR_dup, __NR_dup2, __NR_dup3, __NR_pipe, __NR_pipe2, __NR_fcntl64, __NR_ioctl, __NR_flock,
        __NR_fsync, __NR_fdatasync, __NR_truncate64, __NR_ftruncate64, __NR_ftruncate, __NR_stat64, __NR_lstat64, __NR_fstat64, __NR_fstatat64, __NR_statx, __NR_access, __NR_faccessat, __NR_getdents64, __NR_getcwd, __NR_chdir, __NR_readlink, __NR_readlinkat,
        __NR_unlink, __NR_unlinkat, __NR_rename, __NR_renameat, __NR_mkdir, __NR_mkdirat, __NR_rmdir, __NR_umask, __NR_fchmod, __NR_utimensat, __NR_utimensat_time64, __NR_brk, __NR_mmap2, __NR_munmap, __NR_mremap, __NR_mprotect, __NR_madvise, __NR_msync,
        __NR_poll, __NR_ppoll, __NR_ppoll_time64, __NR__newselect, __NR_pselect6, __NR_pselect6_time64, __NR_epoll_create1, __NR_epoll_ctl, __NR_epoll_wait, __NR_epoll_pwait, __NR_eventfd2, __NR_futex, __NR_futex_time64, __NR_set_robust_list,
        __NR_set_tid_address, __NR_sched_yield, __NR_sched_getaffinity, __NR_membarrier, __NR_rseq, __NR_rt_sigaction, __NR_rt_sigprocmask, __NR_rt_sigreturn, __NR_sigreturn, __NR_rt_sigpending, __NR_rt_sigsuspend, __NR_rt_sigtimedwait,
        __NR_rt_sigtimedwait_time64, __NR_sigaltstack, __NR_setitimer, __NR_nanosleep, __NR_clock_nanosleep, __NR_clock_nanosleep_time64, __NR_clock_gettime, __NR_clock_gettime64, __NR_clock_getres, __NR_clock_getres_time64, __NR_gettimeofday, __NR_times,
        __NR_getrandom, __NR_uname, __NR_sysinfo, __NR_getrusage, __NR_ugetrlimit, __NR_prlimit64, __NR_getuid32, __NR_geteuid32, __NR_getgid32, __NR_getegid32, __NR_getpriority, __NR_setpriority, __NR_connect, __NR_bind, __NR_getsockname,
        __NR_getpeername, __NR_socketpair, __NR_send, __NR_sendto, __NR_sendmsg, __NR_recv, __NR_recvfrom, __NR_recvmsg, __NR_shutdown, __NR_setsockopt, __NR_getsockopt, __ARM_NR_cacheflush, __ARM_NR_set_tls, __ARM_NR_get_tls};
    enum { N = sizeof ok / sizeof ok[0] }; static struct sock_filter f[N + 10]; struct sock_fprog p = {0, f}; int i, n = 0, k = g->audio + 2 * g->rete;
    _Static_assert(N < 250, "i salti di un filtro arrivano a 255");
    #define GB_(...) f[n++] = (struct sock_filter)__VA_ARGS__
    GB_(BPF_STMT(BPF_LD | BPF_W | BPF_ABS, __builtin_offsetof(struct seccomp_data, nr)));
    GB_(BPF_JUMP(BPF_JMP | BPF_JEQ | BPF_K, __NR_socket, 0, 3 + k));
    GB_(BPF_STMT(BPF_LD | BPF_W | BPF_ABS, __builtin_offsetof(struct seccomp_data, args[0])));
    if (g->audio) GB_(BPF_JUMP(BPF_JMP | BPF_JEQ | BPF_K, 1, k, 0));                    // AF_UNIX
    if (g->rete) { GB_(BPF_JUMP(BPF_JMP | BPF_JEQ | BPF_K, 2, 2, 0)); GB_(BPF_JUMP(BPF_JMP | BPF_JEQ | BPF_K, 10, 1, 0)); }           // AF_INET, AF_INET6
    GB_(BPF_STMT(BPF_RET | BPF_K, SECCOMP_RET_ERRNO | EAFNOSUPPORT));
    GB_(BPF_STMT(BPF_RET | BPF_K, SECCOMP_RET_ALLOW));
    for (i = 0; i < N; i++) GB_(BPF_JUMP(BPF_JMP | BPF_JEQ | BPF_K, ok[i], N - i, 0));
    GB_(BPF_STMT(BPF_RET | BPF_K, SECCOMP_RET_ERRNO | ENOSYS));
    GB_(BPF_STMT(BPF_RET | BPF_K, SECCOMP_RET_ALLOW));
    #undef GB_
    p.len = n; my_syscall5(__NR_prctl, 22, 2, &p, 0, 0);        // PR_SET_SECCOMP, SECCOMP_MODE_FILTER
}
#endif
#ifndef UI_TEST
#include <linux/rtnetlink.h>
#include <linux/fib_rules.h>
#endif
static void gb_strade(void)                     // da dentro non si puo' chiamare l'iPad stesso: la condivisione dei documenti risponde a chi e' sul cavo, e lui c'e'. Una volta sola: se le regole ci sono gia', il kernel lo dice
{
#ifndef UI_TEST
    static const unsigned char no[2][5] = {{32, 192, 168, 7, 2}, {8, 127, 0, 0, 0}}; int i, s = my_syscall3(__NR_socket, 16, 3 | O_CLOEXEC, 0);       // AF_NETLINK, SOCK_RAW, NETLINK_ROUTE
    struct { struct nlmsghdr n; struct fib_rule_hdr r; struct nlattr a; unsigned char dst[4]; struct nlattr b; unsigned pref; struct nlattr c; struct fib_rule_uid_range u; } m;
    for (i = 0; s >= 0 && i < 2; i++) {
        memset(&m, 0, sizeof m); m.n.nlmsg_len = sizeof m; m.n.nlmsg_type = RTM_NEWRULE; m.n.nlmsg_flags = NLM_F_REQUEST | NLM_F_CREATE | NLM_F_EXCL;
        m.r.family = 2; m.r.dst_len = no[i][0]; m.r.action = FR_ACT_PROHIBIT; m.a.nla_len = m.b.nla_len = 8; m.c.nla_len = 12;
        m.a.nla_type = FRA_DST; memcpy(m.dst, no[i] + 1, 4); m.b.nla_type = FRA_PRIORITY; m.pref = 1; m.c.nla_type = FRA_UID_RANGE; m.u.start = 1000; m.u.end = 1005;
        write(s, &m, sizeof m);
    }
    if (s >= 0) close(s);
#endif
}
static const struct gb *sp_gabbia;              // quella del prossimo programma che si avvia
static const struct gb *gb_chiesta(char **ev)
{
    unsigned i; for (; ev && *ev; ev++) if (!strncmp(*ev, "GABBIA=", 7)) for (i = 0; i < sizeof GB / sizeof GB[0]; i++) if (!strcmp(*ev + 7, GB[i].nome)) return GB + i;
    return 0;
}
static void gabbia(const struct gb *g)          // nel figlio, prima di execve
{
#ifndef UI_TEST
    struct { unsigned versione; int pid; } h = {0x20080522, 0}; struct { unsigned e, p, i; } c[2] = {{4, 4, 4}, {0, 0, 0}};         // 4: CAP_DAC_READ_SEARCH
    if (g->chiuso && (my_syscall1(__NR_chroot, "/gabbia") < 0 || my_syscall1(__NR_chdir, "/") < 0)) _exit(126);
    if (!g->chiuso) my_syscall5(__NR_prctl, 8, 1, 0, 0, 0);     // PR_SET_KEEPCAPS: senno' cambiando utente si perde tutto
    if (my_syscall2(__NR_setgroups32, 0, 0) < 0 || my_syscall3(__NR_setresgid32, g->uid, g->uid, g->uid) < 0 || my_syscall3(__NR_setresuid32, g->uid, g->uid, g->uid) < 0) _exit(126);
    if (!g->chiuso) { if (my_syscall2(__NR_capset, &h, c) < 0) _exit(126); my_syscall5(__NR_prctl, 47, 2, 2, 0, 0); }                // di root resta solo leggere; PR_CAP_AMBIENT_RAISE: anche dopo execve
    my_syscall5(__NR_prctl, 38, 1, 0, 0, 0);    // PR_SET_NO_NEW_PRIVS: e non puo' tornarlo
    my_syscall5(__NR_prctl, 1, SIGKILL, 0, 0, 0);       // muore con noi: si perde cambiando utente
    gb_filtro(g);
#endif
}
static void gb_file(const struct gb *g, const char *p, int dir)         // un file, o una cartella, che da dentro si puo' scrivere. Dove stanno resta nostro: al loro posto non si possono mettere collegamenti
{
    int f; if (dir) my_syscall2(__NR_mkdir, p, 0700); else if ((f = open(p, O_WRONLY | O_CREAT | O_TRUNC | O_CLOEXEC, 0600)) >= 0) close(f);
#ifndef UI_TEST
    my_syscall3(__NR_chown32, p, g->uid, g->uid);
#endif
    (void)g;
}
