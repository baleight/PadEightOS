/* suono.c - audio dell'iPad 1: codec CS42L61 (i2c 0, 0x4a), I2S0 e DMA, senza driver nel kernel.
 *
 *   suono servizio     resta in ascolto e suona quello che riceve (16 bit LE, stereo, 48000 Hz) da
 *                      /tmp/suono.sock e, solo dal cavo USB, da 192.168.7.2:3130
 *   suono invia        manda al servizio lo standard input      suono tono   manda due note di prova
 *   suono info         mostra clock e registri, non scrive      suono prova [sec [volume]]   prova diretta con misura
 *
 * Volume: /tmp/suono.vol, da 0 (muto) a 16. Stato: /tmp/suono.stato.
 * Cuffie: quando c'e' uno spinotto nella presa tace l'altoparlante, altrimenti tacciono le cuffie.
 * Sequenze e valori vengono dai driver di iOS 5.1.1 (AppleCS42L61, AppleSamsungI2S, AppleCDMA, AppleS5L8930X) e dal
 * suo device tree: vedi README.md. Il codec e' acceso solo mentre suona. Il DMA legge un anello nella RAM riservata
 * (k48,dma-pool), seconda meta': la prima e' della memoria interna. */
#define _GNU_SOURCE
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdint.h>
#include <unistd.h>
#include <fcntl.h>
#include <errno.h>
#include <poll.h>
#include <signal.h>
#include <time.h>
#include <math.h>
#include <sys/mman.h>
#include <sys/ioctl.h>
#include <sys/stat.h>
#include <sys/socket.h>
#include <sys/un.h>
#include <netinet/in.h>
#include <arpa/inet.h>
#include <linux/i2c.h>
#include <linux/i2c-dev.h>
#ifndef DIR_RUN
#define DIR_RUN "/tmp"
#endif
#ifndef GABBIA
#define GABBIA "/gabbia/tmp"                                    /* la /tmp di chi parla con Internet: la radio, YouTube */
#endif
#define RATE 48000
#define BPS (RATE * 4)
#define VMAX 16

typedef volatile uint32_t reg;
#define POOL_PA 0x4f600000u
#define CHAIN 0x80000u                  /* dall'inizio della RAM riservata */
#define RING 0x90000u
#define RSZ 0x10000u                    /* 64 KB: 341 ms */
#define NSEG 8
#define LEAD 24576u                     /* anticipo sul DMA: 128 ms */
#define CH 0x1a
#define GATE(n) pmgr[(0x1010 + 4 * (n)) / 4]
#define CLK(n) pmgr[(0x40 + 4 * (n)) / 4]
enum { G_CDMA = 0x14, G_AUDIO = 0x1f, G_I2S0 = 0x21, G_PWM = 0x3c, C_NCO0 = 8, C_AUDIO = 0x11 };
enum { P_MUTE = 5, P_RESET = 14 };      /* pin di iOS 0x005 e 0x106, attivi bassi */

static reg *pmgr, *gpio, *pwm, *i2s, *dma; static uint8_t *pool; static int i2c = -1, on, vol = 10, hp;

