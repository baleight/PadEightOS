/* archivio - i file grandi dell'iPad 1: la partizione Linux oltre l'immagine di avvio.
 *
 * Li scrive il PC attraverso iOS (../../archivio.py): un'immagine ext4 a ZONA byte dall'inizio della partizione.
 * Qui si legge la NAND attraverso l'indice di iOS (k48nand.c, solo letture) e si serve l'immagine come /dev/nbd0,
 * montata in sola lettura. Niente si scrive: Linux non tocca mai il disco di iOS.
 *
 * La NAND si tiene solo per il tempo di una richiesta, con lo stesso blocco di memoria (/tmp/memoria.lock) e gli
 * stessi blocchi dei bus degli strumenti k48nand: tra una richiesta e l'altra memoria salva i documenti.
 *
 *   archivio CARTELLA     monta l'archivio li' e resta a servirlo. Esito in /tmp/archivio.stato: ok BYTE | no | errore
 *   -DARCHIVIO_TEST       sul PC: un file al posto della partizione (vedi test/test_archivio.py)
 */
#ifndef ARCHIVIO_TEST
#define K48NAND_LIB
#include "k48nand.c"
#else
#include <errno.h>
#include <fcntl.h>
#include <signal.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/file.h>
#include <sys/stat.h>
#include <unistd.h>
#endif
#include <arpa/inet.h>
#include <endian.h>
#include <linux/nbd.h>
#include <poll.h>
#include <sys/ioctl.h>
#include <sys/mount.h>
#include <sys/resource.h>
#include <sys/socket.h>

#define ZONA    (256ull << 20)          /* dove comincia l'archivio, nella partizione Linux */
#define STATO   "/tmp/archivio.stato"
#define PARTI   "/tmp/nand.parti"
#define MASSIMO (4u << 20)              /* richiesta piu' grande accettata */

#define NBD     "/dev/nbd0"
#define CODA    "/sys/block/nbd0/queue/read_ahead_kb"

static uint64_t misura;                 /* byte dell'immagine */

static void stato(const char *s)
{
    FILE *f = fopen(STATO "~", "w");
    if (!f)
        return;
    fprintf(f, "%s\n", s);
    fclose(f);
    rename(STATO "~", STATO);
}

/* ---- la sorgente: la partizione Linux attraverso l'indice di iOS ------------- */
#ifndef ARCHIVIO_TEST
static struct part *partizione;
static int blocco = -1, bus_fd[NBUS] = { -1, -1 };

static void prendi(void)
{
    flock(blocco, LOCK_EX);             /* per primo, come memoria */
    for (int b = 0; b < NBUS; b++)
        if (bus_fd[b] >= 0)
            flock(bus_fd[b], LOCK_EX);
    for (int b = 0; b < NBUS; b++)
        if (timing[b])
            fmi_reset(b);               /* qualcun altro puo' aver lasciato il controllore in un altro stato */
}

static void lascia(void)
{
    for (int b = 0; b < NBUS; b++)
        if (bus_fd[b] >= 0)
            flock(bus_fd[b], LOCK_UN);
    flock(blocco, LOCK_UN);
}

static int leggi(uint64_t da, uint8_t *out, uint32_t n)
{
    prendi();
    int r = read_part(partizione, da, out, n);
    lascia();
    return r;
}

/* per il Monitor: MB di iOS (System e Data) e di Linux */
static void misure_parti(void)
{
    uint64_t ios = 0, noi = 0;
    for (unsigned i = 0; i < (unsigned)LW.n; i++)
        *(strcmp(LW.parts[i].name, "System") && strcmp(LW.parts[i].name, "Data") ? &noi : &ios) += LW.parts[i].size;
    FILE *f = fopen(PARTI "~", "w");
    if (!f)
        return;
    fprintf(f, "%u %u\n", (unsigned)(ios >> 20), (unsigned)(noi >> 20));
    fclose(f);
    rename(PARTI "~", PARTI);
}

