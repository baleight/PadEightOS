// touchd - daemon touch per iPad 1 (Zephyr2 su SPI1), nolibc.
//   touchd [-g MS] <firmware> [file]        (file: default /tmp/touch.dat)
// -g: pausa tra le due letture di un frame. Senza, sull'iPad ~13% dei frame
// arriva slittato di un byte e il controller si blocca; init.sh usa -g 5.
// Avvia il controller con la sequenza provata dal vivo (= mtprobe boot, modo
// 0x3D1) e pubblica lo stato in 7 int32 LE:
//   x, y, down, n. pressioni, x0, y0, xor dei precedenti
// Se il controller non parte o smette di rispondere esce con errore: init.sh
// lo rilancia e il nuovo avvio lo resetta.
#include <nolibc.h>
#include "zephyr2.h"
#include "zframe.h"

#define CAL_ADDR   0x1000c000u
#define ACK_LOAD   0x4BC1
#define ACK_WRITE  0x4AD1
#define FRAME_MAX  2048
#define LOST_MS    1000      // nessun frame mentre il dito e' giu': rilascio perso
#define PROBE_MS   5000      // a riposo, ogni quanto controllare che sia vivo
#define BAD_MS     200       // idem, dopo una lettura corrotta (il controller resta in attesa)
#define MAX_BAD    20        // letture corrotte di fila prima del reset

static int out_fd = -1;
static void publish(const struct touch *t)
{
    // 7 interi come sempre, poi il secondo dito (x, y, giu') con un controllo che li lega ai primi: chi legge solo
    // i primi 28 byte non si accorge di nulla.
    int r[11] = { t->x, t->y, t->down, t->count, t->x0, t->y0, 0, t->x2, t->y2, t->down && t->down2, 0 }, i;
    for (i = 0; i < 6; i++) r[6] ^= r[i];
    for (i = 0; i < 10; i++) if (i != 6) r[10] ^= r[i];
    lseek(out_fd, 0, SEEK_SET);
    write(out_fd, r, sizeof r);
}

static int power_on(void)
{
    unsigned char v;
    // LDO10 a 3,0 V: con meno il front-end analogico si blocca.
    if (pmu_get(0x15, &v) || v == 0) { printf("PMU: lettura non affidabile\n"); return -1; }
    if (pmu_set(0x27, 0x1a)) { printf("PMU: tensione LDO10 non impostata\n"); return -1; }
    if (!(v & 0x10)) {
        if (pmu_set(0x15, v | 0x10)) { printf("PMU: LDO10 non si accende\n"); return -1; }
        usleep(30000);
    }
    if (pmu_set(0x50, 0x53)) { printf("PMU: clock touch non impostato\n"); return -1; }
    usleep(10000);
    return 0;
}

static int load_firmware(int n)
{
    unsigned char r2[2];
    gpio[T_ATN]  = (gpio[T_ATN] & ~0xE) | 0xA | 0x200;      // ingresso + latch sul fronte
    gpio[T_CS]   = gpio[T_CS] | 3;                          // uscita, alto
    gpio[T_ENDL] = gpio[T_ENDL] | 2; gpio[T_ENDL] &= ~1;    // enable_download basso
    gpio[T_RST] &= ~1; usleep(120000);
    atn_clear(); gpio[T_RST] |= 1;
    int atn = t_wait_atn(200);
    { unsigned char a[2] = {0x1A, 0xA1}; t_cs_xfer(a, 2, r2, 2, 289, 5000); }
    printf("reset: ATN=%d ack=%x%x\n", atn, r2[0], r2[1]);
    usleep(20000);
    spi1_setup(5, 0, 0);
    gpio[T_CS] &= ~1;
    spi1_xfer(fwbuf, n, 0, 0, 5);
    gpio[T_CS] |= 1;
    t_wait_atn(500);
    int ack = t_short_ack(r2);
    if (ack != ACK_LOAD) { printf("firmware rifiutato (ack=%x)\n", ack); return -1; }
    return 0;
}

static int calibrate(void)
{
    static const unsigned reg[4][3] = {        // indirizzo, valore, maschera
        {0x10001C04, 0x18DA,   0x1FFF},
        {0x10001C08, 0x840000, 0xFF0000},
        {0x1000300C, 0x05,     0x85},
        {0x1000304C, 0x20,     0xFFFFFFFF},
    };
    unsigned char c[2] = {0x1F, 0x01}, r2[2];
    unsigned ver = 0;
    int i, n = nor_get_mtcl(calbuf, sizeof calbuf);
    if (n <= 0) { printf("ATTENZIONE: calibrazione assente nella NOR, uso zeri\n"); n = 0; }
    if ((n ? t_load_blob(calbuf, n, CAL_ADDR) : t_load_zero_blob(1024, CAL_ADDR)) != ACK_LOAD) return -1;
    t_bl_read(0x10008FFC, &ver);
    printf("versione %x, calibrazione %d byte\n", ver, n);
    if (ver != 0x5A020028)
        for (i = 0; i < 4; i++)
            if (t_bl_write(reg[i][0], reg[i][1], reg[i][2]) != ACK_WRITE) {
                printf("scrittura %x fallita\n", reg[i][0]); return -1; }
    atn_clear();
    t_cs_xfer(c, 2, r2, 2, 289, 10000);
    usleep(65000);
    if (t_wait_atn(500)) t_short_ack(r2);
    return 0;
}