static long ms(void) { struct timespec t; clock_gettime(CLOCK_MONOTONIC, &t); return t.tv_sec * 1000L + t.tv_nsec / 1000000; }
static void nap(int m) { struct timespec t = {m / 1000, m % 1000 * 1000000L}; nanosleep(&t, 0); }
static void state(const char *s)
{
    int f = open(DIR_RUN "/suono.stato", O_WRONLY | O_CREAT | O_TRUNC | O_CLOEXEC, 0644);
    if (f >= 0) { if (write(f, s, strlen(s)) < 0) {} close(f); }
}
static int read_vol(void)
{
    char b[8] = ""; int f = open(DIR_RUN "/suono.vol", O_RDONLY | O_CLOEXEC), v;
    if (f < 0) return vol;
    v = read(f, b, 7) > 0 ? atoi(b) : vol; close(f);
    return v < 0 ? 0 : v > VMAX ? VMAX : v;
}
#ifndef FINTO
static void *map(int fd, uint32_t pa, uint32_t len)
{
    void *p = mmap(0, len, PROT_READ | PROT_WRITE, MAP_SHARED, fd, pa);
    if (p == MAP_FAILED) { perror("mmap"); exit(1); }
    return p;
}
static int hw_open(void)
{
    char b[64]; int n, fd = open("/proc/device-tree/model", O_RDONLY);
    n = fd < 0 ? 0 : read(fd, b, 63); if (fd >= 0) close(fd);
    b[n > 0 ? n : 0] = 0;
    if (!strstr(b, "K48AP") || access("/proc/device-tree/reserved-memory/dma-pool@4f600000", F_OK)) { fprintf(stderr, "suono: serve l'iPad 1 col kernel 6.12\n"); return -1; }
    if ((fd = open("/dev/mem", O_RDWR | O_SYNC | O_CLOEXEC)) < 0 || (i2c = open("/dev/i2c-0", O_RDWR | O_CLOEXEC)) < 0) { perror("suono"); return -1; }
    pmgr = map(fd, 0xbf100000, 0x2000); gpio = map(fd, 0xbfa00000, 0x1000); pwm = map(fd, 0x83500000, 0x1000);
    i2s = map(fd, 0x84500000, 0x1000); dma = map(fd, 0x87000000, 0x26000); pool = map(fd, POOL_PA, 0xfc000);
    close(fd);
    return 0;
}
static int waitz(reg *r, uint32_t m, const char *what)          /* attende che i bit vadano a zero */
{
    long t = ms();
    while (*r & m) if (ms() - t > 50) { fprintf(stderr, "suono: %s fermo a %08x\n", what, *r); return -1; }
    return 0;
}
static int gate(int n)
{
    long t = ms();
    GATE(n) |= 0xf;
    while ((GATE(n) >> 4 & 0xf) != 0xf) if (ms() - t > 50) { fprintf(stderr, "suono: gate %x fermo a %08x\n", n, GATE(n)); return -1; }
    return 0;
}
static void pin(int n, int v) { gpio[n] = (gpio[n] & ~0x6fu) | 2 | (v != 0); }
static int cw(int r, int v)
{
    uint8_t b[2] = {r & 0x7f, v}; struct i2c_msg m = {0x4a, 0, 2, b}; struct i2c_rdwr_ioctl_data d = {&m, 1};
    return ioctl(i2c, I2C_RDWR, &d) == 1 ? 0 : -1;
}
static int cr(int r)
{
    uint8_t a = r & 0x7f, v; struct i2c_msg m[2] = {{0x4a, 0, 1, &a}, {0x4a, I2C_M_RD, 1, &v}}; struct i2c_rdwr_ioctl_data d = {m, 2};
    return ioctl(i2c, I2C_RDWR, &d) == 2 ? v : -1;
}
static int mk(int r)                                            /* registro del Mikey (0x39), il chip della presa cuffie */
{
    uint8_t a = r | 0x80, v[3]; struct i2c_msg m[2] = {{0x39, 0, 1, &a}, {0x39, I2C_M_RD, 3, v}}; struct i2c_rdwr_ioctl_data d = {m, 2};
    return ioctl(i2c, I2C_RDWR, &d) == 2 ? v[0] : -1;
}
/* AppleCD3282Mikey: bit 3 di 0x0c a 1 = spinotto inserito (letti 05 e 0d). Se il chip non risponde vale l'altoparlante. */
static int hp_read(void) { int v = mk(0x0c); return v >= 0 && v & 8; }
static void cm(int r, int mask, int v) { int o = cr(r); if (o >= 0) cw(r, (o & ~mask) | (v & mask)); }
/* Frequenze come le ricava openiBoot: quattro PLL, poi i divisori. */
static uint32_t pll(int i)
{
    static const uint8_t o[4] = {0, 2, 4, 8}; uint32_t c = pmgr[o[i]];
    return c >> 31 && (c >> 14 & 0x3f) ? (uint64_t)(c >> 3 & 0x3ff) * 48000000u / ((uint64_t)(c >> 14 & 0x3f) << (c & 7)) : 0;
}
static uint32_t src(uint32_t c, uint32_t a, uint32_t b, uint32_t d) { uint32_t s = c >> 28 & 3; return s == 0 ? a : s == 1 ? b : s == 2 ? d : 24000000; }
static uint32_t nco_ref(void)
{
    uint32_t c = CLK(0), cpu = src(c, pll(0), pll(1), pll(2)), d7 = c >> 13 & 0x1f, d8 = c >> 18 & 0x1f, n = CLK(C_NCO0), v, d = n & 0x1f;
    v = src(n, d7 ? cpu / d7 : cpu, d8 ? cpu / d8 : cpu, pll(2));
    return d ? v / d : v;
}
static int nco(uint32_t f)
{
    reg *r = &pmgr[0x100 / 4]; uint32_t fs = nco_ref();
    CLK(C_NCO0) |= 1u << 31; if (waitz(&CLK(C_NCO0), 1u << 30, "NCO_REF0")) return -1;
    r[0] = 1u << 31; if (waitz(r, 1u << 30, "NCO")) return -1;
    r[1] = f * 2; if (waitz(r, 0x200, "NCO")) return -1;
    r[2] = f * 2 - fs; if (waitz(r, 0x200, "NCO")) return -1;
    r[0] = 0x80000400; if (waitz(r, 0x200, "NCO")) return -1;
    r[0] = 0x80000c00; return waitz(r, 0x200, "NCO");
}
#define DR(r) dma[(CH * 0x1000 + (r)) / 4]
static uint32_t dma_pos(void) { uint32_t p = DR(0x10) - (POOL_PA + RING); return p < RSZ ? p & ~3u : p == RSZ ? 0 : ~0u; }
static void dma_stop(void)
{
    long t = ms();
    if (!(dma[0x10 / 4] & 1u << CH)) return;
    DR(0) = 2;
    while ((DR(0) & 0x30000) == 0x10000 && ms() - t < 20) ;
    dma[0x08 / 4] = 1u << CH;
}
static int dma_start(void)
{
    volatile uint32_t *c = (void *)(pool + CHAIN); int i;
    if (gate(G_CDMA)) return -1;
    dma_stop();
    memset(pool + RING, 0, RSZ);
    for (i = 0; i < NSEG; i++) {                                /* anello di comandi: l'ultimo torna al primo */
        volatile uint32_t *s = c + 8 * i; int k;
        s[0] = POOL_PA + CHAIN + 32 * ((i + 1) % NSEG); s[1] = 3; s[2] = POOL_PA + RING + RSZ / NSEG * i; s[3] = RSZ / NSEG;
        for (k = 4; k < 8; k++) s[k] = 0;
    }
    __sync_synchronize();
    for (i = 0; i < NSEG; i++) if (c[8 * i + 1] != 3 || c[8 * i + 2] - POOL_PA - RING >= RSZ) return -1;
    dma[0] = 1u << CH;
    if (!(dma[0x10 / 4] & 1u << CH)) { fprintf(stderr, "suono: canale DMA spento\n"); return -1; }
    DR(0) = 2;
    if (DR(0) & 0xc0000) { DR(0) = 0xc0000; DR(0) = 2; }
    DR(4) = 4 << 16 | 0x80 | 2 << 4 | 1 << 2 | 2;               /* richiesta 4, blocchi di 4, 16 bit, verso la periferica */
    DR(8) = 0x84500410; DR(0xc) = 0; DR(0x14) = POOL_PA + CHAIN;
    DR(0) = 0x1c0009;
    return 0;
}
static void set_vol(void)                                       /* mixer digitale del codec: 3 dB a passo */
{
    int a = vol ? (VMAX - vol) * 3 : 0x3f, h = hp ? a : 0x3f, s = hp ? 0x3f : a;
    /* A 0 il mixer (0x3f) non basta: nel silenzio si sentiva ancora. Si spegne l'amplificatore, i guadagni vanno al minimo di iOS e
     * mix() manda zeri. */
    if (hp || !vol) pin(P_MUTE, 0);
    cw(0x22, vol ? 0 : 0x44); cw(0x20, vol ? 0x0f : 0x34); cw(0x21, vol ? 0 : 0x34);
    cw(0x44, h); cw(0x45, h);                                   /* cuffie, sinistra e destra */
    cw(0x63, s); cw(0x67, s);                                   /* i due amplificatori dell'altoparlante */
}
static void hw_stop(void)
{
    if (!pmgr) return;
    pin(P_MUTE, 0);
    if (on) { cw(0x44, 0x3f); cw(0x45, 0x3f); cw(0x63, 0x3f); cw(0x67, 0x3f); cm(7, 0x2f, 0x2f); cm(6, 1, 1); nap(5); i2s[0x408 / 4] = 0; }
    dma_stop();
    pin(P_RESET, 0);
    pwm[0x18 / 4] = 0; pmgr[0x100 / 4] = 0;
    if (on) { i2s[0x400 / 4] = 0; GATE(G_I2S0) &= ~0xfu; }      /* AUDIO, CDMA e PWM restano come li ha lasciati iBoot o altri */
    on = 0;
}
static int hw_start(void)
{
    int id, i;
    pin(P_MUTE, 0); pin(P_RESET, 0); nap(10);
    if (gate(G_PWM) || gate(G_AUDIO) || gate(G_I2S0)) return -1;
    CLK(C_AUDIO) |= 1u << 31; if (waitz(&CLK(C_AUDIO), 1u << 30, "AUDIO-CLK")) return -1;
    pin(P_RESET, 1); nap(2);
    pwm[0] = 2; pwm[1] = 2; pwm[0x18 / 4] = 0x4003;             /* MCLK: 24 MHz / 4 = 6 MHz */
    nap(2);
    id = cr(1);
    if (id != 0x42) { fprintf(stderr, "suono: il codec non risponde (%d)\n", id); return -1; }
    /* FUN_80a870d4, ramo con MCLK a 6 MHz e codec al seguito dell'I2S */
    cm(0x0a, 0x3f, 0x10); cm(0x1b, 0x40, 0x40); cm(0x10, 0x80, 0); cw(0x22, 0xc4); cw(0x24, 0xc4);
    cm(6, 1, 0); cm(7, 0x0a, 0); cm(0x0c, 0x80, 0); cm(0x10, 0x80, 0x80); cm(0x1b, 5, 5); cm(0x11, 4, 4); cm(0x41, 0x18, 0x18);
    cw(0, 0x99); cw(0x7e, 0xa6); cw(0x7f, 0x6b); cw(0, 0);
    cm(0x26, 3, 1); cm(0x27, 3, 1); nap(75);
    /* ingressi spenti (FUN_80a87654 con 0), voce spenta (FUN_80a86e08) */
    cm(6, 0x5e, 0x5e); cw(0x6a, 0);
    for (i = 0; i < 4; i++) { static const uint8_t m[4] = {0, 1, 4, 5}; cw(0x5a + m[i], 0x3f); cw(0x52 + m[i], 0x3f); }
    cm(7, 0x40, 0x40); cm(0x0d, 0x84, 0x80); cm(7, 0x80, 0x80);
    /* uscite mute finche' i dati non scorrono */
    for (i = 0x42; i < 0x52; i++) cw(i, 0x3f);
    for (i = 0x62; i < 0x6a; i++) cw(i, 0x3f);
    if (dma_start()) return -1;
    i2s[0x810 / 4] = 0xc8000300;                                /* reg dell'audio-data in iOS: 0 0 3000081 4 1000 4 c8000300 0 */
    i2s[0x43c / 4] = 1; i2s[0x404 / 4] = 0x3000081; i2s[0x430 / 4] = 0x1000; i2s[0x408 / 4] = 0; i2s[0x434 / 4] = 0;
    i2s[0x440 / 4] = 0; i2s[0x400 / 4] = 1;
    i2s[0x408 / 4] = 6;
    on = 1;
    if (nco(RATE * 32)) return -1;
    cm(7, 0x20, 0);
    /* Guadagni in complemento a due, 0 = 0 dB: cuffie 0x22 (1 dB), altoparlante 0x20 e 0x21 (0,5 dB). iOS scrive
     * indice + 0x44 e indice + 0x34, dove l'indice 0 e' il minimo (-60 e -102 dB), non 0 dB. Il primo amplificatore
     * vuole 7,5 dB in piu' (12,5 - 5: spkr_out-gain-db meno rcvr_out-gain-db). Il volume e' nel mixer. */
    cm(7, 0x0f, 0x02); cm(0x1b, 0x33, 0);          /* i tre guadagni li scrive set_vol */
    { uint8_t b[2] = {0, 1}; struct i2c_msg m = {0x39, 0, 2, b}; struct i2c_rdwr_ioctl_data d = {&m, 1}; ioctl(i2c, I2C_RDWR, &d); }    /* Mikey acceso */
    hp = !!hp_read(); set_vol(); nap(10);
    pin(P_MUTE, !hp && vol);
    return 0;
}
static void ring_put(uint32_t at, const int16_t *s, uint32_t n)
{
    volatile uint32_t *d = (void *)(pool + RING); uint32_t i; const uint32_t *w = (const void *)s;
    for (i = 0; i < n; i += 4) d[((at + i) & (RSZ - 1)) / 4] = w[i / 4];
}
static void info(void)
{
    static const uint8_t g[] = {G_CDMA, G_AUDIO, G_I2S0, G_PWM}; unsigned i;
    for (i = 0; i < 4; i++) printf("gate %02x = %08x\n", g[i], GATE(g[i]));
    for (i = 0; i < 4; i++) printf("PLL%u = %u Hz\n", i, pll(i));
    printf("clk0 %08x  nco_ref %08x -> %u Hz  audio-clk %08x\n", CLK(0), CLK(C_NCO0), nco_ref(), CLK(C_AUDIO));
    printf("nco0 %08x %08x %08x\n", pmgr[0x40], pmgr[0x41], pmgr[0x42]);
    printf("cuffie %s (Mikey 0x0c = %02x)\n", hp_read() ? "inserite" : "assenti", mk(0x0c));
    printf("pin muto %08x  pin reset %08x\n", gpio[P_MUTE], gpio[P_RESET]);
    printf("dma acceso %08x %08x\n", dma[4], dma[5]);
}
#else   /* prova sul PC: il "DMA" avanza con l'orologio e quello che suona finisce in un file */
static uint8_t fring[RSZ]; static long ft; static int fout = -1; static uint32_t fpos;
static int hw_open(void) { return 0; }
static void set_vol(void);
static int hw_start(void) { memset(fring, 0, RSZ); ft = ms(); fpos = 0; on = 1; set_vol(); if (fout < 0) fout = open(DIR_RUN "/uscita", O_WRONLY | O_CREAT | O_APPEND, 0644); return access(DIR_RUN "/guasto", F_OK) ? 0 : -1; }
static int hp_read(void) { return !access(DIR_RUN "/cuffie", F_OK); }
static void pin(int n, int v) { (void)n; (void)v; }
static void hw_stop(void) { on = 0; }
static void set_vol(void) { FILE *f = fopen(DIR_RUN "/vol.applicato", "w"); if (f) { fprintf(f, "%d%s", vol, hp ? " cuffie" : ""); fclose(f); } }
static uint32_t dma_pos(void)
{
    uint32_t p = (uint32_t)((ms() - ft) * (BPS / 1000));
    while (fpos != p) { if (write(fout, fring + (fpos & (RSZ - 1)), 4) < 0) {} fpos += 4; }
    return p & (RSZ - 1);
}
static void ring_put(uint32_t at, const int16_t *s, uint32_t n) { uint32_t i; for (i = 0; i < n; i++) fring[(at + i) & (RSZ - 1)] = ((const uint8_t *)s)[i]; }
static void info(void) {}
#endif