/* apre la NAND in sola lettura e trova la partizione; -1 errore */
static int apri_sorgente(uint64_t *disponibili)
{
    /* i blocchi comuni sono quelli che prendono memoria e k48nand; lo stato di k48nand (e i suoi blocchi,
     * che restano presi fino all'uscita) stanno in una cartella nostra, per non escludere nessuno */
    const char *comune = state_dir();
    char nome[300];
    int fd[NBUS];
    for (int b = 0; b < NBUS; b++) {
        snprintf(nome, sizeof nome, "%s/k48nand-bus%d.lock", comune, b);
        fd[b] = open(nome, O_RDWR | O_CREAT | O_CLOEXEC, 0644);
    }
    mkdir("/tmp/archivio.d", 0700);
    setenv("K48NAND_DIR", "/tmp/archivio.d", 1);
    blocco = open("/tmp/memoria.lock", O_RDWR | O_CREAT | O_CLOEXEC, 0600);
    if (blocco < 0 || fd[0] < 0 || fd[1] < 0)
        return -1;
    trace = 0;
    whiten_init(), aes_init(), aesf_init();
    open_hw();
    flock(blocco, LOCK_EX);
    flock(fd[0], LOCK_EX), flock(fd[1], LOCK_EX);
    int r = -1;
    if ((!access(state_file(), R_OK) || !cmd_id()) && !ftl_open("map") && !build_map(0) && !lwvm_load() &&
        (partizione = part_by_name("Linux")) && partizione->size > ZONA) {
        *disponibili = partizione->size - ZONA;
        misure_parti();
        r = 0;
    }
    bus_fd[0] = fd[0], bus_fd[1] = fd[1];
    lascia();
    return r;
}
#else
static int sorgente = -1;
static int leggi(uint64_t da, uint8_t *out, uint32_t n)
{
    return pread(sorgente, out, n, da) == (ssize_t)n ? 0 : -1;
}
static int apri_sorgente(uint64_t *disponibili)
{
    struct stat st;
    const char *p = getenv("ARCHIVIO_FILE");
    if (!p || (sorgente = open(p, O_RDONLY)) < 0 || fstat(sorgente, &st) || (uint64_t)st.st_size <= ZONA)
        return -1;
    *disponibili = st.st_size - ZONA;
    return 0;
}
#endif

/* byte dell'immagine ext4, 0 se non ce n'e' una intera */
static uint64_t immagine(uint64_t disponibili)
{
    static uint8_t sb[4096] __attribute__((aligned(8)));
    if (leggi(ZONA, sb, sizeof sb))
        return 0;
    const uint8_t *s = sb + 1024;
    uint32_t blocchi, log;
    if (s[0x38] != 0x53 || s[0x39] != 0xef)
        return 0;
    memcpy(&blocchi, s + 0x04, 4);
    memcpy(&log, s + 0x18, 4);
    uint64_t n = (uint64_t)le32toh(blocchi) << (10 + (le32toh(log) & 7));
    return n && !(n & 4095) && n <= disponibili ? n : 0;
}

/* ---- NBD ---------------------------------------------------------------------- */
static int tutto(int fd, void *buf, size_t n, int scrivi)
{
    uint8_t *p = buf;
    while (n) {
        ssize_t r = scrivi ? write(fd, p, n) : read(fd, p, n);
        if (r < 0 && errno == EINTR)
            continue;
        if (r <= 0)
            return -1;
        p += r, n -= r;
    }
    return 0;
}

/* una richiesta del kernel; -1 se il dispositivo e' da chiudere */
static int richiesta(int s)
{
    static uint8_t buf[MASSIMO] __attribute__((aligned(8)));
    struct nbd_request q;
    struct nbd_reply r = { .magic = htonl(NBD_REPLY_MAGIC) };
    if (tutto(s, &q, sizeof q, 0) || q.magic != htonl(NBD_REQUEST_MAGIC))
        return -1;
    uint32_t tipo = ntohl(q.type) & 0xffff, n = ntohl(q.len);
    uint64_t da = be64toh(q.from);
    memcpy(r.handle, q.handle, sizeof r.handle);
    if (tipo == NBD_CMD_DISC)
        return -1;
    if (tipo == NBD_CMD_READ && n <= MASSIMO && da <= misura && n <= misura - da && !leggi(ZONA + da, buf, n))
        return tutto(s, &r, sizeof r, 1) || tutto(s, buf, n, 1) ? -1 : 0;
    if (tipo == NBD_CMD_WRITE)              /* il dispositivo e' in sola lettura: si butta e si rifiuta */
        for (uint32_t k; n; n -= k)
            if (k = n < MASSIMO ? n : MASSIMO, tutto(s, buf, k, 0))
                return -1;
    r.error = htonl(tipo == NBD_CMD_FLUSH ? 0 : tipo == NBD_CMD_READ ? EIO : EPERM);
    return tutto(s, &r, sizeof r, 1);
}