static int start_reports(void)
{
    static const unsigned char bf[4] = {0x9f, 0x0b, 0x0b, 0x02}, zero[1] = {0};
    unsigned char ex[12] = {0x1D,0x53,0x18,0x00,0x10,0x00,0x00,0x01,0,0,0,0}, r[12];
    unsigned ck = 0;
    int i;
    for (i = 2; i < 10; i++) ck += ex[i];
    ex[10] = ck >> 8; ex[11] = ck;
    atn_clear();
    t_cs_xfer(ex, 12, r, 12, 289, 10000);
    gpio[T_ENDL] |= 1;
    usleep(40000);
    for (i = 0; !z2_alive(); i++) {
        if (i == 4) { printf("il firmware non risponde\n"); return -1; }
        usleep(3000);
    }
    z2_get(0xd1, 1, 0, 0);  z2_get(0xd3, 12, 1, 0); z2_get(0xd0, 8, 0, 0);
    z2_get(0xa1, 6, 0, 0);  z2_get(0xd9, 16, 1, 0);
    z2_set(0xab, zero, 1);
    for (i = 0; i < 2; i++) { z2_set(0xbf, bf, 4); z2_set(0xaf, zero, 1); }
    usleep(150000);
    atn_clear();
    return 0;
}

// Legge un frame. Ritorna i byte letti, 0 se non c'e' nulla, -1 se corrotto.
static int read_frame(unsigned char *f, int seq, int gap)
{
    unsigned char q[16], r[16];
    static unsigned char p[FRAME_MAX];
    unsigned ck = 0;
    int i, len, n;
    memset(q, 0, 16); q[0] = 0xEB; q[1] = seq; z2_fill_sum(q);
    t_cs_xfer(q, 16, r, 16, 289, 1000);
    for (i = 0; i < 14; i++) ck += r[i];
    if ((r[0] & 0xF0) != 0xE0 || (r[14] | (r[15] << 8)) != (int)(ck & 0xFFFF)) return -1;
    len = r[1] | (r[2] << 8);
    if (!len) return 0;
    n = len + 5;
    if (n < 16 + 5 || n > FRAME_MAX) return -1;
    memset(p, 0, n);
    p[0] = 0xEB; p[1] = seq; p[2] = 1; z2_fill_sum(p);
    p[n-2] = p[14]; p[n-1] = p[15];
    if (gap) usleep(gap * 1000);
    t_cs_xfer(p, n, f, n, 289, 1000);
    return zf_valid(f, n) ? n : -1;
}

int main(int argc, char **argv)
{
    static unsigned char f[FRAME_MAX];
    static struct touch t;
    int gap = 0, fd, n = 0, r, seq = 1, bad = 0, dead = 0, i = 1;
    unsigned long frames = 0, errs = 0;
    if (argc > 2 && !strcmp(argv[1], "-g")) { gap = atoi(argv[2]); i = 3; }
    if (i >= argc) { printf("uso: touchd [-g MS] <firmware> [file]\n"); return 1; }

    if (z2_lock()) { printf("bus del touch gia' in uso\n"); return 1; }
    out_fd = open(argc > i+1 ? argv[i+1] : "/tmp/touch.dat", O_WRONLY|O_CREAT|O_TRUNC, 0644);
    if (out_fd < 0) { printf("non apro il file di uscita\n"); return 1; }
    fd = open(argv[i], O_RDONLY);
    if (fd < 0) { printf("non apro %s\n", argv[i]); return 1; }
    while ((r = read(fd, fwbuf + n, sizeof fwbuf - n)) > 0) n += r;
    close(fd);
    if (n < 1024) { printf("firmware troppo corto (%d byte)\n", n); return 1; }

    if (z2_map()) return 1;
    if (power_on() || load_firmware(n) || calibrate() || start_reports()) {
        gpio[T_RST] &= ~1;                     // lascia il controller fermo in reset
        return 2;
    }
    printf("touch attivo\n");

    long last = now_ms();                      // ultimo segno di vita
    for (;;) {
        if (!atn_latched() && atn_pin()) {
            long idle = now_ms() - last;
            if (t.down && idle > LOST_MS) {
                // rilascio senza tap: allontana l'inizio dalla posizione finale
                t.down = t.down2 = 0; t.x0 = t.y0 = -30000; publish(&t);
            }
            if (idle > (bad ? BAD_MS : PROBE_MS)) {
                if (idle > PROBE_MS) t.hold = 0;
                if (z2_alive()) { dead = bad = 0; last = now_ms(); }
                else if (++dead == 3) { printf("il controller non risponde piu' (%lu frame)\n", frames); break; }
                else usleep(100000);
                continue;
            }
            usleep(5000);
            continue;
        }
        atn_clear();
        r = read_frame(f, seq, gap);
        seq = 3 - seq;                         // alterna 1/2 anche in errore, come openiBoot
        if (r > 0) {
            if (!frames++) printf("primo frame ricevuto\n");
            bad = dead = 0; last = now_ms();
            if (zf_update(&t, f, r)) publish(&t);
        } else {                                   // corrotte, o ATN attivo senza dati
            errs++;                                // nel log solo a 1, 2, 4, 8...
            if (!(errs & (errs - 1))) printf("letture scartate: %lu (%lu frame buoni)\n", errs, frames);
            if (++bad == MAX_BAD) {
                printf("%d letture a vuoto di fila (%lu frame buoni)\n", bad, frames);
                break;
            }
        }
        usleep(3000);
    }
    gpio[T_RST] &= ~1;
    return 3;
}