/* ---- servizio ---- */
#define NCL 4
#define CB 65536
#define PRIME 12288                                             /* 64 ms prima di partire, per non singhiozzare */
static struct { int fd, n, eof, go; uint8_t *b; } cl[NCL];
static volatile sig_atomic_t quit;
static void on_quit(int s) { (void)s; quit = 1; }
static void drop(int i) { close(cl[i].fd); cl[i].fd = -1; }
static void take(int fd)
{
    struct sockaddr_in a = {0}; socklen_t al = sizeof a; int c = accept4(fd, (void *)&a, &al, SOCK_CLOEXEC | SOCK_NONBLOCK), i;
    if (c < 0) return;
    if (a.sin_family == AF_INET && ntohl(a.sin_addr.s_addr) >> 8 != 0xc0a807) { close(c); return; }     /* solo dal cavo, non dal Wi-Fi */
    for (i = 0; i < NCL; i++) if (cl[i].fd < 0) { cl[i].fd = c; cl[i].n = cl[i].eof = cl[i].go = 0; return; }
    close(c);
}
static void mix(int16_t *out, uint32_t n)
{
    int32_t acc[2048]; uint32_t k, m = n / 2; int i;
    memset(acc, 0, m * 4);
    for (i = 0; i < NCL; i++) {
        uint32_t u = 0; int16_t *s = (void *)cl[i].b;
        if (cl[i].fd < 0) continue;
        if (!cl[i].go && (cl[i].n >= PRIME || cl[i].eof)) cl[i].go = 1;
        if (cl[i].go) {
            u = (uint32_t)cl[i].n & ~3u; if (u > n) u = n;
            for (k = 0; k < u / 2; k++) acc[k] += s[k];
            memmove(cl[i].b, cl[i].b + u, cl[i].n - u); cl[i].n -= u;
            if (u < n && !cl[i].eof) cl[i].go = 0;              /* a secco: si riparte con un po' di scorta */
        }
        if (cl[i].eof && cl[i].n < 4) drop(i);
    }
    if (!vol) { memset(out, 0, n); return; }                    /* muto: silenzio gia' nei dati */
    for (k = 0; k < m; k++) out[k] = acc[k] > 32767 ? 32767 : acc[k] < -32768 ? -32768 : acc[k];
}
static int listen_unix(const char *dove)                        /* aperto anche a chi non e' root: i programmi in gabbia (desktop/gabbia.h) che possono suonare */
{
    struct sockaddr_un a = {.sun_family = AF_UNIX}; int f = socket(AF_UNIX, SOCK_STREAM | SOCK_CLOEXEC | SOCK_NONBLOCK, 0);
    strncpy(a.sun_path, dove, sizeof a.sun_path - 1); unlink(dove);
    if (f < 0 || bind(f, (void *)&a, sizeof a) || chmod(dove, 0666) || listen(f, 4)) { if (f >= 0) close(f); return -1; }
    return f;
}
static int listen_usb(void)                                     /* l'indirizzo compare dopo l'avvio dell'USB: si riprova. Legato a usb0: Linux risponde a quell'indirizzo anche dal Wi-Fi */
{
#ifdef FINTO
    return -1;
#endif
    struct sockaddr_in a = {.sin_family = AF_INET, .sin_port = htons(3130)}; int one = 1, f = socket(AF_INET, SOCK_STREAM | SOCK_CLOEXEC | SOCK_NONBLOCK, 0);
    inet_pton(AF_INET, "192.168.7.2", &a.sin_addr);
    if (f < 0) return -1;
    setsockopt(f, SOL_SOCKET, SO_REUSEADDR, &one, sizeof one);
    if (setsockopt(f, SOL_SOCKET, SO_BINDTODEVICE, "usb0", 5) || bind(f, (void *)&a, sizeof a) || listen(f, 4)) { close(f); return -1; }
    return f;
}
static int service(void)
{
    int lu, lg, lt = -1, i, bad = 0, hq = 0; uint32_t last = 0; uint64_t played = 0, wr = 0; long busy = 0, chk = 0, retry = 0, moved = 0;
    static int16_t buf[2048];
    for (i = 0; i < NCL; i++) { cl[i].fd = -1; if (!(cl[i].b = malloc(CB))) return 1; }
    signal(SIGPIPE, SIG_IGN); signal(SIGTERM, on_quit); signal(SIGINT, on_quit); signal(SIGHUP, SIG_IGN);
    if ((lu = listen_unix(DIR_RUN "/suono.sock")) < 0) { perror("suono.sock"); return 1; }
    lg = access(GABBIA, W_OK) ? -1 : listen_unix(GABBIA "/suono.sock");
    hw_stop(); state("pronto\n");
    while (!quit) {
        struct pollfd p[3 + NCL]; int act = 0; long now;
        if (lt < 0 && ms() - retry > 3000) { retry = ms(); lt = listen_usb(); }
        p[0] = (struct pollfd){lu, POLLIN, 0}; p[1] = (struct pollfd){lt, POLLIN, 0}; p[2 + NCL] = (struct pollfd){lg, POLLIN, 0};
        for (i = 0; i < NCL; i++) p[2 + i] = (struct pollfd){cl[i].fd >= 0 && !cl[i].eof && cl[i].n < CB ? cl[i].fd : -1, POLLIN, 0};
        for (i = 0; i < NCL; i++) act |= cl[i].fd >= 0;
        if (on) nap(15);                                        /* 60 giri al secondo bastano: l'anello ne tiene 340 ms */
        poll(p, 3 + NCL, on ? 0 : lt < 0 ? 3000 : -1);
        if (p[0].revents) take(lu);
        if (p[1].revents) take(lt);
        if (p[2 + NCL].revents) take(lg);
        for (i = 0; i < NCL; i++) if (p[2 + i].revents && cl[i].fd >= 0) {
            int r;
            if (p[2 + i].revents & POLLERR) { cl[i].eof = 1; cl[i].n = 0; act = 1; continue; }     /* chiusa di colpo (pausa): via anche i dati gia' arrivati */
            r = read(cl[i].fd, cl[i].b + cl[i].n, CB - cl[i].n);
            if (r > 0) cl[i].n += r; else if (r == 0) cl[i].eof = 1; else if (errno != EAGAIN) cl[i].eof = 1, cl[i].n = 0;     /* chiusa di colpo (pausa): silenzio subito */
            act = 1;
        }
        now = ms();
        if (act) busy = now;
        if (act && !on) {
            vol = read_vol(); hq = 0;
            if (hw_start()) {
                hw_stop(); state("errore\n");
                for (i = 0; i < NCL; i++) if (cl[i].fd >= 0) drop(i);
                if (++bad >= 5) { fprintf(stderr, "suono: troppi errori\n"); return 1; }
                continue;
            }
            last = 0; played = 0; wr = 4096; bad = 0; moved = now; state("suona\n");
        }
        if (!on) continue;
        {   uint32_t q = dma_pos();
            if (q == ~0u) { fprintf(stderr, "suono: DMA fuori posto\n"); hw_stop(); continue; }
            if (q != last) moved = now;
            played += (q - last) & (RSZ - 1); last = q; }
        if (now - moved > 300) { fprintf(stderr, "suono: DMA fermo\n"); hw_stop(); state("errore\n"); for (i = 0; i < NCL; i++) if (cl[i].fd >= 0) drop(i); if (++bad >= 5) return 1; continue; }
        if (wr < played + 512) wr = (played + 1024) & ~3ull;    /* arrivati tardi */
        while (wr < played + LEAD) { uint32_t n = played + LEAD - wr; if (n > sizeof buf) n = sizeof buf; mix(buf, n); ring_put(wr, buf, n); wr += n; }
        if (now - chk > 60) { int v = read_vol(); chk = now; if (v != vol) { vol = v; set_vol(); pin(P_MUTE, !hp && vol); }
            /* presa cuffie: conta un cambio visto in tre letture di fila, per non inseguire i contatti dello spinotto */
            if (!!hp_read() == hp) hq = 0; else if (++hq >= 3) { hq = 0; hp = !hp; set_vol(); pin(P_MUTE, !hp && vol); } }
        if (now - busy > 2500) { hw_stop(); state("pronto\n"); }
    }
    hw_stop(); unlink(DIR_RUN "/suono.sock"); if (lg >= 0) unlink(GABBIA "/suono.sock"); unlink(DIR_RUN "/suono.stato");
    return 0;
}
static int dial(void)
{
    struct sockaddr_un a = {.sun_family = AF_UNIX, .sun_path = DIR_RUN "/suono.sock"}; int f = socket(AF_UNIX, SOCK_STREAM, 0);
    if (f < 0 || connect(f, (void *)&a, sizeof a)) { perror("suono: servizio assente"); exit(1); }
    return f;
}
static int put(int f, const void *b, int n) { const char *p = b; while (n > 0) { int r = write(f, p, n); if (r <= 0) return -1; p += r; n -= r; } return 0; }
static void tone(int16_t *b, int n, int at, double hz, int len) /* nota che si spegne dolcemente */
{
    int i;
    for (i = 0; i < n; i++) {
        double t = (double)(at + i) / RATE, e = at + i >= len ? 0 : fmin(1, t * 200) * (1 - (double)(at + i) / len);
        b[2 * i] = b[2 * i + 1] = (int16_t)(9000 * e * sin(2 * M_PI * hz * t));
    }
}
int main(int argc, char **argv)
{
    const char *c = argc > 1 ? argv[1] : ""; static int16_t b[4096]; int i, r, f;
    if (!strcmp(c, "servizio")) return hw_open() ? 1 : service();
    if (!strcmp(c, "info")) { if (hw_open()) return 1; info(); return 0; }
    if (!strcmp(c, "invia")) { f = dial(); while ((r = read(0, b, sizeof b)) > 0) if (put(f, b, r)) return 1; return 0; }
    if (!strcmp(c, "tono")) {
        f = dial();
        for (r = 0; r < 2; r++) for (i = 0; i < RATE * 3 / 10; i += 1440) { tone(b, 1440, i, r ? 880 : 660, RATE * 3 / 10); if (put(f, b, 1440 * 4)) return 1; }
        return 0;
    }
    if (!strcmp(c, "prova")) {
        uint32_t last = 0, q; uint64_t pl = 0, wr = 4096; long t0, t1; int sec = argc > 2 ? atoi(argv[2]) : 2;
        if (argc > 3) vol = atoi(argv[3]);
        if (hw_open()) return 1;
        info(); fflush(stdout);
        if (hw_start()) { hw_stop(); return 1; }
        t0 = ms();
        while ((t1 = ms()) - t0 < sec * 1000) {
            q = dma_pos(); if (q == ~0u) { printf("DMA fuori posto\n"); break; }
            pl += (q - last) & (RSZ - 1); last = q;
            while (wr < pl + LEAD) { for (i = 0; i < 256; i++) b[2 * i] = b[2 * i + 1] = 6000 * sin(2 * M_PI * 440 * (double)(wr / 4 + i) / RATE); ring_put(wr, b, 1024); wr += 1024; }
            nap(10);
        }
        printf("%llu byte in %ld ms: %lld Hz\n", (unsigned long long)pl, t1 - t0, (long long)(pl / 4 * 1000 / (t1 - t0)));
#ifndef FINTO
        printf("CSR %08x MAR %08x CAR %08x DBR %08x  I2S %08x %08x %08x stato %08x\ncodec:", DR(0), DR(0x10), DR(0x14), DR(0xc), i2s[0x100], i2s[0x101], i2s[0x102], i2s[0x10f]);
        for (i = 1; i < 0x70; i++) printf("%s%02x", i % 16 == 1 ? "\n  " : " ", cr(i));
        printf("\n");
#endif
        hw_stop();
        return 0;
    }
    fprintf(stderr, "uso: suono servizio | invia | tono | info | prova [secondi [volume 0-16]]\n");
    return 2;
}