static void servi(int s)
{
    struct pollfd p = { s, POLLIN, 0 };
    sigset_t esci;
    sigemptyset(&esci);
    sigaddset(&esci, SIGTERM), sigaddset(&esci, SIGINT), sigaddset(&esci, SIGHUP);
    for (;;) {
        sigprocmask(SIG_UNBLOCK, &esci, NULL);  /* k48nand li trattiene: si esce solo tra due richieste */
        int n = poll(&p, 1, -1);
        sigprocmask(SIG_BLOCK, &esci, NULL);
        if ((n < 0 && errno != EINTR) || (n > 0 && richiesta(s)))
            return;
    }
}

static void scrivi_in(const char *file, const char *testo)
{
    int fd = open(file, O_WRONLY);
    if (fd >= 0) {
        ssize_t r = write(fd, testo, strlen(testo));    /* se non si puo', pazienza */
        (void)r;
        close(fd);
    }
}

#ifndef ARCHIVIO_TEST
/* dispositivo e montaggio su DOVE; il socket da servire, -1 errore */
static int collega(const char *dove)
{
    int s[2], d = open(NBD, O_RDWR | O_CLOEXEC);
    if (d < 0 || socketpair(AF_UNIX, SOCK_STREAM | SOCK_CLOEXEC, 0, s))
        return perror(NBD), -1;
    ioctl(d, NBD_CLEAR_SOCK);
    if (ioctl(d, NBD_SET_BLKSIZE, 4096ul) || ioctl(d, NBD_SET_SIZE_BLOCKS, (unsigned long)(misura / 4096)) ||
        ioctl(d, NBD_SET_FLAGS, (unsigned long)(NBD_FLAG_HAS_FLAGS | NBD_FLAG_READ_ONLY)) ||
        ioctl(d, NBD_SET_SOCK, s[1]))
        return perror("nbd"), -1;
    if (!fork()) {                          /* il kernel lavora dentro questa chiamata finche' il socket e' aperto */
        close(s[0]);
        ioctl(d, NBD_DO_IT);
        ioctl(d, NBD_CLEAR_SOCK);
        _exit(0);
    }
    if (!fork()) {                          /* monta un altro processo: le letture del montaggio le serve il primo */
        close(s[0]), close(s[1]), close(d);
        mkdir(dove, 0755);
        for (int i = 0; i < 100; i++) {
            usleep(100000);
            if (mount(NBD, dove, "ext4", MS_RDONLY | MS_NOSUID | MS_NODEV, "noload"))
                continue;
            scrivi_in(CODA, "512");
            int nulla = open("/dev/null", O_WRONLY);
            if (nulla >= 0)
                dup2(nulla, 1);
            char t[64];
            snprintf(t, sizeof t, "ok %llu", (unsigned long long)misura);
            stato(t);
            /* elenco e inodi subito in memoria: quando `memoria controlla' tiene la NAND (circa 15 s, una volta per
             * avvio) File continua a sfogliare senza fermarsi */
            execl("/bin/busybox", "ls", "-lR", dove, (char *)NULL);
            _exit(0);
        }
        perror("mount");
        stato("errore");
        _exit(1);
    }
    close(s[1]);
    return s[0];
}
#endif

int main(int argc, char **argv)
{
    uint64_t disponibili = 0;
    int s;
    if (argc < 2)
        return fprintf(stderr, "uso: archivio CARTELLA\n"), 2;
    setvbuf(stdout, NULL, _IOLBF, 0);
    scrivi_in("/proc/self/oom_score_adj", "-1000");
    setpriority(PRIO_PROCESS, 0, 10);       /* l'indice si legge senza rallentare l'avvio */
    if (apri_sorgente(&disponibili))
        return stato("errore"), 1;
    if (!(misura = immagine(disponibili)))
        return stato("no"), 0;
    setpriority(PRIO_PROCESS, 0, 0);
#ifdef ARCHIVIO_TEST
    char t[64];
    snprintf(t, sizeof t, "ok %llu", (unsigned long long)misura);
    stato(t);
    s = atoi(argv[1]);                      /* il test da' un socket al posto della cartella */
#else
    signal(SIGCHLD, SIG_IGN);               /* i figli si raccolgono da soli */
    if ((s = collega(argv[1])) < 0)
        return stato("errore"), 1;
#endif
    servi(s);
    return 0;
}
